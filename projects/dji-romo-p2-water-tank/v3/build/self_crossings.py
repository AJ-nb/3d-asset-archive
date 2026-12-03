"""Detect self-crossing nonadjacent faces, separating single shells from overlapping joined pieces."""
import hashlib
import json
import sys
from pathlib import Path
import bpy
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parents[1]

def inspect(obj, graph):
    ev=obj.evaluated_get(graph)
    mesh=ev.to_mesh()
    try:
        verts=[v.co.copy() for v in mesh.vertices]
        faces=[tuple(p.vertices) for p in mesh.polygons]
        if not faces:return {}
        tree=BVHTree.FromPolygons(verts,faces)
        pairs=[(a,b) for a,b in tree.overlap(tree) if a<b and set(faces[a]).isdisjoint(faces[b])]
        if not pairs:return {}
        parent=list(range(len(verts)))
        def top(i):
            while parent[i]!=i:
                parent[i]=parent[parent[i]]
                i=parent[i]
            return i
        for edge in mesh.edges:
            a,b=edge.vertices
            parent[top(a)]=top(b)
        same=sum(top(faces[a][0])==top(faces[b][0]) for a,b in pairs)
        return dict(within_connected_shell=same,between_separate_shells=len(pairs)-same,
                    face_count=len(faces),sample_polygon_pairs=pairs[:4])
    finally:ev.to_mesh_clear()

def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    source=Path(args[0]).resolve() if args else root/'model/ROMO-P2-V3.blend'
    out=Path(args[1]).resolve() if len(args)>1 else root/'qa/self-intersections.json'
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene=bpy.context.scene;scene.frame_set(1)
    graph=bpy.context.evaluated_depsgraph_get()
    hits={};count=0
    for group in (o for o in scene.objects if o.get('assembly_role') in ('station','robot')):
        for obj in group.children_recursive:
            if obj.type not in ('MESH','CURVE','FONT','SURFACE'):continue
            row=inspect(obj,graph);count+=1
            if row:
                hits[obj.name]=row
    report=dict(sha256=hashlib.sha256(source.read_bytes()).hexdigest(),objects_checked=count,
                method='Evaluated Blender BVH polygon overlaps excluding face pairs sharing vertices. Separate-shell crosses in a compound object are reported separately. Does not test between different objects or coplanar contact.',
                parts_within_shell_hits=sum(bool(v['within_connected_shell']) for v in hits.values()),
                parts_between_shell_hits=sum(bool(v['between_separate_shells']) for v in hits.values()),details=hits)
    out.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
    print('SELF_CROSS',count,len(hits),report['parts_within_shell_hits'])

if __name__=='__main__':main()
