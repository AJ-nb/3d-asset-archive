"""Review the five exported MP4s, or the separate wide storyboard with --previs.

Dependencies: FFmpeg/FFprobe on PATH, Python 3.10+, NumPy, Pillow 10.1+.
Outputs are relative to the project root. No production asset is rewritten.
"""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FPS = 24
SHOTS = [
    (1, 48, 27, 'Transparent crown'), (49, 84, 66, 'Stereo optics'),
    (85, 120, 104, 'Mop arm'), (121, 192, 169, 'Cleaning at the edge'),
    (193, 270, 237, 'Water tank station'), (271, 350, 321, 'Return to dock'),
    (351, 432, 406, 'Product and call to action')
]
FF = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-xerror']
GUIDE = 0.05


def duration(stamp):
    h, m, s = stamp.split(':')
    return int(h)*3600 + int(m)*60 + float(s)


@dataclass
class Event:
    line: str
    style: str
    caption: str
    sample_frame: int


def read_ass(path):
    head = []
    events = []
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if not line.startswith('Dialogue:'):
            head.append(line)
            continue
        fields = line.split(',', 9)
        start, end = duration(fields[1]), duration(fields[2])
        caption = re.sub(r'\{[^}]*\}', '', fields[9])
        frame = round((start + (end-start)*.59)*FPS)+1
        events.append(Event(line,fields[3],caption,frame))
    return '\n'.join(head)+'\n',events


def decode_stream(args, shape, visit, cwd=None):
    size = math.prod(shape)
    with tempfile.TemporaryFile() as log:
        with subprocess.Popen(args, stdout=subprocess.PIPE, stderr=log, cwd=cwd) as process:
            count = 0
            while True:
                data = process.stdout.read(size)
                if not data:
                    break
                if len(data) != size:
                    raise ValueError('Partial decoded video frame')
                count += 1
                visit(count, np.frombuffer(data, dtype='uint8').reshape(shape))
            result = process.wait()
            if result:
                log.seek(0)
                raise ValueError(log.read().decode('utf8', 'replace')[-3000:])
    return count


def fingerprint(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for piece in iter(lambda:stream.read(1024*1024), b''):
            h.update(piece)
    return h.hexdigest()


def audio_level(path):
    command=['ffmpeg','-hide_banner','-nostdin','-i',str(path),'-map','0:a:0','-vn',
             '-af','loudnorm=I=-16:TP=-1.0:LRA=9:print_format=json','-f','null','-']
    completed=subprocess.run(command,capture_output=True,encoding='utf8',errors='replace',check=True)
    report=json.loads(completed.stderr[completed.stderr.rfind('{'):completed.stderr.rfind('}')+1])
    return {'integrated_LUFS':float(report['input_i']),'max_true_peak_dBTP':float(report['input_tp']),
            'loudness_range_LU':float(report['input_lra'])}


def inspect_stream(path, samples, expected_frames):
    raw = subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(path)])
    streams = json.loads(raw)['streams']
    video = next(x for x in streams if x['codec_type']=='video')
    audio = next(x for x in streams if x['codec_type']=='audio')
    w, h = video['width'], video['height']
    factor = 640/max(w,h)
    sw, sh = round(w*factor), round(h*factor)
    args = FF+['-err_detect','explode','-i',str(path),'-map','0:v:0','-vf',f'scale={sw}:{sh}:flags=area',
              '-pix_fmt','rgb24','-f','rawvideo','pipe:1','-map','0:a:0','-f','null',os.devnull]
    frames = {}
    past = None
    black = []
    largest = []
    def visit(number, frame):
        nonlocal past
        if number in samples:
            frames[number] = frame.copy()
        reduced = frame[::6,::6,:].astype(np.int16)
        if reduced.max()<15:
            black.append(number)
        if past is not None:
            change = float(np.abs(reduced-past).mean())
            largest.append((round(change,2),number))
        past=reduced
    count = decode_stream(args,(sh,sw,3),visit)
    size_ok = (w > h if 'wide' in path.name or 'feature' in path.name or path.name=='animatic.mp4' else h>w)
    if path.name!='animatic.mp4':
        size_ok &= (w,h)==((1080,1920) if 'vertical' in path.name else (1920,1080))
    metadata_ok = (video['codec_name']=='h264' and video['pix_fmt']=='yuv420p' and
                   video.get('avg_frame_rate')=='24/1' and all(video.get(k)=='bt709' for k in
                   ('color_space','color_primaries','color_transfer')) and video.get('color_range')=='tv'
                   and audio['codec_name']=='aac' and audio.get('sample_rate')=='48000' and audio['channels']==2)
    streams_match = all(abs(float(s['duration'])-expected_frames/FPS) <= 1/FPS for s in (video,audio))
    levels=audio_level(path)
    cuts={37,109} if 'feature' in path.name else {a for a,_,_,_ in SHOTS}
    intrashot=[(v,n) for v,n in largest if n not in cuts]
    sustained=[]; begin=None
    # Tiny coding changes can be made in a held source frame, so this is an observation.
    for delta,n in [*largest,(999,count+1)]:
        if delta<.04:
            if begin is None:begin=n-1
        elif begin is not None:
            if n-begin>=8:sustained.append([begin,n-1])
            begin=None
    passed = math.isfinite(levels['integrated_LUFS']) and count==expected_frames and size_ok and metadata_ok and streams_match and not black
    report = {'file':path.name,'sha256':fingerprint(path),'source_size':[w,h],'sample_size':[sw,sh],
              'decoded_frames':count,'expected_frames':expected_frames,'video_duration':video['duration'],
              'audio_duration':audio['duration'],'video_audio_decoded_to_eof':True,
              'master_metadata_match':bool(metadata_ok and size_ok and streams_match),'fully_black_frames':black,'decoded_audio_levels':levels,
              'visually_still_runs_at_least_eight_frames':sustained,
              'largest_within_shot_adjacent_changes_out_of_255':sorted(intrashot,reverse=True)[:5],
              'largest_adjacent_sampled_rgb_mean_changes_out_of_255':sorted(largest,reverse=True)[:6],
              'decode_and_format_pass':bool(passed)}
    return report,frames


def box(img):
    ys,xs=np.where(img>24)
    if not len(xs):
        return None
    return [int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)]


def union(previous,current):
    if previous is None:return current
    if current is None:return previous
    return [min(previous[0],current[0]),min(previous[1],current[1]),
            max(previous[2],current[2]),max(previous[3],current[3])]


def margins(visible, w, h):
    if visible is None:
        return None
    a,b,c,d=visible
    return [round(100*n/l,2) for n,l in zip((a,b,w-c,h-d),(w,h,w,h))]


def outline_filter(w,h):
    return f'ass=cues.ass,scale={w}:{h}:flags=area,format=gray'


def rendered_text(ass, stream, frames, clean):
    header, events=read_ass(ass)
    w,h=stream['source_size'];sw,sh=stream['sample_size']
    filter_chain=outline_filter(sw,sh)
    def input_cmd(duration_sec):
        return FF+['-f','lavfi','-i',f'color=c=black:s={w}x{h}:r={FPS}:d={duration_sec}']
    end=stream['expected_frames']/FPS
    allbox=None
    guide_frames=[]
    edge_frames=[]
    visible_frames=0
    boxes={}
    def record(frame, mat):
        nonlocal allbox,visible_frames
        b=box(mat)
        if b is None:return
        visible_frames+=1
        allbox=union(allbox,b)
        clearance=min(margins(b,sw,sh))
        if clearance<100*GUIDE:guide_frames.append(frame)
        if clearance<=0:edge_frames.append(frame)
        boxes[frame]=b
    details=[]
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        cue_path=tmp/'cues.ass'
        cue_path.write_bytes(ass.read_bytes())
        args=input_cmd(end)+['-vf',filter_chain,'-pix_fmt','gray','-f','rawvideo','pipe:1']
        n=decode_stream(args,(sh,sw),record,cwd=tmp)
        if n!=stream['expected_frames']:
            raise ValueError('ASS duration differs from MP4 duration')
        for ev in events:
            cue_path.write_text(header+ev.line+'\n',encoding='utf-8-sig')
            filt=f'setpts=PTS+{ev.sample_frame-1},'+filter_chain
            args=input_cmd(.1)+['-vf',filt,'-frames:v','1','-pix_fmt','gray','-f','rawvideo','pipe:1']
            data=subprocess.check_output(args,cwd=tmp)
            mask=np.frombuffer(data,dtype='uint8').reshape(sh,sw)
            b=box(mask)
            detail={'text':ev.caption,'style':ev.style,'frame':ev.sample_frame,
                    'glyph_bbox_review_px':b,'visible_clearance_percent_left_top_right_bottom':margins(b,sw,sh)}
            if clean is not None:
                before=clean[ev.sample_frame].astype(np.int16)
                after=frames[ev.sample_frame].astype(np.int16)
                visible=mask>85
                diff=np.abs(after-before).max(axis=2)
                fraction=float((diff[visible]>=6).mean()) if visible.any() else 0
                detail['clean_comparison_fraction_visible_glyph_pixels_changed_at_least_6_of_255']=round(fraction,4)
                detail['real_burn_in_detected']=bool(visible.sum()>=12 and fraction>=.15)
            details.append(detail)
    end_card=[d for d in details if d['style'] in ('Model','Benefit','Action') and d['glyph_bbox_review_px']]
    overlaps=[]
    for i,first in enumerate(end_card):
        for second in end_card[i+1:]:
            a,b=first['glyph_bbox_review_px'],second['glyph_bbox_review_px']
            if min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1]):
                overlaps.append([first['style'],second['style']])
    coverage = all(d['glyph_bbox_review_px'] is not None for d in details)
    burn_ok=all(d['real_burn_in_detected'] for d in details) if clean is not None else None
    return {'layout_pixel_check':'all frames, libass template on black at native raster, area-downsampled for bounds',
            'bounds_evaluation_size':[sw,sh],'minimum_ink_threshold_of_255':24,
            'real_burn_in_check':('per cue vs corresponding independently encoded clean frames' if clean is not None
                                  else 'not independently checked; no matching clean storyboard'),
            'all_planned_cues_have_pixels':coverage,'sampled_real_burn_ins_pass':burn_ok,
            'overlapping_settled_end_card_text_boxes':overlaps,
            'active_frames':visible_frames,'frames_touching_canvas':edge_frames,
            'frames_inside_canvas_but_crossing_five_percent_guide':sum(f not in edge_frames for f in guide_frames),
            'visible_union_border_clearance_percent_left_top_right_bottom':margins(allbox,sw,sh),
            'five_percent_guide_is_advisory':True,'per_cue':details},boxes


def sheet(path, mode, selected, bounds):
    labels=['previs'] if mode=='previs' else ['wide','vertical']
    cell_w=[500] if mode=='previs' else [492,156]
    left=154; top=78; row=286 if mode!='previs' else 289; gap=18
    width=left+sum(cell_w)+gap*len(labels)+28
    im=Image.new('RGB',(width,top+len(SHOTS)*row+36),'#eceeea')
    d=ImageDraw.Draw(im)
    ft=lambda n:ImageFont.load_default(size=n)
    d.text((17,16),'Film review / '+('sound storyboard' if mode=='previs' else 'encoded masters'),fill='#162724',font=ft(25))
    d.text((17,49),'Cyan: 5% guide     Amber: aggregate visible subtitle bounds',fill='#354844',font=ft(14))
    for rowid,(a,b,f,shot) in enumerate(SHOTS):
        y=top+rowid*row
        d.text((17,y+7),str(rowid+1).zfill(2),fill='#28433a',font=ft(20))
        d.text((17,y+37),shot if len(shot)<19 else shot.replace(' and ','\nand ').replace(' at ','\nat '),fill='#223630',font=ft(14))
        d.text((17,y+87),f'{(a-1)/FPS:.1f} to {b/FPS:.1f} s',fill='#4e5a58',font=ft(12))
        d.text((17,y+110),f'Frame {f}',fill='#4e5a58',font=ft(12))
        x=left
        for key,cw in zip(labels,cell_w):
            src=Image.fromarray(selected[key][f]); orig_w,orig_h=src.size
            dest_h=round(cw*orig_h/orig_w)
            src=src.resize((cw,dest_h),Image.Resampling.LANCZOS)
            bvis=bounds[key].get(f)
            sd=ImageDraw.Draw(src)
            sd.rectangle((round(cw*GUIDE),round(dest_h*GUIDE),cw-round(cw*GUIDE)-1,
                          dest_h-round(dest_h*GUIDE)-1),outline='#65d5d5',width=1)
            if bvis:
                box_scaled=tuple(round(v*(cw/orig_w if i%2==0 else dest_h/orig_h)) for i,v in enumerate(bvis))
                sd.rectangle(box_scaled,outline='#e7a95c',width=1)
            im.paste(src,(x,y));x+=cw+gap
    im.save(path,quality=94,subsampling=0)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=ROOT)
    ap.add_argument('--previs',action='store_true')
    ap.add_argument('--output',type=Path,help='Output folder (default: qa or qa/previs-review)')
    args=ap.parse_args();root=args.root.resolve()
    mode='previs' if args.previs else 'final'
    out=args.output or (root/'qa/previs-review' if args.previs else root/'qa')
    out.mkdir(exist_ok=True,parents=True)
    variants=(['previs'] if args.previs else ['wide','vertical','feature','wide-clean','vertical-clean'])
    streams={}; renderings={}; needed={k:{f for _,_,f,_ in SHOTS} for k in variants}
    assfile={}
    for k in variants:
        if 'clean' in k:continue
        assfile[k]=root/'edit'/('animatic.ass' if k=='previs' else k+'.ass')
        for event in read_ass(assfile[k])[1]:needed[k].add(event.sample_frame)
    if not args.previs:
        for k in ('wide','vertical'):
            needed[k+'-clean'].update(needed[k])
        for f in needed['feature']:
            if 1<=f<=144:
                needed['wide-clean'].add(f+84 if f<=108 else f+288)
    for k in variants:
        path=root/('previs/animatic.mp4' if k=='previs' else
                   ('deliverables/ROMO-P2-feature-6s.mp4' if k=='feature' else f'deliverables/ROMO-P2-{k}.mp4'))
        streams[k],renderings[k]=inspect_stream(path,needed[k],144 if k=='feature' else 432)
    bounds={};textchecks={}
    for k,ass in assfile.items():
        clean=None
        if k in ('wide','vertical'):
            clean=renderings[k+'-clean']
        elif k=='feature':
            clean={f:renderings['wide-clean'][f+84 if f<=108 else f+288] for f in needed[k] if 1<=f<=144}
        textchecks[k],bounds[k]=rendered_text(ass,streams[k],renderings[k],clean)
    sheet(out/'film-contact.jpg',mode,renderings,bounds)
    checks_ok=all(v['decode_and_format_pass'] for v in streams.values())
    checks_ok &= all(v['all_planned_cues_have_pixels'] and not v['frames_touching_canvas']
                     and not v['overlapping_settled_end_card_text_boxes'] and v['sampled_real_burn_ins_pass'] is not False for v in textchecks.values())
    report={'mode':mode,'technical_checks_pass':bool(checks_ok),'streams':streams,'subtitles':textchecks,
            'shot_ranges_1_based':SHOTS,'review_limit':'Decoded continuity and sampled text/shot checks do not certify every frame for visual or artistic defects. A 5% graphic guide is advisory and does not simulate platform UI.'}
    (out/'film-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'mode':mode,'pass':bool(checks_ok),'files':{k:v['decoded_frames'] for k,v in streams.items()}},ensure_ascii=False))
    if not checks_ok:raise SystemExit(2)

if __name__=='__main__':main()
