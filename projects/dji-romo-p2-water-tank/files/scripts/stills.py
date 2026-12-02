"""Cycles photographic studio for the frozen P2 assembly.

Run with Blender -b --python stills.py -- --preview  or  -- --shots hero,macro.
The studio timeline stores named camera markers and constant poses for each view.
"""
import argparse
import math
import os
import sys
from pathlib import Path
import bpy
from mathutils import Vector

script=Path(__file__).resolve()
root_dir=script.parent.parent
out=root_dir/'stills'
out.mkdir(exist_ok=True)
args=argparse.ArgumentParser()
args.add_argument('--preview',action='store_true')
args.add_argument('--shots',default='all')
args.add_argument('--no-save',action='store_true')
options=args.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
temporary=Path(os.environ.get('TEMP','/tmp'))/'romo_still_proofs'
temporary.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
for source in ('robot.py','station.py'):
    exec(compile((script.parent/source).read_text(encoding='utf-8'),str(script.parent/source),'exec'),globals())
scene=bpy.context.scene; robot=bpy.data.objects['RobotRoot']; station=bpy.data.objects['StationRoot']
scene.render.engine='CYCLES'
pref=bpy.context.preferences.addons['cycles'].preferences
for engine in ('OPTIX','CUDA'):
    try:
        pref.compute_device_type=engine;pref.refresh_devices()
        for device in pref.devices: device.use=device.type==engine
        if any(d.use for d in pref.devices):
            scene.cycles.device='GPU';break
    except RuntimeError: continue
scene.cycles.use_denoising=True; scene.cycles.denoiser='OPENIMAGEDENOISE'
scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.018
scene.cycles.max_bounces=8;scene.cycles.transmission_bounces=7;scene.cycles.transparent_max_bounces=12
scene.cycles.sample_clamp_indirect=8;scene.cycles.seed=452
scene.view_settings.view_transform='AgX'; scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=-.42
scene.render.image_settings.color_depth='8'
scene.render.image_settings.color_mode='RGB'
scene.render.image_settings.compression=20
scene.unit_settings.system='METRIC'
world=bpy.data.worlds.new('Studio | soft ambient fill');world.use_nodes=True
scene.world=world
background=world.node_tree.nodes['Background'];background.inputs[0].default_value=(.67,.76,.79,1)
background.inputs[1].default_value=.16
studio=bpy.data.collections.new('Studio | cameras, reflectors and mineral sweep');scene.collection.children.link(studio)

def studio_object(name,data):
    o=bpy.data.objects.new(name,data);studio.objects.link(o);return o

def point(o,position):
    o.rotation_euler=(Vector(position)-o.location).to_track_quat('-Z','Y').to_euler()

def light(name,position,target,power,width,height,color):
    l=bpy.data.lights.new(name,'AREA');l.energy=power;l.shape='RECTANGLE';l.size=width;l.size_y=height;l.color=color
    o=studio_object(name,l);o.location=position;point(o,target);return o

light('Softbox | warm overhead key',(.47,.25,.93),(0,0,.17),20,.39,.70,(1,.896,.775))
light('Strip | polar rim',(-.56,-.31,.59),(0,0,.25),24,.14,.78,(.65,.85,1))
light('Strip | glass tracing',(.35,-.51,.64),(0,-.04,.25),17,.072,.65,(.80,.95,1))
light('Bounce | frontal optical panel',(-.39,.80,.38),(0,.07,.17),7,.38,.49,(.92,.96,1))
light('Eyeline | graphite sensors',(.24,.59,.23),(0,.12,.1),2.15,.32,.042,(1,.87,.76))
light('Sweep | distant horizon',(-.38,-.28,.58),(.1,-.78,.20),7,.45,.21,(.39,.73,.76))

def sweep_surface():
    # Warm mineral floor turns up into a deep teal cyclorama behind the product.
    grid=[(4,-.00055),(-.43,-.00055),(-.64,-.00055)]
    for i in range(1,33):
        a=math.pi/2*i/32;grid.append((-.64-.39*math.sin(a),-.00055+.39*(1-math.cos(a))))
    grid.append((-1.03,3.2))
    v=[];f=[]
    for y,z in grid:v.extend([(-5,y,z),(5,y,z)])
    for j in range(len(grid)-1):
        i=j*2;f.append((i,i+2,i+3,i+1))
    me=bpy.data.meshes.new('Continuous studio sweep');me.from_pydata(v,[],f)
    for face in me.polygons:face.use_smooth=True
    o=studio_object('Studio | continuous mineral and teal cyclorama',me)
    material=bpy.data.materials.new('Studio | mineral foreground, petrol horizon')
    material.use_nodes=True;me.materials.append(material);tree=material.node_tree; nodes=tree.nodes
    bs=nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.53
    xyz=nodes.new('ShaderNodeSeparateXYZ');world_pos=nodes.new('ShaderNodeNewGeometry')
    tree.links.new(world_pos.outputs['Position'],xyz.inputs[0])
    remap=nodes.new('ShaderNodeMapRange');remap.inputs['From Min'].default_value=-1.025;remap.inputs['From Max'].default_value=.035
    tree.links.new(xyz.outputs['Y'],remap.inputs[0]);ramp=nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation='EASE'
    stops=[(0,(.009,.037,.040,1)),(.28,(.022,.072,.075,1)),(.54,(.08,.139,.136,1)),(.77,(.20,.219,.183,1)),(1,(.31,.273,.223,1))]
    ramp.color_ramp.elements[0].position=stops[0][0];ramp.color_ramp.elements[0].color=stops[0][1]
    ramp.color_ramp.elements[-1].position=stops[-1][0];ramp.color_ramp.elements[-1].color=stops[-1][1]
    for at,color in stops[1:-1]:ramp.color_ramp.elements.new(at).color=color
    tree.links.new(remap.outputs[0],ramp.inputs[0])
    mix=nodes.new('ShaderNodeMixRGB');mix.name='Art direction to neutral';mix.inputs[2].default_value=(.47,.50,.505,1)
    tree.links.new(ramp.outputs[0],mix.inputs[1]);tree.links.new(mix.outputs[0],bs.inputs['Base Color'])
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=780;noise.inputs['Detail'].default_value=2.2
    tree.links.new(world_pos.outputs['Position'],noise.inputs['Vector'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.14;bump.inputs['Distance'].default_value=.00025
    tree.links.new(noise.outputs['Fac'],bump.inputs['Height']);tree.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    return o,mix.inputs[0]

floor,neutral=sweep_surface()
def cam(name,location,target,scale,shift=0):
    data=bpy.data.cameras.new(name);o=studio_object(name,data);o.location=location;point(o,target)
    data.type='ORTHO';data.ortho_scale=scale;data.shift_x=shift;data.clip_start=.008;data.clip_end=25
    data.passepartout_alpha=.88;return o

# Order, file, product state, neutral setting, resolution and photographic aperture.
# The oblique service pose is a stage presentation, not an operating orientation.
poses={
    'hero':(1,'01-Hero',(-.72,1.38,.72),(-.028,.075,.218),1.17,0,(2400,1500),'pair',False),
    'portrait':(2,'02-Hero-portrait',(-.63,1.58,.80),(.012,.088,.198),1.08,0,(1440,1800),'pair',False),
    'dock':(3,'03-Docked-reference',(0,1.52,.49),(0,0,.213),.77,0,(1800,1350),'dock',True),
    'underside':(4,'04-Arm-and-rollers',(-.15,.55,.74),(.018,.024,.126),.592,0,(1900,1450),'bottom',False),
    'macro':(5,'05-Optical-window',(-.165,.66,.23),(-.006,.12,.066),.366,0,(1850,1120),'optics',False),
    'cutout':(6,'06-Pair-transparent',(-.72,1.38,.72),(.004,.085,.217),.995,0,(1900,1450),'pair',False),
    'channels':(7,'07-Hero-passes',(-.72,1.38,.72),(-.028,.075,.218),1.17,0,(1408,880),'pair',False),
    'station':(8,'08-Wash-deck',(0,.31,.112),(0,-.087,.019),.29,0,(1650,1050),'station',False),
}
cams={}

def pose_key(shot,frame,state):
    if state=='pair':
        robot.location=(.098,.331,.0001);robot.rotation_euler=(0,0,.24);station.location=(-.053,-.089,0)
    elif state=='dock':
        station.location=(0,0,0);robot.location=(0,.026,.012);robot.rotation_euler=(0,0,0)
    elif state=='bottom':
        station.location=(7,0,0);robot.location=(0,0,.156);robot.rotation_euler=(math.radians(145),-.046,-.18)
    elif state=='optics':
        station.location=(7,0,0);robot.location=(0,-.026,.0001);robot.rotation_euler=(0,0,.08)
    elif state=='station':
        station.location=(0,0,0);robot.location=(7,0,0);robot.rotation_euler=(0,0,0)
    for obj in (station,robot):
        for prop in ('location','rotation_euler'):obj.keyframe_insert(data_path=prop,frame=frame)
    for prop,value in [('mop_swing',1.0 if state=='bottom' else 0),('side_swing',.1 if state=='bottom' else 0),('brush_spin',0.0)]:
        robot[prop]=value;robot.keyframe_insert(data_path='["'+prop+'"]',frame=frame)
    neutral.default_value=float(poses[shot][-1]);neutral.keyframe_insert(data_path='default_value',frame=frame)
    floor.hide_render=shot=='cutout';floor.keyframe_insert(data_path='hide_render',frame=frame)
    for name, standard, closeup in [('Strip | glass tracing',17,2.2),('Strip | polar rim',24,9)]:
        lamp=bpy.data.lights[name];lamp.energy=closeup if state=='optics' else standard
        lamp.keyframe_insert(data_path='energy',frame=frame)

for shot,(frame,label,eye,target,scale,shift,res,state,neutrality) in poses.items():
    camera=cam('CAM | '+label,eye,target,scale,shift);cams[shot]=camera
    if shot=='station':
        # Interior-camera placement keeps the optics ahead of the translucent crown.
        camera.data.type='PERSP';camera.data.lens=25;camera.data.sensor_width=36
    camera['deliverable_pixels']=list(res);camera['subject']=state
    marker=scene.timeline_markers.new(label,frame=frame);marker.camera=camera
    pose_key(shot,frame,state)

# All switching keys are holds; there is no object interpolation between photographs.
for act in bpy.data.actions:
    for layer in act.layers:
        for strip in layer.strips:
            for channelbag in strip.channelbags:
                for curve in channelbag.fcurves:
                    for key in curve.keyframe_points:key.interpolation='CONSTANT'

scene.frame_start=1;scene.frame_end=len(poses)
scene['studio_notes']='Frames 1–8 select eight photographic views. Camera custom properties record intended render size. F6 uses film transparency; F7 uses multilayer OpenEXR.'
scene.render.resolution_percentage=100
def select(shot):
    f,label,eye,target,scale,shift,size,state,neutrality=poses[shot]
    scene.frame_set(f);scene.camera=cams[shot]
    scene.render.resolution_x,scene.render.resolution_y=size
    scene.render.resolution_percentage=33 if options.preview else 100
    scene.render.film_transparent=shot=='cutout'
    fmt=scene.render.image_settings
    exr=shot=='channels' and not options.preview
    fmt.media_type='MULTI_LAYER_IMAGE' if exr else 'IMAGE'
    fmt.file_format='OPEN_EXR_MULTILAYER' if exr else 'PNG'
    fmt.color_mode='RGBA' if shot=='cutout' or exr else 'RGB';fmt.color_depth='16' if exr else '8'
    if exr:
        fmt.exr_codec='PIZ'
        fmt.use_exr_interleave=True
    layer=scene.view_layers[0]
    for t in ['z','normal','diffuse_color','diffuse_direct','diffuse_indirect','glossy_color','glossy_direct','glossy_indirect','transmission_color','transmission_direct','transmission_indirect']:
        setattr(layer,'use_pass_'+t,exr)
    scene.cycles.samples=12 if options.preview else (32 if exr else 60)
    scene.render.filepath=str((temporary if options.preview else out)/(label+('.exr' if exr else '.png')))
select('hero')
scene.render.resolution_percentage=100
bpy.context.preferences.filepaths.save_version=0
if not options.preview and not options.no_save:
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Lighting-studio.blend'),compress=True)
shots=poses.keys() if options.shots=='all' else options.shots.split(',')
for shot in shots:
    select(shot);print('STILL',shot,scene.render.filepath,flush=True)
    bpy.ops.render.render(write_still=True)
