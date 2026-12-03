"""Render a native full-resolution region around the visible controls for version comparison."""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0,str(Path(__file__).resolve().parent))
from product_scene import gpu

ap=argparse.ArgumentParser()
ap.add_argument('--scene',type=Path,required=True);ap.add_argument('--dest',type=Path,required=True)
ap.add_argument('--cover-from',type=Path,help='Use only the clear cover mesh from another native scene for a paired reference')
ap.add_argument('--frames',nargs='+',type=int,required=True)
ap.add_argument('--samples',type=int,default=32)
ap.add_argument('--seed-offset',type=int,default=0)
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
args.dest=args.dest.resolve()
args.dest.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(args.scene.resolve()))
if args.cover_from:
    name='RF_Clear sculpted top cover';cover=bpy.data.objects[name];current=list(cover.data.materials)
    with bpy.data.libraries.load(str(args.cover_from.resolve()),link=False) as (_,loaded):loaded.meshes=[name]
    alternate=loaded.meshes[0];alternate.materials.clear()
    for mat in current:alternate.materials.append(mat)
    cover.data=alternate
sc=bpy.context.scene;gpu(sc);sc.render.use_persistent_data=True
sc.render.resolution_percentage=100
sc.render.use_border=True;sc.render.use_crop_to_border=True
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.cycles.samples=args.samples
sc.cycles.seed=(sc.cycles.seed+args.seed_offset)%2147483647
if os.environ.get('PRODUCT_RENDER_CPU')=='1':
    sc.render.threads=int(os.environ.get('PRODUCT_CPU_THREADS','6'))
trough=bpy.data.objects['RF_Soft-smoke key trough']
for frame in args.frames:
    if (args.dest/f'f_{frame:04}.json').is_file() and (args.dest/f'f_{frame:04}.png').is_file():continue
    sc.frame_set(frame);cam=sc.camera
    w,h=sc.render.resolution_x,sc.render.resolution_y
    # Include the complete rim and an additional full-resolution 48-pixel lens/filter guard band.
    rays=[world_to_camera_view(sc,cam,trough.matrix_world@Vector((x,y,z))) for x in (-.027,.027)
          for y in (-.010,.010) for z in (.001,.006)]
    xx=[p.x*w for p in rays];yy=[p.y*h for p in rays]
    left=max(0,math.floor(min(xx))-48);right=min(w,math.ceil(max(xx))+48)
    lower=max(0,math.floor(min(yy))-48);upper=min(h,math.ceil(max(yy))+48)
    # Offset a fraction of one pixel from the boundary to negate float32 border rounding in Cycles.
    for axis,l,u,span in [('x',left,right,w),('y',lower,upper,h)]:
        setattr(sc.render,'border_min_'+axis,(l+.002)/span)
        setattr(sc.render,'border_max_'+axis,min(1,(u+.002)/span))
    sc.render.filepath=str(args.dest/f'f_{frame:04}.png')
    bpy.ops.render.render(write_still=True)
    (args.dest/f'f_{frame:04}.json').write_text(json.dumps({'bounds_top_down':[left,h-upper,right,h-lower],
                                                         'full_frame':[w,h]}))
