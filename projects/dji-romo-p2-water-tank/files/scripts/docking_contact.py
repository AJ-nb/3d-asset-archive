"""Check the assembled surfaces on all 42 frames of the filmed docking move."""
import json
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

folder=Path(__file__).resolve().parents[1]/'film'
bpy.ops.wm.open_mainfile(filepath=str(folder/'ROMO-P2-Film-Wide.blend'))
scene=bpy.context.scene
robot=bpy.data.objects['RobotRoot']
station=bpy.data.objects['StationRoot']

def geometry(parent):
    return [o for o in parent.children_recursive if o.type in ('FONT','MESH','CURVE') and not o.hide_render]

def snapshot(ob,graph):
    obj=ob.evaluated_get(graph)
    matrix=obj.matrix_world
    corners=[matrix@Vector(c) for c in obj.bound_box]
    bounds=[(min(c[i] for c in corners),max(c[i] for c in corners)) for i in range(3)]
    return obj, bounds

def tree(obj):
    mesh=obj.to_mesh()
    xyz=[obj.matrix_world@v.co for v in mesh.vertices]
    mesh.calc_loop_triangles()
    faces=[tuple(tri.vertices) for tri in mesh.loop_triangles]
    obj.to_mesh_clear()
    return BVHTree.FromPolygons(xyz,faces,all_triangles=True) if faces else None

def overlap(a,b):
    return all(l0<=r1 and r0<=l1 for (l0,l1),(r0,r1) in zip(a,b))

scene.frame_set(289)
graph=bpy.context.evaluated_depsgraph_get()
fixed=[]
for ob in geometry(station):
    ev,bounds=snapshot(ob,graph)
    if bounds[2][0]<=.13:
        fixed.append((ob.name,bounds,tree(ev)))
moving=geometry(robot)
poses=[]
contact_frames={}
for f in range(289,331):
    scene.frame_set(f)
    graph=bpy.context.evaluated_depsgraph_get()
    pose={'frame':f,'root_yz_mm':[round(robot.location[i]*1000,2) for i in (1,2)],'contacts':[]}
    for ob in moving:
        ev,bb=snapshot(ob,graph)
        candidates=[(name,bvh) for name,bounds,bvh in fixed if bvh and overlap(bounds,bb)]
        if candidates:
            mobile=tree(ev)
            if not mobile:
                continue
            for name,bvh in candidates:
                if bvh.overlap(mobile):
                    pair=ob.name+' | '+name
                    pose['contacts'].append(pair)
                    contact_frames.setdefault(pair,[]).append(f)
    poses.append(pose)
report={'method':'Evaluated world-space triangle surfaces of the actual 42 animated frames in the final .blend. Surface intersections include elastic ground contacts, trim, and mating parts; positive separation, volumetric containment, compression depth, force and suspension response are outside this test.','contact_pairs_and_frames':contact_frames,'poses':poses}
(folder/'docking-contact.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('Distinct surface pairs',len(contact_frames),flush=True)
