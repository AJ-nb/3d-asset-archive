"""Build both camera masters or render their complete JPEG frame sequences.

blender --factory-startup -b -P scripts/film.py -- build
blender --factory-startup -b film/ROMO-P2-Film-Wide.blend -P scripts/film.py -- render wide
Use --frames 43,120,340 and --proof to select isolated proof frames.
"""
import argparse
import bpy
import json
import math
import os
import shutil
import sys
import time
from mathutils import Vector
from pathlib import Path

SCRIPTS=Path(__file__).resolve().parent
ROOT=SCRIPTS.parent
FILM=ROOT/'film'
STARTS=(1,43,85,115,160,193,241,289,331,361)
SHOT_NAMES=('Detail reveal','Hero in residence','Cabinet approach','Edge contact','Clean track',
            'Sensor and debris','Sweep and collect','Reverse docking','Wash mechanism','Hero lockup')

def load_asset(name):
    ns={'__name__':'__asset__','__file__':str(SCRIPTS/name)}
    exec(compile((SCRIPTS/name).read_text(encoding='utf8'),str(SCRIPTS/name),'exec'),ns)
    return ns

def action_curves(obj):
    if obj.animation_data and obj.animation_data.action:
        for layer in obj.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    yield from bag.fcurves

def set_interpolation(obj,method):
    for curve in action_curves(obj):
        for key in curve.keyframe_points:
            key.interpolation=method

def keyprop(o,prop,samples):
    for frame,value in samples:
        o[prop]=value
        o.keyframe_insert(data_path='["'+prop+'"]',frame=frame)

def ease_camera_channels(owner):
    # One-third-time horizontal handles are an exact smoothstep for every span.
    for curve in action_curves(owner):
        keys=list(curve.keyframe_points)
        for i,key in enumerate(keys):
            x,y=key.co
            left=x-keys[i-1].co.x if i else keys[1].co.x-x
            right=keys[i+1].co.x-x if i+1<len(keys) else x-keys[i-1].co.x
            key.interpolation='BEZIER'
            key.handle_left_type='FREE';key.handle_right_type='FREE'
            key.handle_left=(x-left/3,y);key.handle_right=(x+right/3,y)
        curve.update()

def animate_lenses(scene,robot,all_cams,setups):
    # Coordinates below are metres. Set lens once per shot and move the
    # physical camera. The locked packshot ends at the approved original eye.
    for layout,cams in all_cams.items():
        wide=layout=='wide'
        def move(index,frames,eye_offsets,aim_offsets,description):
            cam=cams[index]
            eye,aim,_=setups[layout][index]
            for frame,shift,look in zip(frames,eye_offsets,aim_offsets):
                cam.location=Vector(eye)+Vector(shift)
                target=Vector(aim)+Vector(look)
                cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
                cam.keyframe_insert('location',frame=frame)
                cam.keyframe_insert('rotation_euler',frame=frame)
            ease_camera_channels(cam)
            cam['operator_move']=description
            return cam

        def focal_mark(cam,frame,target):
            scene.frame_set(frame)
            point=target()
            eye=cam.matrix_world.translation
            axis=cam.matrix_world.to_quaternion()@Vector((0,0,-1))
            cam.data.dof.focus_distance=(point-eye).dot(axis)
            cam.data.keyframe_insert(data_path='dof.focus_distance',frame=frame)

        reveal=move(0,(1,42),
                    ((-.024,.026,.012),(.028,-.025,.017)) if wide else ((.025,.025,.010),(-.023,-.023,.008)),
                    ((-.010,.001,.002),(.012,.009,.008)) if wide else ((.010,-.002,.008),(-.011,.009,.001)),
                    'Truck tangentially and ease forward across the transparent crown.')
        reveal.data.dof.use_dof=True
        reveal.data.dof.aperture_fstop=13 if wide else 15
        reveal.data.dof.aperture_blades=9
        for f,local in ((1,(-.035,.046,.095)),(42,(.020,.055,.095))):
            focal_mark(reveal,f,lambda:robot.matrix_world@Vector(local))
        ease_camera_channels(reveal.data)
        reveal['focus_note']='Crown and the heat spreader beneath it; two marks in robot space.'

        sensor=move(5,(193,240),
                    ((-.012,.011,.004),(.011,-.033,.019)) if wide else ((.011,.014,.007),(-.014,-.031,.017)),
                    ((0,-.006,.002),(.012,.031,-.013)) if wide else ((0,-.008,.002),(.015,.037,-.017)),
                    'Push in over the approach and tilt from the optical window toward the debris.')
        sensor.data.dof.use_dof=True
        sensor.data.dof.aperture_fstop=9 if wide else 13
        sensor.data.dof.aperture_blades=9
        # Grain 12 is common to the two compositions and untouched until f260.
        particle=bpy.data.objects['FX_Crumb 12']
        optical=lambda:robot.matrix_world@Vector((0,.174,.054))
        live_grain=lambda:particle.matrix_world.translation.copy()
        for f,target in ((193,optical),(205,optical),(232,live_grain),(240,live_grain)):
            focal_mark(sensor,f,target)
        ease_camera_channels(sensor.data)
        sensor['focus_note']='Front optical glass through f205; pull to the visible physical FX_Crumb 12 by f232.'

        pack=cams[9]
        eye,aim,_=setups[layout][9]
        push=(Vector(aim)-Vector(eye)).normalized()*(.074 if wide else .056)
        move(9,(361,384),(push,(0,0,0)),
             ((.003,.003,-.007) if wide else (.002,.002,-.004),(0,0,0)),
             'Ease back and finish at the locked endboard pose on f384.')
        pack.data.dof.use_dof=False
        pack['focus_note']='Deep-focus product pair; the settled final plate matches the fixed heading and focal length.'
    scene.frame_set(1)

def set_devices(scene):
    preferences=bpy.context.preferences.addons['cycles'].preferences
    for backend in ('OPTIX','CUDA'):
        try:
            preferences.compute_device_type=backend;preferences.refresh_devices()
            for dev in preferences.devices:dev.use=dev.type==backend
            names=[dev.name for dev in preferences.devices if dev.use]
            if names:
                scene.cycles.device='GPU'
                return backend+' '+', '.join(names)
        except RuntimeError:pass
    scene.cycles.device='CPU'
    return 'CPU'

def preferences(scene):
    scene.render.engine='CYCLES'
    scene['render_device']=set_devices(scene)
    scene.cycles.samples=10
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.07
    scene.cycles.use_denoising=True
    scene.cycles.denoiser='OPTIX' if scene['render_device'].startswith('OPTIX') else 'OPENIMAGEDENOISE'
    scene.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
    scene.cycles.max_bounces=5;scene.cycles.diffuse_bounces=2
    scene.cycles.glossy_bounces=3;scene.cycles.transmission_bounces=4
    scene.cycles.transparent_max_bounces=8;scene.cycles.sample_clamp_indirect=5
    scene.cycles.use_animated_seed=False
    scene.render.use_persistent_data=True
    scene.render.use_motion_blur=False
    scene.render.fps=24
    scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=94
    scene.render.image_settings.color_mode='RGB'
    scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=-.48
    scene.render.resolution_percentage=100

def build():
    FILM.mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    load_asset('robot.py');load_asset('station.py')
    robot=bpy.data.objects['RobotRoot'];station=bpy.data.objects['StationRoot']
    scene=bpy.context.scene
    scene.name='ROMO P2 | Residential film'
    scene.frame_start=1;scene.frame_end=432
    scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
    sets=load_asset('film_set.py')['add_film_set']()
    preferences(scene)
    for f,pos in [(1,(.136,.248,0)),(42,(.141,.265,0)),(43,(.141,.265,0)),(84,(.157,.285,0)),
                  (85,(3,-.18,0)),(192,(3,.33,0)),(193,(6,-.265,0)),(288,(6,.265,0)),
                  (289,(0,.525,0)),(300,(0,.411,0)),(319,(0,.143,.009)),(330,(0,.026,.012)),
                  (360,(0,.026,.012)),(361,(.157,.255,0)),(432,(.157,.255,0))]:
        robot.location=pos;robot.keyframe_insert('location',frame=f)
    keyprop(robot,'mop_swing',[(1,0.),(84,0.),(85,0.),(114,1.),(192,1.),(193,0.),(432,0.)])
    keyprop(robot,'side_swing',[(1,0.),(85,0.),(108,1.),(192,1.),(193,.72),(288,.72),(289,0.),(432,0.)])
    keyprop(robot,'drive',[(1,0.),(84,.95),(85,0.),(192,-14.16),(193,0.),(288,-14.72),
                           (289,0.),(330,13.88),(432,13.88)])
    keyprop(robot,'brush_spin',[(1,0.),(84,0.),(85,0.),(192,35.24),(193,0.),(288,37.8),
                                (289,0.),(330,0.),(360,0.),(361,0.),(432,0.)])
    set_interpolation(robot,'LINEAR')
    for f,pos in ((1,(-.115,-.065,0)),(84,(-.115,-.065,0)),(85,(0,0,0)),(360,(0,0,0)),(361,(-.115,-.065,0)),(432,(-.115,-.065,0))):
        station.location=pos;station.keyframe_insert('location',frame=f)
    set_interpolation(station,'CONSTANT')
    scene.frame_set(1)
    # During the labeled mechanism insert, leave the removable tray and its source fittings visible.
    tray=bpy.data.objects['ST_WashTray_Remove']
    tray_items=set(tray.children_recursive)
    for ob in [*robot.children_recursive, *station.children_recursive]:
        if ob in tray_items or ob.type not in ('MESH','CURVE','FONT'):continue
        for f,h in ((330,False),(331,True),(360,True),(361,False)):
            ob.hide_render=h;ob.keyframe_insert('hide_render',frame=f)
    effects=load_asset('function_fx.py')['add_function_fx'](robot,station)
    load_asset('film_debris.py')['add_debris_fx'](robot)
    # A dark optical bench and two negative-fill cards give the transparent wash
    # streams distinct reflection edges during the mechanism cutaway.
    cutaway=bpy.data.collections.new('Film | Wash insert surfaces')
    scene.collection.children.link(cutaway)
    plank=bpy.data.materials.new('Film | Petrol optical bench')
    plank.diffuse_color=(.021,.046,.048,1);plank.use_nodes=True
    bs=plank.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(.021,.046,.048,1);bs.inputs['Roughness'].default_value=.59
    flag=bpy.data.materials.new('Film | Reflection flags')
    flag.diffuse_color=(.003,.008,.012,1);flag.use_nodes=True
    fbs=flag.node_tree.nodes.get('Principled BSDF');fbs.inputs['Base Color'].default_value=(.003,.008,.012,1)
    def insert_surface(name,verts,faces,mat,flag_only=False):
        me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(mat)
        ob=bpy.data.objects.new(name,me);cutaway.objects.link(ob)
        if flag_only:
            ob.visible_camera=False;ob.visible_diffuse=False;ob.visible_shadow=False
        for f,h in ((330,True),(331,False),(360,False),(361,True)):
            ob.hide_render=h;ob.keyframe_insert('hide_render',frame=f)
        return ob
    section=[(.75,.0008),(-.23,.0008),(-.27,.009),(-.30,.034),(-.32,.08),(-.32,.75)]
    verts=[(x,y,z) for y,z in section for x in (-1.3,1.3)]
    sweep=insert_surface('Insert | seamless reflection bench',verts,
            [(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(section)-1)],plank)
    for face in sweep.data.polygons:face.use_smooth=True
    for i,y in enumerate((-.212,.20)):
        insert_surface('Insert | negative fill '+str(i),[(-.42,y,.013),(.42,y,.013),(.42,y,.35),(-.42,y,.35)],
                       [(0,1,2,3)],flag,True)
    for f,ev in ((330,-.48),(331,-1.04),(360,-1.04),(361,-.48)):
        scene.view_settings.exposure=ev;scene.view_settings.keyframe_insert('exposure',frame=f)
    cameras=bpy.data.collections.new('Film | 20 shot cameras')
    scene.collection.children.link(cameras)
    def camera(layout,seq,eye,aim,width):
        name='CAM '+layout+' | '+SHOT_NAMES[seq]
        d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);cameras.objects.link(o)
        o.location=eye;o.rotation_euler=(Vector(aim)-o.location).to_track_quat('-Z','Y').to_euler()
        d.type='PERSP';d.sensor_width=36;d.sensor_fit='HORIZONTAL'
        d.lens=36*(Vector(eye)-Vector(aim)).length/width
        d.clip_start=.002;d.clip_end=40;d.display_size=.055
        o['composition_target_m']=aim
        o['field_width_at_target_m']=width
        return o
    setups={
        'wide':[
          ((-.38,.812,.216),(.126,.259,.070),.49),
          ((-.64,1.14,.53),(.015,.065,.185),1.18),
          ((2.515,.522,.37),(3.044,-.050,.076),.72),
          ((3.152,.51,.487),(3.141,.011,.037),.48),
          ((2.675,-.69,.61),(3.028,.19,.032),.78),
          ((5.91,.71,.171),(6.,-.085,.067),.58),
          ((5.55,.84,.51),(6,.134,.049),.67),
          ((-.55,.86,.40),(0,.130,.168),1.055),
          ((.052,.32,.208),(0,-.076,.014),.338),
          ((-.59,1.05,.428),(.012,.048,.166),1.18)],
        'vertical':[
          ((.37,.77,.47),(.14,.255,.073),.425),
          ((.64,.89,.74),(.009,.05,.165),.61),
          ((2.84,.78,.66),(3.03,-.01,.05),.515),
          ((3.185,.50,.57),(3.111,.012,.036),.352),
          ((2.91,-.67,.68),(3.025,.205,.065),.51),
          ((6.099,.77,.267),(6.,-.048,.050),.43),
          ((6.104,1.,.695),(6.0,.139,.050),.48),
          ((.22,.95,.58),(0,.128,.125),.54),
          ((.038,.30,.255),(0,-.069,.010),.330),
          ((.58,.86,.733),(.0,.045,.126),.612)]
    }
    all_cams={layout:[camera(layout,j,*cfg) for j,cfg in enumerate(configs)] for layout,configs in setups.items()}
    animate_lenses(scene,robot,all_cams,setups)
    def moving_strip(name,host,frames,targets,sizes,tint):
        d=bpy.data.lights.new('Film | '+name,'AREA')
        d.shape='RECTANGLE';d.size,d.size_y=sizes;d.color=tint
        o=bpy.data.objects.new('Film | '+name,d)
        sets[host].objects.link(o)
        for (f,pos,power),target in zip(frames,targets):
            o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
            o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
            d.energy=power;d.keyframe_insert('energy',frame=f)
        set_interpolation(o,'BEZIER');set_interpolation(d,'BEZIER')
    moving_strip('Traveling highlight','A',[(1,(-.51,.20,.30),.5),(32,(-.15,.32,.40),4.0),
                  (64,(.14,.20,.51),3.0),(84,(.25,.13,.43),1.1),(85,(.25,.13,.43),0),
                  (360,(.25,.13,.43),0),(361,(-.38,.32,.47),3.0),(384,(-.18,.30,.56),2.2),
                  (432,(-.18,.30,.56),2.2)],[(.04,.16,.09)]*9,(.06,.48),(.68,.86,1))
    moving_strip('Lens-edge sweep','C',[(192,(5.67,.54,.24),0),(193,(5.67,.54,.24),1.1),
                 (225,(5.98,.52,.26),1.8),(260,(6.21,.51,.33),1.3),(288,(6.37,.59,.33),.6),
                 (289,(6.37,.59,.33),0)],[(6,.04,.06)]*6,(.095,.23),(.76,.89,1))
    scene['frozen_from_frame']=385
    note=bpy.data.texts.new('READ ME | Film camera masters')
    note.write('18-second ROMO P2 demonstration at 24 fps. The masters share editable geometry, residential sets, articulated mechanisms, stains, debris and wash effects. Each layout has ten independently composed physical cameras. The opening trucks over the crown. The sensor insert pushes forward and pulls focus from the optical glass to the actual twelfth grain. The ending pulls back into a deep-focus plate, settling at frame 384. Units are metres. Wash and debris motions are art-directed. See finish.py for titles and sound.\n')
    for layout,cam_list in all_cams.items():
        for marker in list(scene.timeline_markers):scene.timeline_markers.remove(marker)
        for f,label,cam in zip(STARTS,SHOT_NAMES,cam_list):
            marker=scene.timeline_markers.new(label,frame=f);marker.camera=cam
        scene.camera=cam_list[0]; scene['layout']=layout
        scene.render.resolution_x,scene.render.resolution_y=(1920,1080) if layout=='wide' else (1080,1920)
        scene.frame_set(1)
        scene.render.filepath='//../frames/'+layout+'/f_'
        bpy.ops.wm.save_as_mainfile(filepath=str(FILM/('ROMO-P2-Film-'+layout.capitalize()+'.blend')),compress=True)
    print('BUILT',scene['render_device'],flush=True)

def frame_list(spec):
    if not spec:return list(range(1,433))
    out=[]
    for part in spec.split(','):
        if '-' in part:
            a,b=map(int,part.split('-'));out.extend(range(a,b+1))
        else:out.append(int(part))
    return sorted(set(out))

def render(args):
    scene=bpy.context.scene;layout=args.layout
    if scene.get('layout')!=layout:
        bpy.ops.wm.open_mainfile(filepath=str(FILM/('ROMO-P2-Film-'+layout.capitalize()+'.blend')))
        scene=bpy.context.scene
    preferences(scene)
    scene.render.resolution_percentage=args.percent if args.proof else 100
    scene.cycles.samples=args.samples if args.samples else (4 if args.proof else 10)
    folder=(ROOT/'previs'/'camera-proofs'/layout) if args.proof else (ROOT/'frames'/layout)
    folder.mkdir(parents=True,exist_ok=True)
    frames=frame_list(args.frames)
    markers=sorted(scene.timeline_markers,key=lambda m:m.frame)
    total_time=0;native=0;held=0
    for f in frames:
        dest=folder/f'f_{f:04}.jpg'
        if not args.proof and dest.is_file() and dest.stat().st_size>2048 and not args.overwrite:continue
        hold=385
        if not args.proof and f>hold and (folder/f'f_{hold:04}.jpg').is_file():
            shutil.copyfile(folder/f'f_{hold:04}.jpg',dest);held+=1;continue
        scene.frame_set(f);scene.camera=next(m.camera for m in reversed(markers) if m.frame<=f)
        scene.render.filepath=str(dest.with_name(dest.stem+'.writing.jpg'))
        tick=time.perf_counter();bpy.ops.render.render(write_still=True)
        Path(scene.render.filepath).replace(dest)
        elapsed=time.perf_counter()-tick;total_time+=elapsed;native+=1
        print('FILM_FRAME',layout,f,round(elapsed,3),'seconds',scene['render_device'],flush=True)
    print('FINISHED',layout,native,'renders',held,'hold frames',round(total_time,3),'seconds',flush=True)

parser=argparse.ArgumentParser()
parser.add_argument('command',choices=('build','render'));parser.add_argument('layout',choices=('wide','vertical'),nargs='?')
parser.add_argument('--frames');parser.add_argument('--proof',action='store_true')
parser.add_argument('--percent',type=int,default=34);parser.add_argument('--samples',type=int)
parser.add_argument('--overwrite',action='store_true')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
if args.command=='build':build()
else:render(args)
