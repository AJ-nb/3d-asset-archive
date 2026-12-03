"""Fully decode the film inserts, verify release math, and build QC contact strips."""
import hashlib
import json
import subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from action_inserts import BASE


def inspect(shot,layout):
    path=BASE/f'{shot}-{layout}.mp4'
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))['streams']
    assert len(info)==1
    s=info[0]
    total=72 if shot in ('p1','p2','p3') else 96
    width,height=(1920,1080) if layout=='wide' else (1080,1920)
    assert (s['width'],s['height'],s['avg_frame_rate'],s['codec_name'],s['color_space'],s['color_primaries'],s['color_transfer'])==(
        width,height,'24/1','h264','bt709','bt709','bt709')
    assert int(s['nb_frames'])==total and abs(float(s['duration'])-total/24)<.00001
    sample_size=(320,180) if layout=='wide' else (180,320)
    data=subprocess.check_output(['ffmpeg','-hide_banner','-v','error','-xerror','-i',str(path),
                                  '-vf',f'scale={sample_size[0]}:{sample_size[1]}','-an','-f','rawvideo','-pix_fmt','rgb24','-'])
    stride=sample_size[0]*sample_size[1]*3
    assert len(data)==stride*total
    snapshots=[]
    for n in [0,total//3,2*total//3,total-1]:
        snapshots.append(Image.frombytes('RGB',sample_size,data[n*stride:(n+1)*stride]))
    return {'file':path.name,'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'pixels':[width,height],'fps':24,'frames_decoded':total,'audio_streams':0,
            'codec':'H.264','pixel_format':s['pix_fmt'],'color':'Rec. 709, TV range'},snapshots


def main():
    checks=[]
    for layout in ('wide','vertical'):
        size=(320,180) if layout=='wide' else (180,320)
        sheet=Image.new('RGB',(4*size[0]+30,(size[1]+21)*5+15),(22,24,29))
        draw=ImageDraw.Draw(sheet)
        for nr in range(1,6):
            shot='p'+str(nr);check,frames=inspect(shot,layout);checks.append(check)
            y=9+(size[1]+21)*(nr-1);draw.text((10,y),f'{shot.upper()}    {check["frames_decoded"]} FRAMES    {layout.upper()}',fill=(224,221,208))
            for column,img in enumerate(frames):sheet.paste(img,(10+column*size[0],y+16))
        sheet.save(BASE/'proof'/f'product-sequence-{layout}.jpg',quality=95)
    (BASE/'proof'/'decode-validation.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    print('DECODE VERIFIED',sum(c['frames_decoded'] for c in checks),'frames across',len(checks),'clips.')


if __name__=='__main__':main()
