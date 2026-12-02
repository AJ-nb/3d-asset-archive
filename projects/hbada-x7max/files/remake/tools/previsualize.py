"""Build the timed edit from real test renders before final photography."""
import bisect
import json
import subprocess
import sys
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'evidence/previs-input'))
from graphics import stage_frame

def create(fmt):
    src=ROOT/'evidence/previs-input'
    tracking=json.loads((src/f'tracking-{fmt}.json').read_text('utf-8'))['frames']
    keys=sorted(int(p.stem.split('-')[-1]) for p in src.glob(fmt+'-*.jpg'))
    w,h=(768,432) if fmt=='wide' else (432,768)
    pics={n:Image.open(src/f'{fmt}-{n:03d}.jpg').convert('RGB').resize((w,h),Image.Resampling.LANCZOS) for n in keys}
    target=ROOT/'evidence'/f'previsualization-{fmt}.mp4'
    args=['ffmpeg','-y','-hide_banner','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{w}x{h}','-framerate','8','-i','-','-i',str(src/f'{fmt}-mix.wav'),'-map','0:v','-map','1:a','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p','-r','24','-c:v','libx264','-crf','20','-preset','veryfast','-threads','3','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:a','aac','-b:a','192k','-movflags','+faststart',str(target)]
    pipe=subprocess.Popen(args,stdin=subprocess.PIPE)
    try:
        for i in range(0,len(tracking),3):
            shot=tracking[i]['shot']
            candidates=[n for n in keys if tracking[n]['shot']==shot]
            a=max([n for n in candidates if n<=i],default=candidates[0]);b=min([n for n in candidates if n>=i],default=candidates[-1])
            f=0 if a==b else (i-a)/(b-a)
            rgb=Image.blend(pics[a],pics[b],f*f*(3-2*f)) if a!=b else pics[a]
            graphics,_,_=stage_frame(fmt,i,tracking[i])
            overlay=graphics.resize((w,h),Image.Resampling.LANCZOS)
            out=rgb.copy();out.paste(overlay,(0,0),overlay);pipe.stdin.write(out.tobytes())
    finally:
        pipe.stdin.close()
    if pipe.wait():raise RuntimeError('animatic encode failed')
    print(target.name, target.stat().st_size,flush=True)
for ratio in ('wide','tall'):create(ratio)
