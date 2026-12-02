"""Unit checks for an opened ROMO P2 assembly. Nothing in the source file is saved."""
import argparse
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def inspect_tray_path(tray, service, sync):
    """Test the complete rigid set against every other display surface in the station."""
    joint=service.pose.bones['Wash_Tray_Slide']
    joint.location.y=0
    sync()
    deps=bpy.context.evaluated_depsgraph_get()

    def geometry(obj):
        ev=obj.evaluated_get(deps); mesh=ev.to_mesh()
        vertices=[ev.matrix_world@v.co for v in mesh.vertices]
        faces=[tuple(p.vertices) for p in mesh.polygons]; ev.to_mesh_clear()
        if not faces:return None
        limits=tuple((min(v[i] for v in vertices),max(v[i] for v in vertices)) for i in range(3))
        return obj.name,vertices,faces,limits

    parts={obj.name for obj in tray.children_recursive}
    moving=[];fixed=[]
    for obj in service.parent.children_recursive:
        if obj.type not in ('MESH','CURVE','FONT'):continue
        row=geometry(obj)
        if row is None:continue
        if obj.name in parts:moving.append(row)
        else:
            name,verts,faces,limits=row
            fixed.append((name,BVHTree.FromPolygons(verts,faces),limits))

    def along(path_mm):
        joint.location.y=path_mm/1000
        sync()
        return tray.matrix_world.translation.copy()

    home=along(0)
    samples=(0,.25,.5,1,1.5,2,2.5,3,3.5,4,4.5,5,5.5,6,7,8,12,18,25,40,55,65,80,95,110,125,140,155,170,185,200,215,230,245,260,275,290,305,320,335,350,365,375)
    positions={};values=[]
    for step in samples:
        positions[step]=along(step)
        d=positions[step]-home
        hits=[]
        for name,verts,faces,moving_bounds in moving:
            active=[(other,tree) for other,tree,bounds in fixed if all(
                moving_bounds[i][0]+d[i]<=bounds[i][1]+1e-8 and
                moving_bounds[i][1]+d[i]>=bounds[i][0]-1e-8 for i in range(3))]
            if not active:continue
            tree=BVHTree.FromPolygons([v+d for v in verts],faces)
            for other,target in active:
                overlap=tree.overlap(target)
                if overlap:
                    hits.append({'moving':name,'fixed':other,'face_pairs':len(overlap)})
        values.append({'input_mm':step,'forward_mm':round(1000*d.y,5),'above_seat_mm':round(1000*d.z,5),'surface_contacts':hits})
    reverse_max_mm=max((along(step)-positions[step]).length*1000 for step in reversed(samples))
    end=positions[samples[-1]]-home
    forward_clearance=1000*(min(row[3][1][0] for row in moving)+end.y-max(row[2][1][1] for row in fixed))
    lowest=min(row[3][2][0] for row in moving)
    front_landing=max(bounds[2][1] for name,tree,bounds in fixed if 'wheel ramp' in name or 'traction flutes' in name)
    floor_clearance=(lowest+end.z-front_landing)*1000
    collision_free_after_lift=all(not row['surface_contacts'] for row in values if row['input_mm']>=6)
    collision_free_whole_path=all(not row['surface_contacts'] for row in values)
    return {'pass':collision_free_whole_path and forward_clearance>5 and floor_clearance>1 and reverse_max_mm<.0001,
            'moving_surfaces':len(moving),'fixed_station_surfaces':len(fixed),'outbound_samples':len(samples),'return_samples':len(samples),
            'comparison':'BVH polygon-surface intersections against all station display surfaces and same-input return world position; sampled, not continuous collision or physical tolerancing.',
            'sweep_free_of_surface_intersection_after_initial_lift':collision_free_after_lift,
            'all_samples_free_of_surface_intersection_including_seated_pose':collision_free_whole_path,
            'fully_extracted_rear_edge_to_station_foremost_edge_mm':round(forward_clearance,4),
            'raised_group_lowest_to_landing_highest_mm':round(floor_clearance,4),
            'max_return_path_difference_mm':reverse_max_mm,'outbound_surface_observations':values}


def check_joint_limits():
    scene=bpy.context.scene
    robots=bpy.data.objects['Robot_Mechanical_Rig']
    service=bpy.data.objects['Station_Service_Rig']
    root=bpy.data.objects['RobotRoot']
    scene.frame_set(1)
    for rig in (robots,service):
        for track in rig.animation_data.nla_tracks:track.mute=True
    scene.frame_set(1)
    definitions=[
        (robots,'Mop_Sweep','rotation_euler',2,math.radians(123),'mop_swing','RF_MopSwingPivot'),
        (robots,'Climbing_Feet','rotation_euler',0,.7,'foot_deploy','RF_MechanicalFoot_R'),
        (robots,'Edge_Brush_Slide','location',0,.012,'side_swing','RF_SideBrushMount_R'),
        (service,'Service_Cover','rotation_euler',0,.80,None,'ST_FrontServiceCover'),
        (service,'Clean_Tank_Lift','location',2,.080,None,'ST_TankClean_Lift'),
        (service,'Clean_Tank_Handle','rotation_euler',0,1.08,None,'ST_TankClean_Handle'),
        (service,'Dirty_Tank_Lift','location',2,.055,None,'ST_TankDirty_Lift'),
        (service,'Dirty_Tank_Handle','rotation_euler',0,.90,None,'ST_TankDirty_Handle'),
        (service,'Wash_Tray_Slide','location',1,.375,None,'ST_WashTray_Remove'),
    ]
    probe=['RF_BodyCarrier','RF_Mop_R','RF_SideBrushRotor_R','RF_MechanicalFoot_L',
           'RF_MopSwingPivot','RF_Wheel_R','RF_Wheel_L','RF_Roller_R',
           'RF_SideBrushRotor_L','RF_MechanicalFoot_R']
    probe.extend(d[-1] for d in definitions)
    probe.extend(x.name for x in service.parent.children_recursive if x.name.endswith('carry handle'))
    probe=sorted(set(probe))
    def sync():
        root.update_tag();robots.update_tag();service.update_tag();bpy.context.view_layer.update()
    def reset():
        for rig in (robots,service):
            for b in rig.pose.bones:
                b.location=(0,0,0);b.rotation_euler=(0,0,0);b.scale=(1,1,1)
        for p in ('mop_swing','foot_deploy','side_swing','drive','brush_spin'):root[p]=0.
        sync()
    def snap():
        sync()
        return {n:bpy.data.objects[n].matrix_world.copy() for n in probe}
    def diff(left,right):
        return max(abs(left[n][i][j]-right[n][i][j]) for n in left for i in range(4) for j in range(4))
    def set_joint(definition,factor):
        rig,name,channel,axis,hi,_,_=definition
        getattr(rig.pose.bones[name],channel)[axis]=factor*hi
    cases={}
    reset()
    for d in definitions:
        rig,name,channel,axis,hi,rprop,objname=d
        bone=rig.pose.bones[name];entity=bpy.data.objects[objname]
        signs={'Climbing_Feet':-1,'Clean_Tank_Handle':entity.get('opening_sign',1),
               'Dirty_Tank_Handle':entity.get('opening_sign',1)}
        start=getattr(entity,channel)[axis]
        max_delta=hi*signs.get(name,1)
        report=[]
        for factor in (-100,-.01,0,.35,1,1.01,100):
            set_joint(d,factor);sync()
            expected=start+max_delta*min(1,max(0,factor))
            if name=='Wash_Tray_Slide':
                expected=start+.375*min(1,max(0,(factor*hi-.006)/.369))
            error=abs(getattr(entity,channel)[axis]-expected)
            report.append({'normalized_input':factor,'driven_value':round(getattr(entity,channel)[axis],7),'abs_error':round(error,9)})
        constraint=next(c for c in bone.constraints if c.type==('LIMIT_LOCATION' if channel=='location' else 'LIMIT_ROTATION'))
        axis_label='xyz'[axis]
        native_limits=getattr(constraint,'min_'+axis_label),getattr(constraint,'max_'+axis_label)
        checks=all(row['abs_error']<2e-6 for row in report) and constraint.owner_space=='LOCAL' and constraint.use_transform_limit and abs(native_limits[0])<1e-6 and abs(native_limits[1]-hi)<1e-6
        cases[name]={'pass':checks,'input_channel':channel+'.'+axis_label,'entity':objname,'input_range':[0,hi],
                     'unit':'radians' if channel=='rotation_euler' else 'metres','local_transform_constraint':True,'observations':report}
        reset()
    combined={}
    for label,requested,safe in [('all_low',[-20]*9,[0]*9),('all_high',[20]*9,[1]*9),
                                 ('mixed',[5,-.60,.31,-20,20,.48,-.20,20,.37],[1,0,.31,0,1,.48,0,1,.37])]:
        reset()
        for d,factor in zip(definitions,safe):set_joint(d,factor)
        expected=snap()
        for d,factor in zip(definitions,requested):set_joint(d,factor)
        combined[label]=diff(expected,snap())
    # Root values and bone values are both accessible through RNA even when the UI limits them.
    for rvalue,bvalue,safe in ((-8,0,0),(11,0,1),(-5,.5,.5),(.4,-12,.4),(.67,.9,1),(-6,18,1)):
        reset()
        for d in definitions[:3]:root[d[5]]=safe
        expected=snap()
        for d in definitions[:3]:root[d[5]]=rvalue;set_joint(d,bvalue)
        combined[f'root_{rvalue}_bone_{bvalue}']=diff(expected,snap())
    reset()
    for rig in (robots,service):
        for bone in rig.pose.bones:
            bone.location=(.7,-.6,.2);bone.rotation_euler=(.83,-.67,.51);bone.scale=(3,.3,2)
    for d in definitions:set_joint(d,0)
    robots.pose.bones['Wheels_Drive'].rotation_euler.x=0
    robots.pose.bones['Brush_Spin'].rotation_euler.x=0
    off_axis=snap()
    reset()
    combined['script_injected_off_axis_and_scale']=diff(snap(),off_axis)
    spin={}
    for name,obj,ratio in (('Wheels_Drive','RF_Wheel_R',-1),('Brush_Spin','RF_Roller_R',-1.5)):
        b=robots.pose.bones[name]
        spin[name]=[]
        for angle in (-5*math.tau,.42,12*math.tau):
            b.rotation_euler.x=angle;sync()
            actual=bpy.data.objects[obj].rotation_euler.x
            spin[name].append({'input_rad':angle,'output_rad':actual,'absolute_error_rad':abs(actual-angle*ratio)})
        reset()
    def geometry_center(entity,portion=None):
        ev=entity.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh()
        local=[v.co.copy() for v in mesh.vertices];ev.to_mesh_clear()
        if portion=='rear_grip':
            rear=min((entity.matrix_world@p).y for p in local)
            local=[p for p in local if (entity.matrix_world@p).y<=rear+.002]
        return sum(local,Vector((0,0,0)))/len(local)
    direction={}
    for name in ('Clean','Dirty'):
        hinge=bpy.data.objects['ST_Tank'+name+'_Handle']
        part=next(o for o in hinge.children if 'carry handle' in o.name)
        ref=geometry_center(part,'rear_grip')
        start=(part.matrix_world@ref).z-hinge.matrix_world.translation.z
        definition=next(d for d in definitions if d[1]==name+'_Tank_Handle')
        set_joint(definition,1);sync()
        end=(part.matrix_world@ref).z-hinge.matrix_world.translation.z
        direction[name+'_handle_grip']={'rise_mm':round(1000*(end-start),4),'height_above_hinge_at_stop_mm':round(1000*end,4),'pass':end-start>.030}
        reset()
    for control,entity,axis,minimum in (('Service_Cover','ST_Clear access lower latch',1,.08),
                                       ('Wash_Tray_Slide','ST_Wash tray recessed collector',1,.3749),
                                       ('Clean_Tank_Lift','ST_Clean tank welded floor',2,.0799),
                                       ('Dirty_Tank_Lift','ST_Dirty tank welded floor',2,.0549)):
        ob=bpy.data.objects[entity];ref=geometry_center(ob);start=ob.matrix_world@ref
        set_joint(next(d for d in definitions if d[1]==control),1);sync()
        delta=(ob.matrix_world@ref)-start
        direction[control]={'travel_xyz_mm':[round(x*1000,4) for x in delta],'pass':delta[axis]>minimum}
        reset()
    path=inspect_tray_path(bpy.data.objects['ST_WashTray_Remove'],service,sync)
    ok=path['pass'] and all(x['pass'] for x in cases.values()) and max(combined.values())<5e-6 and max(row['absolute_error_rad'] for items in spin.values() for row in items)<2e-5
    return {'pass':ok and all(row['pass'] for row in direction.values()),'scope':'The nine bounded pose channels and two continuous channels on the two named rigs, plus the three normalized RobotRoot properties. Raw RNA values may exceed the interval; mechanical entities are saturated independently.',
            'range_basis':'Authoring travels only. Tray rises 12 mm and translates 375 mm in this exploded view to clear the modeled front landing. The DJI water-tank maintenance guide describes inspection and wiping of the washboard; whole-tray removal is not specified. No hardware travel or clearance was measured.',
            'care_guide':'https://support.dji.com/help/content?customId=01700043697&lang=en&paperDocType=ARTICLE&re=DK&spaceId=17',
            'illustrated_parts_p8':'https://manuals.romo.tech/b837a7b0f0e74b71a2a5d2b994507c0e/romo-2/UM/ROMO_P2_A2_UM_zh-cn.pdf#page=8',
            'individual_ranges':cases,'combined_world_matrix_max_element_errors':combined,'unbounded_continuous_rotation':spin,
            'mesh_landmark_directions':direction,'wash_tray_exploded_round_trip':path}


def scan_native_poses(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene=bpy.context.scene
    nodes=[o for o in scene.objects if o.type in ('MESH','CURVE','FONT','EMPTY')]
    frames={}
    for f in range(1,122):
        scene.frame_set(f)
        frames[f]={o.name:o.matrix_world.copy() for o in nodes}
    scene.frame_set(1)
    dg=bpy.context.evaluated_depsgraph_get();envelopes={}
    for root in ('RobotRoot','StationRoot'):
        low=[float('inf')]*3;high=[-float('inf')]*3
        for o in bpy.data.objects[root].children_recursive:
            if o.type not in ('MESH','CURVE','FONT'):continue
            ev=o.evaluated_get(dg);mesh=ev.to_mesh()
            for v in mesh.vertices:
                p=ev.matrix_world@v.co
                for i in range(3):low[i]=min(p[i],low[i]);high[i]=max(p[i],high[i])
            ev.to_mesh_clear()
        envelopes[root]=[*low,*high]
    return frames,envelopes


def compare_poses(original,current):
    older,old_bounds=scan_native_poses(original);newer,new_bounds=scan_native_poses(current)
    changed={};peak=0;rest=0
    for f,poses in older.items():
        if set(poses)!=set(newer[f]):raise ValueError('Object set differs from baseline')
        for name,old in poses.items():
            now=newer[f][name]
            error=max(abs(old[i][j]-now[i][j]) for i in range(4) for j in range(4))
            peak=max(peak,error)
            if f==1:rest=max(rest,error)
            if error>3e-6:
                row=changed.setdefault(name,{'first':f,'last':f,'peak_world_matrix_difference':0})
                row['last']=f;row['peak_world_matrix_difference']=max(row['peak_world_matrix_difference'],error)
    allowed=set()
    permitted=['ST_TankClean_Handle','ST_TankDirty_Handle','ST_WashTray_Remove']
    for name in permitted:
        parent=bpy.data.objects[name];allowed.update([name,*[o.name for o in parent.children_recursive]])
    envelope_error={name:1000*max(abs(a-b) for a,b in zip(bounds,new_bounds[name])) for name,bounds in old_bounds.items()}
    return {'pass':rest<1e-7 and max(envelope_error.values())<.002 and set(changed)<=allowed,'frames':len(older),'entities_per_frame':len(older[1]),
            'neutral_outer_envelope_max_error_mm':envelope_error,'internal_fit_changes':['ST_Plinth • wheel ramp','ST_Plinth • recessed foot','ST_Plinth • lower boundary'],
            'neutral_pose_max_world_matrix_element_difference':rest,'max_world_matrix_element_difference':peak,
            'permitted_changed_subtrees':permitted,
            'unexpected_changed_nodes':sorted(set(changed)-allowed),'changed_nodes':changed}


if __name__=='__main__':
    import sys
    parser=argparse.ArgumentParser()
    parser.add_argument('--report',type=Path,required=True)
    parser.add_argument('--baseline',type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source=Path(bpy.data.filepath)
    result=check_joint_limits()
    if args.baseline:
        result['previous_native_clip_comparison']=compare_poses(args.baseline,source)
        result['pass']=result['pass'] and result['previous_native_clip_comparison']['pass']
    args.report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print('RIG UNIT CHECKS',result['pass'])
    if not result['pass']:raise RuntimeError('Inspect '+str(args.report))
