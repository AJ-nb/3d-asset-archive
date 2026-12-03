"""Build the native window-light insert and foldout ending from the V3 residential set."""
import argparse
import json
import math
import os
import sys
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE=Path(__file__).resolve().parent
BASE=Path(os.environ.get('PRODUCT_SHOT_ROOT',str(HERE.parent))).resolve()
sys.path.insert(0,str(HERE))
from skin_performer import finger as index_finger
from control_socket import cut_key_window,fit_pressure
TAU=math.tau

def material(name,rgb,roughness):
    m=bpy.data.materials.new(name);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*rgb,1)
    p.inputs['Roughness'].default_value=roughness
    return m

def mesh(name,verts,faces,mats,indices=None):
    m=bpy.data.meshes.new(name)
    m.from_pydata(verts,[],faces);m.update()
    o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o)
    for mat in mats:m.materials.append(mat)
    if indices:
        for face,idx in zip(m.polygons,indices):face.material_index=idx
    return o

def paper():
    # A slightly relaxed accordion on the floor; alternate ridges are raised.
    sheet=material('Foldout | warm cotton stock',(.67,.63,.49),.79)
    img=bpy.data.images.load(str(HERE/'sea-print.png'),check_existing=True);img.pack()
    nt=sheet.node_tree;t=nt.nodes.new('ShaderNodeTexImage');t.image=img
    nt.links.new(t.outputs['Color'],nt.nodes['Principled BSDF'].inputs['Base Color'])
    verts=[];faces=[]
    for j in range(9):
        x=-.243+.057*j
        for side in (0,1):verts.append((x,(side-.5)*.155,.0006+(.007 if j%2 else 0)))
        if j:faces.append((2*j-2,2*j,2*j+1,2*j-1))
    ob=mesh('Folio | Blue coast, eight folding panels',verts,faces,[sheet])
    ob.location=(-.05,-.539,0);ob.rotation_euler[2]=-.13
    uv=ob.data.uv_layers.new(name='Continuous printed front')
    for poly in ob.data.polygons:
        for ix in poly.loop_indices:
            idx=ob.data.loops[ix].vertex_index
            uv.data[ix].uv=(int(idx/2)/8,idx%2)
    s=ob.modifiers.new('Cotton sheet 0.26mm','SOLIDIFY');s.thickness=.00026
    b=ob.modifiers.new('Worn score radius','BEVEL');b.width=.00048;b.segments=3
    orange=material('Boat | vermilion uncoated stock',(.69,.114,.031),.69)
    pale=material('Boat | warm back of paper',(.74,.30,.089),.76)
    # Origami hull: two turned-up ends, separate downward keel, triangular interior hat.
    vv=[(-.044,0,.028),(.044,0,.028),(-.020,-.012,.004),(.021,-.012,.004),
        (.020,.012,.004),(-.020,.012,.004),(-.009,0,.001),(.011,0,.001),
        (-.002,0,.037),(-.022,0,.011),(.021,0,.011),(-.004,-.006,.014),(-.004,.006,.014)]
    ff=[(0,2,3,1),(1,4,5,0),(0,5,6,2),(2,6,7,3),(3,7,4,1),(5,4,7,6),
        (9,11,8),(11,10,8),(10,12,8),(12,9,8),(9,12,10,11)]
    o=mesh('Folio | child’s folded paper boat',vv,ff,[orange,pale],[0,0,1,1,1,0,1,0,1,0,1])
    o.location=(.071,-.510,.005);o.rotation_euler[2]=.23
    s=o.modifiers.new('Uncoated paper 0.18mm','SOLIDIFY');s.thickness=.00018
    b=o.modifiers.new('Fold radius','BEVEL');b.width=.0003;b.segments=2
    return ob,o

def aim(o,target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()

def camera(name,start,end,span,layout,lens,first,last,focus_dist,aperture):
    cam=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,cam);bpy.context.collection.objects.link(o)
    cam.type='PERSP';cam.sensor_fit='HORIZONTAL';cam.lens=lens;cam.clip_start=.001;cam.clip_end=30
    cam.dof.use_dof=True;cam.dof.aperture_fstop=aperture
    cam.dof.focus_distance=focus_dist
    for fr,(eye,look) in ((first,start),(last,end)):
        o.location=eye;aim(o,look);o.keyframe_insert('location',frame=fr);o.keyframe_insert('rotation_euler',frame=fr)
    return o

def gpu(s):
    if os.environ.get('PRODUCT_RENDER_CPU')=='1':
        s.cycles.device='CPU';s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE'
        if hasattr(s.cycles,'denoising_use_gpu'):s.cycles.denoising_use_gpu=False
        s.render.threads_mode='FIXED';s.render.threads=10
        return
    pref=bpy.context.preferences.addons['cycles'].preferences
    for mode in ('OPTIX','CUDA'):
        try:
            pref.compute_device_type=mode;pref.refresh_devices()
            for d in pref.devices:d.use=(d.type==mode)
            if any(d.use for d in pref.devices):s.cycles.device='GPU';break
        except RuntimeError:pass
    s.render.use_persistent_data=True;s.cycles.use_denoising=True;s.cycles.use_animated_seed=False
    s.cycles.denoiser='OPTIX' if s.cycles.device=='GPU' else 'OPENIMAGEDENOISE'

def build(layout,source):
    bpy.ops.wm.open_mainfile(filepath=str(source))
    sc=bpy.context.scene
    for mark in list(sc.timeline_markers):sc.timeline_markers.remove(mark)
    sc.frame_set(1)
    cols=bpy.data.collections.new('Story | folio, boat, performer and two cameras')
    sc.collection.children.link(cols)
    bpy.context.view_layer.active_layer_collection=bpy.context.view_layer.layer_collection.children[cols.name]
    ob,boat=paper()
    cut_key_window()
    key=bpy.data.objects['RF_Start soft silver key']
    slit=bpy.data.objects['RF_Start indicator slit']
    center=slit.matrix_world.translation.copy();center.z+=.000125
    finger=index_finger(center,mesh,material)
    # A warm bounce from the room's window is confined to the macro performer.
    receive=bpy.data.collections.new('Macro performer | window bounce')
    sc.collection.children.link(receive)
    for part in (finger,*finger.children):receive.objects.link(part)
    data=bpy.data.lights.new('Warm bounce | narrow linen card','AREA')
    data.shape='RECTANGLE';data.size=.075;data.size_y=.16;data.energy=.105;data.color=(1,.88,.78)
    bounce=bpy.data.objects.new('Warm bounce | near camera',data);cols.objects.link(bounce)
    bounce.location=center+Vector((.045,-.095,.135));aim(bounce,center)
    bounce.light_linking.receiver_collection=receive
    data.keyframe_insert('energy',frame=72);data.energy=0;data.keyframe_insert('energy',frame=73)
    for item in (key,slit):
        z=item.location.z
        for f,dz in ((1,0),(27,0),(30,-.00043),(34,-.00043),(38,0),(72,0)):
            item.location.z=z+dz;item.keyframe_insert('location',frame=f)
    fit_pressure(sc,finger,(key,slit))
    for part in (finger,*finger.children):
        part.hide_render=False;part.keyframe_insert('hide_render',frame=72)
        part.hide_render=True;part.keyframe_insert('hide_render',frame=73)
    # Product owner stays clear of the robot's floor path.
    for prop in (ob,boat):
        prop.hide_render=True;prop.keyframe_insert('hide_render',frame=72)
        prop.hide_render=False;prop.keyframe_insert('hide_render',frame=73)
    wide=layout=='wide'
    sc.render.resolution_x,sc.render.resolution_y=(1920,1080) if wide else (1080,1920)
    sc.render.resolution_percentage=100;sc.render.fps=24
    sc.frame_start=1;sc.frame_end=168
    # Slightly asymmetric target includes the independent return key in context.
    target=center+Vector((.009,.005,0))
    eye=target+Vector((-.044,-.116,.110));end_eye=target+Vector((-.031,-.109,.100))
    if not wide:eye+=Vector((.009,-.026,.018));end_eye+=Vector((.008,-.021,.017))
    macro_lens=59 if wide else 81
    macro=camera(f'I. Short press | {macro_lens} mm macro', (eye,target),(end_eye,target),0,layout,macro_lens,1,72,(end_eye-center).length+.002,12)
    # Window-side angle gives the pair mass on the right and keeps the folio in front.
    if wide:
        a=(.57,-1.83,.422);e=(.53,-1.86,.415);look=(-.174,-.091,.170);endlook=(-.179,-.089,.177);lens=49
    else:
        a=(.59,-2.06,.70);e=(.55,-2.08,.71);look=(-.018,-.079,.275);endlook=(-.02,-.078,.275);lens=76
    hero=camera('II. Shoreline | window-light pair', (a,look),(e,endlook),0,layout,lens,73,145,1.93,18)
    for f,c in ((1,macro),(73,hero)):
        mark=sc.timeline_markers.new(c.name,frame=f);mark.camera=c
    sc.camera=macro;sc.frame_set(1)
    gpu(sc);sc.cycles.samples=32;sc.view_settings.exposure=-.15
    sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=96;sc.render.image_settings.color_mode='RGB'
    sc['set_design']='Ink-blue seascape printed on a physical accordion, vermilion folded boat. Product from V3.'
    sc['contact_timing']='F27 bare finger meets Start. F30 pressure compresses the pad while the key travels 0.43 mm (animation estimate). F34 release begins. First frame of hero F73.'
    sc.render.filepath='//../work/'+layout+'/f_####'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE/'scenes'/('Last Fold - '+layout+'.blend')),compress=True)
    print('START_CENTER',tuple(center),flush=True)

def render(layout,kind,frames,step=1):
    bpy.ops.wm.open_mainfile(filepath=str(BASE/'scenes'/('Last Fold - '+layout+'.blend')))
    s=bpy.context.scene;gpu(s)
    if kind=='look':
        s.render.resolution_percentage=61;s.cycles.samples=20
        s.frame_set(30);s.render.filepath=str(BASE/'proof'/f'{layout}-030-bare.jpg')
        bpy.ops.render.render(write_still=True)
    elif kind=='proof':
        (BASE/'proof').mkdir(parents=True,exist_ok=True)
        s.render.resolution_percentage=47;s.cycles.samples=12
        for f in (1,30,104):
            s.frame_set(f);s.render.filepath=str(BASE/'proof'/f'{layout}-{f:03}.jpg')
            bpy.ops.render.render(write_still=True)
    else:
        folder=BASE/'work'/layout;folder.mkdir(parents=True,exist_ok=True)
        s.render.image_settings.quality=96
        s.cycles.samples=30;s.cycles.adaptive_threshold=.075
        import tempfile
        from itertools import groupby
        selected=[n for n in range(frames[0],frames[1]+1,step) if not (folder/f'f_{n:04}.jpg').is_file()]
        with tempfile.TemporaryDirectory(dir=folder) as stage:
            s.render.filepath=str(Path(stage)/'f_####')
            def store_frame(scene,*args):
                current=scene.frame_current
                Path(scene.render.frame_path(frame=current)).replace(folder/f'f_{current:04}.jpg')
                print('PRODUCT_FRAME',layout,current,flush=True)
            bpy.app.handlers.render_write.append(store_frame)
            try:
                for _,group in groupby(enumerate(selected),key=lambda it:it[1]-it[0]*step):
                    numbers=[f for _,f in group]
                    s.frame_start,s.frame_end=numbers[0],numbers[-1]
                    s.frame_step=step;s.frame_set(numbers[0])
                    bpy.ops.render.render(animation=True)
            finally:bpy.app.handlers.render_write.remove(store_frame)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('mode');ap.add_argument('layout');ap.add_argument('--source',type=Path,required=False)
    ap.add_argument('--first',type=int,default=1);ap.add_argument('--last',type=int,default=145)
    ap.add_argument('--step',type=int,default=1)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if a.mode=='build':build(a.layout,a.source)
    else:render(a.layout,a.mode,(a.first,a.last),a.step)
