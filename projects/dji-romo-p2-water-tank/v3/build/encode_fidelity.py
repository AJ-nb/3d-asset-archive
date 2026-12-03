"""Compare every source JPEG with the corresponding clean, decoded release frame.

Run with the project Python (Pillow and NumPy), FFmpeg and FFprobe on PATH.
Use --self-test for an exact FFV1 control and a known single-frame error.
"""
import argparse
import csv
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import finish
from film_review import SHOTS

COMPONENTS = ('Y','U','V','All')
LINE = re.compile(r'n:(\d+)\s+Y:([-\d.]+)\s+U:([-\d.]+)\s+V:([-\d.]+)\s+All:([-\d.]+)')
VIDEO_TO_RGB = 'scale=in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24'
FFMPEG = ['ffmpeg','-nostdin','-v','error','-xerror','-filter_threads','2','-filter_complex_threads','2']


def run(args,**kwargs):
    p=subprocess.run([str(x) for x in args],capture_output=True,**kwargs)
    if p.returncode:
        raise RuntimeError(p.stderr.decode(errors='replace')[-2000:])
    return p.stdout


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_digest(folder,count):
    combined=hashlib.sha256()
    for n in range(1,count+1):
        name=f'f_{n:04d}.jpg'
        combined.update(name.encode('ascii')+b'\0'+bytes.fromhex(digest(folder/name)))
    return combined.hexdigest()


def timestamps(movie,count):
    raw=run(['ffprobe','-v','error','-select_streams','v:0','-show_frames',
             '-show_entries','frame=best_effort_timestamp_time','-of','json',movie])
    times=[float(f['best_effort_timestamp_time']) for f in json.loads(raw)['frames']]
    if len(times)!=count:
        raise ValueError(f'{movie.name}: decoded {len(times)} frames, expected {count}')
    largest=max(abs(t-i/finish.FPS) for i,t in enumerate(times))
    # Matroska control samples use 1 ms ticks. Production MP4s use finer ticks.
    epsilon=.00051 if movie.suffix=='.mkv' else .000021
    if largest>epsilon:raise ValueError(f'{movie.name}: frame grid error {largest}')
    return round(largest,7)


def compare(movie,folder,count,work):
    movie,folder=movie.resolve(),folder.resolve()
    drift=timestamps(movie,count)
    work.mkdir(exist_ok=True,parents=True)
    graph=(f'[0:v]{finish.JPEG_TO_VIDEO}[ref];'
           '[1:v][ref]ssim=stats_file=frames.log:shortest=1:repeatlast=0[out]')
    run([*FFMPEG,'-framerate',finish.FPS,'-start_number',1,'-threads','2','-i',folder/'f_%04d.jpg',
         '-threads','2','-i',movie,'-filter_complex',graph,'-map','[out]','-an','-frames:v',count,
         '-f','null','-'],cwd=work)
    records=[]
    for line in (work/'frames.log').read_text().splitlines():
        m=LINE.match(line)
        if not m:raise ValueError(f'Missing channels in {line}')
        number=int(m[1])
        if number!=len(records)+1:raise ValueError(f'Discontinuous metrics at frame {number}')
        records.append({'frame':number,**dict(zip(COMPONENTS,map(float,m.groups()[1:])))})
    if len(records)!=count:raise ValueError(f'{len(records)}/{count} frames matched')
    return records,drift


def summarize(rows):
    low=min(rows,key=lambda r:r['All'])
    return dict(first_frame=rows[0]['frame'],last_frame=rows[-1]['frame'],count=len(rows),
                mean={k:round(sum(r[k] for r in rows)/len(rows),6) for k in COMPONENTS},
                minimum={k:min(r[k] for r in rows) for k in COMPONENTS},
                worst_all_frame=low['frame'],worst_all_time_s=round((low['frame']-1)/finish.FPS,6))


def extract(movie,folder,shots,work):
    numbers=sorted(s['worst_all_frame'] for s in shots)
    expr='+'.join(f'eq(n\\,{n-1})' for n in numbers)
    run([*FFMPEG,'-threads','2','-i',movie,'-vf',f'select={expr},{VIDEO_TO_RGB}',
         '-fps_mode','passthrough','-threads','2',work/'decoded-%02d.png'])
    for idx,n in enumerate(numbers,1):
        run([*FFMPEG,'-i',folder/f'f_{n:04d}.jpg','-vf',f'{finish.JPEG_TO_VIDEO},{VIDEO_TO_RGB}',
             '-frames:v',1,'-threads','2',work/f'ref-{idx:02d}.png'])
    return numbers


def comparison_sheet(movie,folder,shots,work,destination):
    numbers=extract(movie,folder,shots,work)
    w,h=1090,188
    tile=144
    page=Image.new('RGB',(w,len(shots)*h+65),'#161c20')
    draw=ImageDraw.Draw(page)
    fontfile=Path('C:/Windows/Fonts/segoeui.ttf')
    font=ImageFont.truetype(str(fontfile),16) if fontfile.exists() else ImageFont.load_default(size=16)
    draw.text((14,6),movie.name+'    /    Lowest combined SSIM frame per shot',font=font,fill='white')
    for x,label in [(14,'Source'),(243,'Decoded'),(500,'Source crop 1:1'),(671,'Decoded crop 1:1'),(842,'Absolute RGB error x4')]:
        draw.text((x,33),label,font=font,fill='#bdc9cc')
    for idx,(shot,n) in enumerate(zip(shots,numbers),1):
        y=60+(idx-1)*h
        src=Image.open(work/f'ref-{idx:02d}.png').convert('RGB')
        got=Image.open(work/f'decoded-{idx:02d}.png').convert('RGB')
        if src.size!=got.size:raise ValueError('Dimension mismatch in comparison views')
        for x,im in ((14,src),(243,got)):
            thumb=im.copy();thumb.thumbnail((216,tile),Image.Resampling.LANCZOS)
            page.paste(thumb,(x+(216-thumb.width)//2,y+(tile-thumb.height)//2))
        a=np.asarray(src,dtype='int16');b=np.asarray(got,dtype='int16')
        plane=np.abs(a-b).mean(axis=2)
        starts=lambda extent: list(range(0,extent-tile+1,tile))+[extent-tile]
        _,xx,yy=max((float(plane[cy:cy+tile,cx:cx+tile].mean()),cx,cy)
                    for cy in starts(plane.shape[0]) for cx in starts(plane.shape[1]))
        region=(xx,yy,xx+tile,yy+tile)
        page.paste(src.crop(region),(500,y));page.paste(got.crop(region),(671,y))
        diff=np.clip(4*np.abs(a[yy:yy+tile,xx:xx+tile]-b[yy:yy+tile,xx:xx+tile]),0,255).astype('uint8')
        page.paste(Image.fromarray(diff),(842,y))
        draw.text((14,y+148),f"{idx:02d}   {shot['shot']}   /   F{n:03d}   /   SSIM {shot['minimum']['All']:.6f}   /   source crop ({xx}, {yy})",font=font,fill='#f2f2eb')
    page.save(destination,format='PNG',optimize=True)


def self_test():
    # Each frame is distinct in both luma and chroma.
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);source=tmp/'frames';source.mkdir();count=8
        for n in range(1,count+1):
            y,x=np.indices((96,160))
            arr=np.stack(((x+n*29)%256,(2*y+n*17)%256,(x+y+n*31)%256),axis=2).astype('uint8')
            Image.fromarray(arr).save(source/f'f_{n:04d}.jpg',quality=91)
        for name,extras in [('lossless',''),('known-error',",drawbox=x=16:y=8:w=80:h=60:color=black:t=fill:enable='eq(n,4)'")]:
            path=tmp/(name+'.mkv')
            run([*FFMPEG,'-framerate',finish.FPS,'-start_number',1,'-i',source/'f_%04d.jpg',
                 '-vf',finish.JPEG_TO_VIDEO+extras,'-frames:v',count,'-c:v','ffv1',path])
            records,_=compare(path,source,count,tmp/name)
            bad=[r['frame'] for r in records if r['All']!=1]
            expected=[5] if extras else []
            if bad!=expected:raise AssertionError((name,bad,expected))
        try:timestamps(path,count-1)
        except ValueError:pass
        else:raise AssertionError('Truncated timebase passed')
        return dict(exact_control_frames=count,exact_control_ssim=1.0,damaged_frame_expected=5,
                    damaged_frame_detected=bad[0],damaged_frame_ssim=records[4]['All'],incorrect_frame_count_rejected=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=finish.ROOT)
    parser.add_argument('--self-test',action='store_true')
    args=parser.parse_args()
    if args.self_test:
        print(json.dumps(self_test(),indent=2));return
    root=args.root.resolve();out=root/'qa';out.mkdir(exist_ok=True)
    result=dict(method='Every decoded clean H.264 frame is compared, in YUV420 8-bit limited range, with its same-index source JPEG converted by the production filter. FFmpeg SSIM All is sample-count weighted across three planes. Per-shot means are arithmetic means across frames.',
                source_video_conversion=finish.JPEG_TO_VIDEO,frames_per_second=finish.FPS,
                ffmpeg_version=run(['ffmpeg','-version']).decode(errors='replace').splitlines()[0],
                ordered_source_digest='SHA256 of consecutive ASCII filename, NUL and binary file SHA256, one record per frame in timeline order.',
                comparison_sheets='Full-frame source and decoder thumbnails, corresponding 1:1 crops at the 144-pixel grid tile of largest mean absolute RGB error, and the RGB difference magnified x4. Ref and decoded views both use the same limited BT.709 to full RGB conversion.',
                scope='Measures still-image encoding similarity from the produced JPEG source and the clean edit. Motion/design defects already present in JPEGs, functional truth, audio, captions, palette calibration and subsequent platform transcodes are outside this metric.',
                calibration=self_test(),layouts={})
    all_rows=[]
    for layout in ('wide','vertical'):
        pattern,size=finish.sequence(root,layout)
        movie=root/'deliverables'/f'ROMO-P2-{layout}-clean.mp4'
        finish.validate_movie(movie,finish.FULL_FRAMES,*size)
        with tempfile.TemporaryDirectory() as td:
            work=Path(td)
            rows,drift=compare(movie,pattern.parent,finish.FULL_FRAMES,work)
            shots=[{'shot':name,**summarize(rows[first-1:last])} for first,last,_,name in SHOTS]
            assert sum(item['count'] for item in shots)==len(rows)
            for row in rows:
                all_rows.append({'layout':layout,**row})
            sheet=out/f'encode-fidelity-{layout}.png'
            comparison_sheet(movie,pattern.parent,shots,work,sheet)
            result['layouts'][layout]=dict(file=movie.name,file_sha256=digest(movie),
                sequence_sha256=source_digest(pattern.parent,finish.FULL_FRAMES),width=size[0],height=size[1],
                max_pts_deviation_s=drift,all_frames=summarize(rows),shots=shots,
                comparison=sheet.name,comparison_sha256=digest(sheet))
            print(layout,result['layouts'][layout]['all_frames'],flush=True)
    with (out/'encode-fidelity-frames.csv').open('w',encoding='utf-8',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=['layout','frame',*COMPONENTS])
        writer.writeheader();writer.writerows(all_rows)
    finish.dump(out/'encode-fidelity.json',result)


if __name__=='__main__':
    main()
