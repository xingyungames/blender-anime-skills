"""Blender 4.5 CLI. Audit a neutral eye or add a non-destructive one-eye prototype."""
from pathlib import Path
from math import sin, cos, pi, sqrt
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
import sys, json, argparse
import bpy
import numpy as np

def unit(a):
    v=V(a)
    if len(v)!=3 or v.length<1e-7: raise ValueError("invalid 3D axis")
    return v.normalized()

def smooth(x):
    x=min(1,max(0,x))
    return x*x*(3-2*x)

def arch(u,p):
    # Piecewise parabolas meeting at a horizontal tangent.
    return max(0,1-((u-p)/(p if u<p else 1-p))**2)

def trace_fit(trace):
    # Horizontal coordinates go from tear duct to actual outer canthus, excluding the wing.
    (x0,y0),(x1,y1)=trace["upper"][0],trace["upper"][-1]
    w=x1-x0
    if abs(w)<1 or trace["lower"][0]!=[x0,y0] or trace["lower"][-1]!=[x1,y1]:
        raise ValueError("Trace must share inner and outer endpoints")
    def curve(points):
        x=np.array([(p[0]-x0)/w for p in points])
        y=np.array([(y0+(y1-y0)*u-p[1])/abs(w) for u,p in zip(x,points)])
        if len(x)<3 or x[0]!=0 or x[-1]!=1 or np.any(np.diff(x)<=0):
            raise ValueError("Trace X must be strictly ordered from inner to outer canthus.")
        slopes=np.diff(y)/np.diff(x)
        derivatives=[slopes[0]]+[0 if l*r<=0 else 2*l*r/(l+r) for l,r in zip(slopes,slopes[1:])]+[slopes[-1]]
        def interp(u):
            j=max(0,min(len(x)-2,int(np.searchsorted(x,u))-1))
            dx=x[j+1]-x[j];v=(u-x[j])/dx
            return float((1-smooth(v))*y[j]+smooth(v)*y[j+1]+dx*v*(1-v)*((1-v)*derivatives[j]-v*derivatives[j+1]))
        return interp
    high,low,ink=[curve(trace[k]) for k in ['upper','lower','ink_top']]
    for i in range(1,200):
        u=i/200
        if not low(u)<high(u)<=ink(u)+1e-5:raise ValueError("Crossing contours in trace")
    return high,low,ink

def pigment(h):
    x=np.array(list(bytes.fromhex(h)),float)/255
    return np.where(x<.04045,x/12.92,((x+.055)/1.055)**2.4)

def sample_surface(o,dg):
    if not o or o.type!='MESH': raise ValueError("Expected an existing mesh")
    obj=o.evaluated_get(dg);m=obj.data;M=obj.matrix_world.copy()
    co=[M@v.co for v in m.vertices]
    return BVHTree.FromPolygons(co,[p.vertices[:] for p in m.polygons])

class Frame:
    def __init__(self,c):
        self.c=c
        self.F=F=unit(c["forward"]);up=unit(c["up"])
        self.Z=Z=unit(up-F*up.dot(F))
        self.A=V(c["inner"]);delta=V(c["outer"])-self.A
        axis=delta-F*delta.dot(F)-Z*delta.dot(Z)
        self.W=axis.length;self.X=unit(axis)
        self.slope=delta.dot(Z)/self.W
        self.side=1 if self.X.cross(Z).dot(F)>0 else -1
    def xyz(self,u,z,d):
        return self.A+self.W*(u*self.X+z*self.Z+d*self.F)
    def local(self,p):
        q=(p-self.A)/self.W
        return q.dot(self.X),q.dot(self.Z),q.dot(self.F)
    def cast(self,tree,u,z):
        hit=tree.ray_cast(self.xyz(u,z,1.6),-self.F,3.2*self.W)[0]
        return self.local(hit)[2] if hit is not None else None

def audit(f,skin,eye):
    rows=[]
    for u in np.linspace(.04,.96,21):
        u=float(u);z=u*f.slope
        e=f.cast(eye,u,z);d=f.cast(skin,u,z)
        if e is not None:rows.append((u,e,d))
    if len(rows)<9 or rows[-1][0]-rows[0][0]<.58:
        raise ValueError("Eye ray coverage too low. Check anchors, axes, object and gaze.")
    x=np.array([i[0] for i in rows]);y=np.array([i[1] for i in rows])
    residual=y-np.polyval(np.polyfit(x,y,1),x)
    gap=[e-d for u,e,d in rows if d is not None and abs(e-d)<.22]
    def val(u):return round(float(np.interp(u,x,y)),6)
    report=dict(width_BU=f.W,samples=len(rows),depth_W=[val(t) for t in [.1,.35,.5,.65,.9]],
                section_sag_W=(val(.5)-.5*(val(.1)+val(.9))),
                section_rms_W=float(np.mean(residual**2)**.5),outer_drop_W=val(.65)-val(.9),
                paired_samples=len(gap),gap_W=[min(gap),float(np.median(gap)),max(gap)] if gap else None)
    print('EYE_AUDIT '+json.dumps(report))
    return report

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--config",required=True)
    parser.add_argument("--out",help="New blend only. Omit for read-only measurements.")
    a=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    c=json.loads(Path(a.config).read_text(encoding='utf-8-sig'))
    s=bpy.context.scene;f=Frame(c);dg=bpy.context.evaluated_depsgraph_get()
    skin=sample_surface(s.objects.get(c["skin"]),dg)
    if c.get("source_eye"):
        if c["source_eye"]==c["skin"]:raise ValueError('Skin and white must be distinct meshes')
        audit(f,skin,sample_surface(s.objects.get(c["source_eye"]),dg))
    if not a.out:
        if not c.get("source_eye"): raise ValueError("Need source_eye to audit")
        return
    path=Path(a.out).resolve()
    if not bpy.app.background or path.suffix.lower()!='.blend' or path.exists() or not path.parent.is_dir():
        raise ValueError("Use background mode and a new .blend path with existing parent")
    tag=c["tag"]
    if not tag or tag in bpy.data.collections:raise ValueError("Choose a new unique tag")
    for a0,b0 in zip(c["lower_ink"],c["lower_ink"][1:]):
        if b0[0]<a0[1]:raise ValueError("lower_ink intervals must be ordered without overlap")
    for name,lo,hi in [('height',.15,.92),('peak',.2,.8),('lower_peak',.2,.8),('upper_share',.2,.8),
      ('camber',0,.12),('edge_gap',.001,.04),('lid_thickness',.015,.20),('wing',.01,.38),
      ('iris_u',.22,.78),('iris_width',.26,.9),('top_cover',0,.48),('bottom_cover',0,.24),('pupil_width',.08,.64)]:
        if not lo<=c[name]<=hi:raise ValueError(name+' outside prototype range')
    H=c['height'];p=c['peak'];q=c['lower_peak'];r=c['upper_share'];cu=c['iris_u']
    trace=c.get('trace')
    if trace:
        high,low,top=trace_fit(trace)
        H=max(high(i/160)-low(i/160) for i in range(161))
    def limits(u,t):
        base=u*f.slope
        shut=base-.14*H*arch(u,.54)
        lo=base-(1-r)*H*arch(u,q)
        hi=base+r*H*arch(u,p)
        if trace:lo,hi=base+low(u),base+high(u)
        return (lo*(1-t)+t*(shut-.00015),hi*(1-t)+t*(shut+.00015))
    lo,hi=limits(cu,0)
    diameter=(hi-lo)/(1-c['top_cover']-c['bottom_cover'])
    cz=hi+diameter*(c['top_cover']-.5)
    print('EYE_FIT',dict(slope=f.slope,diameter_W=diameter,center_z_W=cz))
    for n in c.get("mute",[]):
        obj=s.objects.get(n)
        if not obj or obj.type!="MESH" or n==c['skin']:
            raise ValueError("Check mute, only old mesh parts allowed: "+n)
        obj.hide_render=True;obj.hide_set(True)
    coll=bpy.data.collections.new(tag);s.collection.children.link(coll)
    def add(n,data):
        o=bpy.data.objects.new(tag+'.'+n,data);coll.objects.link(o);return o
    ctrl=add('Controls',None);ctrl.empty_display_size=.075*f.W;ctrl.location=f.xyz(.5,0,0)
    for prop,lim in [('Blink',(0,1)),('LookX',(-1,1)),('LookY',(-1,1))]:
        ctrl[prop]=0.;ctrl.id_properties_ui(prop).update(min=float(lim[0]),max=float(lim[1]),default=0.)
    def driver(fc,prop,expr):
        d=fc.driver;d.type='SCRIPTED';v=d.variables.new();v.name='t';v.type='SINGLE_PROP'
        v.targets[0].id=ctrl;v.targets[0].data_path='["'+prop+'"]';d.expression=expr
    # Positive d is forward, in horizontal eye widths. Reject through-head hits.
    from functools import lru_cache
    @lru_cache(None)
    def depth(u,z):
        d=f.cast(skin,u,z)
        if d is None or abs(d-u*(V(c['outer'])-f.A).dot(f.F)/f.W)>.48:
            raise ValueError("Missing skin support at u,z="+str((u,z))+"; inspect hole or winding")
        return d
    def pos(u,z,push):return f.xyz(u,z,depth(u,z)+push)
    def material(n,col):
        mat=bpy.data.materials.new(tag+'.'+n);mat.use_nodes=True;nt=mat.node_tree;nt.nodes.clear()
        mat.diffuse_color=(*col,1);em=nt.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(*col,1)
        out=nt.nodes.new('ShaderNodeOutputMaterial');out.location=(320,0);nt.links.new(em.outputs[0],out.inputs[0])
        return mat
    ink=material('Upper',pigment(c['ink']))
    faint=material('Lower',pigment(c['ink'])*.68+pigment('F1ABA2')*.32)
    crease=material('Fold',pigment('B86F78'))
    white=material('Iris',pigment(c['white']))
    def patch(n,mat,m,k,fn,thick=0):
        def pts(t):return [fn(i/m,j/k,t) for j in range(k+1) for i in range(m+1)]
        faces=[]
        for j in range(k):
            for i in range(m):
                a=j*(m+1)+i;face=[a,a+1,a+m+2,a+m+1]
                faces.append(face[::f.side])
        mesh=bpy.data.meshes.new(tag+'.'+n);mesh.from_pydata(pts(0),[],faces);mesh.update()
        o=add(n,mesh);mesh.materials.append(mat);o.visible_shadow=False
        o.shape_key_add(name='Basis',from_mix=False)
        for t,name,expr in [(.5,'Half','1-abs(2*t-1)'),(1,'Close','max(0,2*t-1)')]:
            key=o.shape_key_add(name=name,from_mix=False)
            for v,co in zip(key.data,pts(t)):v.co=co
            driver(key.driver_add('value'),'Blink',expr)
        if thick:
            md=o.modifiers.new('Thickness','SOLIDIFY');md.thickness=f.W*thick;md.offset=-1
        return o
    gap=c['edge_gap'];camber=c['camber'];T=c['lid_thickness']
    def bowl(u,v):return gap+camber*4*u*(1-u)*4*v*(1-v)
    def sclera(u,v,t):
        u=.0003+.9994*u;a,b=limits(u,t)
        return pos(u,a+v*(b-a),bowl(u,v)*(1-t**6)-t**6*.025)
    eye=patch('White',white,80,28,sclera)
    def band(u,v,t):
        a,b=limits(u,t)
        width=T*(.10+.76*arch(u,.69)+.18*smooth((u-.67)/.26))*(1-.45*t)
        if trace:
            width=(1-t)*max(.002,(top(u)-high(u))*T/.12)+t*width
        width*=.025+.975*smooth(u/.072)
        z=b+(v-.028)*width-.060*smooth((u-.89)/.11)*(1-v)*(1-.7*t)
        return pos(u,z,gap+smooth(u/.115)*(.014+.009*sin(pi*v)))
    patch('Upper',ink,88,6,band,.014)
    def join(u,v,t):
        u=.0003+.9994*u
        edge=band(u,0,t);_,z,d=f.local(edge)
        return f.xyz(u,z,(1-v)*(depth(u,z)+gap-.002)+v*d)
    patch('Contact',ink,88,2,join)
    # Measure actual lower edge of the lash strip, including overlap.
    rim_z=f.local(band(cu,0,0))[1]
    cover=(cz+diameter*.5-rim_z)/diameter
    visible=(rim_z-lo)/diameter
    print("EYE_DESIGN "+json.dumps(dict(cover=cover,visible_fraction=visible,
          width_W=c["iris_width"],height_W=diameter,opening_W=hi-lo,
          lid_width_W=f.local(band(cu,1,0))[1]-rim_z,
          lower_ink_fraction=sum(b-a for a,b in c["lower_ink"]))))
    if not 0<visible<=1:raise ValueError("Invalid vertical iris exposure")
    def wing(u,v,t):
        x=.905+u*(.095+c['wing'])
        root=band(.905,v,t);end=band(1,v,t)
        yr=f.local(root)[1];ye=f.local(end)[1];tip=f.slope+.028+.04*t
        g=min(1,(x-.905)/.095)
        z=yr*(1-g)+ye*g if x<=1 else tip+(ye-tip)*max(0,1-(x-1)/c['wing'])**1.8
        return pos(x,z,gap+.018+.001*v)
    patch('Wing',ink,40,4,wing,.007)
    for j,(base,length) in enumerate([(.60,.165),(.79,.20)]):
        def flick(u,v,t):
            x=base+length*u
            z=f.local(band(base,.83-.55*t,t))[1]+(.052-.15*t)*u**2.5+.038*v*(1-u)**1.4
            return pos(x,z,gap+.024)
        patch('Flick'+str(j),ink,20,2,flick)
    for j,(a,b) in enumerate(c['lower_ink']):
        if not 0<a<b<1:raise ValueError("lower_ink intervals must be internal")
        def tick(u,v,t):
            x=a+u*(b-a);z=limits(x,t)[0]+.010*(v-.72)*sin(pi*u)
            return pos(x,z,gap+.006-.042*t**4)
        patch('Lower'+str(j),faint,26,2,tick)
    if c['lower_ink']:
        for j,x0 in enumerate([.562,.642,.762]):
            if not any(l<=x0<=r for l,r in c['lower_ink']):continue
            def lash(u,v,t):
                x=x0+.025*u+.014*(v-.5)*(1-u)
                return pos(x,limits(x0,t)[0]-.021*u,gap+.009-.049*t**4)
            patch("Fine"+str(j),faint,10,2,lash)
    def fold(u,v,t):
        x=.04+.69*u;z=f.local(band(x,1,t))[1]+.020+.073*arch(u,.42)+.012*v*sin(pi*u)
        return pos(x,z,.006-.022*t**3)
    patch('Crease',crease,44,2,fold)
    paint(eye,white,f,c,diameter,cu,cz,add,driver)
    bpy.context.view_layer.update()
    audit(f,skin,sample_surface(eye,bpy.context.evaluated_depsgraph_get()))
    bpy.ops.wm.save_as_mainfile(filepath=str(path),copy=True,compress=True,relative_remap=True)
    if not path.is_file(): raise RuntimeError("Output missing")

def paint(eye,mat,f,c,diameter,cu,cz,add,driver):
    # Project the intact painted iris after eyelid deformation. Fixed upper shadow uses a separate UV.
    scale=max(1.65,diameter*1.42)
    data=bpy.data.cameras.new(c['tag']+'.UV');data.type='ORTHO';data.ortho_scale=f.W*scale
    cam=add('Projection',data);cam.hide_render=True;cam.hide_set(True)
    cam.rotation_euler=Matrix((f.side*f.X,f.Z,f.F)).transposed().to_euler()
    origin=f.xyz(cu,cz,1.82);cam.location=origin
    # Move the origin along two axes via a guide parent.
    pan=add('Gaze',None);pan.empty_display_size=.02*f.W;cam.parent=pan
    for i in range(3):
        driver(pan.driver_add('location',i),'LookX','t*'+str(f.W*.135*f.X[i]*f.side))
        driver(cam.driver_add('location',i),'LookY',str(origin[i])+'+t*'+str(f.W*.094*f.Z[i]))
    m=eye.data;uv=m.uv_layers.new(name='Iris');m.uv_layers.new(name='Lid')
    for l in m.loops:
        i=l.vertex_index;u,z,d=f.local(m.vertices[i].co)
        m.uv_layers['Iris'].data[l.index].uv=(.5+f.side*(u-cu)/scale,.5+(z-cz)/scale)
        m.uv_layers['Lid'].data[l.index].uv=(i%81/80,i//81/28)
    mod=eye.modifiers.new('Stable iris','UV_PROJECT');mod.uv_layer='Iris';mod.projectors[0].object=cam
    n=768;axis=((np.arange(n)+.5)/n-.5)*scale
    x=axis[None,:]/(.5*c['iris_width']);z=axis[:,None]/(.5*diameter)
    r=np.hypot(x,z);angle=np.arctan2(z,x)
    def blend(a,b,t):return a+(b-a)*np.clip(t,0,1)[...,None]
    dark=pigment(c['iris_dark']);light=pigment(c['iris_light']);white=pigment(c['white'])
    strands=(.018*np.sin(angle*63+4*r)+.012*np.sin(angle*94-7*r))*np.clip((r-.3)*4,0,1)
    color=blend(dark,light,((.53-.62*z).clip(0,1))**1.45+strands)
    color=blend(color,dark*.66,(r-.87)*10)
    color=blend(color,dark*.65,(1-np.hypot(x/c['pupil_width'],z/.284))*20)
    for dx,dz,w in [(-.39,.235,.106),(-.025,.19,.076),(.43,-.47,.038)]:
        color=blend(color,np.array([1.,.93,.98]),(1-np.hypot((x-dx)/w,(z-dz)/(.8*w)))*12)
    rgba=np.ones((n,n,4),dtype='f');rgba[:,:,:3]=blend(white,color,(1-r)*90)
    im=bpy.data.images.new(c['tag']+'.Paint',width=n,height=n,alpha=False)
    im.colorspace_settings.name='sRGB';im.pixels.foreach_set(rgba.ravel());im.update();im.pack()
    nt=mat.node_tree;nodes=nt.nodes
    em=next(n for n in nodes if n.type=='EMISSION')
    tex=nodes.new('ShaderNodeTexImage');tex.image=im;tex.extension='EXTEND';tex.location=(-660,240)
    def coords(name,y):
        a=nodes.new('ShaderNodeUVMap');a.uv_map=name;a.location=(-930,y);return a.outputs[0]
    nt.links.new(coords('Iris',240),tex.inputs[0])
    sep=nodes.new('ShaderNodeSeparateXYZ');sep.location=(-660,-100)
    nt.links.new(coords('Lid',-100),sep.inputs[0])
    ramp=nodes.new('ShaderNodeValToRGB');ramp.location=(-460,-140)
    a,b=ramp.color_ramp.elements;a.position=.72;a.color=(1,1,1,1);b.position=.99;b.color=(.69,.59,.72,1)
    nt.links.new(sep.outputs[1],ramp.inputs[0])
    mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.location=(-180,100)
    nt.links.new(tex.outputs[0],mix.inputs[1]);nt.links.new(ramp.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],em.inputs[0])
    nodes.active=tex

if __name__=='__main__':main()

