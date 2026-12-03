"""Independently check all old/new source and encoded frames after the optical update."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import cv2
import numpy as np
from PIL import Image,ImageDraw
from action_inserts import BASE,source_at

ap=argparse.ArgumentParser();ap.add_argument('--layout',required=True);ap.add_argument('--archive',required=True,type=Path)
ap.add_argument('--scratch',type=Path,default=BASE,help='Working tree containing work/socket-film')
ap.add_argument('--encodes',type=Path,default=BASE,help='Directory containing final full-size MP4s')
ap.add_argument('--proof',type=Path,default=BASE/'proof')
a=ap.parse_args();layout=a.layout;stage=a.scratch/'work'/'socket-film';proof=a.proof
proof.mkdir(parents=True,exist_ok=True);cv2.setNumThreads(2)
w,h=(1920,1080) if layout=='wide' else (1080,1920)
results=[];sheet=Image.new('RGB',(1050,535),(24,26,28));draw=ImageDraw.Draw(sheet)
draw.text((10,8),'Native context                              Previously locked cut                                 Final optical update',fill='white')
for row,shot in enumerate(('p2','p4','p5')):
    movie=f'{shot}-{layout}.mp4';before=stage/'previous'/movie;after=a.encodes/movie
    timing=json.loads((stage/f'{shot}-{layout}-transfer.json').read_text())
    regions=timing['native_regions'];rows=[]
    def pipe(p):
        return subprocess.Popen(['ffmpeg','-v','error','-threads','2','-i',str(p),'-f','rawvideo','-pix_fmt','gray','-threads','2','-'],stdout=subprocess.PIPE)
    op=pipe(before);np_=pipe(after)
    try:
        for idx in range(timing['output_frames']):
            at=min(73+idx,145) if shot=='p5' else source_at(shot,idx)
            integer=int(at)
            boxes=[regions[str(integer)]['bounds_top_down']]
            if at!=integer:boxes.append(regions[str(integer+1)]['bounds_top_down'])
            l=max(0,min(b[0] for b in boxes)-3);t=max(0,min(b[1] for b in boxes)-3)
            r=min(w,max(b[2] for b in boxes)+3);b=min(h,max(b[3] for b in boxes)+3)
            if at!=integer:
                retime=a.archive/'retime'/shot/layout
                source=(retime if retime.is_dir() else a.scratch/'work'/('retime-'+shot+'-'+layout))/f'f_{idx+1:04}.jpg'
            else:
                hero=a.archive/'hero'/layout
                source=((hero if hero.is_dir() else a.scratch/'work'/layout) if shot=='p5' else a.archive/'frames'/layout)/f'f_{integer:04}.jpg'
            src=cv2.imread(str(source));out=cv2.imread(str(stage/'pictures'/layout/shot/f'f_{idx+1:04}.png'))
            changed=np.any(src!=out,axis=2)
            inside=int(changed[t:b,l:r].sum());outside=int(changed.sum())-inside
            assert outside==0,(shot,idx,inside,outside)
            im1=np.frombuffer(op.stdout.read(w*h),np.uint8).reshape(h,w)
            im2=np.frombuffer(np_.stdout.read(w*h),np.uint8).reshape(h,w)
            diff=cv2.absdiff(im1,im2);mask=np.ones(diff.shape,dtype=bool);mask[t:b,l:r]=False
            rows.append({'output_frame':idx+1,'source_time':at,'changes_outside_guard_before_encode':outside,
                         'source_pixels_modified':inside,'mean_abs_8bit_luma_outside_guard_after_encode':round(float(diff[mask].mean()),4),
                         'outside_guard_8bit_luma_p95_after_encode':int(np.percentile(diff[mask],95))})
            if (shot,integer) in [('p2',68),('p4',157),('p5',104)] and at==integer:
                def read_color(p):
                    data=subprocess.check_output(['ffmpeg','-v','error','-ss',str(idx/24),'-i',str(p),'-frames:v','1',
                                                  '-threads','2','-f','rawvideo','-pix_fmt','rgb24','-'])
                    return Image.frombytes('RGB',(w,h),data)
                old,new=[read_color(path) for path in (before,after)]
                y0=27+row*166;draw.text((9,y0),f'{shot.upper()}  /  output frame {idx+1}',fill='white')
                context=new.copy();ct=ImageDraw.Draw(context);ct.rectangle((l,t,r,b),outline=(249,115,56),width=5)
                context.thumbnail((320,132),Image.Resampling.LANCZOS);sheet.paste(context,((346-context.width)//2,y0+18))
                for col,im in enumerate((old,new),start=1):
                    cx=(l+r)//2;cy=(t+b)//2
                    roi=im.crop((max(0,cx-171),max(0,cy-64),min(w,cx+171),min(h,cy+64)))
                    sheet.paste(roi,(350*col+(345-roi.width)//2,y0+20))
        assert not op.stdout.read(1) and not np_.stdout.read(1)
    finally:
        op.stdout.close();np_.stdout.close();assert op.wait()==np_.wait()==0
    avg=[r['mean_abs_8bit_luma_outside_guard_after_encode'] for r in rows]
    summary={'shot':shot,'old_sha256':hashlib.file_digest(before.open('rb'),'sha256').hexdigest(),
             'final_sha256':hashlib.file_digest(after.open('rb'),'sha256').hexdigest(),
             'native_pair_count':timing['native_pair_count'],'all_output_frames_checked':len(rows),
             'changed_pixels_outside_guard_before_encode_total':sum(r['changes_outside_guard_before_encode'] for r in rows),
             'worst_mean_abs_luma_outside_guard_after_h264':max(avg),
             'maximum_per_frame_p95_luma_outside_guard_after_h264':max(r['outside_guard_8bit_luma_p95_after_encode'] for r in rows),
             'worst_native_outer_guard_p99_abs_rgb':max(r['guard_outer_6px_p99_abs_rgb'] for r in regions.values()),
             'frames':rows}
    results.append(summary)
sheet.save(proof/f'optical-final-{layout}.jpg',quality=96)
(proof/f'optical-transfer-{layout}.json').write_text(json.dumps(results,indent=2))
print('OPTICAL CHECK',layout,[(r['shot'],r['worst_mean_abs_luma_outside_guard_after_h264']) for r in results],flush=True)
