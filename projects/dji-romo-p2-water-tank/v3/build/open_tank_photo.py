"""Photograph both open water tanks from the original service take at frame 75."""
from pathlib import Path
import argparse
import sys

import bpy
from mathutils import Vector

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/"build"))
import studio

args=argparse.ArgumentParser()
args.add_argument("--native",type=Path,default=BASE/"model/ROMO-P2-V3-Service.blend")
args.add_argument("--output",type=Path,default=BASE/"qa/open-tanks-both.png")
args.add_argument("--proof",action="store_true")
opts=args.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
bpy.ops.wm.open_mainfile(filepath=str(opts.native))
scene=bpy.context.scene
scene.frame_set(75)
bpy.context.view_layer.update()
active=set()
for side in ("clean","waste"):
    lift=bpy.data.objects["Dock_"+side+"_tank_lift"]
    active.update(lift.children_recursive)
    angle=bpy.data.objects["Dock_"+side+"_tank_lid_hinge"].matrix_local.to_euler().x
    if abs(angle+1.483529864)>0.004:
        raise ValueError(f"Unexpected lid angle before tank photograph: {side}, {angle}")
for ob in scene.objects:
    if ob.type in ("MESH","FONT","CURVE") and ob not in active:ob.hide_render=True

# Props have already left the dock at F75. Put the studio tabletop beneath
# the actual two reservoir feet, preserving all animated part transforms.
bottom=min((ob.matrix_world @ v.co).z for ob in active if "reservoir body" in ob.name for v in ob.data.vertices)
centre=Vector((.235,.16,bottom))
studio.gpu()
floor=studio.make_stage()
for ob in floor.users_collection[0].objects:ob.location+=centre
camera=studio.camera("Service | open water tanks",(.475,-.66,1.065),(.235,.170,bottom+.164),.65,perspective=True)
scene.camera=camera
studio.light("Inside | soft tank mouth fill",(.15,-.34,1.23),(.235,.143,bottom+.13),(.48,.38),5.6,(.93,.96,1))
scene.render.resolution_x,scene.render.resolution_y=1800,1440
scene.render.resolution_percentage=42 if opts.proof else 100
scene.cycles.samples=20 if opts.proof else 96
scene.render.image_settings.file_format="PNG"
scene.render.filepath=str(opts.output.resolve())
bpy.ops.render.render(write_still=True)
