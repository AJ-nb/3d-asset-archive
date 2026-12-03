"""Reproduce the two near-contact notices in primary-shells.json using Blender.

blender -b model/ROMO-P2-V3.blend --python-exit-code 3 -P qa/shell_warning_detail.py
"""
from collections import defaultdict
from itertools import combinations
from pathlib import Path
import hashlib
import json
import bmesh
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

BUMPER = 'RF_One-piece porcelain U bumper'
CANOPY = 'D2.continuous front canopy'
RADIUS_M = 1e-5
DOT_LIMIT = -.999
AREA_LIMIT_MM2 = 1e-7


def world_mesh(name):
    obj = bpy.data.objects[name]
    bm = bmesh.new()
    bm.from_object(obj, bpy.context.evaluated_depsgraph_get())
    bm.transform(obj.matrix_world)
    bm.faces.ensure_lookup_table()
    bm.verts.ensure_lookup_table()
    return bm


def inside(p, triangle, normal):
    edges = zip(triangle, triangle[1:] + triangle[:1])
    return all((v-u).cross(p-u).dot(normal) >= -1e-9 for u,v in edges)


def skill_contact_pairs():
    bm = world_mesh(BUMPER)
    vertices = [v.co.copy() for v in bm.verts]
    original = bm.faces.layers.int.new('qa_original_polygon')
    for face in bm.faces:
        face[original] = face.index
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    triangles = [tuple(v.index for v in face.verts) for face in bm.faces]
    normals = [face.normal.copy() for face in bm.faces]
    polygon_ids = [face[original] for face in bm.faces]
    bm.free()
    occupancy = [set(t) for t in triangles]
    tree = BVHTree.FromPolygons(vertices, triangles, epsilon=0)
    pairs = set()
    for i, triangle in enumerate(triangles):
        a,b,c = [vertices[k] for k in triangle]
        center = (a+b+c)/3
        samples = (center, center.lerp(a,.6), center.lerp(b,.6), center.lerp(c,.6))
        for sample in samples:
            for _,_,j,_ in tree.find_nearest_range(sample, RADIUS_M):
                if occupancy[i] & occupancy[j] or normals[i].dot(normals[j]) >= DOT_LIMIT:
                    continue
                other = [vertices[k] for k in triangles[j]]
                projected = sample - normals[j]*normals[j].dot(sample-other[0])
                if inside(projected, other, normals[j]):
                    pairs.add(tuple(sorted((i,j))))
    return [{'qa_triangles':[i,j], 'evaluated_polygons':[polygon_ids[i],polygon_ids[j]]}
            for i,j in sorted(pairs)]


def cross2(v,w):
    return v[0]*w[1]-v[1]*w[0]


def clipped_area(triangle, clip):
    if cross2(clip[1]-clip[0],clip[2]-clip[0]) < 0:
        clip = clip[::-1]
    vertices = list(triangle)
    for k,edge_start in enumerate(clip):
        direction = clip[(k+1)%3] - edge_start
        result = []
        for j,point in enumerate(vertices):
            previous = vertices[j-1]
            p = cross2(direction,previous-edge_start)
            q = cross2(direction,point-edge_start)
            if (p>=0) != (q>=0):
                result.append(previous+(point-previous)*p/(p-q))
            if q>=0:
                result.append(point)
        vertices = result
    if len(vertices)<3:
        return 0.
    origin = vertices[0]
    return .5*abs(sum(cross2(a-origin,b-origin)
                      for a,b in zip(vertices,vertices[1:]+vertices[:1])))


def check_native_faces(polygon_ids):
    obj = bpy.data.objects[BUMPER].evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = obj.to_mesh()
    try:
        mesh.calc_loop_triangles()
        candidates = defaultdict(list)
        for tri in mesh.loop_triangles:
            if tri.polygon_index not in polygon_ids:
                continue
            points = np.array([tuple(obj.matrix_world @ mesh.vertices[i].co) for i in tri.vertices])*1000
            normal = np.cross(points[1]-points[0],points[2]-points[0])
            if np.linalg.norm(normal)>0:
                candidates[tri.polygon_index].append((points, normal/np.linalg.norm(normal), tri.index))
        tested = 0
        opposing = 0
        hits = []
        for polygon, triangles in candidates.items():
            for (a,n,i),(b,m,j) in combinations(triangles,2):
                tested += 1
                if n@m >= DOT_LIMIT:
                    continue
                opposing += 1
                x = a[1]-a[0]
                x /= np.linalg.norm(x)
                basis = np.stack((x,np.cross(n,x))).T
                area = clipped_area((a-a[0])@basis, (b-a[0])@basis)
                if area > AREA_LIMIT_MM2:
                    hits.append({'polygon':polygon,'triangles':[i,j],'area_mm2':area})
        return {'triangle_pairs_tested':tested,'opposing_pairs':opposing,
                'positive_overlap_pairs':len(hits),'overlap_details':hits}
    finally:
        obj.to_mesh_clear()


def canopy_pairs():
    bm = world_mesh(CANOPY)
    tree = KDTree(len(bm.verts))
    for v in bm.verts:
        tree.insert(v.co,v.index)
    tree.balance()
    result = []
    for v in bm.verts:
        for _,other,distance in tree.find_range(v.co,RADIUS_M):
            if other>v.index:
                result.append({'vertex_indices':[v.index,other], 'distance_um':distance*1e6,
                               'connected_by_edge':any(edge.other_vert(v).index==other for edge in v.link_edges)})
    bm.free()
    return result


def main():
    quality = Path(__file__).resolve().parent
    primary = json.loads((quality/'primary-shells.json').read_text(encoding='utf8'))
    source = Path(bpy.data.filepath)
    sha = hashlib.sha256(source.read_bytes()).hexdigest()
    if primary['master_sha256'] != sha:
        raise ValueError('Primary-shell audit belongs to a different native scene')
    warnings = skill_contact_pairs()
    native_ids = {n for pair in warnings for n in pair['evaluated_polygons']}
    expected = primary['results'][BUMPER]['back_to_back'][0]['tri_pairs']
    if expected != len(warnings):
        raise ValueError(f'Expected {expected} warning pairs, reproduced {len(warnings)}')
    output = {'master':source.name,'sha256':sha,'blender':bpy.app.version_string,
              'source_report':'primary-shells.json',
              'method':'Reproduce 10 micrometre BMesh BEAUTY back-to-back notices with original evaluated polygon IDs. For the identified polygons enumerate their native Mesh.calc_loop_triangles pairs. Test normal dot < -0.999 and clip projected triangles in double-precision millimetres at area > 1e-7 mm2. Check canopy near-neighbour distance and actual evaluated edge connectivity.',
              'scope':'Two numerical warning types in the primary-shell report. Additional notices in that report remain as recorded. The result is specific to this Blender scene and its native render tessellation.',
              'bumper':{'object':BUMPER,'qa_tri_pair_count':len(warnings),'original_polygon_count':len(native_ids),
                        'original_polygon_indices':sorted(native_ids),
                        'within_same_original_polygon':sum(len(set(row['evaluated_polygons']))==1 for row in warnings),
                        'native_tessellation':check_native_faces(native_ids),'qa_pairs':warnings},
              'canopy':{'object':CANOPY,'pairs_within_10um':canopy_pairs()}}
    path = quality/'shell-warning-detail.json'
    path.write_text(json.dumps(output,indent=2),encoding='utf8')
    print(output['bumper']['native_tessellation'], output['canopy'])


if __name__=='__main__':
    main()
