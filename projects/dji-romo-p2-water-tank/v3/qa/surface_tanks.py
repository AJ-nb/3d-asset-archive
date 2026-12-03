"""Audit closed reservoir sections, physical seating and vertical withdrawal."""
import hashlib
import json
import sys
from itertools import combinations
from pathlib import Path
import bpy
import bmesh
from math import radians
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent/'build'))
from tank_revision import (MOUTH_Z, SECTIONS, HINGE_Y, HINGE_Z, OPEN_ANGLE, MOUTH,
                           tank_ring,lid_interface,roof_allowance)

s = bpy.context.scene
graph = bpy.context.evaluated_depsgraph_get()
dock = bpy.data.objects['Dock_Root']
inv = dock.matrix_world.inverted()

def mesh_info(obj):
    ev = obj.evaluated_get(graph)
    mesh = ev.to_mesh()
    mat = inv @ ev.matrix_world
    verts = [mat@v.co for v in mesh.vertices]
    faces = [[n for n in p.vertices] for p in mesh.polygons]
    bm = bmesh.new()
    bm.from_mesh(mesh)
    topo = dict(open_or_multiface=sum(not e.is_manifold for e in bm.edges),
                inconsistent_winding=sum(not e.is_contiguous for e in bm.edges if e.is_manifold),
                zero_area=sum(f.calc_area()<1e-16 for f in bm.faces),
                volume_mm3=round(bm.calc_volume(signed=True)*1e9,3))
    bm.free()
    ev.to_mesh_clear()
    return verts, faces, topo

def bvh(info, transform=None):
    verts,faces,_=info
    return BVHTree.FromPolygons([transform@v for v in verts] if transform else verts,faces)

targets = ['continuous front canopy','rear structural spine',
           'satin side panel -1','satin side panel 1','inner column -1','inner column 1']
fixed = {n:bvh(mesh_info(bpy.data.objects['D2.'+n])) for n in targets}
records = {}
failures = []
labels = ('waste','clean')
groups = {}
for side,label in zip((-1,1),labels):
    kinds = ['reservoir body','upper lid collar','compressed tank lid seal','shaped smoked tank lid','tank hinge pin']
    obs = {k:bpy.data.objects['D2.'+label+' '+k] for k in kinds}
    data = {k:mesh_info(o) for k,o in obs.items()}
    tree = {k:bvh(v) for k,v in data.items()}
    groups[label] = data
    for k,info in data.items():
        faces=info[1]
        nonadjacent = sum(a<b and not set(faces[a]).intersection(faces[b])
                          for a,b in tree[k].overlap(tree[k]))
        info[2]['nonadjacent_face_crossings']=nonadjacent
        if nonadjacent:
            failures.append([label,k,'self crossings',nonadjacent])
        if any(info[2][f] for f in ['open_or_multiface','inconsistent_winding','zero_area']) or info[2]['volume_mm3']<=0:
            failures.append([label,k,'topology'])
        expected='Dock_'+label+('_tank_lift' if k in ('reservoir body','tank hinge pin') else '_tank_lid_hinge')
        if obs[k].parent.name != expected:
            failures.append([label,k,'parent'])
    internal = {}
    for a,b in combinations(kinds,2):
        count = len(tree[a].overlap(tree[b]))
        internal[a+' + '+b] = count
        if count: failures.append([label,a,b,count])
    collar=obs['upper lid collar']
    cap=obs['shaped smoked tank lid']
    clear=[]
    max_seat_error=0
    for inset in (0,1.85):
        roof=lid_interface(cap,side,inset)
        seats=roof_allowance(roof)
        for (x,y,cz),(_,_,target_z) in zip(roof,seats):
            nearest=tree['upper lid collar'].find_nearest(Vector((x,y,target_z))*.001)
            max_seat_error=max(max_seat_error,nearest[3]*1000)
            clear.append(cz-nearest[0].z*1000)
    if max_seat_error>.01 or not all(.15<g<.97 for g in clear):
        failures.append([label,'roof clearance',min(clear),max(clear),max_seat_error])
    seal_z=[f(p.z for p in data['compressed tank lid seal'][0])*1000 for f in (min,max)]
    seats=[]
    for x,y,_ in tank_ring(side,1.2,MOUTH_Z,MOUTH):
        down=tree['reservoir body'].ray_cast(Vector((x,y,MOUTH_Z+.02))*.001,Vector((0,0,-1)))[0]
        up=tree['upper lid collar'].ray_cast(Vector((x,y,MOUTH_Z+.76))*.001,Vector((0,0,1)))[0]
        if down is None or up is None:raise ValueError('Open gasket seat')
        seats.append((seal_z[0]-down.z*1000,up.z*1000-seal_z[1]))
    if not all(.02<g<.06 for row in seats for g in row):
        failures.append([label,'gasket seating'])
    hinge=bpy.data.objects['Dock_'+label+'_tank_lid_hinge']
    centre=(inv@hinge.matrix_world).translation
    assert (centre-Vector((.0825*side,HINGE_Y/1000,HINGE_Z/1000))).length<1e-6
    assert hinge.parent==obs['reservoir body'].parent
    assert abs(hinge.constraints[0].min_x+radians(OPEN_ANGLE))<1e-6
    lift_counts={}
    def check(k,node,others,pose):
        for n,t in others.items():
            count=len(node.overlap(t))
            if count:lift_counts.setdefault(k+' / '+n,[]).append([pose,count])
    for z in range(0,256,5):
        transform=Matrix.Translation((0,0,z*.001))
        for k,info in data.items():check(k,bvh(info,transform),fixed,[z,0])
    for a in range(0,OPEN_ANGLE+1):
        pivot=Matrix.Translation(centre)@Matrix.Rotation(radians(-a),4,'X')@Matrix.Translation(-centre)
        for k in kinds[1:4]:
            check(k,bvh(data[k],pivot),{name:tree[name] for name in ('reservoir body','tank hinge pin')},['individual',a])
            for z in (200,255):
                transform=Matrix.Translation((0,0,z*.001))@pivot
                check(k,bvh(data[k],transform),fixed,[z,a])
    if lift_counts:failures.append([label,'travel overlaps',lift_counts])
    records[label]=dict(topology={k:d[2] for k,d in data.items()},neutral_part_pairs=internal,
                        rigid_transform_parent=hinge.name,local_x_open_degrees=-OPEN_ANGLE,
                        pin_shank_diameter_mm=2.78,knuckle_bore_diameter_mm=3.04,
                        roof_front_to_back_intervals_mm=[round(f(clear),4) for f in (min,max)],
                        maximum_seat_registration_error_mm=round(max_seat_error,5),
                        seal_seat_min_max_mm=[[round(f(row[i] for row in seats),5) for f in (min,max)] for i in (0,1)],
                        travel_intersections=lift_counts)

pair_checks = {}
for a,info in groups['clean'].items():
    left = bvh(info)
    for b,other in groups['waste'].items():
        count = len(left.overlap(bvh(other)))
        pair_checks[a+' / '+b] = count
        if count: failures.append(['clean/waste',a,b,count])

sha = lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
report = dict(master=Path(bpy.data.filepath).name,master_sha256=sha(bpy.data.filepath),
              script_sha256=sha(here.parent/'build/tank_revision.py'),blender=bpy.app.version_string,
              source='DJI ROMO P2/A2 user manual v1.0, p.9, opened water-tank drawings',
              service_reference='https://repair.dji.com/help/content?customId=01700043697&documentType=&lang=zh-CN&paperDocType=ARTICLE&re=CN&spaceId=17',
              estimated_sections='The mouth, crown collar, seal, physical wall thickness and intervals are fitted presentation geometry.',
              method='6 fixed dock targets at 52 vertical positions across 0-255 mm. Moving lid/collar/gasket vs integrated body knuckles and pin at 1-degree intervals through 85 degrees. Also swept against dock targets when extracted 200 and 255 mm. Per-part self-tests omit shared-vertex faces. Both seal interfaces have 224 measured sectors.',
              limitations='The user manual depicts the opening motion. Rear hinge details, mechanical stop and closed seal section are presentation estimates. Internal dip-tube, float and hoses are not reconstructed.',
              fixed_targets=targets,checked_roof_vertices_per_tank=2*SECTIONS,clean_waste_pairs=pair_checks,
              reservoirs=records,issues=failures,status='PASS' if not failures else 'FAIL')
out=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else here/'surface-tanks.json'
out.write_text(json.dumps(report,indent=2),encoding='utf8')
print('TANKS',report['status'],str(failures)[:2300],flush=True)
if failures: raise ValueError('Tank QA failed')
