"""Build the paper-sea film from 13 picture edits, seven transitions and the mix.

python editor.py --phase proof --layout wide
python editor.py --phase final --layout vertical
Requires OpenCV, NumPy, Pillow and ffmpeg with libass/libx264 on PATH.
"""
import argparse
import hashlib
import json
import math
import os
import subprocess
from pathlib import Path

import cv2
import numpy as np
from timeline import ROOT, FPS, SHOTS, BRIDGES, CUES

cv2.setNumThreads(2)
PROOF = ROOT/'proof'
MASTER = ROOT/'master'
EDIT = ROOT/'edit'

def smooth(v):
    v = np.clip(v, 0, 1)
    return v*v*(3-2*v)

def timestamp(s):
    cs=round(s*100)
    return f'{cs//360000}:{(cs//6000)%60:02}:{(cs//100)%60:02}.{cs%100:02}'

def digest(path):
    with path.open('rb') as stream:
        checksum=hashlib.sha256()
        for block in iter(lambda:stream.read(1024*1024),b''):
            checksum.update(block)
        return checksum.hexdigest()

def write_titles(layout,w,h):
    portrait=layout=='vertical'
    EDIT.mkdir(exist_ok=True)
    lines=['[Script Info]','ScriptType: v4.00+',f'PlayResX: {w}',f'PlayResY: {h}',
           'ScaledBorderAndShadow: yes','YCbCr Matrix: TV.709','[V4+ Styles]',
           'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding']
    unit=w if portrait else h
    def style(key,font,sz,color,bold=False):
        lines.append(f'Style: {key},{font},{max(11,round(sz*unit))},{color},&H00FFFFFF,&H80302720,&H80302720,{int(bold)*-1},0,0,0,100,100,0,0,1,{max(.45,unit/1250):.2f},{unit/900:.2f},7,0,0,0,1')
    style('story','Microsoft YaHei',.062 if portrait else .054,'&H00F1F6FA')
    style('product','Microsoft YaHei',.059 if portrait else .050,'&H003B2D20',True)
    style('print','SimSun',.052,'&H00DCEBF4')
    style('title','SimSun',.081 if portrait else .095,'&H00F1F6FA',True)
    style('brand','Arial',.044,'&H00F1F6FA',True)
    style('line','Microsoft YaHei',.055 if portrait else .039,'&H00F1F6FA')
    lines+=['[Events]','Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    def shade(a,b,x,y,width,height,fade):
        # Feather the exposure only under optical titles. Clean masters retain the source lighting.
        px,py=round(x*w),round(y*h)
        pw,ph=round(width*w),round(height*h)
        hero=a>44
        blur=round(unit*(.20 if hero else .073))
        alpha='88' if hero else 'AB'
        vector=f'm 0 0 l {pw} 0 {pw} {ph} 0 {ph}'
        effects=f'{{\\an7\\pos({px},{py})\\p1\\bord0\\shad0\\blur{blur}\\1c&H251C13&\\1a&H{alpha}&\\fad({fade},{0 if hero else 90})}}'
        lines.append(f'Dialogue: 0,{timestamp(a)},{timestamp(b)},story,,0,0,0,,{effects}{vector}')
    def line(a,b,k,txt,x,y,fade=110):
        ink=r'\shad0\3c&HFFFFFF&\3a&HBF&' if k=='product' else ''
        pos=f'{{\\pos({round(x*w)},{round(y*h)})\\fad({fade},{0 if b==48 else 90}){ink}}}'
        lines.append(f'Dialogue: 1,{timestamp(a)},{timestamp(b)},{k},,0,0,0,,{pos}{txt}')
    for a,b,k,txt in CUES:
        if k=='print':
            shade(a,b,-.09,.082 if portrait else .09,.54 if portrait else .32,.105 if portrait else .145,150)
            line(a,b,k,txt,.082,.11 if portrait else .13)
        elif k=='product' and not portrait and a>28:
            line(a,b,k,txt,.644 if a<31 else .712,.091)
        else:
            if k!='product':
                shade(a,b,-.12,.771 if portrait else .793,.90 if portrait else .56,.115 if portrait else .19,120)
            line(a,b,k,txt,.073 if portrait else .069,.805 if portrait else .850)
    x=.076 if portrait else .068
    if portrait:
        shade(44.14,48,-.35,-.32,1.76,.60,230)
    else:
        shade(44.14,48,-.28,-.23,1.10,.70,230)
    line(44.20,48,'brand','DJI ROMO P2',x,.088 if portrait else .116)
    line(44.46,48,'title','把海铺到墙边',x,.127 if portrait else .177,180)
    line(44.82,48,'line','贴边清洁   /   了解水箱版',x,.198 if portrait else .292)
    path=EDIT/f'{layout}-{w}.ass';path.write_text('\n'.join(lines)+'\n',encoding='utf-8-sig')
    return path

def media_for(shot,layout,proof):
    kind=shot[0]
    if kind=='h':
        moving=ROOT/'human'/'motion'/f'{shot}.mp4'
        return ROOT/'human'/f'{shot}.png' if proof else moving
    folder=ROOT/('product' if kind=='p' else 'virtual')
    return folder/('proxy' if proof else '')/f'{shot}-{layout}.mp4'

class Source:
    def __init__(self,shot,layout,proof,wh,length):
        self.shot=shot;self.layout=layout;self.size=wh;self.frames=length
        self.file=media_for(shot,layout,proof)
        if not self.file.is_file(): raise FileNotFoundError(self.file)
        self.cap=None;self.last=-1;self.img=None;self.last_out=None
        if self.file.suffix=='.png':
            self.img=cv2.imdecode(np.fromfile(self.file,np.uint8),cv2.IMREAD_COLOR)
            if self.img is None: raise ValueError(self.file)
            self.count=length
        else:
            probe=self.open_video()
            self.count=round(probe.get(cv2.CAP_PROP_FRAME_COUNT))
            probe.release()
            if self.count!=length:raise ValueError(f'{self.file} contains {self.count} frames, expected {length}')
    def open_video(self):
        return cv2.VideoCapture(str(self.file),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,2])
    def frame(self,idx):
        idx=int(np.clip(idx,0,self.count-1))
        if self.last==idx and self.last_out is not None:return self.last_out
        if self.img is not None: src=self.img
        else:
            if self.cap is None:self.cap=self.open_video()
            if idx!=self.last+1: self.cap.set(cv2.CAP_PROP_POS_FRAMES,idx)
            ok,src=self.cap.read()
            if not ok:raise RuntimeError(f'Frame {idx} missing from {self.file}')
        self.last=idx
        if self.shot[0]=='h':
            out=self.human_frame(src,idx)
        elif self.shot=='v4' and self.layout=='vertical':
            # Move onto the paper boat as the camera comes around the low bank.
            # The close framing continues onto the child's hand in the next shot.
            arrival=smooth((idx-63)/49)
            out=self.camera_frame(src,.5-.051*arrival,.5+.097*arrival,1+.57*arrival)
        else:
            out=cv2.resize(src,self.size,interpolation=cv2.INTER_AREA) if self.size!=(src.shape[1],src.shape[0]) else src
        self.last_out=out
        return out
    def human_frame(self,src,idx):
        # Different eye-lines and camera tracks for the portrait and landscape edits.
        t=smooth(idx/max(1,self.frames-1))
        portrait=self.layout=='vertical'
        horizontal={
          'h1':(.49,.49,.44,.45,1,1.05),'h2':(.49,.55,.58,.60,1.015,1.14),
          'h3':(.54,.50,.50,.47,1.04,1.),'h4':(.492,.390,.475,.53,1.12,1.)}
        vertical={
          'h1':(.365,.48,.398,.49,1.,1.045),'h2':(.547,.55,.609,.62,1.,1.10),
          'h3':(.573,.5,.544,.48,1.01,1.02),'h4':(.431,.450,.458,.55,1.12,1.01)}
        sx,sy,ex,ey,z0,z1=(vertical if portrait else horizontal)[self.shot]
        return self.camera_frame(src,sx+(ex-sx)*t,sy+(ey-sy)*t,z0+(z1-z0)*t)
    def camera_frame(self,src,cx,cy,zoom):
        w,h=self.size; ih,iw=src.shape[:2]; scale=max(w/iw,h/ih)*zoom
        cx=np.clip(cx*iw,w/(2*scale),iw-w/(2*scale))
        cy=np.clip(cy*ih,h/(2*scale),ih-h/(2*scale))
        mat=np.array([[scale,0,w/2-scale*cx],[0,scale,h/2-scale*cy]],np.float32)
        return cv2.warpAffine(src,mat,(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    def close(self):
        if self.cap:
            self.cap.release()
            self.cap=None
        self.last_out=None

class Portal:
    def __init__(self,wh,layout):
        w,h=wh;self.layout=layout
        yp,xp=np.mgrid[0:h,0:w].astype(np.float32)
        self.x=xp/w;self.y=yp/h; self.aspect=w/h
        # Low-contrast engraved shoreline at the edge where paper meets reality.
        self.grain=.56+.32*np.sin(xp*.69+yp*.19)+.12*np.cos(yp*1.31)
        self.ripple=.008*np.sin(15*self.y+.6*np.cos(6*self.x))+.0027*np.sin(45*self.y+8*self.x)
    def combine(self,a,b,t,mode):
        x,y=self.x,self.y
        if mode=='aperture':
            field=np.hypot((x-.52)*self.aspect,y-.52)
        elif mode=='slit':
            field=np.abs(y-.49-.10*(x-.48))+.025*np.cos(7*x)
        elif mode=='engrave':
            field=x-.33*y+self.ripple
        elif mode=='fold':
            field=np.maximum((x-.5)*.87+(y-.38)*.52,-(x-.5)*.51+(y-.38)*.76)
        elif mode in ('shore','fan'):
            # A curved front crosses the cabinet lane and opens into the printed sea.
            field=np.hypot((x-(1.18 if self.layout=='wide' else 1.10))*self.aspect,(y-.66)*1.15)+self.ripple*1.45
        else:
            cx,cy=(.49,.42) if self.layout=='vertical' else (.445,.515)
            field=np.hypot((x-cx)*self.aspect,(y-cy)*1.1)+self.ripple*.35
        lower,upper=field.min(),field.max()
        field=(field-lower)/max(.0001,upper-lower)
        progress=float(smooth(t))*1.12-.06
        distance=progress-field
        width=.033 if mode=='shore' else .019
        mix=smooth(.5+distance/(width*2)).astype(np.float32)
        base=a*(1-mix[:,:,None])+b*mix[:,:,None]
        # A pair of inked impression lines, with a warm fibrous deckle between.
        opacity=np.exp(-np.square((distance+.004)/(width*.53)))*self.grain
        if mode=='slit': opacity*=.48
        out=base*(1-.42*opacity[:,:,None]) + np.array([125,190,223],np.float32)*(.42*opacity[:,:,None])
        fine=np.exp(-np.square((distance-width*.7)/(width*.09)))*.48
        return np.clip(out*(1-fine[:,:,None])+np.array([69,52,25],np.float32)*fine[:,:,None],0,255).astype(np.uint8)

def source_sample(sources,n,portal):
    for i,(shot,start,end,_) in enumerate(SHOTS):
        if n<end*FPS:break
    for j in (i,i+1):
        if not 0<j<len(SHOTS):continue
        key=SHOTS[j][1]
        if key not in BRIDGES:continue
        before,after,mode=BRIDGES[key];delta=n-key*FPS
        if -before<=delta<after:
            frac=(delta+before)/(before+after-1)
            old=sources[j-1];new=sources[j]
            oldidx=round(old.frames-1-before+before*frac)
            newidx=round(after*frac)
            return portal.combine(old.frame(oldidx),new.frame(newidx),frac,mode)
    return sources[i].frame(n-start*FPS)

def encode(layout,phase):
    proof=phase=='proof'
    folder=PROOF if proof else MASTER
    folder.mkdir(exist_ok=True);wh=(800,450) if proof else (1920,1080)
    if layout=='vertical':wh=tuple(reversed(wh))
    w,h=wh;duration=48
    name=('Animatic' if proof else 'The-Last-Fold')+'-'+layout
    temp=ROOT/'work';temp.mkdir(exist_ok=True)
    clean=(temp if proof else folder)/(name+'-clean.mp4')
    clean_wip=temp/(name+'-rendering.mp4')
    # Explicit conversion from full-range sRGB-like BGR display values to 709 YUV.
    col=['-pix_fmt','yuv420p','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-color_range','tv']
    video=['-c:v','libx264','-threads','4','-preset','veryfast','-crf','17' if not proof else '19']
    final_video=['-c:v','libx264','-threads','4','-preset','fast','-crf','16' if not proof else '18']
    common=['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-y']
    audio=ROOT/'audio'/'mix.wav'
    if not proof and layout=='vertical':audio=ROOT/'audio'/'mix-mobile.wav'
    if not audio.is_file():raise FileNotFoundError(audio)
    cmd=common+['-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r','24','-i','pipe:0','-i',str(audio),
         '-vf','scale=out_color_matrix=bt709:out_range=tv,setsar=1','-map','0:v','-map','1:a',*video,*col,'-c:a','aac','-b:a','320k','-movflags','+faststart',str(clean_wip)]
    sources=[Source(s,layout,proof,wh,(b-a)*FPS) for s,a,b,_ in SHOTS]
    hashes={s.shot:digest(s.file) for s in sources} if not proof else {}
    portal=Portal(wh,layout);p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    release_at={end*FPS+max(1,BRIDGES.get(end,(0,0,''))[1]):i for i,(_,_,end,_) in enumerate(SHOTS[:-1])}
    try:
        for n in range(duration*FPS):
            if n in release_at:sources[release_at[n]].close()
            f=source_sample(sources,n,portal);p.stdin.write(f.tobytes())
            if n%192==0:print(name,n,flush=True)
    finally:
        p.stdin.close()
        for s in sources:s.close()
    if p.wait():raise RuntimeError('Encoding failed')
    if hashes and any(digest(s.file)!=hashes[s.shot] for s in sources):
        raise RuntimeError('A source changed while the cut was rendering')
    os.replace(clean_wip,clean)
    ass=write_titles(layout,w,h)
    filmed=folder/(name+'.mp4')
    subprocess.run(common+['-i',str(clean),'-vf',"ass="+ass.relative_to(ROOT).as_posix(),*final_video,*col,'-c:a','copy','-movflags','+faststart',str(clean_wip)],cwd=ROOT,check=True)
    os.replace(clean_wip,filmed)
    report={s.shot:{'file':s.file.relative_to(ROOT).as_posix(),'frames':s.frames} for s in sources}
    if hashes:
        for shot,checksum in hashes.items():report[shot]['sha256']=checksum
        report['_mix']={'file':audio.relative_to(ROOT).as_posix(),'sha256':digest(audio)}
        report['_titles']={'file':ass.relative_to(ROOT).as_posix(),'sha256':digest(ass)}
    (folder/(name+'-inputs.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(str(filmed),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--phase',choices=('proof','final'),required=True)
    parser.add_argument('--layout',choices=('wide','vertical'),required=True)
    args=parser.parse_args(); encode(args.layout,args.phase)
