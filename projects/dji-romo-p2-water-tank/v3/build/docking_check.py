"""Measure contact in the wide film using its evaluated product and stage meshes."""
import hashlib
import json
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

base=Path(__file__).resolve().parents[1]
source=base/'film/ROMO-P2-V3-wide.blend'
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene
scene.frame_set(271)
graph=bpy.context.evaluated_depsgraph_get()
ob=bpy.data.objects
robot=ob['RobotRoot']; dock=ob['Dock_Root']

def geom(o):
    ev=o.evaluated_get(graph); mesh=ev.to_mesh();mesh.calc_loop_triangles()
    vv=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get('co',vv)
    tt=np.empty(len(mesh.loop_triangles)*3,np.int32);mesh.loop_triangles.foreach_get('vertices',tt)
    ev.to_mesh_clear();return vv.reshape(-1,3),tt.reshape(-1,3)

def transform(x,o):
    m=np.asarray(o.matrix_world)
    return x @ m[:3,:3].T +m[:3,3]

def bvh(o):
    v,t=geom(o);return BVHTree.FromPolygons(transform(v,o).tolist(),t.tolist(),all_triangles=True)

def sample_points(o,spacing=.004):
    v,t=geom(o)
    if len(v)<900 or 'tire' in o.name or 'wheel tread' in o.name:return v
    # Keep the lowest sample in each 4 mm cell in the neutral object space.
    # Yarn fields are rigid and only rotate about local Z in this shot.
    if 'yarn' not in o.name:
        v=np.concatenate([v,v[t].mean(axis=1)])
    ix=np.argsort(v[:,2]);v=v[ix]
    _,ids=np.unique(np.floor(v[:,:2]/spacing).astype(np.int32),axis=0,return_index=True)
    return v[ids]

floor=['Stage | continuous sweep','D2.removable toeplate','D2.wash foundation','D2.wash plate']
floor.extend(o.name for o in dock.children_recursive if any(token in o.name for token in ['toeplate wheel tread','mop wash ribs','wash nozzle','drain channel edge']))
floor_trees=[(n,bvh(ob[n])) for n in floor]
rear_objects=[o for o in dock.children_recursive if any(x in o.name for x in ['bulkhead behind','gold spring contact','floating contact seat','contact recess','dust duct surround','dust port recessed','fluid coupler plate','alignment pins','waste coupling','mating socket','contact emboss','black docking window'])]
rear_trees=[(o.name,bvh(o)) for o in rear_objects]
def channels(tokens):
    return [o.name for o in robot.children_recursive if any(token in o.name for token in tokens)]

categories={
    'left_wheel':['RF_Broken-chevron wheel tread -1','RF_Suspension tire -1'],
    'right_wheel':['RF_Broken-chevron wheel tread 1','RF_Suspension tire 1'],
    'caster':['RF_Free front caster wheel'],
    'mop_pile':channels(['Cut pile chenille','Mop centre textile patch','Microfiber disk']),
    'mop_carrier':channels(['Snap-on mop backplate','Rigid right mop sweep link','Right mop arm underside']),
    'belly':channels(['Lower pan underside','Floating roller hood','Roller cage transverse','Foot tread','Climbing foot tread','Front service cover','Caster fork fairing']),
}
def min_clear(pts):
    best=(1000,None)
    surfaces=[(n,t) for n,t in floor_trees if pts[:,1].max()>-.230 or 'Stage' in n]
    for x,y,z in pts:
        highest=(-1,None)
        for n,tree in surfaces:
            hit=tree.ray_cast((x,y,.21),(0,0,-1),.24)[0]
            if hit and hit.z>highest[0]:highest=(hit.z,n)
        dist=(z-highest[0])*1000
        if dist<best[0]:best=(dist,highest[1])
    return best

clouds={n:sample_points(ob[n]) for lst in categories.values() for n in lst}
rear_robot=channels(['Rear docking service carrier','Nickel charging electrode','Charging electrode recess','Lower chassis wrap','Lower pan underside','One-piece porcelain U bumper','Underglass mounting tub','Rear pan parting seam'])
rear_geo={n:geom(ob[n]) for n in rear_robot}
internal_pairs=[(mv,shell) for mv in channels(['Snap-on mop backplate','Tapered underside of mop arm']) for shell in ['RF_Lower pan underside','RF_Lower chassis wrap']]
internal_geo={n:geom(ob[n]) for pair in internal_pairs for n in pair}
stats={};rows=[];hits={};inside_hits={};rear_projection=[]
for f in range(271,351):
    scene.frame_set(f)
    row={'frame':f,'robot_origin_mm':[round(1000*x,4) for x in robot.matrix_world.translation],'pitch_deg':round(math.degrees(robot.rotation_euler.x),4)}
    row['pad_lift_mm']=round(float(robot.get('mop_lift',0))*1000,4)
    internal_trees={n:BVHTree.FromPolygons(transform(v,ob[n]).tolist(),t.tolist(),all_triangles=True) for n,(v,t) in internal_geo.items()}
    for a,b in internal_pairs:
        if internal_trees[a].overlap(internal_trees[b]):inside_hits.setdefault(a+' / '+b,[]).append(f)
    for k,names in categories.items():
        values=[(*min_clear(transform(clouds[n],ob[n])),n) for n in names]
        val,dst,src=min(values,key=lambda rec:rec[0]);val=float(val)
        row[k]=round(val,3)
        stats.setdefault(k,[]).append((val,f,src,dst))
    for n,(verts,triangles) in rear_geo.items():
        vv=transform(verts,ob[n]); ymax=vv[:,1].max()
        if ymax>=.113:
            body_tree=BVHTree.FromPolygons(vv.tolist(),triangles.tolist(),all_triangles=True)
            for fixed,tree in rear_trees:
                if body_tree.overlap(tree):hits.setdefault(n+' / '+fixed,[]).append(f)
        if f==350:
            for x,y,z in vv[vv[:,1]>.060]:
                for fixed,tree in rear_trees:
                    hit=tree.ray_cast((x,.060,z),(0,1,0),.110)[0]
                    if hit:rear_projection.append((y-hit.y)*1000)
    rows.append(row)

def center(n):
    vv,_=geom(ob[n]);vv=transform(vv,ob[n]);return (vv.max(axis=0)+vv.min(axis=0))/2

contacts={}
for sg in (-1,1):
    nr='RF_Nickel charging electrode '+str(-sg*82);nd='D2.gold spring contact '+str(sg)
    a=center(nr);b=center(nd)
    av,_=geom(ob[nr]);av=transform(av,ob[nr]);bv,_=geom(ob[nd]);bv=transform(bv,ob[nd]);at=bvh(ob[nr]);bt=bvh(ob[nd])
    near=min(min(bt.find_nearest(v)[3] for v in av),min(at.find_nearest(v)[3] for v in bv))*1000
    contacts[str(sg)]={'robot_center_mm':[round(float(e)*1000,2) for e in a],'bay_center_mm':[round(float(e)*1000,2) for e in b],'bay_minus_robot_mm':[round(float(e)*1000,2) for e in (b-a)],'nearest_sampled_metal_surface_mm':round(near,3)}

def entry(record):
    val,frame,part,surface=record
    return {'gap_mm':round(val,3),'frame':frame,'moving_part':part,'surface':surface}

summary={k:{'minimum':entry(min(v)),'maximum':entry(max(v))} for k,v in stats.items()}
max_body=max(rear_projection) if rear_projection else None
payload={'source':source.name,'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'range':[271,350], 'units':'mm, vertical signed gap of lowest sampled surface; negative is penetration', 'methods':['Evaluated geometry of wide film, 80 actual frames. All road, wash and stage contacts are vertical rays to the top visible local surface.','Wheel tread, tire and caster use evaluated vertices. Dense mops use lowest points per 4mm cell. Positive mop-carrier and belly gaps are expected.','Rear overlap uses triangle BVH of named rear chassis and bulkhead interfaces. Maximum depth is positive projected +Y vertex travel beyond first dock surface at the terminal frame.','Gold and nickel electrode bounding box centres at the terminal frame.'], 'measured_floor_objects':floor,'selected_rear_robot_parts':rear_robot,'extrema':summary,'rearmost_surface_intersections':hits,'terminal_max_rear_penetration_mm':round(float(max_body),3) if max_body is not None else None,'terminal_electrode_centres':contacts,'frames':rows}
out=base/'qa/docking-path.json'
payload['terminal_rear_projection_ray_hits']=len(rear_projection)
payload['inside_guide_shell_intersections']=inside_hits
payload['service_approach_before_electrical_contact']=all(row['nearest_sampled_metal_surface_mm']>.05 for row in contacts.values())
payload['electrical_contact_scope']='The model uses visual proxy contact faces. Dimensions, metallurgy, spring travel, circuit state and charging are unverified.'
payload['checks_pass']=not hits and not inside_hits and min(t[0] for t in stats['belly'])>0 and min(t[0] for t in stats['mop_carrier'])>0 and all(max(abs(t[0]) for t in stats[k])<1 for k in ['left_wheel','right_wheel','caster'])
out.write_text(json.dumps(payload,indent=2,ensure_ascii=False),encoding='utf8')
print('INTERNAL',inside_hits,'CHECKS PASS',payload['checks_pass'])
print(json.dumps({k:v for k,v in payload.items() if k in ('extrema','terminal_max_rear_penetration_mm','terminal_electrode_centres','rearmost_surface_intersections')},ensure_ascii=False))

if not payload['checks_pass']:raise RuntimeError('Docking clearance check failed: '+str(out))
