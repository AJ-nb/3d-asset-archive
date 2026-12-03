"""Rigid approach solution on the actual toeplate and wash deck. All lengths in metres."""
import json
import math
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TRACK=Path(__file__).resolve().with_name('docking-trajectory.json')

def approach_y(frame):
    t=(frame-271)/79
    if frame<=330:
        return -.397+.341*t*t*(3-2*t)
    # Cubic Hermite splice preserves speed on entry and comes to rest 18 mm
    # before the former endpoint, leaving both the central dust port and
    # the roller blade clear of the toeplate with the complete shell present.
    u=(frame-330)/20
    join_t=(330-271)/79
    start=-.397+.341*join_t**2*(3-2*join_t)
    speed=.341*6*join_t*(1-join_t)/79
    return (2*u**3-3*u**2+1)*start+(u**3-2*u**2+u)*20*speed+(-2*u**3+3*u**2)*(-.074)

def terrain(scene,dock):
    graph=bpy.context.evaluated_depsgraph_get();v=[];t=[]
    names=('toeplate wheel tread','removable toeplate','wash foundation','wash plate','wash nozzle','mop wash ribs','drain channel edge')
    parts=[o for o in dock.children_recursive if any(s in o.name for s in names)]+[bpy.data.objects['Stage | continuous sweep']]
    for o in parts:
        ev=o.evaluated_get(graph);me=ev.to_mesh();me.calc_loop_triangles();off=len(v)
        v.extend(ev.matrix_world@p.co for p in me.vertices);t.extend(tuple(i+off for i in tri.vertices) for tri in me.loop_triangles)
        ev.to_mesh_clear()
    tree=BVHTree.FromPolygons(v,t,all_triangles=True)
    def height(x,y):
        hit=tree.ray_cast((x,y,.20),(0,0,-1),.25)[0]
        return hit.z if hit is not None else -.0005
    return height

def solve(scene,dock):
    scene.frame_set(271);z_at=terrain(scene,dock)
    def circle(base_y,r,xs):
        pts=[]
        for deg in range(-62,63,3):
            a=math.radians(deg)
            for x in xs:pts.append((x,base_y+r*math.sin(a),r-r*math.cos(a)))
        return pts
    wheel=circle(0,.036,[-.122,-.119,-.115,-.111,-.108])
    caster=circle(-.140,.009,[-.006,0,.006])
    pads=[]
    for cx in [-.069,.065]:
        for dx in range(-65,66,3):
            for dy in range(-65,66,3):
                if dx*dx+dy*dy<65.4**2:
                    pads.append((cx+.001*dx,.095+.001*dy,.00025))
    def gap(points,y,z,angle):
        c=math.cos(angle);s=math.sin(angle)
        return min(z+v*s+w*c-z_at(x,y+v*c-w*s) for x,v,w in points)
    raw=[]
    for f in range(271,351):
        y=approach_y(f)
        angle=z=0
        for _ in range(5):
            a=gap(wheel,y,z,angle);b=gap(caster,y,z,angle)
            z-=a;angle+=(b-a)/.140
        lift=max(0,.00035-gap(pads,y,z,angle))
        raw.append([y,z,angle,lift,-(y+.397)/.036])
    # Half-millimetre ribs create unrealistic single-frame discontinuities on a
    # rigid wheel. A short symmetric filter represents tyre compliance.
    tracks=[]
    for i,row in enumerate(raw):
        tri=[raw[min(len(raw)-1,max(0,i+j))] for j in range(-2,3)]
        z,angle=[sum(t[k]*w for t,w in zip(tri,(.08,.22,.4,.22,.08))) for k in (1,2)]
        # The pads retract slightly before the leading tuft reaches the lip.
        lift=max(raw[min(len(raw)-1,max(0,i+j))][3]-abs(j)*.00075 for j in range(-4,5))
        tracks.append([round(x,8) for x in (row[0],z,angle,lift,row[4])])
    if max(r[3] for r in tracks)>.016:raise RuntimeError('Approach exceeds telescoping guide stroke')
    TRACK.write_text(json.dumps({'frames':[271,350],'columns':['world_y_m','world_z_m','pitch_rad','pad_lift_m','drive_phase_rad'],'samples':tracks},indent=2),encoding='utf8')
    return tracks

def samples():
    return json.loads(TRACK.read_text(encoding='utf8'))['samples']

def apply_approach(scene,robot,dock):
    rows=samples()
    if len(rows)!=80:raise RuntimeError('Incomplete docking trajectory')
    for f in (1,270,351,432):
        robot['mop_lift']=0.;robot.keyframe_insert(data_path='["mop_lift"]',frame=f)
    for f,(y,z,pitch,lift,phase) in enumerate(rows,271):
        robot.location=(0,y,z);robot.rotation_euler=(pitch,0,0)
        robot['mop_lift']=float(lift);robot['drive']=float(phase)
        for key in ['location','rotation_euler','["mop_lift"]','["drive"]']:
            robot.keyframe_insert(data_path=key,frame=f)
    # The next shot cuts to a level floor.
    robot.rotation_euler=(0,0,0);robot.keyframe_insert('rotation_euler',frame=351)
    # This next shot is a separately posed static studio composition.
    robot['drive']=-.341/.036
    for f in (351,432):robot.keyframe_insert(data_path='["drive"]',frame=f)
    return rows[-1]

def still_pose():
    y,z,pitch,lift,phase=samples()[-1]
    return (0,y,z),(pitch,0,0),lift,phase

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    bpy.ops.wm.open_mainfile(filepath=str(root/'film/ROMO-P2-V3-wide.blend'))
    v=solve(bpy.context.scene,bpy.data.objects['Dock_Root']);print('Dock track:',v[-1],max(r[3] for r in v))
