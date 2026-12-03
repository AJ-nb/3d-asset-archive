"""Read back the physical key/fingertip contact and frame-accurate camera cuts."""
import json
import os
import sys
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

root=Path(os.environ.get('PRODUCT_SHOT_ROOT',str(Path(__file__).resolve().parents[1]))).resolve()
scenes=root/'scenes'
result={}
for layout in ('wide','vertical'):
    bpy.ops.wm.open_mainfile(filepath=str(scenes/('Last Fold - '+layout+'.blend')))
    sc=bpy.context.scene
    hand=bpy.data.objects['Performer | bare index finger']
    objects=[bpy.data.objects[n] for n in ('RF_Start soft silver key','RF_Start indicator slit')]
    samples=[]
    for f in (1,20,26,27,28,29,30,31,32,33,34,35,36,37,38,43,72):
        sc.frame_set(f);graph=bpy.context.evaluated_depsgraph_get()
        obj=hand.evaluated_get(graph)
        low=min((obj.matrix_world@v.co for v in obj.data.vertices),key=lambda p:p.z)
        faces=[]
        for part in objects:
            ev=part.evaluated_get(graph);inv=ev.matrix_world.inverted()
            origin=inv@Vector((low.x,low.y,low.z+.10))
            direction=(inv.to_3x3()@Vector((0,0,-1))).normalized()
            hit,pos,_,_=ev.ray_cast(origin,direction)
            if hit:faces.append((ev.matrix_world@pos).z)
        projected=world_to_camera_view(sc,sc.camera,objects[1].matrix_world.translation)
        samples.append({'frame':f,'lowest_pad_z_mm':round(low.z*1000,3),
                        'skin_to_key_at_tip_mm':round((low.z-max(faces))*1000,3) if faces else None,
                        'pad_compression_shape':round(hand.data.shape_keys.key_blocks['Pad compression against key'].value,4),
                        'start_center_screen_xy':[round(projected.x,4),round(projected.y,4)]})
    result[layout]={'lens_names':[m.camera.name for m in sc.timeline_markers],
                    'focal_lengths_mm':[m.camera.data.lens for m in sc.timeline_markers],
                    'film_frames_total':sc.frame_end,'samples':samples}
out=root/'proof'/'button-contact.json'
out.write_text(json.dumps(result,indent=2),encoding='utf-8')
print('CONTACT',json.dumps(result['wide']['samples']),flush=True)
deps={}
for path in sorted(scenes.rglob('*.blend')):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    data=bpy.data
    unresolved=[im.name for im in data.images if im.source in {'FILE','TILED','SEQUENCE'} and im.filepath
                and not im.packed_file and not Path(bpy.path.abspath(im.filepath)).is_file()]
    links=[lib.filepath for lib in data.libraries if not Path(bpy.path.abspath(lib.filepath)).is_file()]
    assert not unresolved and not links,(path,unresolved,links)
    deps[path.relative_to(root).as_posix()]={'objects':len(data.objects),'packaged_images':[im.name for im in data.images if im.packed_file],
                                             'unresolved_images':unresolved,'unresolved_libraries':links}
(root/'proof'/'scene-dependencies.json').write_text(json.dumps(deps,indent=2),encoding='utf-8')
