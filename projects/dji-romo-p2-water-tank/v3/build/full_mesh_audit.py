"""Inspect every evaluated mesh, curve and text descendant in both featured assemblies."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import bpy
import bmesh
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

def canonical(points):
    points = list(points)
    candidates = []
    low = min(points)
    for seq in (points, points[::-1]):
        for i, point in enumerate(seq):
            if point == low:
                candidates.append(tuple(seq[i:] + seq[:i]))
    return min(candidates)

def inspect(obj, graph):
    evaluated = obj.evaluated_get(graph)
    mesh = evaluated.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    # Curve cap rings and text fill tessellation can be coincident but unwelded in Blender.
    # Count actual evaluated topology before any welding or other virtual repair.
    hits = Counter()
    for edge in bm.edges:
        linked = len(edge.link_faces)
        if linked == 0: hits['loose_edges'] += 1
        if linked == 1: hits['open_edges'] += 1
        if linked > 2: hits['edges_with_3plus_faces'] += 1
        if linked == 2 and not edge.is_contiguous: hits['inconsistent_edges'] += 1
    hits['isolated_vertices'] = sum(not v.link_edges for v in bm.verts)
    seen = set()
    for face in bm.faces:
        key = canonical(tuple(v.co) for v in face.verts)
        if key in seen: hits['coincident_polygons'] += 1
        seen.add(key)
        if face.calc_area() <= 1e-16: hits['degenerate_polygons'] += 1
    if not hits['open_edges'] and not hits['edges_with_3plus_faces'] and bm.faces:
        if bm.calc_volume(signed=True) <= 0: hits['inward_or_zero_net_volume'] += 1
    row = {'object_type':obj.type,'vertices':len(bm.verts),'faces':len(bm.faces),
           'issues':{k:v for k,v in hits.items() if v}}
    if obj.type=='CURVE':
        row['tube_m'] = round(obj.data.bevel_depth,6)
        row['capped'] = obj.data.use_fill_caps
        row['cyclic'] = all(s.use_cyclic_u for s in obj.data.splines)
    bm.free()
    evaluated.to_mesh_clear()
    return row

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    bpy.ops.wm.open_mainfile(filepath=str(args.source.resolve()))
    sc=bpy.context.scene
    sc.frame_set(1)
    graph=bpy.context.evaluated_depsgraph_get()
    details={}
    for root in [o for o in sc.objects if o.get('assembly_role') in ('robot','station')]:
        for obj in sorted(root.children_recursive,key=lambda o:o.name):
            if obj.type not in ('MESH','FONT','CURVE','SURFACE'): continue
            details[obj.name]=inspect(obj,graph)
    issues=Counter()
    for row in details.values(): issues.update(row['issues'])
    report={'source':args.source.name,'sha256':hashlib.sha256(args.source.read_bytes()).hexdigest(),
        'method':'Unwelded evaluated topology for all product descendants at the assembly pose, including curves and font geometry. Exact coordinate-loop duplicates independent of winding. Inconsistent winding at two-face edges. Volume sign is net per closed object. Area epsilon 1e-16 square metres in object coordinates. Excludes the photographic stage. Intersections between different parts require separate motion and clearance checks.',
        'objects':len(details),'evaluated_polygons':sum(r['faces'] for r in details.values()),
        'issue_totals':dict(issues),'details':details}
    args.out.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
    print('MESH_REPORT',report['objects'],report['evaluated_polygons'],dict(issues),flush=True)
if __name__=='__main__':main()
