"""Editable ROMO P2 water-tank studio, inspection cameras and film camera moves. Units: m."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "build"))
for section in ("model", "stills", "film", "qa", "work", "previs"):
    (BASE / section).mkdir(exist_ok=True)


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def configure_devices(scene):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for key in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = key
            prefs.refresh_devices()
            for item in prefs.devices:
                item.use = item.type == key
            if any(item.use for item in prefs.devices):
                scene.cycles.device = "GPU"
                break
        except RuntimeError:
            continue


def gpu():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    configure_devices(scene)
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPTIX" if scene.cycles.device == "GPU" else "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 10
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 20
    scene.cycles.glossy_bounces = 4
    scene.cycles.use_animated_seed = False
    scene.cycles.sample_clamp_indirect = 7
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -.68
    scene.render.use_persistent_data = True
    scene.render.fps = 24
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "MILLIMETERS"
    scene.render.use_stamp = False
    bpy.context.preferences.filepaths.save_version = 0


def item(name, data=None):
    ob = bpy.data.objects.new(name, data)
    bpy.data.collections["PHOTO | Studio"].objects.link(ob)
    return ob


def light(label, loc, target, size, power, tint):
    data = bpy.data.lights.new(label, "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = size
    data.energy = power
    data.color = tint
    ob = item(label, data)
    ob.location = loc
    aim(ob, target)
    return ob


def make_stage():
    scene = bpy.context.scene
    collection = bpy.data.collections.new("PHOTO | Studio")
    scene.collection.children.link(collection)
    scene.world = bpy.data.worlds.new("Ambient | silver studio")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (.82,.87,.96,1)
    bg.inputs[1].default_value = .24
    light("Key | high diffused daylight", (-.57,-.57,1.10),(0,0,.16),(.73,.60),24,(1,.967,.934))
    light("Rim | slim right strip", (.51,.38,.69),(0,0,.21),(.12,.74),21,(.79,.88,1))
    light("Rim | left back strip", (-.56,.36,.44),(0,0,.22),(.11,.63),11,(.94,.97,1))
    light("Fill | frontal white card", (.43,-.87,.31),(0,-.01,.16),(.49,.40),7,(1,1,1))
    light("Ceiling | crown strip", (.17,.04,1.13),(0,0,.12),(.18,.72),10,(1,1,1))
    data = bpy.data.meshes.new("Cyclorama")
    rows = [(-5,0),(.51,0)]
    for i in range(1,49):
        rad = math.pi*i/96
        rows.append((.51+.7*math.sin(rad),.7-.7*math.cos(rad)))
    rows.append((1.21,3.5))
    data.from_pydata([(x,y,z-.0005) for y,z in rows for x in (-5,5)],[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(rows)-1)])
    data.update()
    for face in data.polygons:
        face.use_smooth = True
    floor=item("Stage | continuous sweep", data)
    mat=bpy.data.materials.new("Stage | graphite silver gradient")
    mat.use_nodes=True
    nt=mat.node_tree
    bs=nt.nodes.get("Principled BSDF")
    bs.inputs["Roughness"].default_value=.46
    geo=nt.nodes.new("ShaderNodeNewGeometry")
    sep=nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"],sep.inputs[0])
    ramp=nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color=(.19,.209,.236,1)
    ramp.color_ramp.elements[1].color=(.045,.061,.078,1)
    ramp.color_ramp.elements.new(.46).color=(.11,.13,.157,1)
    nt.links.new(sep.outputs["Y"],ramp.inputs[0])
    nt.links.new(ramp.outputs[0],bs.inputs["Base Color"])
    data.materials.append(mat)
    return floor


def camera(name, eye, target, span, up=None, perspective=False):
    data=bpy.data.cameras.new(name)
    ob=item(name,data)
    ob.location=eye
    aim(ob,target)
    if up is not None:
        ob.rotation_euler=up
    data.type="PERSP" if perspective else "ORTHO"
    data.sensor_fit="HORIZONTAL"
    data.lens=36*(Vector(eye)-Vector(target)).length/span
    data.ortho_scale=span
    data.clip_start=.001
    data.clip_end=50
    data.display_size=.05
    return ob


def pose(ob, xyz, rot=(0,0,0)):
    ob.location=xyz
    ob.rotation_euler=rot


def mark(name, frame, cam):
    m=bpy.context.scene.timeline_markers.new(name, frame=frame)
    m.camera=cam
    return m


def views(docked, toe_hint):
    # Roots move as rigid assemblies. Escaped products are placed outside each lens.
    R=(0,0,0); far=(6,0,0); dock=(0,0,0); away_robot=(3.5,-3.5,0)
    P=(.080,.090,0); Q=(-.085,-.318,0)
    return {
      "01-Assembly": ((.72,-1.28,.66),(.001,-.046,.194),1.04,Q,P,(0,0,0),(0,0,0),None,(1920,1380)),
      "02-Robot-top": ((0,0,1),(0,0,0),.414,R,far,(0,0,0),(0,0,0),(0,0,math.pi),(1400,1400)),
      "03-Station-front": ((0,-2,.220),(0,0,.220),.493,away_robot,dock,(0,0,0),(0,0,0),None,(1400,1400)),
      "04-Docked": ((.70,-1.45,.58),(0,-.015,.207),.73,docked,dock,(0,0,0),(0,0,0),None,(1536,1280)),
      "05-Robot-optics": ((.32,-.84,.29),(0,-.012,.052),.44,R,far,(0,0,0),(0,0,0),None,(1620,960)),
      "06-Station-side": ((1.4,-.02,.236),(0,0,.221),.565,away_robot,dock,(0,0,0),(0,0,0),None,(1450,1320)),
      "07-Underside": ((.16,-.25,.93),(0,0,.084),.50,(0,0,.100),far,(math.pi,0,0),(0,0,0),None,(1500,1250)),
      "08-Robot-profile": ((1.4,0,.056),(0,0,.056),.418,R,far,(0,0,0),(0,0,0),None,(1600,660)),
      "09-Station-fascia": ((.08,-.86,.45),(0,-.075,.27),.49,away_robot,dock,(0,0,0),(0,0,0),None,(1600,1050)),
      "12-Window-macro": ((.065,-.49,.114),(0,-.163,.056),.178,R,far,(0,0,0),(0,0,0),None,(1920,1080)),
      "13-Station-grille": ((-.29,-.98,.51),(-.035,-.065,.348),.306,away_robot,dock,(0,0,0),(0,0,0),None,(1800,1120)),
      "14-Rolling-assembly": ((.175,-.30,.77),(.010,-.006,.083),.35,(0,0,.102),far,(math.pi,0,0),(0,0,0),None,(1800,1300)),
      "10-Cutout": ((.72,-1.28,.66),(.001,-.046,.194),1.04,Q,P,(0,0,0),(0,0,0),None,(1920,1380)),
    }


def const_keys(ob):
    if not ob.animation_data or not ob.animation_data.action:
        return
    for layer in ob.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:
                        k.interpolation="CONSTANT"


def set_startup_view():
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                sp=area.spaces.active
                sp.region_3d.view_distance=1.05
                sp.region_3d.view_location=(0,-.04,.19)
                sp.region_3d.view_rotation=bpy.context.scene.camera.rotation_euler.to_quaternion()
                sp.region_3d.view_perspective="CAMERA"
                sp.overlay.show_overlays=False
                sp.shading.color_type="MATERIAL"


def find_toe(dock):
    return [ob for ob in dock.children_recursive if ob.get("detachable_toeplate") or ob.get("qa_hide_for_isolated_front")]


def save(stem):
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE/stem),compress=True)


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    gpu()
    from robot import build_robot
    from dock import build_dock
    robot=build_robot()
    dock=build_dock()
    from mesh_revision import apply as refine_mesh
    from surface_revision import apply as refine_optics
    from rig_revision import apply as refine_motion
    refine_mesh(robot,dock)
    refine_optics()
    refine_motion()
    from tank_revision import apply as refine_tanks
    refine_tanks()
    robot["assembly_role"]="robot"
    dock["assembly_role"]="station"
    bpy.context.view_layer.update()
    return robot,dock


def scene_info():
    scene=bpy.context.scene
    r=next(o for o in scene.objects if o.get("assembly_role")=="robot")
    d=next(o for o in scene.objects if o.get("assembly_role")=="station")
    return scene,r,d


def build():
    from docking_motion import still_pose
    r,d=fresh()
    floor=make_stage()
    scene=bpy.context.scene
    scene.name="ROMO P2 | exterior reconstruction"
    pos,dock_pitch,dock_lift,dock_phase=still_pose()
    d['robot_docked_origin_m']=list(pos)
    d['robot_approach_end_pitch_rad']=dock_pitch[0]
    toe=find_toe(d)
    entries=views(pos, toe)
    scene.frame_start=1;scene.frame_end=len(entries)
    scene["frames"]="Named timeline markers select each view. F1 displays both products. Units metres."
    for frame,(name,(eye,target,span,rp,dp,rr,dr,upwh,sz)) in enumerate(entries.items(),1):
        cam=camera("View | "+name,eye,target,span,upwh)
        mark(name,frame,cam)
        at_dock=name=="04-Docked"
        pose(r,rp,dock_pitch if at_dock else rr);pose(d,dp,dr)
        r['mop_lift']=float(dock_lift) if at_dock else 0.
        r['drive']=float(dock_phase) if at_dock else 0.
        for key in ('mop_lift','drive'):r.keyframe_insert(data_path='["'+key+'"]',frame=frame)
        for obj in (r,d):
            for key in ("location","rotation_euler"):obj.keyframe_insert(data_path=key,frame=frame)
        for obj in toe:
            obj.hide_render=name=="03-Station-front"
            obj.keyframe_insert(data_path="hide_render",frame=frame)
        floor.hide_render=name=="10-Cutout"
        floor.keyframe_insert(data_path="hide_render",frame=frame)
        cam["resolution"]=list(sz)
    for obj in (r,d,floor,*toe):const_keys(obj)
    scene.frame_set(1);scene.camera=scene.timeline_markers["01-Assembly"].camera
    scene.render.resolution_x,scene.render.resolution_y=entries["01-Assembly"][-1]
    scene.cycles.samples=64
    set_startup_view()
    save("model/ROMO-P2-V3.blend")


def render_view(label, small=False, mask=False):
    scene,r,d=scene_info()
    gpu()
    m=scene.timeline_markers[label]
    scene.frame_set(m.frame);scene.camera=m.camera
    sz=m.camera["resolution"]
    scene.render.resolution_x,scene.render.resolution_y=sz
    scene.render.resolution_percentage=48 if small else 100
    scene.cycles.samples=12 if small else (72 if label in ("01-Assembly","02-Robot-top","03-Station-front","04-Docked","10-Cutout") else (96 if label.startswith(("12-","13-","14-")) else 48))
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGBA"
    scene.render.film_transparent=label=="10-Cutout" or mask
    # hide_render has keyed values in the master. Camera-ray visibility also holds
    # when Blender evaluates that action again at the start of a still render.
    floor=bpy.data.objects["Stage | continuous sweep"]
    floor.visible_camera=label not in ("07-Underside","14-Rolling-assembly") and not mask
    if mask:
        bpy.data.objects["Stage | continuous sweep"].hide_render=True
        mat=bpy.data.materials.new("QA | opaque silhouette")
        mat.use_nodes=True
        scene.view_layers[0].material_override=mat
        scene.cycles.samples=4
        scene.cycles.use_denoising=False
    if label in ("07-Underside","14-Rolling-assembly"): # The fixture supports the flipped head off-camera for this inspection.
        bpy.data.objects["Stage | continuous sweep"].hide_render=True
        scene.render.film_transparent=True
    folder=BASE/("qa" if mask else "previs" if small else "stills")
    dest=folder/(label+("-mask" if mask else "")+".png")
    scene.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)
    if mask: scene.view_layers[0].material_override=None
    print("PLATE",dest.name,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["build","render","mask"])
    p.add_argument("names",nargs="*")
    p.add_argument("--small",action="store_true")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if a.mode=="build":
        build()
    else:
        if not bpy.context.scene.get("frames"):
            bpy.ops.wm.open_mainfile(filepath=str(BASE/"model/ROMO-P2-V3.blend"))
        for n in a.names or [x.name for x in bpy.context.scene.timeline_markers]:
            render_view(n,a.small,a.mode=="mask")
