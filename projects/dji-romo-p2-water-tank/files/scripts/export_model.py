"""Build and round-trip the editable, studio-free ROMO P2 mechanical assembly.
Run: blender -b -P scripts/export_model.py
Use -- --out DIRECTORY for an isolated verification run.
"""
import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector

scripts = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--out', type=Path, default=scripts.parent / 'model')
parser.add_argument('--baseline-blend',type=Path,help='Optionally compare every frame against the previous published assembly.')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out = args.out.resolve()
out.mkdir(parents=True, exist_ok=True)
blend_path = out / 'ROMO-P2-assembly.blend'
glb_path = out / 'ROMO-P2-motion.glb'
qa_path = out / 'compatibility.json'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
for filename in ('robot.py','station.py'):
    namespace={'__name__':'__asset_build__','__file__':str(scripts/filename)}
    exec(compile((scripts/filename).read_text(encoding='utf8'),str(scripts/filename),'exec'),namespace)
robot=bpy.data.objects['RobotRoot']
station=bpy.data.objects['StationRoot']
def relieve_exploded_tray_seat():
    # The representation used by the film is seated permanently. The articulated
    # edition needs working clearance around and beneath the entire rigid tray.
    ramp=bpy.data.objects['ST_Plinth • wheel ramp']
    for v in ramp.data.vertices:
        x,y,z=v.co
        if abs(x)>.15101 or y<-.13901 or y>.00801:continue
        if abs(abs(x)-.151)<.00001:v.co.x=math.copysign(.15265,x)
        if abs(y+.139)<.00001:v.co.y=-.14065
        elif abs(y-.008)<.00001:v.co.y=.00965
    ramp.data.update()
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,-.0655,.0094))
    cutter=bpy.context.object
    cutter.dimensions=(.3055,.1508,.015)  # top of the resulting seat at z=1.9 mm
    bpy.context.view_layer.update()
    for name in ('ST_Plinth • recessed foot','ST_Plinth • lower boundary'):
        part=bpy.data.objects[name]
        cut=part.modifiers.new('Exploded-view internal tray seat','BOOLEAN')
        cut.operation='DIFFERENCE';cut.solver='EXACT';cut.object=cutter
        bpy.context.view_layer.objects.active=part
        bpy.ops.object.modifier_apply(modifier=cut.name)
    cube_data=cutter.data
    bpy.data.objects.remove(cutter,do_unlink=True)
    bpy.data.meshes.remove(cube_data)
relieve_exploded_tray_seat()
station.location=(-.505,-.045,0)
scene=bpy.context.scene
scene.name='ROMO P2 | Assembly'
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1
scene.render.fps=24
scene.frame_start=1
scene.frame_end=121
for frame,name in [(1,'Parked'),(31,'Edge brushing'),(51,'Raise handles'),(73,'Combined mechanism check'),(97,'Service extended'),(121,'Parked')]:
    scene.timeline_markers.new(name,frame=frame)
bpy.context.view_layer.update()

joint_ranges={
    'Mop_Sweep':(0,math.radians(123)), 'Wheels_Drive':None, 'Brush_Spin':None,
    'Climbing_Feet':(0,.7), 'Edge_Brush_Slide':(0,.012),
    'Service_Cover':(0,.80), 'Clean_Tank_Lift':(0,.080), 'Clean_Tank_Handle':(0,1.08),
    'Dirty_Tank_Lift':(0,.055), 'Dirty_Tank_Handle':(0,.90), 'Wash_Tray_Slide':(0,.375),
}

def fit_limits(bone,channel,axis,limits):
    for prop,kind in (('location','LIMIT_LOCATION'),('rotation_euler','LIMIT_ROTATION'),('scale','LIMIT_SCALE')):
        limit=bone.constraints.new(kind)
        limit.name={'location':'Local translation stops','rotation_euler':'Local rotation stops','scale':'Rigid unit scale'}[prop]
        limit.owner_space='LOCAL';limit.use_transform_limit=True
        for i,letter in enumerate('xyz'):
            active=prop==channel and i==axis
            interval=limits if active else ((1.,1.) if prop=='scale' else (0.,0.))
            if interval is None:continue  # Free rotation, including multi-turn clips.
            low,high=interval
            if prop=='rotation_euler':setattr(limit,'use_limit_'+letter,True)
            else:
                setattr(limit,'use_min_'+letter,True);setattr(limit,'use_max_'+letter,True)
            setattr(limit,'min_'+letter,low);setattr(limit,'max_'+letter,high)

def armature(name,root,specifications):
    data=bpy.data.armatures.new(name)
    rig=bpy.data.objects.new(name,data)
    root.users_collection[0].objects.link(rig)
    rig.parent=root
    rig.show_in_front=False
    data.display_type='BBONE'
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    for spec in specifications:
        name,head,channel,axis=spec
        b=data.edit_bones.new(name)
        b.head=head; b.tail=Vector(head)+Vector((0,.023,0))
        b.use_deform=False
        b.bbone_x=.0032; b.bbone_z=.0032
    bpy.ops.object.mode_set(mode='OBJECT')
    for name,head,channel,axis in specifications:
        b=rig.pose.bones[name]
        b.rotation_mode='XYZ'
        b.lock_scale=(True,True,True)
        b.lock_rotation=tuple(not (channel=='rotation_euler' and i==axis) for i in range(3))
        b.lock_location=tuple(not (channel=='location' and i==axis) for i in range(3))
        fit_limits(b,channel,axis,joint_ranges[name])
        if hasattr(b,'color'): b.color.palette='THEME04' if root==robot else 'THEME03'
    return rig

def local_head(root,object_name):
    return tuple(root.matrix_world.inverted_safe()@bpy.data.objects[object_name].matrix_world.translation)

def rig_signal(driver,rig,bone,channel,axis):
    variable=driver.variables.new()
    variable.name='joint'; variable.type='SINGLE_PROP'; variable.targets[0].id=rig
    variable.targets[0].data_path=f'pose.bones["{bone}"].{channel}[{axis}]'

def locs(name):
    return local_head(robot,name)
robot_specs=[('Mop_Sweep',locs('RF_MopSwingPivot'),'rotation_euler',2),
             ('Wheels_Drive',(0,0,.036),'rotation_euler',0),
             ('Brush_Spin',(0,.039,.018),'rotation_euler',0),
             ('Climbing_Feet',locs('RF_MechanicalFoot_R'),'rotation_euler',0),
             ('Edge_Brush_Slide',locs('RF_SideBrushMount_R'),'location',0)]
robot_rig=armature('Robot_Mechanical_Rig',robot,robot_specs)
robot_rig['operation']='Pose channels add to the matching RobotRoot numeric inputs. Mop Sweep Z 0..123 degrees; Climbing Feet X 0..0.7 radians; Edge Brush Slide local X 0..0.012 m. Wheel and brush phases are radians.'
signals={'mop_swing':(0,'min(1,min(1,max(0,p))+min(1,max(0,joint/2.14675497995)))'),
         'drive':(1,'(p+joint)'),'brush_spin':(2,'(p+joint)'),
         'foot_deploy':(3,'min(1,min(1,max(0,p))+min(1,max(0,joint/0.7)))'),
         'side_swing':(4,'min(1,min(1,max(0,p))+min(1,max(0,joint/0.012)))')}
animated=[]
for item in robot.children_recursive:
    if not item.animation_data: continue
    current=list(item.animation_data.drivers)
    if not current: continue
    for curve in current:
        d=curve.driver
        src=d.variables.get('p').targets[0].data_path.split('"')[1]
        spec,replacement=signals[src]
        name,head,channel,axis=robot_specs[spec]
        original=d.expression
        rig_signal(d,robot_rig,name,channel,axis)
        import re
        d.expression=re.sub(r'\bp\b',replacement,original)
    animated.append(item.name)

station_spec_data=[('Service_Cover','ST_FrontServiceCover','rotation_euler',0),
                   ('Clean_Tank_Lift','ST_TankClean_Lift','location',2),
                   ('Clean_Tank_Handle','ST_TankClean_Handle','rotation_euler',0),
                   ('Dirty_Tank_Lift','ST_TankDirty_Lift','location',2),
                   ('Dirty_Tank_Handle','ST_TankDirty_Handle','rotation_euler',0),
                   ('Wash_Tray_Slide','ST_WashTray_Remove','location',1)]
station_specs=[(n,local_head(station,target),chan,ax) for n,target,chan,ax in station_spec_data]
station_rig=armature('Station_Service_Rig',station,station_specs)
station_rig['operation']='Turn the cover or handles about bone X, lift tanks along bone Z. The green wash-tray bone Y stages a 12 mm rise followed by a 375 mm forward exploded view. Model illustration only.'
for n,target,channel,axis in station_spec_data:
    o=bpy.data.objects[target]
    initial=getattr(o,channel)[axis]
    driver=o.driver_add(channel,axis).driver
    rig_signal(driver,station_rig,n,channel,axis)
    low,high=joint_ranges[n]
    # The folded crossbar sits behind its hinge. Negative entity-local X
    # lifts it, although the operator's positive channel still means "raise".
    opening_sign=-1 if n in ('Clean_Tank_Handle','Dirty_Tank_Handle') else 1
    if opening_sign==-1:
        o['opening_sign']=-1
        o['motion']='Positive operator input raises the folded crossbar using negative entity-local X.'
    if n=='Wash_Tray_Slide':
        # The pocket sits inside a raised front landing. Lift fully before passing it.
        driver.expression=f'{initial:.10g}+0.375*min(1,max(0,(joint-0.006)/0.369))'
        lift=o.driver_add('location',2).driver
        rig_signal(lift,station_rig,n,channel,axis)
        u='min(1,max(0,joint/0.006))'
        lift.expression=f'{o.location.z:.10g}+0.012*({u})**2*(3-2*({u}))'
        o['motion']='Exploded CG illustration: lift 12 mm, then translate 375 mm forward; the reverse reseats it. The manual supplies no whole-tray removal step.'
    else:
        driver.expression=f'{initial:.10g}+({opening_sign})*min({high:.10g},max({low:.10g},joint))'
    animated.append(o.name)

frames=[1,31,51,73,97,121]
def make_clip(rig,specs,profile,clip_name):
    for (name,head,channel,axis),values in zip(specs,profile):
        bone=rig.pose.bones[name]
        keys=list(zip(frames,values))
        if name=='Wash_Tray_Slide':
            keys.extend(((57,.006),(115,.006)))
        for frame,v in sorted(keys):
            getattr(bone,channel)[axis]=v
            bone.keyframe_insert(data_path=channel,index=axis,frame=frame,group=name)
    ad=rig.animation_data
    action=ad.action; action.name=clip_name
    slot=ad.action_slot
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points: key.interpolation='LINEAR'
    ad.action=None
    track=ad.nla_tracks.new(); track.name=clip_name
    strip=track.strips.new(clip_name,1,action); strip.action_slot=slot; strip.extrapolation='NOTHING'
    return action

make_clip(robot_rig,robot_specs,[(0,math.radians(123),1.4,math.radians(123),.5,0),
                                 (0,2.4,5.5,7.2,8.8,4*math.pi),
                                 (0,2*math.pi,3.4*math.pi,5.3*math.pi,7.2*math.pi,8*math.pi),
                                 (0,0,0,.7,.25,0),
                                 (0,.012,.007,.012,.006,0)],'01_Robot_motion')
make_clip(station_rig,station_specs,[(0,0,.22,.80,.80,0),
                                     (0,0,0,.045,.080,0),
                                     (0,0,1.08,1.08,1.08,0),
                                     (0,0,0,.025,.055,0),
                                     (0,0,.90,.90,.90,0),
                                     (0,0,0,.105,.375,0)],'02_Station_service')
scene.frame_set(1)
for obj in bpy.context.selected_objects: obj.select_set(False)
bpy.context.view_layer.objects.active=robot
for ws in bpy.data.workspaces:
    for screen in ws.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active; sp.region_3d.view_distance=1.23
                sp.region_3d.view_location=(-.23,0,.14)
                sp.region_3d.view_rotation=Vector((-.58,-1,-.60)).to_track_quat('-Z','Y')
                sp.clip_start=.001
                sp.overlay.show_extras=False
                sp.shading.color_type='MATERIAL'
note=bpy.data.texts.new('READ ME | Rig and interchange')
note.write('ROMO P2 | Robot and removable-water-tank station\n\nUnits are metres. Blender +Y points forward, +Z upward. Roots are on the floor. The station is placed 0.505 m left of the robot with a 0.045 m rearward offset.\n\nRobotRoot retains all original numeric controls. The blue robot bones add to those controls. Green station bones drive service-cover rotation, reservoir lift, handles and wash-tray withdrawal. Disable the appropriate NLA track to pose from rest; the two demonstrations run together on frames 1-121.\n\nThe source keeps native shaders, procedural microfiber, transparent layered materials, curves, text, named bones and additive control drivers. The accompanying GLB stores visible rigid parts and a single baked 5-second TRS clip. Portable glazing uses standard alpha blending. Approximate pivots, strokes and internal structure have not been measured from a physical unit.')
note.write('\n\nLocal service stops (model animation ranges): front cover 0–0.80 rad, clean reservoir lift 0–80 mm, dirty reservoir lift 0–55 mm, clean/dirty handle inputs 0–1.08/0.90 rad. The wash-tray input ranges from 0–375 mm and first lifts the part 12 mm, then pulls it 375 mm forward. This is an exploded presentation view; the official water-tank care instructions describe checking the washboard and wiping it with a damp cloth. Robot limits: mop 0–123 degrees, feet 0–0.7 rad, brush carrier 0–12 mm. Wheel and brush rotations are continuous. Pose channels have local interactive stops; the mechanical drivers also saturate raw inputs supplied from scripts. Individual meshes and assembly helper objects remain editable for modeling.')
bpy.ops.wm.save_as_mainfile(filepath=str(blend_path),compress=True)

def group_bounds(root):
    dg=bpy.context.evaluated_depsgraph_get()
    outmin=[float('inf')]*3;outmax=[-float('inf')]*3
    for ob in root.children_recursive:
        if ob.type not in ('MESH','CURVE','FONT'): continue
        ev=ob.evaluated_get(dg); data=ev.to_mesh()
        for v in data.vertices:
            pos=ev.matrix_world@v.co
            for i in range(3):
                outmin[i]=min(outmin[i],pos[i]); outmax[i]=max(outmax[i],pos[i])
        ev.to_mesh_clear()
    return {'min_m':outmin,'max_m':outmax,'size_mm':[round((b-a)*1000,3) for a,b in zip(outmin,outmax)]}

expected_bounds={r.name:group_bounds(r) for r in [robot,station]}
source_counts={k:sum(o.type==k for o in scene.objects) for k in ['MESH','CURVE','FONT','ARMATURE','CAMERA','LIGHT']}
probe=sorted(set(animated+['RF_Mop_R','RF_Mop_L','RobotRoot','StationRoot','ST_TankClean_Lid','ST_TankDirty_Lid','RF_Caster cup']))
world={}
baked={name:[] for name in animated}
for f in range(1,122):
    scene.frame_set(f)
    for n in animated:
        ob=bpy.data.objects[n]
        baked[n].append(ob.matrix_local.copy())
    if f in set(frames)|{54,57,109,115,118}:
        world[f]={n:bpy.data.objects[n].matrix_world.copy() for n in probe}
scene.frame_set(1)
# Create a disposable interchange graph after the .blend has been saved.
for n in animated: bpy.data.objects[n].animation_data_clear()
for rig in [robot_rig,station_rig]: bpy.data.objects.remove(rig,do_unlink=True)
for n,keys in baked.items():
    ob=bpy.data.objects[n];ob.rotation_mode='QUATERNION';previous=None
    for f,key in enumerate(keys,1):
        translation,rot,scale=key.decompose()
        if previous is not None: rot.make_compatible(previous)
        previous=rot.copy()
        ob.location=translation; ob.rotation_quaternion=rot; ob.scale=scale
        ob.keyframe_insert(data_path='location',frame=f)
        ob.keyframe_insert(data_path='rotation_quaternion',frame=f)
    ob.animation_data.action.name=n+' | Interchange bake'

# Curves, markings and text become meshes so all target renderers can show them.
scene.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
converted=0
for old in list(scene.objects):
    if old.type not in ('CURVE','FONT'): continue
    name=old.name
    ev=old.evaluated_get(dg)
    data=bpy.data.meshes.new_from_object(ev,depsgraph=dg)
    new=bpy.data.objects.new(name+'__mesh',data)
    for col in old.users_collection: col.objects.link(new)
    new.parent=old.parent; new.matrix_parent_inverse=old.matrix_parent_inverse.copy()
    new.matrix_basis=old.matrix_basis.copy()
    for child in list(old.children): child.parent=new
    bpy.data.objects.remove(old,do_unlink=True);new.name=name
    converted+=1

converted_glass=[]
for m in bpy.data.materials:
    if not m.node_tree:continue
    nt=m.node_tree
    p=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not p: continue
    target=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    alpha=m.diffuse_color[3]
    mixed=any(n.type=='BSDF_TRANSPARENT' for n in nt.nodes)
    nt.links.new(p.outputs[0],target.inputs['Surface'])
    for socket in ['Normal','Base Color']:
        for ln in list(p.inputs[socket].links):nt.links.remove(ln)
    p.inputs['Base Color'].default_value=(*m.diffuse_color[:3],1)
    if mixed:
        p.inputs['Alpha'].default_value=max(.12,min(.76,alpha))
        p.inputs['Transmission Weight'].default_value=0
        m.surface_render_method='BLENDED'
        converted_glass.append(m.name)
    for node in list(nt.nodes):
        if node not in (p,target):nt.nodes.remove(node)
bpy.context.view_layer.update()
clip_name='ROMO P2 | Motion and service'
bpy.ops.export_scene.gltf(filepath=str(glb_path),export_format='GLB',export_yup=True,
    export_extras=False,export_cameras=False,export_lights=False,export_apply=True,
    export_animations=True,export_animation_mode='SCENE',export_anim_scene_split_object=False,export_anim_slide_to_zero=True,
    export_nla_strips_merged_animation_name=clip_name,
    export_frame_range=True,export_frame_step=1,export_force_sampling=True,
    export_optimize_animation_size=True,export_skins=False,export_morph=False)

# Read the glTF document independently and make the clip discoverable under a stable name.
binary=bytearray(glb_path.read_bytes())
json_len,json_type=struct.unpack_from('<II',binary,12)
assert json_type==0x4E4F534A
gltf=json.loads(binary[20:20+json_len])
if len(gltf.get('animations',[]))!=1:
    raise RuntimeError(f"Expected one portable assembly clip, received {len(gltf.get('animations',[]))}")
gltf['animations'][0]['name']=clip_name
normalized=json.dumps(gltf,ensure_ascii=False,separators=(',',':')).encode('utf8')
normalized+=b' '*((-len(normalized))%4)
tail=binary[20+json_len:]
glb_path.write_bytes(struct.pack('<4sII',b'glTF',2,20+len(normalized)+len(tail))+struct.pack('<II',len(normalized),0x4E4F534A)+normalized+tail)
channels=gltf['animations'][0]['channels']
targets={gltf['nodes'][ch['target']['node']]['name'] for ch in channels}
gltf_names={node['name'] for node in gltf['nodes'] if 'name' in node}
if set(animated)-targets: raise RuntimeError('Missing animated nodes '+str(set(animated)-targets))
# A fresh Blender scene imports precisely the file a downstream viewer receives.
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps=24
bpy.ops.import_scene.gltf(filepath=str(glb_path))
scene=bpy.context.scene
scene.render.fps=24
def vec_round(v,n=7):return [round(a,n) for a in v]
per_frame={}
max_translation=0
max_orientation=0
max_scale=0
for frame,observations in world.items():
    scene.frame_set(frame-1)
    da=dt=ds=0
    for n,prior in observations.items():
        ob=bpy.data.objects.get(n)
        if not ob:raise RuntimeError('Imported scene missing '+n)
        actual=ob.matrix_world
        dt=max(dt,(actual.translation-prior.translation).length*1000)
        q1=actual.to_quaternion().normalized();q2=prior.to_quaternion().normalized()
        d=2*math.degrees(math.atan2(math.sqrt(sum((a-b)**2 for a,b in zip(q1,q2))),math.sqrt(sum((a+b)**2 for a,b in zip(q1,q2)))))
        # atan2 chord formula above gives the half-angle between unit quaternions.
        angle=2*min(d,180-d)
        da=max(da,angle)
        ds=max(ds,(actual.to_scale()-prior.to_scale()).length)
    max_translation=max(max_translation,dt);max_orientation=max(max_orientation,da);max_scale=max(max_scale,ds)
    per_frame[frame]={'maximum_translation_error_mm':round(dt,6),'maximum_angle_error_degrees':round(da,6),'maximum_scale_vector_error':round(ds,8),'world_mop_R_m':vec_round(bpy.data.objects['RF_Mop_R'].matrix_world.translation),'world_clean_tank_m':vec_round(bpy.data.objects['ST_TankClean_Lift'].matrix_world.translation),'world_front_cover_rotation_degrees':vec_round([math.degrees(v) for v in bpy.data.objects['ST_FrontServiceCover'].matrix_world.to_euler()],4)}
    per_frame[frame]['world_wash_tray_m']=vec_round(observations['ST_WashTray_Remove'].translation)
    per_frame[frame]['world_handles_x_degrees']={name:round(math.degrees(observations['ST_Tank'+name+'_Handle'].to_euler().x),6) for name in ('Clean','Dirty')}
scene.frame_set(0)
imported_bounds={n:group_bounds(bpy.data.objects[n]) for n in expected_bounds}
rest_size_error=max(abs(a-b) for n in expected_bounds for a,b in zip(expected_bounds[n]['size_mm'],imported_bounds[n]['size_mm']))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
native_hashes={n:sha(scripts/n) for n in ('robot.py','station.py')}
raw_root_positions={node['name']:node.get('translation',[0,0,0]) for node in gltf['nodes'] if node.get('name') in ['RobotRoot','StationRoot','RF_Caster cup']}
all_times=[gltf['accessors'][s['input']] for s in gltf['animations'][0]['samplers']]
duration=max(a['max'][0] for a in all_times)-min(a['min'][0] for a in all_times)
status=max_translation<.07 and max_orientation<.07 and max_scale<.0002 and rest_size_error<.03 and abs(duration-5)<.002
report={
 'pass':status,'blender_version':bpy.app.version_string,'unit_metres_per_blender_unit':1,
 'source_script_sha256':native_hashes,'file_bytes':{p.name:p.stat().st_size for p in [blend_path,glb_path]},
 'file_sha256':{p.name:sha(p) for p in [blend_path,glb_path]},
 'source_counts':source_counts,'camera_light_free':not(gltf.get('cameras') or gltf.get('extensions',{}).get('KHR_lights_punctual')),
 'armature_controls':{'Robot_Mechanical_Rig':[s[0] for s in robot_specs],'Station_Service_Rig':[s[0] for s in station_specs]},
 'native_actions':['01_Robot_motion','02_Station_service'],'native_static_frame':1,
 'portable_animation':{'clip':clip_name,'duration_s':duration,'authored_sample_rate_fps':24,'source_sample_count':121,'baked_rigid_nodes':sorted(animated),'glTF_animation_target_count':len(targets),'glTF_channel_count':len(channels),'skins':len(gltf.get('skins',[]))},
 'portable_content':{'nodes':len(gltf['nodes']),'meshes':len(gltf['meshes']),'materials':len(gltf['materials']),'alpha_BLEND_materials':[m['name'] for m in gltf['materials'] if m.get('alphaMode')=='BLEND'],'curves_and_text_converted':converted,'extensions_used':gltf.get('extensionsUsed',[]),'extensions_required':gltf.get('extensionsRequired',[])},
 'axis_check':{'source':'+X robot right, +Y forward, +Z up','glTF':'+X robot right, -Z forward, +Y up','raw_glTF_node_translations_m':raw_root_positions},
 'neutral_bounds_source':expected_bounds,'neutral_bounds_round_trip':imported_bounds,
 'engine_check':'glTF 2.0 binary decoded and reimported into an empty Blender scene, using its bundled glTF importer. Independent Unity/Unreal/WebGL playback was not tested.',
 'round_trip':{'sampled_frames':per_frame,'named_objects_compared':probe,'maximum_translation_error_mm':max_translation,'maximum_rotation_error_degrees':max_orientation,'maximum_scale_vector_error':max_scale,'maximum_neutral_extent_error_mm':rest_size_error},
 'compatibility_limits':['The source keeps native pose controls, NLA, driver expressions, bevels, procedural grain and transparent surface mixes. The GLB carries rigid transform animation and triangulated evaluated geometry; native authoring controls and drivers are only in the BLEND.','Portable clear shells use glTF alpha blending. Surface micro-noise and fine procedural fiber shading reduce to a PBR base colour/roughness; actual modeled yarn, tread, optical details and lettering remain geometry. Transparent sorting and optical contrast may differ by viewer.','The reference-based hinge locations and service travel are presentation values; model-format checks do not validate physical tolerances.']}
# Verify the saved authoring file in a fresh dependency graph, including an
# original root control acting without its pre-authored bone movement.
bpy.ops.wm.open_mainfile(filepath=str(blend_path))
native_scene=bpy.context.scene
rest_frame=native_scene.frame_current
native_rigs=[bpy.data.objects[name] for name in report['armature_controls']]
native_tracks=[track.name for rig in native_rigs for track in rig.animation_data.nla_tracks]
native_scene.frame_set(73)
def native_xyz(name):
    return vec_round(bpy.data.objects[name].matrix_world.translation)
reopened_mop=native_xyz('RF_Mop_R')
reopened_tank=native_xyz('ST_TankClean_Lift')
native_scene.frame_set(1)
for track in native_rigs[0].animation_data.nla_tracks: track.mute=True
root=bpy.data.objects['RobotRoot']
root['mop_swing']=1.0
root.update_tag()
bpy.context.view_layer.update()
custom_property_mop=native_xyz('RF_Mop_R')
driver_status=[f.driver.is_valid for ob in native_scene.objects if ob.animation_data for f in ob.animation_data.drivers]
native_pass=rest_frame==1 and len(native_tracks)==2 and all(driver_status) and len(driver_status)>0 and (Vector(reopened_mop)-Vector((.189,-.087,.0203446))).length<.00002 and (Vector(reopened_tank)-Vector((-.5895,-.157,.29))).length<.00002 and (Vector(custom_property_mop)-Vector((.189,-.087,0))).length<.00002
report['native_reopen']={'pass':native_pass,'saved_frame':rest_frame,'nla_tracks':native_tracks,'valid_drivers':sum(driver_status),'total_drivers':len(driver_status),'world_mop_R_at_frame_73_m':reopened_mop,'world_clean_tank_at_frame_73_m':reopened_tank,'world_mop_R_at_frame_1_root_mop_swing_only_m':custom_property_mop}
qa_module={'__name__':'model_limit_checks','__file__':str(scripts/'model_limits_qa.py')}
exec(compile((scripts/'model_limits_qa.py').read_text(encoding='utf8'),str(scripts/'model_limits_qa.py'),'exec'),qa_module)
bpy.ops.wm.open_mainfile(filepath=str(blend_path))
limit_report=qa_module['check_joint_limits']()
if args.baseline_blend:
    limit_report['previous_native_clip_comparison']=qa_module['compare_poses'](args.baseline_blend,blend_path)
    limit_report['pass']=limit_report['pass'] and limit_report['previous_native_clip_comparison']['pass']
(out/'rig-limit-validation.json').write_text(json.dumps(limit_report,indent=2)+'\n',encoding='utf8')
report['manual_edit_limits']={'pass':limit_report['pass'],'unit_test_report':'rig-limit-validation.json',
                              'bounded_channels':9,'continuous_channels':2,'native_limit_owner_space':'LOCAL',
                              'range_basis':limit_report['range_basis']}
status=status and native_pass and limit_report['pass']
report['pass']=status
qa_path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
print('ASSEMBLY QA',status,'mm',max_translation,'degrees',max_orientation,'extent mm',rest_size_error,'seconds',duration)
if not status: raise RuntimeError('Round-trip failed; see '+str(qa_path))

