"""Sample the verified V3 rig at the exact times used in the director's cut.

Three inserts use the V3 editable native film. Integer poses can reuse the
corresponding 24 fps plate. Fractional poses are new Cycles renders, with the
full arm, rollers, wheel rotation, stain controller and camera evaluated.
"""
import argparse
import json
import math
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
SHOTS={'p2':(49,84,72), 'p3':(85,120,72), 'p4':(121,192,96)}

def source_at(shot,index):
    start,end,count=SHOTS[shot]
    if shot=='p2' or shot=='p3':
        return min(end,start+index*.5)
    return min(end,start+index*.75)

def sample(layout,source,shots,full,integer_plates,qa_frames):
    import bpy
    sys.path.insert(0,str(HERE))
    from product_scene import gpu
    bpy.ops.wm.open_mainfile(filepath=str(source/'film'/('ROMO-P2-V3-'+layout+'.blend')))
    scene=bpy.context.scene;gpu(scene)
    scene.render.image_settings.file_format='JPEG';scene.render.image_settings.color_mode='RGB';scene.render.image_settings.quality=94
    scene.render.resolution_percentage=100
    # Preserve camera cuts manually. The integer camera change is outside the
    # final held pose of all three inserts.
    marks=sorted(scene.timeline_markers,key=lambda m:m.frame)
    for shot in shots:
        path=source/'frames'/layout if integer_plates else BASE/'work'/(shot+'-'+layout)
        if qa_frames:path=BASE/'work'/('qa-'+shot+'-'+layout)
        path.mkdir(exist_ok=True,parents=True)
        first,last,count=SHOTS[shot];camera=next(m.camera for m in reversed(marks) if m.frame<=first)
        scene.cycles.samples=camera.get('film_samples',48)
        timeline=[(f,f) for f in range(first,last+1)] if integer_plates else [(n+1,source_at(shot,n)) for n in range(count)]
        for output,original in timeline:
            if qa_frames and output not in qa_frames:continue
            integer=math.floor(original)
            if not integer_plates and original==integer and (source/'frames'/layout/f'f_{integer:04}.jpg').is_file() and not full:continue
            dest=path/f'f_{output:04}.jpg'
            if dest.exists():continue
            scene.frame_set(integer,subframe=original-integer);scene.camera=camera
            scene.render.filepath=str(path/'rendering.jpg')
            bpy.ops.render.render(write_still=True)
            Path(scene.render.filepath).replace(dest)
            print('SAMPLED',shot,layout,output,original,flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('layout');parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--shots',nargs='+',default=['p2','p3','p4'])
    parser.add_argument('--full',action='store_true',help='Render integer frames as well. Use for fresh downloads.')
    parser.add_argument('--integer-plates',action='store_true',help='Rebuild original integer camera plates for the motion-compensated release edit.')
    parser.add_argument('--qa-frames',type=int,nargs='+',help='Sample selected edit frames into a separate native-reference folder.')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    sample(args.layout,args.source.resolve(),args.shots,args.full,args.integer_plates,args.qa_frames)
