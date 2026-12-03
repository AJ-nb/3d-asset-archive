"""Generate paired neutral optical renders and opaque geometry passes without saving the .blend.
Usage: blender -b version.blend -P render_comparison.py -- out robot-root dock-root +Y|-Y
Geometry and materials are the stored .blend file's own evaluated surfaces. The two
versions share this lamp rig, camera frame and color management."""
from pathlib import Path
import math,sys,json
import bpy
from mathutils import Vector

outarg,robot_name,dock_name,front=sys.argv[sys.argv.index('--')+1:]
out=Path(outarg);out.mkdir(exist_ok=True,parents=True)
s=bpy.context.scene;s.frame_set(1);s.timeline_markers.clear()
robot,dock=(bpy.data.objects[n] for n in (robot_name,dock_name))
for ob in s.objects:
    # Baked studio visibility and hero-camera keys would be reevaluated at render time.
    # Keep mechanical drivers active while removing staged visibility/property actions.
    if ob.animation_data and ob.animation_data.action:ob.animation_data.action=None
for r in (robot,dock):
    if r.animation_data and r.animation_data.action:r.animation_data.action=None
    r.location=(0,0,0);r.rotation_euler=(0,0,math.pi if front=='+Y' else 0)
# Hide old lights and any other renderable test/staging material.
for ob in s.objects:
    if ob.type=='LIGHT':ob.hide_render=True
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.transparent_max_bounces=24
try:
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='OPTIX';pref.refresh_devices()
    for d in pref.devices:d.use=d.type=='OPTIX'
    if any(d.use for d in pref.devices):s.cycles.device='GPU'
except Exception:pass
s.render.resolution_x=s.render.resolution_y=900;s.render.resolution_percentage=100
s.render.film_transparent=True;s.render.use_compositing=False;s.render.use_sequencer=False
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.2
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.image_settings.color_depth='8'
w=bpy.data.worlds.new('QA neutral world');w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.58,.62,.67,1)
w.node_tree.nodes['Background'].inputs[1].default_value=.30;s.world=w
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def lamp(n,pos,point,w,h,power):
    ld=bpy.data.lights.new(n,'AREA');ld.shape='RECTANGLE';ld.size=w;ld.size_y=h;ld.energy=power
    ob=bpy.data.objects.new(n,ld);s.collection.objects.link(ob);ob.location=pos;aim(ob,point)
lamp('broad left key',(-.53,-.70,.91),(0,0,.20),.48,.72,18)
lamp('vertical right edge',(.67,-.17,.59),(0,0,.21),.10,.61,9)
lamp('rear band',(.02,.66,.91),(0,0,.18),.76,.23,16)
lamp('soft frontal read',(-.11,-.8,.26),(0,0,.17),.47,.35,3)
camd=bpy.data.cameras.new('Static image-space inspection');camd.type='ORTHO';camd.clip_start=.002;camd.clip_end=7.
cam=bpy.data.objects.new(camd.name,camd);s.collection.objects.link(cam);s.camera=cam
flat=bpy.data.materials.new('Opaque emission to measure occupied projection');flat.use_nodes=True
em=flat.node_tree.nodes.new('ShaderNodeEmission')
flat.node_tree.links.new(em.outputs[0],flat.node_tree.nodes.get('Material Output').inputs[0])
v=s.view_layers[0]
for key,root,z,span in [('robot-top',robot,.049,.44),('station-front',dock,.22,.52)]:
    members=set(root.children_recursive)|{root}
    for ob in s.objects:
        if ob.type in {'MESH','CURVE','FONT','SURFACE','META','VOLUME','POINTCLOUD'}:
            ob.hide_render= ob not in members or bool(key=='station-front' and (ob.get('qa_hide_for_isolated_front') or ob.get('detachable_toeplate')))
    target=Vector((0,0,z));camd.ortho_scale=span
    if key=='robot-top':cam.location=target+Vector((0,0,1.4));cam.rotation_euler=(0,0,math.pi)
    else:cam.location=target+Vector((0,-1.6,0));aim(cam,target)
    for kind in ('neutral','matte'):
        v.material_override=flat if kind=='matte' else None
        s.cycles.use_denoising=kind=='neutral';s.cycles.samples=36 if kind=='neutral' else 3
        s.render.filepath=str(out/(key+'-'+kind+'.png'));bpy.ops.render.render(write_still=True)
