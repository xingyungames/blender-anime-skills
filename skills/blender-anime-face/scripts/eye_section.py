"""Read-only Blender probe. Surface depths along a world-space eye cross-section."""
import argparse
import json
import sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--skin",required=True)
    p.add_argument("--eye",required=True)
    p.add_argument("--front",choices=["X","-X","Y","-Y","Z","-Z"],default="-Y")
    p.add_argument("--line",choices=["X","Y","Z"],default="X")
    p.add_argument("--center",type=float,nargs=3,required=True)
    p.add_argument("--span",type=float,required=True)
    p.add_argument("--samples",type=int,default=17)
    p.add_argument("--frame",type=int)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if args.line==args.front[-1] or args.span<=0 or not 3<=args.samples<=501:
        p.error("Choose a perpendicular line, positive span and 3..501 samples.")
    scene=bpy.context.scene
    if args.frame is not None:
        if not bpy.app.background:
            p.error("Frame overrides are for background Blender only.")
        scene.frame_set(args.frame)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    center=Vector(args.center)
    def axis(name):
        a=Vector((0,0,0));a["XYZ".index(name[-1])]=-1 if name.startswith("-") else 1
        return a
    front=axis(args.front);along=axis(args.line)
    if args.eye==args.skin:
        p.error("Use distinct skin and eye surface objects.")
    reach=args.span
    trees=[]
    for name in (args.skin,args.eye):
        obj=scene.objects.get(name)
        if not obj or obj.type!="MESH":p.error("Expected a mesh in the active scene: "+name)
        ob=obj.evaluated_get(dg)
        matrix=ob.matrix_world.copy()
        coords=[matrix@v.co for v in ob.data.vertices]
        if not coords or not ob.data.polygons:p.error("Empty evaluated mesh: "+name)
        reach=max(reach,max((v-center).length for v in coords)+args.span)
        trees.append(BVHTree.FromPolygons(coords,[poly.vertices[:] for poly in ob.data.polygons]))
    rows=[]
    for i in range(args.samples):
        offset=args.span*(i/(args.samples-1)-.5)
        origin=center+along*offset+front*reach
        hits=[tree.ray_cast(origin,-front,reach*2)[0] for tree in trees]
        skin,eye=[(hit-center).dot(front) if hit is not None else None for hit in hits]
        gap=eye-skin if eye is not None and skin is not None else None
        rows.append([round(x,7) if x is not None else None for x in [offset,skin,eye,gap]])
    if not all(any(row[j] is not None for row in rows) for j in (1,2)):
        p.error("Section missed a mesh. Check center, visible pose, axes and span.")
    print("EYE_SECTION "+json.dumps(dict(frame=scene.frame_current,center=args.center,
          front=args.front,line=args.line,units="Blender units",
          columns=["offset","skin_depth","eye_depth","eye_minus_skin"],rows=rows)))
if __name__=="__main__":
    main()
