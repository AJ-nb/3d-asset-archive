"""Build/edit/round-trip ROMO P2 V3 service rig from master. Run blender -b -P build/motion.py."""
import hashlib
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

BASE=Path(__file__).resolve().parents[1]
master=BASE/'model/ROMO-P2-V3.blend'
native=BASE/'model/ROMO-P2-V3-Service.blend'
portable=BASE/'model/ROMO-P2-V3-Service.glb'
report=BASE/'qa/service-roundtrip.json'
fps=24
end=121
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def obj(n):return bpy.data.objects[n]
def update():bpy.context.view_layer.update()
def delta(a,b):
    pa,qa,sa=a.decompose();pb,qb,sb=b.decompose()
    # q and -q describe an identical rigid orientation.
    # Calculate in Python double precision after Blender's float matrix decomposition.
    dot=abs(sum(x*y for x,y in zip(qa,qb)))/math.sqrt(sum(x*x for x in qa)*sum(y*y for y in qb))
    rot=2*math.degrees(math.acos(min(1.,dot)))
    return ((pa-pb).length*1000,rot,(sa-sb).length)

schema=[
    ('Hatch · lower hinge','Dock_Hatch_lower_hinge_X','rotation_euler',0,math.radians(100)),
    ('Clean tank · lift','Dock_clean_tank_lift','location',2,.255),
    ('Waste tank · lift','Dock_waste_tank_lift','location',2,.255),
    ('Detergent · extract','Dock_detergent_cartridge','location',1,-.132),
    ('Disinfectant · extract','Dock_disinfectant_cartridge','location',1,-.132),
    ('Clean tank · lid hinge','Dock_clean_tank_lid_hinge','rotation_euler',0,math.radians(-85)),
    ('Waste tank · lid hinge','Dock_waste_tank_lid_hinge','rotation_euler',0,math.radians(-85)),
]

frames=[1,13,31,47,61,77,91,105,121]

robot_keys={
    'mop_swing':[0,0,0,0,.42,1,.49,.12,0],
    'mop_lift':[0,.008,.016,0,0,0,0,0,0],
    'side_swing':[0,.12,.48,1,1,1,.34,.12,0],
    'foot_deploy':[0,0,.2,.72,1,1,.50,.10,0],
    'caster_yaw':[0,-.4,-1.5,-3.14159265,-.75,3.14159265,1.4,.45,0],
    'drive':[0,0,1.1,2.5,3.8,4.6,3,1.26,0],
    'brush_spin':[0,.9,3.1,6.4,9.2,12.57,8.9,3.85,0]}

base_master_sha=sha(master)
use_existing="--existing-native" in sys.argv

def build_native():
    bpy.ops.wm.open_mainfile(filepath=str(master))
    bpy.context.preferences.filepaths.save_version=0
    s=bpy.context.scene;s.frame_set(1)
    r=obj('RobotRoot');d=obj('Dock_Root')
    keep=set([r,d]+list(r.children_recursive)+list(d.children_recursive))
    for ob in list(s.objects):
        if ob not in keep:
            bpy.data.objects.remove(ob,do_unlink=True)
            continue
        if ob.animation_data and ob.animation_data.action:ob.animation_data.action=None
        ob.hide_render=False
    for col in list(bpy.data.collections):
        if not col.objects and not col.children:bpy.data.collections.remove(col,do_unlink=True)
    s.timeline_markers.clear()
    s.name='SERVICE | ROMO P2 water tank';s.camera=None
    s.frame_start=1;s.frame_end=end;s.render.fps=fps
    d.location=(.235,.035,0);r.location=(-.235,-.075,0)
    d.rotation_euler=(0,0,0);r.rotation_euler=(0,0,0);update()
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
    # Mechanical pose bones are local +Y-aligned at the original object origins.
    # Full rigid control transforms in station space preserve fixed child meshes.
    data=bpy.data.armatures.new('Service controls | CRB2P')
    rig=bpy.data.objects.new('Dock_Service_Rig',data);d.users_collection[0].objects.link(rig)
    rig.parent=d;rig.show_in_front=False;data.display_type='STICK'
    bpy.context.view_layer.objects.active=rig;rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for name,target,channel,axis,travel in schema:
        ob=obj(target)
        pos=d.matrix_world.inverted() @ ob.matrix_world.translation
        b=data.edit_bones.new(name)
        b.head=pos;b.tail=pos+Vector((0,.030,0));b.roll=0
        if target.endswith('_tank_lid_hinge'):
            parent_name=next(label for label,station,*_ in schema if station==ob.parent.name)
            b.parent=data.edit_bones[parent_name]
    bpy.ops.object.mode_set(mode='OBJECT')
    for name,target,channel,axis,travel in schema:
        p=rig.pose.bones[name];p.rotation_mode='XYZ'
        p.lock_rotation=[channel!='rotation_euler' or i!=axis for i in range(3)]
        p.lock_location=[channel!='location' or i!=axis for i in range(3)]
        p.lock_scale=(True,True,True)
        ct=p.constraints.new('LIMIT_ROTATION' if channel=='rotation_euler' else 'LIMIT_LOCATION')
        ct.owner_space='LOCAL';ct.use_transform_limit=True
        for i,a in enumerate('xyz'):
            if channel=='rotation_euler':setattr(ct,'use_limit_'+a,True)
            else:setattr(ct,'use_min_'+a,True);setattr(ct,'use_max_'+a,True)
            setattr(ct,'min_'+a,min(0,travel) if i==axis else 0)
            setattr(ct,'max_'+a,max(0,travel) if i==axis else 0)
        ob=obj(target)
        hinge=target.endswith('_tank_lid_hinge')
        c=ob.constraints.new('COPY_ROTATION' if hinge else 'COPY_TRANSFORMS')
        c.name='Rigid service rig';c.target=rig;c.subtarget=name;c.target_space='LOCAL' if hinge else 'POSE';c.owner_space='LOCAL'
        if len(ob.constraints)>1:ob.constraints.move(len(ob.constraints)-1,0)
        if hinge:
            guard=c
            guard.name='Rigid hinge | tank-seat clearance'
            fcurve=guard.driver_add('influence')
            driver=fcurve.driver
            var=driver.variables.new();var.name='lift';var.type='SINGLE_PROP'
            # The artist may pose the lid bone while seated. Keep the output
            # hinge shut to 200 mm, then ease the safe angular range to 85°.
            var.targets[0].id=rig
            var.targets[0].data_path=rig.pose.bones[next(label for label,station,*_ in schema if station==ob.parent.name)].path_from_id("location")+"[2]"
            t="min(1,max(0,(lift-.200)/.040))"
            driver.expression=f"({t})**2*(3-2*({t}))"

    # Cartridges do not translate until the bottom-hinged hatch is fully open,
    # and return to the sockets before it closes.
    control_curves=[
        [0,.30,1,1,1,1,1,.45,0],
        [0,0,.18,.65,1,1,.54,.18,0],
        [0,0,0,.30,1,1,.38,0,0],
        [0,0,0,.48,1,1,0,0,0],
        [0,0,0,.27,.74,1,0,0,0]]
    for (name,_,channel,axis,travel),values in zip(schema[:5],control_curves):
        p=rig.pose.bones[name]
        for f,val in zip(frames,values):
            getattr(p,channel)[axis]=travel*val;p.keyframe_insert(data_path=channel,index=axis,frame=f)
    for label,target,channel,axis,travel in schema[1:3]:
        p=rig.pose.bones[label]
        getattr(p,channel)[axis]=travel
        p.keyframe_insert(data_path=channel,index=axis,frame=86)
    # Both tank mouths have cleared the station before the first lid moves.
    # Keep the translation on a plateau until both gaskets are back on their rims.
    for control,keys in zip(schema[5:],[
        [(1,0),(61,0),(71,1),(77,1),(79,1),(84,0),(121,0)],
        [(1,0),(64,0),(75,1),(77,1),(80,1),(85,0),(121,0)]]):
        label,target,channel,axis,travel=control
        p=rig.pose.bones[label]
        for f,amount in keys:
            getattr(p,channel)[axis]=travel*amount
            p.keyframe_insert(data_path=channel,index=axis,frame=f)
    rig.animation_data.action.name='Service | open, extract, reseat and close'
    for k,values in robot_keys.items():
        for f,v in zip(frames,values):r[k]=float(v);r.keyframe_insert(data_path='["'+k+'"]',frame=f)
    r.animation_data.action.name='Robot | rigid articulation diagnostic'
    for f,name in [(1,'01 Rest'),(13,'02 Hatch starts'),(31,'03 Service access'),(47,'04 Extraction'),(61,'05 Extended'),(75,'Open tank lids / service inspection'),(77,'06 Combined end stops'),(86,'Tank lids reseated'),(91,'07 Cartridges seated'),(105,'08 Close'),(121,'09 Restored')]:
        s.timeline_markers.new(name,frame=f)
    s.frame_set(1);update()
    if max((obj(t).matrix_world.translation - (obj(t).parent.matrix_world@Vector(obj(t).location))).length for _,t,*_ in schema)>.00001:raise RuntimeError('Neutral bone placement changed')
    for ws in bpy.data.workspaces:
        for sc in ws.screens:
            for a in sc.areas:
                if a.type=='VIEW_3D':
                    sp=a.spaces.active;sp.region_3d.view_distance=1.29;sp.region_3d.view_location=(0,-.02,.23)
                    sp.region_3d.view_rotation=Vector((-.44,1,-.58)).to_track_quat('-Z','Y');sp.clip_start=.001
                    sp.overlay.show_extras=False;sp.shading.color_type='MATERIAL'
    note=bpy.data.texts.new('Service actions · 使用说明')
    note.write('帧 1 与 121 为基准姿态。24 fps，5 秒。时间线列出提箱、开盖、取瓶和回装。基站选择 Dock_Service_Rig 后在姿态模式使用 7 根单自由度骨骼，机器人使用 RobotRoot 的 7 个自定义控制量（含万向轮转向）。帧 13 和 31 分别检验拖布在收拢状态下抬升 8 和 16 毫米，帧 47 降回清洁位置后再启动外摆。两箱在第 61 至 86 帧保持完全提出，翻盖逐次打开、合拢后再下降。第 75 帧适合检查打开的箱口。所有运动件刚性父子连接。停用对应动作可单独操作。X 向右，-Y 为产品正前，Z 向上，单位米。水箱升程、拖布提起量、前盖限位和耗材抽出量为演示设定，维修时依实物和 DJI 指南。GLB 采用逐帧刚性变换烘焙，透明效果按 glTF PBR 近似。')
    s['master_sha256']=base_master_sha;s['animation']='Service and robot joint test, 1–121 inclusive, 24 fps'
    bpy.ops.wm.save_as_mainfile(filepath=str(native),compress=True)

if not use_existing:
    build_native()
# Reopen the actual editable deliverable before sampling its dependency graph.
bpy.ops.wm.open_mainfile(filepath=str(native))
s=bpy.context.scene;r=obj('RobotRoot');d=obj('Dock_Root');rig=obj('Dock_Service_Rig')
if s.get('master_sha256') != base_master_sha:
    raise RuntimeError('The service master hash does not match the current model. Rebuild or update the service file before exporting.')
driven=sorted(set([t for _,t,*_ in schema]+[ob.name for ob in r.children_recursive if ob.animation_data and len(ob.animation_data.drivers)]))
required_rolling_axes={"RF_Caster_Yaw","RF_Caster_Axle","RF_Wheel_L","RF_Wheel_R"}
if not required_rolling_axes.issubset(driven):raise RuntimeError("Missing mechanical axes in rigid animation bake")
probes=sorted(set(driven+['RobotRoot','Dock_Root','D2.service glazing','D2.clean reservoir body','D2.waste reservoir body','D2.detergent keyed case','D2.disinfectant keyed case','RF_Mop_R','RF_Mop_L','D2.clean D-profile lid seam','D2.waste D-profile lid seam']))
degs=bpy.context.evaluated_depsgraph_get()
tank_groups = [[f"D2.{side} {part}" for part in ("reservoir body","upper lid collar","compressed tank lid seal","shaped smoked tank lid","tank hinge pin")] for side in ("clean","waste")]
tank_nodes = [part for group in tank_groups for part in group]
probes = sorted(set(probes + tank_nodes + ["RF_Right mop moulded recess","RF_Right mop actuator service cover","RF_Mop arm hinge heel"]))
def check_manual_lid_guards():
    saved_action=rig.animation_data.action
    rig.animation_data.action=None
    readings={}
    for side,label in (("clean","Clean"),("waste","Waste")):
        lift=rig.pose.bones[label+" tank · lift"]
        request=rig.pose.bones[label+" tank · lid hinge"]
        hinge=obj("Dock_"+side+"_tank_lid_hinge")
        samples=[]
        for millimetres in (0,100,200,210,220,230,240,255):
            lift.location.z=millimetres*.001
            request.rotation_euler.x=-math.radians(85)
            update()
            measured=math.degrees(hinge.evaluated_get(degs).matrix_local.to_euler().x)
            t=max(0,min(1,(millimetres-200)/40))
            expected=-85*t*t*(3-2*t)
            if abs(expected-measured)>.025:
                raise RuntimeError(f"Manual {side} lid allowed {measured} instead of {expected} degrees at {millimetres} mm")
            samples.append([millimetres,round(measured,4)])
        readings[side]=samples
        lift.location.z=0;request.rotation_euler.x=0
    rig.animation_data.action=saved_action
    s.frame_set(1);update()
    return readings

manual_lid_guards=check_manual_lid_guards()
revision_names = sorted(o.name for o in s.objects if o.type in ("MESH","CURVE","FONT") and (o.name in tank_nodes or o.name.startswith(
    ('RF_Front service cover', 'RF_Caster fork','RF_Caster yoke','RF_Caster axle','RF_Caster swivel','RF_Wheel well upper bridge','RF_Floating roller hood','RF_Free front caster wheel','RF_Main roller core',
     'RF_Side brush socket','RF_Right mop moulded recess','RF_Right mop actuator service cover','RF_Mop arm hinge heel','RF_Pad transmission cap screw','RF_Underside screw (51, -57)','D2.clean D-profile lid seam','D2.waste D-profile lid seam'))))

def detail_meshes():
    samples={}
    for name in revision_names:
        ob=obj(name);ev=ob.evaluated_get(degs);me=ev.to_mesh();me.calc_loop_triangles()
        coordinates=[ev.matrix_world@v.co for v in me.vertices]
        extents=[round(op(p[k] for p in coordinates)*1000,5) for op in (min,max) for k in range(3)]
        pigments=Counter()
        # glTF omits unused material slots. Compare each applied RGB and the
        # number of triangles actually using it in both evaluated meshes.
        palette={}
        for slot,material in enumerate(me.materials):
            if material is None or not material.node_tree:continue
            bsdf=next(n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            palette[slot]=tuple(round(float(v),5) for v in bsdf.inputs['Base Color'].default_value[:3])
        for triangle in me.loop_triangles:
            pigments[palette[triangle.material_index]]+=1
        samples[name]={'xyz_bounds_mm':extents,'base_colors_linear':dict(pigments),'triangles':len(me.loop_triangles)}
        ev.to_mesh_clear()
    return samples

def bounds(root):
    lo=Vector((1e5,)*3);hi=-lo
    for part in root.children_recursive:
        if part.type not in ('MESH','FONT','CURVE'):continue
        ev=part.evaluated_get(degs);me=ev.to_mesh();mx=ev.matrix_world
        for v in me.vertices:
            co=mx@v.co
            for i in range(3):lo[i]=min(lo[i],co[i]);hi[i]=max(hi[i],co[i])
        ev.to_mesh_clear()
    return [round((b-a)*1000,4) for a,b in zip(lo,hi)]
s.frame_set(1);native_details=detail_meshes();source_bounds={o.name:bounds(o) for o in [r,d]}
canopy='D2.continuous front canopy';door='D2.service glazing'
bottles=['D2.detergent keyed case','D2.disinfectant keyed case']
fixed_tank_shells=[canopy, "D2.rear structural spine", "D2.inner column -1", "D2.inner column 1", "D2.satin side panel -1", "D2.satin side panel 1"]
surface_pairs=[tuple(bottles)]+[(door,n) for n in bottles]
surface_pairs.extend((part,fixed) for part in tank_nodes for fixed in fixed_tank_shells)
surface_pairs.extend((a,b) for a in tank_groups[0] for b in tank_groups[1])
for group in tank_groups:
    surface_pairs.extend((a,b) for i,a in enumerate(group) for b in group[i+1:])
for moving in ['RF_Snap-on mop backplate -1','RF_Snap-on mop backplate 1','RF_Tapered underside of mop arm']:
    for fixed in ['RF_Lower pan underside','RF_Lower chassis wrap']:
        surface_pairs.append((moving,fixed))
surface_parts={}
for n in set(x for pair in surface_pairs for x in pair):
    ev=obj(n).evaluated_get(degs);mesh=ev.to_mesh();mesh.calc_loop_triangles()
    surface_parts[n]=([v.co.copy() for v in mesh.vertices],[tuple(t.vertices) for t in mesh.loop_triangles]);ev.to_mesh_clear()
surface_failures={}
surface_cache={}
local={n:[] for n in driven};world={};sweeps={};tank_lid_audit={side:[] for side in ('clean','waste')}
for f in range(1,end+1):
    s.frame_set(f)
    world[f]={n:obj(n).matrix_world.copy() for n in probes}
    for n in driven:local[n].append(obj(n).matrix_local.copy())
    trees={}
    for n,(vertices,triangles) in surface_parts.items():
        transform=obj(n).matrix_world
        signature=tuple(v for row in transform for v in row)
        if n not in surface_cache or surface_cache[n][0]!=signature:
            surface_cache[n]=(signature,BVHTree.FromPolygons([transform@v for v in vertices],triangles,all_triangles=True))
        trees[n]=surface_cache[n][1]
    for a,b in surface_pairs:
        if trees[a].overlap(trees[b]):surface_failures.setdefault(a+' / '+b,[]).append(f)
    for side in tank_lid_audit:
        lift=f'Dock_{side}_tank_lift'
        hinge=f'Dock_{side}_tank_lid_hinge'
        angle=math.degrees(local[hinge][-1].to_euler().x-local[hinge][0].to_euler().x)
        height=1000*(local[lift][-1].translation.z-local[lift][0].translation.z)
        tank_lid_audit[side].append([f,round(height,4),round(angle,4)])
        if (abs(angle)>.005 and height<254.9) or angle< -85.005 or angle>.005:
            raise RuntimeError(f"{side} tank lid interlock: frame {f}, {angle} degrees at {height} mm")
    if f in frames:
        sweeps[f]={key:round(float(r[key]),5) for key in robot_keys}
        for part in ('RF_Mop_L','RF_MopSwingPivot'):
            sweeps[f][part+' carriage lift mm']=round((local[part][-1].translation.z-local[part][0].translation.z)*1000,4)
            if abs(sweeps[f][part+' carriage lift mm']-r['mop_lift']*1000)>.01:raise RuntimeError('Carriage travel mismatch at '+str(f))
        for name,t,channel,a,travel in schema:
            mat=local[t][-1];neutral=local[t][0]
            sweeps[f][t+(' deg' if channel=='rotation_euler' else ' mm')]=round(math.degrees(mat.to_euler()[a]-neutral.to_euler()[a]) if channel=='rotation_euler' else 1000*(mat.translation[a]-neutral.translation[a]),5)
for name,t,ch,a,travel in schema:
    actual=sweeps[77][t+(' deg' if ch=='rotation_euler' else ' mm')]
    intended=math.degrees(travel) if ch=='rotation_euler' else travel*1000
    if abs(actual-intended)>.02:raise RuntimeError(f'{name} actual {actual}, requested {intended}')
for k,values in robot_keys.items():
    for f,v in zip(frames,values):
        if abs(sweeps[f][k]-v)>.0001:raise RuntimeError(f'Robot control {k} is not continuous float at frame {f}')
neutral_pose_error=[max(delta(world[1][n],world[end][n])[i] for n in probes) for i in range(3)]
neutral_error=neutral_pose_error[0]
if neutral_pose_error[0]>.01 or neutral_pose_error[1]>.01 or neutral_pose_error[2]>.00003:raise RuntimeError('Did not return to assembly zero')
s.frame_set(1)
# In the interchange copy only, replace every driver/constraint with per-frame
# quaternion transforms. The native rig and editable materials above are retained.
for name in driven:
    ob=obj(name);ob.animation_data_clear();ob.constraints.clear()
r.animation_data_clear();bpy.data.objects.remove(rig,do_unlink=True)
for name,mats in local.items():
    ob=obj(name);ob.rotation_mode='QUATERNION';last=None
    for f,m in enumerate(mats,1):
        p,q,sc=m.decompose()
        if last is not None:q.make_compatible(last)
        last=q.copy();ob.location=p;ob.rotation_quaternion=q;ob.scale=sc
        ob.keyframe_insert(data_path='location',frame=f);ob.keyframe_insert(data_path='rotation_quaternion',frame=f)
    ob.animation_data.action.name='Bake '+name
s.frame_set(1);update();degs=bpy.context.evaluated_depsgraph_get()
converted=0
for old in list(s.objects):
    if old.type not in ('CURVE','FONT'):continue
    name=old.name;data=bpy.data.meshes.new_from_object(old.evaluated_get(degs),depsgraph=degs)
    new=bpy.data.objects.new(name+' mesh',data)
    for col in old.users_collection:col.objects.link(new)
    new.parent=old.parent;new.matrix_parent_inverse=old.matrix_parent_inverse.copy();new.matrix_basis=old.matrix_basis.copy()
    for child in list(old.children):child.parent=new
    bpy.data.objects.remove(old,do_unlink=True);new.name=name;converted+=1
glazing=[]
for m in bpy.data.materials:
    if not m.node_tree:continue
    nt=m.node_tree;bs=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if bs is None:continue
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    mixed=any(n.type=='BSDF_TRANSPARENT' for n in nt.nodes)
    for n in list(nt.nodes):
        if n not in (bs,out):nt.nodes.remove(n)
    nt.links.new(bs.outputs[0],out.inputs['Surface'])
    if mixed:
        bs.inputs['Alpha'].default_value=max(.11,min(.7,m.diffuse_color[3]))
        bs.inputs['Transmission Weight'].default_value=0;m.surface_render_method='BLENDED'
        glazing.append(m.name)
clip='ROMO P2 V3 | Service and articulation'
bpy.ops.export_scene.gltf(filepath=str(portable),export_format='GLB',export_yup=True,export_cameras=False,export_lights=False,export_apply=True,export_skins=False,export_morph=False,export_animations=True,export_animation_mode='SCENE',export_anim_scene_split_object=False,export_anim_slide_to_zero=True,export_nla_strips_merged_animation_name=clip,export_frame_range=True,export_frame_step=1,export_force_sampling=True,export_optimize_animation_size=True)
binary=portable.read_bytes();ln,kind=struct.unpack_from('<II',binary,12);assert kind==0x4e4f534a
g=json.loads(binary[20:20+ln]);assert len(g['animations'])==1
anim=g['animations'][0];anim['name']=clip;js=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
tail=binary[20+ln:];portable.write_bytes(struct.pack('<4sII',b'glTF',2,20+len(js)+len(tail))+struct.pack('<II',len(js),kind)+js+tail)
access=[g['accessors'][sam['input']] for sam in anim['samplers']]
t0=min(x['min'][0] for x in access);t1=max(x['max'][0] for x in access)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.fps=fps;bpy.ops.import_scene.gltf(filepath=str(portable));degs=bpy.context.evaluated_depsgraph_get()
action=next(a for a in bpy.data.actions if len(a.slots))
first_frame=int(round(action.frame_range[0]));maxerr=[0.,0.,0.]
for f in range(1,end+1):
    s.frame_set(first_frame+f-1)
    for n in probes:
        e=delta(world[f][n],obj(n).matrix_world)
        maxerr=[max(a,b) for a,b in zip(maxerr,e)]
s.frame_set(first_frame);portable_details=detail_meshes();glb_bounds={n:bounds(obj(n)) for n in source_bounds}
drift=max(abs(a-b) for n in source_bounds for a,b in zip(source_bounds[n],glb_bounds[n]))
ok=(maxerr[0]<.035 and maxerr[1]<.11 and maxerr[2]<.00003 and drift<.07 and abs(t1-t0-5)<.002)
payload={'pass':ok,'blender_version':bpy.app.version_string,'fps':fps,'duration_seconds':t1-t0,'master_sha256':base_master_sha,'native_sha256':sha(native),'glb_sha256':sha(portable),'reproduction':'blender -b -P build/motion.py -- --existing-native' if use_existing else 'blender -b -P build/motion.py','frames_sampled':end,'mechanical_landmarks':probes,'roundtrip_comparisons':end*len(probes),'source_pose_values':sweeps,'native_controls':{'service_armature':[name for name,*_ in schema],'robot_root':list(robot_keys)},'source_neutral_to_endpoint_delta_mm':neutral_error,'max_roundtrip_errors':{'translation_mm':maxerr[0],'orientation_deg':maxerr[1],'scale_vector':maxerr[2],'neutral_extent_mm':drift},'neutral_extents_mm_source':source_bounds,'neutral_extents_mm_reimport':glb_bounds,'portable_content':{'clip':clip,'nodes':len(g['nodes']),'mesh_objects':len(g['meshes']),'materials':len(g['materials']),'curves_text_converted':converted,'alpha_blend_glazings':glazing,'animated_rigid_nodes':driven,'gltf_y_up':True,'blender_front':'-Y','restored_initial_frame':first_frame},'limitations':['The two appliances are separated on the diagnostic stage; this is not a docking simulation.','Tank lift, bottle withdrawal, mechanical foot deployment and hatch endpoint are reconstruction / test poses, not factory measured travel.','Round trip checks rigid transforms at every authored frame and both neutral mesh bounds in Blender; they do not establish swept-volume clearance for all parts or validate a physical product.','glTF clear layers use alpha-blended PBR approximations. Procedural microscopic shading is native to Blender.']}
payload['tank_lid_motion']={'basis':'The DJI manual shows hinged tank lids. Hinge locations, -85 degree end stops and the 255 mm extraction are CG reconstruction values.',
    'validation':'Open only with both tanks held at full extraction; close before lowering. Columns are native frame, lift in millimetres and local X angle in degrees.',
    'samples':tank_lid_audit,'manual_clearance_guard_tests_mm_and_deg':manual_lid_guards}
payload['portable_content']['animation_channels_by_path']=dict(Counter(c['target']['path'] for c in anim['channels']))
payload['source_neutral_to_endpoint_delta_deg']=neutral_pose_error[1]
payload['source_neutral_to_endpoint_delta_scale']=neutral_pose_error[2]
payload['service_clearance_samples']={'method':'BVH triangle surface intersection of selected shell pairs at each native frame. Seating contacts and hinge bearing fits are excluded.','pairs':surface_pairs,'tested_pair_frames':len(surface_pairs)*end,'intersecting_frames':surface_failures}
bounds_error=max(abs(a-b) for name in revision_names for a,b in zip(native_details[name]['xyz_bounds_mm'],portable_details[name]['xyz_bounds_mm']))
pigment_mismatch=[name for name in revision_names if native_details[name]['base_colors_linear']!=portable_details[name]['base_colors_linear']]
triangle_mismatch=[name for name in revision_names if native_details[name]['triangles']!=portable_details[name]['triangles']]
payload['revised_visible_parts']={'count':len(revision_names),'parts':revision_names,'max_bound_difference_mm':bounds_error,'base_color_mismatches':pigment_mismatch,'triangle_count_mismatches':triangle_mismatch}
payload['pass']=ok=ok and not surface_failures and bounds_error<.035 and not pigment_mismatch and not triangle_mismatch
report.parent.mkdir(exist_ok=True);report.write_text(json.dumps(payload,indent=2,ensure_ascii=False),encoding='utf8')
print('SERVICE-QA',ok,'error',maxerr,'bounds',drift,'seconds',t1-t0,flush=True)
if not ok:raise RuntimeError('GLB interchange QA failed: '+str(payload['max_roundtrip_errors']))
