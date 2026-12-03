"""Check evaluated finger / product surfaces throughout the press and rebound."""
import json
import os
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root=Path(os.environ.get('PRODUCT_SHOT_ROOT',str(Path(__file__).resolve().parents[1]))).resolve()
bpy.ops.wm.open_mainfile(filepath=str(root/'scenes'/'Last Fold - wide.blend'))
sc=bpy.context.scene
hand=bpy.data.objects['Performer | bare index finger']

def limits(obj):
    pts=[obj.matrix_world@Vector(p) for p in obj.bound_box]
    return [(min(p[i] for p in pts),max(p[i] for p in pts)) for i in range(3)]

def tree(obj):
    mesh=obj.data
    return BVHTree.FromPolygons([obj.matrix_world@v.co for v in mesh.vertices],
                                [p.vertices[:] for p in mesh.polygons])

rows=[]
frames=sorted(set(range(1,73))|{i/16 for i in range(26*16,38*16)})
for frame in frames:
    sc.frame_set(int(frame),subframe=frame-int(frame));graph=bpy.context.evaluated_depsgraph_get()
    performer=hand.evaluated_get(graph);bounds=limits(performer)
    candidates=[]
    for obj in sc.objects:
        if obj.type!='MESH' or obj.hide_render or obj.name.startswith('Performer |'):continue
        ev=obj.evaluated_get(graph)
        if not ev.data.vertices:continue
        box=limits(ev)
        if all(a<=d and c<=b for (a,b),(c,d) in zip(bounds,box)):candidates.append(ev)
    collisions=[]
    if candidates:
        skin=tree(performer)
        for ev in candidates:
            overlap=skin.overlap(tree(ev))
            if overlap:collisions.append({'object':ev.name,'surface_triangle_pairs':len(overlap)})
    rows.append({'frame':frame,'plausible_candidates':len(candidates),'surface_intersections':collisions})
(root/'proof'/'press-interference.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print('SKIN_SURFACE_OVERLAPS',[(r['frame'],r['surface_intersections']) for r in rows if r['surface_intersections']],flush=True)
assert not any(r['surface_intersections'] for r in rows)
