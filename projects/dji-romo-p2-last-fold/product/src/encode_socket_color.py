"""Keep the locked JPEG-to-Rec.709 conversion; convert only the optical RGB delta to YUV."""
from pathlib import Path
from threading import Thread
import json
import hashlib
import subprocess
import numpy as np
from PIL import Image
from action_inserts import BASE,source_at


def raw_planes(root,archive,layout,shot):
    work=root/'work'/'socket-film'
    target=work/'yuv'/layout/(shot+'.yuv');target.parent.mkdir(parents=True,exist_ok=True)
    w,h=(1920,1080) if layout=='wide' else (1080,1920)
    count=72 if shot=='p2' else 96;bytes_frame=w*h*3//2
    meta=json.loads((work/f'{shot}-{layout}-transfer.json').read_text())['native_regions']
    records=[]
    for index in range(count):
        at=min(73+index,145) if shot=='p5' else source_at(shot,index);integer=int(at)
        boxes=[meta[str(integer)]['bounds_top_down']]
        if at!=integer:
            boxes.append(meta[str(integer+1)]['bounds_top_down'])
            retime=archive/'retime'/shot/layout
            old=(retime if retime.is_dir() else root/'work'/('retime-'+shot+'-'+layout))/f'f_{index+1:04}.jpg'
        else:
            hero=archive/'hero'/layout
            old=((hero if hero.is_dir() else root/'work'/layout) if shot=='p5' else archive/'frames'/layout)/f'f_{integer:04}.jpg'
        l=max(0,(min(b[0] for b in boxes)-4)//2*2);t=max(0,(min(b[1] for b in boxes)-4)//2*2)
        r=min(w,(max(b[2] for b in boxes)+5)//2*2);b=min(h,(max(b[3] for b in boxes)+5)//2*2)
        records.append((old,work/'pictures'/layout/shot/f'f_{index+1:04}.png',(l,t,r,b)))
    stamp=target.with_suffix('.source-sha256')
    hashed=hashlib.sha256(b'original-rec709-colorspace-v1')
    for old,new,box in records:
        hashed.update(old.read_bytes());hashed.update(new.read_bytes());hashed.update(str(box).encode())
    fingerprint=hashed.hexdigest()
    if target.is_file() and target.stat().st_size==count*bytes_frame and stamp.is_file() and stamp.read_text()==fingerprint:return target
    filt=f'scale={w}:{h}:flags=lanczos:in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p,setsar=1'
    cmd=['ffmpeg','-v','error','-threads','2','-f','image2pipe','-framerate','24','-vcodec','mjpeg','-i','-',
         '-vf',filt,'-threads','2','-f','rawvideo','-pix_fmt','yuv420p','-']
    decoder=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def send():
        try:
            for old,_,_ in records:decoder.stdin.write(old.read_bytes())
        finally:decoder.stdin.close()
    writer=Thread(target=send,daemon=True);writer.start()
    def add(plane,sl,change):plane[sl]=np.clip(plane[sl].astype(np.int16)+np.rint(change).astype(np.int16),0,255)
    try:
        with target.with_suffix('.writing').open('wb') as stream:
            for old,new,(l,t,r,b) in records:
                raw=bytearray(decoder.stdout.read(bytes_frame));assert len(raw)==bytes_frame
                with Image.open(old) as im:before=np.asarray(im.crop((l,t,r,b)).convert('RGB'),dtype=np.float32)
                with Image.open(new) as im:after=np.asarray(im.crop((l,t,r,b)).convert('RGB'),dtype=np.float32)
                d=after-before;lum=.2126*d[:,:,0]+.7152*d[:,:,1]+.0722*d[:,:,2]
                planes=np.frombuffer(raw,np.uint8)
                add(planes[:w*h].reshape(h,w),np.s_[t:b,l:r],lum*(219/255))
                # A 2x2 aperture corresponds to each 4:2:0 chroma sample.
                for k,channel,divisor in [(0,2,1.8556),(1,0,1.5748)]:
                    change=(d[:,:,channel]-lum)*(224/(255*divisor))
                    change=change.reshape((b-t)//2,2,(r-l)//2,2).mean(axis=(1,3))
                    offset=w*h+k*(w*h//4)
                    add(planes[offset:offset+w*h//4].reshape(h//2,w//2),np.s_[t//2:b//2,l//2:r//2],change)
                stream.write(raw)
        assert not decoder.stdout.read(1) and decoder.wait()==0;writer.join()
        target.with_suffix('.writing').replace(target)
        stamp.write_text(fingerprint)
    finally:
        decoder.stdout.close()
        if decoder.poll() is None:decoder.kill();decoder.wait()
    return target


def encode(root,archive,project,layout,shot,proof):
    w,h=(1920,1080) if layout=='wide' else (1080,1920)
    raw=raw_planes(root,archive,layout,shot)
    out=(project/'proxy' if proof else project)/f'{shot}-{layout}.mp4';out.parent.mkdir(parents=True,exist_ok=True)
    temp=out.with_suffix('.writing.mp4')
    tags=['-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv']
    cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','yuv420p','-video_size',f'{w}x{h}','-framerate','24',*tags,'-i',str(raw)]
    if proof:cmd+=['-vf','scale=768:432:flags=lanczos,setsar=1' if layout=='wide' else 'scale=432:768:flags=lanczos,setsar=1']
    cmd+=['-an','-c:v','libx264','-threads','5','-crf','19' if proof else '15','-preset','veryfast' if proof else 'fast',
          '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv',
          '-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0',
          '-movflags','+faststart',str(temp)]
    subprocess.run(cmd,check=True);temp.replace(out)
