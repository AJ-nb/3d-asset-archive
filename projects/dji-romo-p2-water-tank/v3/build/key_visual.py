"""Campaign photograph of the same saved assemblies, plus a layered linear-light master."""
import argparse
import sys
from pathlib import Path

import bpy

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "build"))
import studio


def place(name, eye, target, size, watts, color):
    lamp = bpy.data.objects[name]
    lamp.location = eye
    studio.aim(lamp, target)
    lamp.data.size, lamp.data.size_y = size
    lamp.data.energy = watts
    lamp.data.color = color


def photograph(test=False):
    bpy.ops.wm.open_mainfile(filepath=str(BASE / "model/ROMO-P2-V3.blend"))
    scene, robot, dock = studio.scene_info()
    studio.gpu()
    scene.frame_set(1)
    for obj in (robot, dock):
        obj.animation_data_clear()
    robot.location = (-.135,-.275,0)
    robot.rotation_euler.z = -.075
    dock.location = (.091,.088,0)
    dock.rotation_euler.z = -.05
    scene.name = "ROMO P2 | Campaign portrait"
    scene.frame_start, scene.frame_end = 1,1
    for mark in list(scene.timeline_markers):
        scene.timeline_markers.remove(mark)
    camera = studio.camera("Hero | industrial portrait",(.64,-1.54,.565),(-.034,-.062,.18),1.01,perspective=True)
    scene.camera = camera
    studio.mark("Silver and graphite",1,camera)
    scene.render.resolution_x,scene.render.resolution_y = 2560,1856
    scene.render.resolution_percentage = 40 if test else 100
    scene.cycles.samples = 20 if test else 128
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .052
    scene.view_settings.exposure = -.53
    stage = bpy.data.materials["Stage | graphite silver gradient"]
    for e,c in zip(stage.node_tree.nodes.get("Color Ramp").color_ramp.elements,
                   ((.085,.101,.125,1),(.046,.057,.075,1),(.025,.032,.045,1))):
        e.color = c
    stage.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value = .32
    place("Key | high diffused daylight",(-.80,-.56,.86),(-.01,-.08,.185),(.39,.96),17,(.91,.94,1.0))
    place("Rim | slim right strip",(.70,.17,.57),(.08,.08,.20),(.066,.67),12,(.86,.94,1.))
    place("Rim | left back strip",(-.69,.27,.48),(.03,.08,.21),(.074,.47),4.1,(1,.91,.79))
    place("Fill | frontal white card",(.13,-.95,.38),(-.02,-.08,.15),(.29,.51),2.6,(1,.95,.88))
    place("Ceiling | crown strip",(.24,.40,1.08),(.09,.09,.37),(.36,.061),10.,(.94,.96,1))
    studio.light("Background | graduated cove",(-.80,.30,.68),(.0,.98,.30),(.32,.38),8,(.52,.70,.95))
    studio.set_startup_view()
    scene.render.image_settings.file_format="PNG"
    png=BASE/("work/hero-light-test.png" if test else "stills/11-Campaign.png")
    scene.render.filepath=str(png)
    layer=scene.view_layers[0]
    for channel in ("use_pass_z","use_pass_normal","use_pass_diffuse_direct","use_pass_glossy_direct",
                    "use_pass_transmission_direct","use_pass_diffuse_color","use_pass_cryptomatte_object"):
        setattr(layer,channel,True)
    if not test:
        scene.render.filepath="//../stills/11-Campaign.png"
        studio.save("model/ROMO-P2-V3-Key-Visual.blend")
        scene.render.filepath=str(png)
    render_files(scene,test)


def render_files(scene,test=False):
    bpy.ops.render.render(write_still=True)
    if not test:
        (BASE/"passes").mkdir(exist_ok=True)
        scene.render.image_settings.media_type="MULTI_LAYER_IMAGE"
        scene.render.image_settings.file_format="OPEN_EXR_MULTILAYER"
        scene.render.image_settings.color_depth="16"
        scene.render.image_settings.exr_codec="PIZ"
        bpy.data.images["Render Result"].save_render(str(BASE/"passes/11-Campaign.exr"),scene=scene)


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--test",action="store_true")
    p.add_argument("--from-scene",action="store_true",help="Use the saved campaign camera, lighting and geometry.")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if a.from_scene:
        bpy.ops.wm.open_mainfile(filepath=str(BASE/'model/ROMO-P2-V3-Key-Visual.blend'))
        s=bpy.context.scene
        studio.configure_devices(s)
        s.render.filepath=str(BASE/'stills/11-Campaign.png')
        render_files(s)
    else:
        photograph(a.test)
