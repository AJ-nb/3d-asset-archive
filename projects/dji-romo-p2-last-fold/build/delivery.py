"""Make the two 15-second edits, sidecar captions, posters and inspection sheets."""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from timeline import ROOT, FPS, SHOTS, CUES, BRIDGES

PROOF = ROOT / 'proof'
MASTER = ROOT / 'master'
EXPORT = ROOT / 'edit'
SAMPLES = [2.12, 5.54, 8.25, 12.60, 15.55, 19.45, 22.05, 26.4, 29.72, 32.73, 38.50, 41.83, 46.33]
FONT_ROOT = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'

def run(*args):
    return subprocess.run(list(map(str, args)), check=True, capture_output=True).stdout

def sample(path, seconds):
    cap = cv2.VideoCapture(str(path))
    cap.set(cv2.CAP_PROP_POS_FRAMES, round(seconds*FPS))
    ok, bgr = cap.read()
    cap.release()
    if not ok: raise ValueError(f'{path} at {seconds}')
    return Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))

def font(name,size):
    try: return ImageFont.truetype(str(FONT_ROOT/name),size)
    except OSError: return ImageFont.truetype('DejaVuSans.ttf',size)

def contact(path, dest, layout):
    portrait = layout=='vertical'
    cols, tile_w, tile_h = (7,151,268) if portrait else (3,360,202)
    gap, pad, rowfoot = 12, 30, 34
    rows = (len(SAMPLES)+cols-1)//cols
    w=pad*2+cols*tile_w+(cols-1)*gap
    h=110+rows*(tile_h+rowfoot+gap)+18
    sheet=Image.new('RGB',(w,h),'#172831')
    d=ImageDraw.Draw(sheet)
    d.text((pad,14),'把海铺到墙边',font=font('simsun.ttc',43),fill='#ffedd0')
    d.text((pad+304,31),'THE LAST FOLD',font=font('arialbd.ttf',22),fill='#ed8255')
    d.text((pad,76),f'DJI ROMO P2    /    00:48    /    24 FPS    /    {layout.upper()}',font=font('consola.ttf',16),fill='#bec8bf')
    for i,((shot,a,b,title),sec) in enumerate(zip(SHOTS,SAMPLES)):
        x=pad+(i%cols)*(tile_w+gap)
        y=106+(i//cols)*(tile_h+rowfoot+gap)
        sheet.paste(sample(path,sec).resize((tile_w,tile_h),Image.Resampling.LANCZOS),(x,y))
        d.text((x,y+tile_h+5),f'{a:02}s',font=font('consola.ttf',14),fill='#ed8255')
        d.text((x+34,y+tile_h+3),title,font=font('msyh.ttc',14),fill='#e5e9d9')
    sheet.save(dest,quality=94,subsampling=0)

def bridge(proof=True):
    wide=PROOF/'Animatic-wide.mp4'
    dest=PROOF/'transition-test.mp4'
    run('ffmpeg','-v','error','-y','-ss','32.75','-i',wide,'-t','5','-c:v','libx264','-crf','16','-c:a','aac','-b:a','256k','-movflags','+faststart',dest)
    times=[33.9,34.5,34.82,35.03,35.35,36.06]
    board=Image.new('RGB',(1020,438),'#142832')
    d=ImageDraw.Draw(board)
    d.text((19,12),'沿着同一道弧线',font=font('simsun.ttc',31),fill='#f2e6cb')
    d.text((278,23),'SHORE TRANSITION  /  24 FPS',font=font('consola.ttf',17),fill='#e58a61')
    for i,t in enumerate(times):
        x=18+(i%3)*330
        y=60+(i//3)*184
        board.paste(sample(wide,t).resize((316,158),Image.Resampling.LANCZOS),(x,y))
        d.text((x,y+159),f'{t:.2f} s',font=font('consola.ttf',14),fill='#d8decd')
    board.save(PROOF/'transition-strip.jpg',quality=94)

def timed_srt():
    def stamp(t):
        m=round(t*1000)
        return f'{m//3600000:02d}:{m//60000%60:02d}:{m//1000%60:02d},{m%1000:03d}'
    entries=[(a,b,txt) for a,b,k,txt in CUES]+[(44.35,48,'DJI ROMO P2　把海铺到墙边\n贴边清洁　了解水箱版')]
    (EXPORT/'The-Last-Fold.zh-CN.srt').write_text('\n\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{txt}' for i,(a,b,txt) in enumerate(entries))+'\n',encoding='utf-8-sig')

def quick_cut(layout):
    # Preserve the control detent, right-pad swing and original musical tail.
    spans=[(172,238),(672,840),(900,954),(1080,1152)]
    filters=[]; pairs=[]
    for i,(a,b) in enumerate(spans):
        filters.append(f'[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v{i}]')
        filters.append(f'[0:a]atrim=start={a/FPS}:end={b/FPS},asetpts=PTS-STARTPTS,afade=t=in:d=0.018,afade=t=out:st={(b-a)/FPS-.032}:d=.032[a{i}]'.replace('d=.032','d=0.032'))
        pairs.append(f'[v{i}][a{i}]')
    filters.append(''.join(pairs)+f'concat=n={len(spans)}:v=1:a=1[v][a]')
    out=MASTER/f'Edge-cleaning-15s-{layout}.mp4'
    run('ffmpeg','-v','error','-y','-i',MASTER/f'The-Last-Fold-{layout}.mp4','-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-c:v','libx264','-threads','4','-crf','16','-preset','fast','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-b:a','320k','-movflags','+faststart',out)
    return out

def verify(path,duration,layout):
    # Exercise each compressed frame as well as the AAC stream. Timestamps, labels
    # and peak stats come from the encoded file rather than the source project.
    data=json.loads(run('ffprobe','-v','error','-of','json','-show_streams','-show_format',path))
    v=next(s for s in data['streams'] if s['codec_type']=='video')
    a=next(s for s in data['streams'] if s['codec_type']=='audio')
    expected=(1920,1080) if layout=='wide' else (1080,1920)
    assert (v['width'],v['height'])==expected and v['avg_frame_rate']=='24/1' and int(v['nb_frames'])==duration*FPS, path
    assert v['color_space']=='bt709' and a['channels']==2 and a['sample_rate']=='48000', path
    assert abs(float(v['duration'])-duration)<.002 and abs(float(a['duration'])-duration)<.025, path
    run('ffmpeg','-v','error','-xerror','-i',path,'-f','null','-')
    meter=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(path),'-vn','-af','loudnorm=print_format=json','-f','null','-'],capture_output=True,check=True).stderr.decode(errors='replace')
    vol=json.loads(re.findall(r'{[^{}]+}',meter)[-1])
    assert float(vol['input_tp'])<=0, path
    return {'file':path.name,'size_bytes':path.stat().st_size,'frames':int(v['nb_frames']),'fps':24,'pixels':expected,'video_duration':v['duration'],'audio_duration':a['duration'],'codec':[v['codec_name'],a['codec_name']],'colour':v['color_space'],'integrated_lufs':float(vol['input_i']),'true_peak_dbtp':float(vol['input_tp']),'decoded_to_eof':True}

def motion_audit(path,layout):
    w,h=(192,108) if layout=='wide' else (108,192)
    raw=run('ffmpeg','-v','error','-i',path,'-an','-vf',f'scale={w}:{h}:flags=area','-pix_fmt','gray','-f','rawvideo','-')
    gray=np.frombuffer(raw,dtype=np.uint8).reshape((-1,h,w))
    assert len(gray)==48*FPS
    avg=gray.mean(axis=(1,2))
    dif=np.abs(np.diff(gray.astype(np.int16),axis=0)).mean(axis=(1,2))
    report={'source':path.name,'method':'average absolute luma change per pixel, 8-bit, downsampled; editorial bridges excluded','shots':{}}
    for shot,a,b,_ in SHOTS:
        left=a*FPS+BRIDGES.get(a,(0,0,''))[1]+1
        right=b*FPS-BRIDGES.get(b,(0,0,''))[0]-1
        windows=dif[left-1:right]
        worst=left+int(windows.argmax())
        report['shots'][shot]={'range':[left,right],'median_delta':round(float(np.median(windows)),3),'max_delta':round(float(windows.max()),3),'max_at_frame':worst,'min_average_luma':round(float(avg[left:right+1].min()),2),'max_average_luma':round(float(avg[left:right+1].max()),2)}
    (PROOF/f'motion-audit-{layout}.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('phase',choices=['proof','final'])
    p.add_argument('layout',choices=['wide','vertical'])
    args=p.parse_args()
    layout=args.layout
    if args.phase=='proof':
        contact(PROOF/f'Animatic-{layout}.mp4',PROOF/f'keyframes-{layout}.jpg',layout)
        if layout=='wide': bridge();timed_srt()
    else:
        main=MASTER/f'The-Last-Fold-{layout}.mp4'
        short=quick_cut(layout)
        frame=sample(main,46.6);frame.save(MASTER/f'poster-{layout}.jpg',quality=96,subsampling=0)
        contact(main,PROOF/f'final-{layout}.jpg',layout)
        audits=[verify(main,48,layout),verify(MASTER/f'The-Last-Fold-{layout}-clean.mp4',48,layout),verify(short,15,layout)]
        (PROOF/f'encoded-{layout}.json').write_text(json.dumps(audits,indent=2)+'\n',encoding='utf8')
        motion_audit(MASTER/f'The-Last-Fold-{layout}-clean.mp4',layout)

