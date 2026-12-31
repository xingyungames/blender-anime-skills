"""Read-only Blender QA for one deforming armature in the active scene."""
import argparse
import json
import sys
from collections import Counter

import bpy

def check():
    cli = argparse.ArgumentParser()
    cli.add_argument("--armature", help="Exact armature object name if several exist")
    cli.add_argument("--max-weights", type=int, default=4)
    args = cli.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    scene = bpy.context.scene
    rigs = [o for o in scene.objects if o.type == "ARMATURE" and
            (args.armature is None or o.name == args.armature)]
    if len(rigs) != 1 or args.max_weights < 1:
        raise ValueError("Choose one armature with --armature and a positive --max-weights")
    rig = rigs[0]
    deform = {b.name for b in rig.data.bones if b.use_deform}
    totals = Counter()
    samples = {}
    used = set()
    owners = [rig]
    def issue(kind, item):
        totals[kind] += 1
        if len(samples.setdefault(kind, [])) < 6:
            samples[kind].append(item)
    bpy.context.view_layer.update()
    for o in scene.objects:
        if o.type != "MESH":
            continue
        mods = [m for m in o.modifiers if m.type == "ARMATURE" and m.object == rig]
        if not mods:
            if o.parent == rig and o.parent_type != "BONE":
                issue("review_unbound_child", o.name)
            continue
        if not any(m.use_vertex_groups for m in mods):
            issue("review_envelope_skin", o.name)
            continue
        totals["meshes"] += 1
        owners.append(o)
        if o.data.shape_keys:
            owners.append(o.data.shape_keys)
            totals["shape_channels"] += len(o.data.shape_keys.key_blocks)-1
        ids = {g.index:g.name for g in o.vertex_groups if g.name in deform}
        for v in o.data.vertices:
            weights = [g for g in v.groups if g.group in ids and g.weight > 0]
            used.update(ids[g.group] for g in weights)
            totals["vertices"] += 1
            totals["peak_weights"] = max(totals["peak_weights"], len(weights))
            if not weights:
                issue("unweighted", [o.name,v.index])
            elif abs(sum(g.weight for g in weights)-1.0) > 1e-4:
                issue("not_normalized", [o.name,v.index])
            if len(weights) > args.max_weights:
                issue("over_limit", [o.name,v.index])
    for owner in owners:
        if owner.animation_data:
            for curve in owner.animation_data.drivers:
                totals["drivers"] += 1
                if not curve.driver.is_valid:
                    issue("invalid_driver", [owner.name,curve.data_path])
    print("SKIN_QA",json.dumps(dict(armature=rig.name,frame=scene.frame_current,
          totals=dict(totals),examples=samples,unused=sorted(deform-used)),ensure_ascii=False))
    if not totals["vertices"] or any(totals[k] for k in
            ("unweighted","not_normalized","over_limit","invalid_driver")):
        raise RuntimeError("Check SKIN_QA results")
if __name__ == "__main__":
    check()
