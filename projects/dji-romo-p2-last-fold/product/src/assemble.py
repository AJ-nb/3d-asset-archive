"""Encode the five native product inserts. Use --proof for the director's first board."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from action_inserts import source_at,SHOTS,BASE
from PIL import Image

def encode(project,source,layout,shot,proof):
    count=96 if shot in ('p4','p5') else 72
    if shot in ('p2','p4','p5') and (BASE/'work'/'socket-film'/'pictures'/layout/shot/f'f_{count:04}.png').is_file():
        from encode_socket_color import encode as grade_encode
        grade_encode(BASE,source,project,layout,shot,proof)
        return
    size=(1920,1080) if layout=='wide' else (1080,1920)
    if proof:size=(768,432) if layout=='wide' else (432,768)
    paths=[]
    for n in range(count):
        corrected=BASE/'work'/'socket-film'/'pictures'/layout/shot/f'f_{n+1:04}.png'
        if corrected.is_file():
            path=corrected
        elif shot in SHOTS:
            original=source_at(shot,n)
            path=BASE/'work'/(shot+'-'+layout)/f'f_{n+1:04}.jpg'
            if not path.is_file() and not proof:
                path=BASE/'work'/('retime-'+shot+'-'+layout)/f'f_{n+1:04}.jpg'
            if not path.exists():
                if not proof and original!=int(original):
                    raise FileNotFoundError('Fractional native pose missing: '+str(path))
                path=source/'frames'/layout/f'f_{round(original):04}.jpg'
        elif proof:
            key=(1 if n<23 or n>=39 else 30) if shot=='p1' else 104
            path=BASE/'proof'/f'{layout}-{key:03}.jpg'
            frame=n+1 if shot=='p1' else min(73+n,145)
            nearest=BASE/'work'/layout/f'f_{frame if frame%2 else frame-1:04}.jpg'
            if nearest.is_file():path=nearest
        else:
            frame=n+1 if shot=='p1' else min(73+n,145)
            path=BASE/'work'/layout/f'f_{frame:04}.jpg'
        if not path.exists():raise FileNotFoundError(path)
        paths.append(path)
    dest=(project/'proxy' if proof else project)/f'{shot}-{layout}.mp4'
    dest.parent.mkdir(exist_ok=True)
    temp=dest.with_suffix('.writing.mp4')
    # All source JPEGs are full-range. Express the 601 JPEG to 709 display
    # conversion explicitly so the product stays consistent with the V3 masters.
    filt=f'scale={size[0]}:{size[1]}:flags=lanczos:in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p,setsar=1'
    codecs={path.suffix.lower() for path in paths}
    assert len(codecs)==1,'Source frame set is incomplete: '+str(codecs)
    input_codec='png' if '.png' in codecs else 'mjpeg'
    cmd=['ffmpeg','-y','-v','error','-f','image2pipe','-framerate','24','-vcodec',input_codec,'-i','-',
         '-vf',filt,'-c:v','libx264','-threads','5','-preset','veryfast' if proof else 'fast','-crf','19' if proof else '15',
         '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv',
         '-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0',
         '-an','-movflags','+faststart',str(temp)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for path in paths:proc.stdin.write(path.read_bytes())
        proc.stdin.close()
        if proc.wait():raise RuntimeError(shot+' '+layout)
    temp.replace(dest)
    check=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_read_frames,duration','-of','json',str(dest)]))['streams'][0]
    assert (check['width'],check['height'])==size and int(check['nb_read_frames'])==count and check['avg_frame_rate']=='24/1'
    print('VERIFIED',dest,check['nb_read_frames'],flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True)
    ap.add_argument('--proof',action='store_true');ap.add_argument('--layouts',nargs='+',default=['wide','vertical'])
    ap.add_argument('--shots',nargs='+',default=['p1','p2','p3','p4','p5'])
    args=ap.parse_args()
    for layout in args.layouts:
        for shot in args.shots:encode(BASE,args.source,layout,shot,args.proof)
