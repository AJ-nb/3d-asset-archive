"""Transfer the exact fitted cover mesh to both native action scenes, preserving their material."""
import argparse
import sys
from pathlib import Path
import bpy

arguments=argparse.ArgumentParser()
arguments.add_argument('--native',type=Path,required=True)
arguments.add_argument('--source',type=Path,required=True)
arguments.add_argument('--destination',type=Path,required=True)
args=arguments.parse_args(sys.argv[sys.argv.index('--')+1:])
source=args.source.resolve();dest=args.destination.resolve()
dest.mkdir(parents=True,exist_ok=True)
cover_name='RF_Clear sculpted top cover'
for path in source.glob('*.blend'):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    cover=bpy.data.objects[cover_name]
    old=cover.data
    original_materials=list(old.materials)
    with bpy.data.libraries.load(str(args.native.resolve()),link=False) as (src,data):
        data.meshes=[cover_name]
    updated=data.meshes[0]
    assert updated is not None and len(updated.vertices)>len(old.vertices)-250
    updated.materials.clear()
    for mat in original_materials:updated.materials.append(mat)
    cover.data=updated
    if not old.users:bpy.data.meshes.remove(old)
    updated.name=cover_name
    cover['formed_key_socket']='50.6 × 16.3 mm; supported by the existing 52.2 × 17.8 mm tray flange. Scene reconstruction.'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/path.name),compress=True)
