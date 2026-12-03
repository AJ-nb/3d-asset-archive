"""Read-only ROMO P2 exterior, optical pocket and rigid-motion verification."""
import hashlib, sys, math, json
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
p=Path(__file__).resolve().parent
sys.path.insert(0,str(p))
master=p.parent/'model/ROMO-P2-V3.blend'
bpy.ops.wm.open_mainfile(filepath=str(master))
root=bpy.data.objects['RobotRoot']
root.animation_data_clear()
root.location=(0,0,0);root.rotation_euler=(0,0,0)
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
def pointmm(o): return [round(n*1000,3) for n in o.evaluated_get(deps).matrix_world.translation]
def obj(x): return bpy.data.objects['RF_'+x]
def ray(x,z):
    a=Vector((x/1000,-.33,z/1000))
    b=a+Vector((0,.001,0));hits=[]
    for ob in root.children_recursive:
        if ob.type!='MESH': continue
        eo=ob.evaluated_get(deps);inv=eo.matrix_world.inverted_safe()
        op=inv@a;direction=(inv@b-op).normalized()
        ok,pos,_,_=eo.ray_cast(op,direction)
        if ok:
            wy=(eo.matrix_world@pos).y
            if wy<-.125:hits.append((wy,ob.name))
    hits.sort();return {'x_mm':x,'z_mm':z,'nearest_part':hits[0][1],'nearest_y_mm':round(1000*hits[0][0],3)}
shells=['One-piece porcelain U bumper','Clear sculpted top cover','Clear aft continuous wrap','Lower chassis wrap','Lower pan underside','Sculpted optical window reveal','Optical hardcoat window','Underglass mounting tub']
geo={}; xyz=[]
for name in shells:
    eo=obj(name).evaluated_get(deps); me=eo.to_mesh()
    ps=[tuple(eo.matrix_world@v.co) for v in me.vertices]
    bm=bmesh.new();bm.from_mesh(me)
    bounds=[[round(1000*min(v[k] for v in ps),4),round(1000*max(v[k] for v in ps),4)] for k in range(3)]
    geo[name]={'open_or_nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'bounds_mm':bounds}
    xyz+=ps;bm.free();eo.to_mesh_clear()
report={'coordinates':'ground-centered, forward -Y; neutral solid casing and eight structural meshes','envelope_of_named_shells_mm':[[round(min(v[k] for v in xyz)*1000,4),round(max(v[k] for v in xyz)*1000,4)] for k in range(3)],'shells':geo,'front_aperture_rays':[ray(i,55) for i in (-65,-43,-25,0,25,43,65)]}
expected={-65:'Sculpted optical window reveal',-43:'Optical hardcoat window',-25:'Fisheye coated glass 1',
          0:'Centre lidar saddle',25:'Fisheye coated glass -1',43:'Optical hardcoat window',65:'Sculpted optical window reveal'}
for sample in report['front_aperture_rays']:
    assert sample['nearest_part']=='RF_'+expected[sample['x_mm']],sample
apertures=[]
for name in ['Fisheye coated glass -1','Fisheye coated glass 1','Projector glass -6.4','Projector glass 6.1']:
    location=pointmm(obj(name))
    sample=ray(location[0],location[2])
    assert sample['nearest_part']=='RF_'+name,(name,sample)
    apertures.append(sample)
report['exposed_pocket']=True
report['rays_to_lens_centres']=apertures
assert all(row['open_or_nonmanifold_edges']==0 for row in geo.values()),geo
report['rig']=[];dists=[]
for k in range(31):
    f=k/30
    for key,v in [('mop_swing',f),('side_swing',f),('drive',3*f),('brush_spin',5*f),('foot_deploy',0.)]:root[key]=v
    root.update_tag();bpy.context.view_layer.update()
    pair=[obj('MopSwingPivot'),obj('Mop_R')]
    dist=(pair[0].evaluated_get(deps).matrix_world.translation-pair[1].evaluated_get(deps).matrix_world.translation).length*1000
    dists.append(dist)
    if k in (0,15,30):report['rig'].append({'control':round(f,3),'pivot_mm':pointmm(pair[0]),'pad_mm':pointmm(pair[1]),'hinge_to_pad_mm':round(dist,4),'local_swing_degrees':round(math.degrees(pair[0].evaluated_get(deps).rotation_euler.z),3),'wheel_rotation_radians':round(obj('Wheel_L').evaluated_get(deps).rotation_euler.x,3)})
report['drive_frames_tested']=len(dists);report['max_link_length_drift_mm']=round(max(dists)-min(dists),6)
report['screen_openings']=next(ob['hole_count'] for ob in bpy.data.objects if 'hole_count' in ob)
report['mesh_objects']=sum(o.type=='MESH' for o in bpy.data.objects)
service=[ob for ob in bpy.data.objects if ob.name.startswith("RF_Front service cover") or ob.name=="RF_Caster fork fairing"]
counts={}
for ob in service:
    bm=bmesh.new();bm.from_mesh(ob.data)
    counts[ob.name]=sum(not e.is_manifold for e in bm.edges)
    bm.free()
assert len(service)==19 and all(e==0 for e in counts.values())
from mathutils.bvhtree import BVHTree
def world_tree(ob):
    b=bmesh.new();b.from_mesh(ob.data);b.transform(ob.matrix_world)
    tree=BVHTree.FromBMesh(b,epsilon=0.0);b.free()
    return tree
crossings=world_tree(obj("Caster fork fairing")).overlap(world_tree(obj("Free front caster wheel")))
assert not crossings, "Caster tyre intersects its fork shroud"
report['underside_service_details']={'closed_parts':len(service),'nonmanifold_edges':sum(counts.values()),'caster_tyre_fairing_surface_intersections':len(crossings)}
# The new fixed covers sit near the live side brushes. Test the complete brush
# meshes, including the beveled filament curves, through one turn and extension.
fixed=[world_tree(ob) for ob in service]
brushes=[ob for side in ('L','R') for ob in obj('SideBrushRotor_'+side).children_recursive if ob.type in ('MESH','CURVE')]
moving=[]
for ob in brushes:
    evaluated=ob.evaluated_get(deps);data=evaluated.to_mesh()
    vs=[v.co.copy() for v in data.vertices]
    faces=[tuple(poly.vertices) for poly in data.polygons]
    moving.append((ob,vs,faces))
    evaluated.to_mesh_clear()
for i in range(37):
    root["brush_spin"]=2*math.pi*i/36
    root["side_swing"]=i/36
    root.update_tag();bpy.context.view_layer.update()
    for ob,vs,faces in moving:
        matrix=ob.evaluated_get(deps).matrix_world
        live=BVHTree.FromPolygons([matrix@v for v in vs],faces)
        assert all(not box.overlap(live) for box in fixed),(ob.name,i)
report['underside_service_details'].update({'side_brush_clearance_poses':37,'side_brush_members_tested_per_pose':len(moving),'fixed_to_side_brush_mesh_intersections':0,'angular_sampling_degrees':10})
report['attention']='Photo-reconstructed hidden supports, control positions and dimensional tolerances are inferred. No physical unit measured.'
report['master_sha256']=hashlib.sha256(master.read_bytes()).hexdigest()
report['reproduction']='blender -b -P build/robot_geometry_check.py'
output=p.parent/'qa/robot-geometry-and-rig.json'
output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print('Verified robot shell rays and 31 rigid poses:',output,flush=True)
