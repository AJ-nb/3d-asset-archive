"""Frame-accurate editorial graphics; normalized tracking points originate in the Three.js camera."""
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math
import numpy as np

FPS = 24
ROOT = Path(__file__).resolve().parents[1]
TIMES = {
    'wide': [0,72,144,240,360,456,576],
    'tall': [0,48,120,180,240,288]
}
SIZES = {'wide': (1920,1080), 'tall': (1080,1920)}
INK=(248,247,235,255)
MUTED=(196,202,192,255)
LIME=(216,246,126,255)
RED=(255,110,87,255)
DEEP=(19,26,25,255)
CN='Dengb.ttf'
BOOK='Deng.ttf'
LAT='bahnschrift.ttf'
MONO='consola.ttf'

@lru_cache(maxsize=100)
def font(face,size):
    return ImageFont.truetype(str(Path('C:/Windows/Fonts')/face),size)

def clamp(t):
    return min(1,max(0,t))

def ease(t):
    t=clamp(t)
    return t*t*(3-2*t)

def rgb(c,amount):
    return (*c[:3],round(c[3]*clamp(amount)))

def rect(d,coords,col):
    d.rectangle(tuple(round(v) for v in coords),fill=col)

def line(d,points,fill,width=2):
    d.line([tuple(round(a) for a in p) for p in points],fill=fill,width=width)

@lru_cache(maxsize=8)
def veil(fmt,kind):
    w,h=SIZES[fmt]
    y,x=np.ogrid[0:h,0:w]
    # A matte behind the editorial rail gives light and dark plates the same reading contrast.
    if fmt=='wide':
        u=np.clip((x/w-.15)/(.42 if kind=='clock' else .405),0,1)
        fade=1-u*u*(3-2*u)
        opacity=np.broadcast_to(228*fade,(h,w))
    else:
        top,bottom=(.247,.42) if kind=='clock' else (.20,.352)
        u=np.clip((y/h-top)/(bottom-top),0,1)
        opacity=np.broadcast_to(231*(1-u*u*(3-2*u)),(h,w))
    arr=np.empty((h,w,4),dtype=np.uint8);arr[:,:,:3]=[12,19,20];arr[:,:,3]=opacity
    return Image.fromarray(arr)

class Layout:
    def __init__(self,fmt):
        self.fmt=fmt;self.tall=fmt=='tall'
        self.w,self.h=SIZES[fmt]
        self.x=80 if self.tall else 106
        self.y=145 if self.tall else 230
        self.limits=(61,104,1008,1715) if self.tall else (80,54,1840,1026)
        self.boxes=[]
    def text(self,d,xy,s,face,size,color=INK):
        ft=font(face,size)
        box=d.textbbox(xy,s,font=ft,anchor='lt')
        self.boxes.append((s,box))
        d.text(xy,s,font=ft,fill=color,anchor='lt')
        return box[2]
    def header(self,d,x,y,eng,ch,accent):
        rect(d,(x,y+2,x+5,y+24),accent)
        edge=self.text(d,(x+19,y),eng,MONO,23,accent)
        line(d,[(edge+17,y+12),(edge+45,y+12)],rgb(MUTED,.64))
        self.text(d,(edge+59,y),ch,BOOK,24,MUTED)
    def under(self,d,x,y,text):
        self.text(d,(x,y),text,BOOK,34 if self.tall else 33,INK)

def gauge(d,x,y,w,p,accent):
    rect(d,(x,y,x+w,y+5),(104,116,107,230))
    if p>0: rect(d,(x,y,x+w*clamp(p),y+5),accent)
    for n in range(4):
        xx=x+w*n/3
        line(d,[(xx,y+10),(xx,y+18)],MUTED,2)

def reticle(d,coord,fmt,col,p,mode):
    if not coord or coord.get('visible') is False:return
    w,h=SIZES[fmt];x=coord['x']*w;y=coord['y']*h
    if not (.06*w<x<.94*w and .10*h<y<.92*h):return
    if mode=='waist':
        r=19-4*ease(p)
        rBox=tuple(round(v) for v in (x-r,y-r,x+r,y+r))
        d.ellipse(rBox,outline=(*DEEP[:3],230),width=6)
        d.ellipse(rBox,outline=col,width=3)
        line(d,[(x,y+r+3),(x,y+r+24)],(*DEEP[:3],215),5)
        line(d,[(x,y+r+3),(x,y+r+24)],col,2)
    else:
        r=(55 if fmt=='wide' else 48)-9*ease(p)
        # Brackets leave the centre fully unobstructed, including the operator's fingertip.
        for sx,sy in [(-1,-1),(1,-1),(-1,1),(1,1)]:
            a=(x+sx*(r-12),y+sy*r);b=(x+sx*r,y+sy*r);c=(x+sx*r,y+sy*(r-12))
            line(d,[a,b,c],(*DEEP[:3],200),5);line(d,[a,b,c],col,2)

def notices(d,L,x,y,n):
    tall=L.tall
    events=[6,30] if tall else [9,33,57]
    rows=[('退回','附件版本有误'),('催办','请补发最终版'),('新消息','客户端正在等候')]
    for k,e in enumerate(events):
        if n<e:continue
        f=ease((n-e+1)/6); xx=x+round((1-f)*19); yy=y+k*(48 if tall else 54)
        rect(d,(xx,yy+3,xx+3,yy+29),rgb(RED,f))
        end=L.text(d,(xx+16,yy+1),rows[k][0],CN,24,rgb(RED,f))
        L.text(d,(end+20,yy),rows[k][1],BOOK,28,rgb(INK,f))

def manual_icon(d,x,y,flip,amount):
    col=LIME; faint=(145,158,145,255)
    # A side schematic uses the same rail/pad orientation across the two instructions.
    x+=5;y+=8
    line(d,[(x,y),(x+78,y),(x+93,y+11)],faint,5)
    line(d,[(x+8,y+10),(x+58,y+10)],faint,3)
    extension=42+round(30*amount) if not flip else 72
    px,py=x+36+extension,y+20
    line(d,[(x+15,y+20),(px,py)],col,3)
    angle=math.radians(145*(1-amount) if flip else 145)
    q=(px+37*math.cos(angle),py+37*math.sin(angle))
    line(d,[(px,py),q],col,7)
    d.ellipse((px-4,py-4,px+4,py+4),fill=INK)
    if not flip:
        line(d,[(x+102,y-3),(x+133,y-3),(x+125,y-10)],col,3)
    else:
        d.arc((px-28,py-28,px+28,py+28),12,122,fill=col,width=2)
        line(d,[(px+20,py+10),(px+27,py+5),(px+28,py+14)],col,2)

@lru_cache(maxsize=2)
def stamp(kind):
    im=Image.new('RGBA',(604,214));d=ImageDraw.Draw(im)
    color=RED if kind=='return' else LIME
    main=('退','回') if kind=='return' else ('签','收')
    edge=[(23,4),(578,4),(600,26),(600,179),(574,207),(24,207),(5,188),(5,23)]
    d.polygon(edge,fill=(17,23,25,240));d.line(edge+[edge[0]],fill=color,width=7,joint='curve')
    d.line([(23,31),(23,181),(46,191),(561,191),(581,171)],fill=rgb(color,.8),width=2)
    for j in range(5):
        x=449+j*18;d.polygon([(x,20),(x+8,20),(x-3,37),(x-11,37)],fill=color)
    for x,char in zip((63,267),main):d.text((x,32),char,font=font('msyhbd.ttc',123),fill=color,anchor='lt')
    d.line([(41,164),(557,164)],fill=color,width=2)
    d.text((48,171),'RETURNED' if kind=='return' else 'RECEIVED',font=font(MONO,18),fill=color,anchor='lt')
    # Small print chips interrupt the ink, without compromising the strokes.
    rng=np.random.default_rng(9186)
    for x,y,r in zip(rng.integers(14,590,280),rng.integers(13,195,280),rng.uniform(.4,2.4,280)):
        d.line([(int(x),int(y)),(int(x+r),int(y+.35*r))],fill=(17,23,25,178),width=1)
    return im

def angled_stamp(paint,kind,center,width,angle,opacity=1,split=0,boxes=None):
    source=stamp(kind)
    def lay(piece,dx,dy):
        size=(max(2,round(width)),max(2,round(width*piece.height/piece.width)))
        rotated=piece.resize(size,Image.Resampling.LANCZOS).rotate(angle,Image.Resampling.BICUBIC,expand=True)
        if opacity<1:rotated.putalpha(rotated.getchannel('A').point(lambda v:round(v*opacity)))
        xx=round(center[0]-rotated.width/2+dx);yy=round(center[1]-rotated.height/2+dy)
        if boxes is not None and opacity>.22:
            bounds=rotated.getchannel('A').point(lambda v: 255 if v>=40 else 0).getbbox()
            if bounds is not None:
                xa,ya,xb,yb=bounds
                boxes.append(('退回印章' if kind=='return' else '签收印章',(xx+xa,yy+ya,xx+xb,yy+yb)))
        paint.alpha_composite(rotated,(xx,yy))
    if split<=0:lay(source,0,0);return
    w,h=source.size
    # A jagged diagonal edge separates the two halves of the signed receipt.
    mask=Image.new('L',source.size);md=ImageDraw.Draw(mask)
    md.polygon([(0,0),(w*.56,0),(w*.51,h*.26),(w*.53,h*.33),(w*.48,h*.50),(w*.505,h*.54),(w*.43,h*.80),(w*.45,h*.84),(w*.40,h),(0,h)],fill=255)
    transparent=Image.new('RGBA',source.size)
    left=Image.composite(source,transparent,mask);right=Image.composite(transparent,source,mask)
    lay(left,-width*.26*split,width*.057*split);lay(right,width*.26*split,-width*.057*split)

def gesture(paint,fmt,n,boxes):
    tall=fmt=='tall';w,h=SIZES[fmt]
    hit=6 if tall else 9
    v=n-hit
    if -4<=v<=(23 if tall else 28):
        if v<0:
            u=(v+4)/4; scale=1.34-.34*ease(u);lift=-48*(1-ease(u));opacity=ease(u)
        else:
            u=clamp(v/7);scale=1+.10*math.sin(u*math.pi)*math.exp(-u);lift=10*math.sin(u*math.pi);opacity=1
        retreat=ease((v-(8 if tall else 10))/(14 if tall else 17))
        cx=(.674 if tall else .460)*w;cy=(.268 if tall else .333)*h
        tx=(.795 if tall else .341)*w;ty=(.145 if tall else .146)*h
        center=(cx+(tx-cx)*retreat,cy+(ty-cy)*retreat+lift)
        width=(415 if tall else 525)*(scale*(1-.65*retreat))
        opacity*=1-ease((retreat-.63)/.37)
        angled_stamp(paint,'return',center,width,10+3*(1-retreat),opacity,boxes=boxes)
    resolved=240 if tall else 360
    k=n-resolved
    if 0<=k<(20 if tall else 24):
        if tall: cx,cy=.615*w,.280*h; ww=425
        else: cx,cy=.467*w,.413*h;ww=580
        draw=ImageDraw.Draw(paint)
        u=clamp(k/7)
        if k<8:
            # A narrow slash tears across the centre; most of the plate remains exposed.
            sx=(-.13+1.31*ease(u))*w;span=w*.21*(1-u*.65)
            line(draw,[(sx-span,cy+span*.16),(sx,cy)],rgb(LIME,.9*(1-u)),8)
            line(draw,[(sx-span*.70,cy+span*.112+12),(sx-26,cy+17)],rgb(INK,.60*(1-u)),2)
        reveal=ease((k+1)/4)
        s=ease((k-(7 if tall else 9))/(12 if tall else 14))
        angled_stamp(paint,'receipt',(cx+(1-reveal)*w*.12,cy),ww*(1.05-.05*reveal),7+2*s,max(0,min(reveal,1-s*s)),s,boxes)

def submit(d,L,n):
    tall=L.tall;start,click,end=(224,237,244) if tall else (337,356,364)
    if not start<=n<end:return
    p=ease((n-start+1)/4); out=1-ease((n-(end-4))/4)
    alpha=p*out;x=L.x+round((1-p)*18);y=497 if tall else 723;w=448 if tall else 474;h=101
    if alpha<=0:return
    rect(d,(x,y,x+w,y+h),rgb((22,37,38,255),alpha))
    line(d,[(x,y),(x+w,y)],rgb(LIME,alpha),2)
    L.text(d,(x+15,y+9),'工作台 / 交付',BOOK,22,rgb(MUTED,alpha))
    line(d,[(x,y+38),(x+w,y+38)],rgb((70,86,78,255),alpha))
    line(d,[(x+18,y+59),(x+18,y+78),(x+41,y+78),(x+41,y+59),(x+18,y+59)],rgb(MUTED,alpha),2)
    d.polygon([(x+27,y+62),(x+27,y+74),(x+35,y+68)],fill=rgb(MUTED,alpha))
    L.text(d,(x+51,y+56),'终版.mp4',BOOK,28,rgb(INK,alpha))
    bx=x+w-207;by=y+44;pressed=n>=click
    rect(d,(bx,by,x+w-12,y+h-8),rgb(LIME if pressed else (58,75,68,255),alpha))
    L.text(d,(bx+15,y+53),'发送终稿',CN,31,rgb(DEEP if pressed else INK,alpha))
    a=ease((n-start)/(click-start)); px=x+w-45+36*(1-a);py=y+64+56*(1-a)
    d.polygon([(px,py),(px+2,py+28),(px+9,py+22),(px+17,py+34),(px+22,py+31),(px+14,py+19),(px+24,py+17)],fill=rgb(INK,alpha),outline=rgb(DEEP,alpha),width=2)
    if 0<=n-click<6:
        r=4+5*(n-click)
        d.arc((px-r,py-r,px+r,py+r),175,310,fill=rgb(LIME,alpha*(1-(n-click)/6)),width=3)

def stage_frame(fmt,n,tracking=None):
    L=Layout(fmt);x,y=L.x,L.y;tall=L.tall
    cuts=TIMES[fmt];stage=next(i for i in range(len(cuts)-1) if cuts[i]<=n<cuts[i+1])
    local=n-cuts[stage];dur=cuts[stage+1]-cuts[stage]
    role=['clock','key','waist','foot', 'hero' if tall else 'receipt','hero'][stage]
    layer=veil(fmt,'clock' if role=='clock' else 'regular').copy()
    # Separate graphics from the matte so translucent fine strokes composite correctly.
    paint=Image.new('RGBA',layer.size);d=ImageDraw.Draw(paint)
    if role not in ('clock','hero'): y+=round(12*(1-ease(local/7)))
    track=tracking or {}
    if role=='clock':
        L.header(d,x,y,'DEADLINE','工作群',RED)
        L.text(d,(x-2,y+55),'交付倒计时',CN,54 if tall else 61)
        s=(12 if tall else 24)-local//24
        L.text(d,(x-5,y+(116 if tall else 126)),f'00:{s:02d}',LAT,124 if tall else 174)
        notices(d,L,x,y+(250 if tall else 304),n)
    elif role=='key':
        L.header(d,x,y,'HOLD','操作指令',LIME)
        L.text(d,(x-3,y+63),'长按 AI 键',CN,82 if tall else 91)
        # One continuous 72-frame shot, with release/confirmation at the following cut.
        p=local/72
        yy=y+(172 if tall else 196)
        L.text(d,(x,yy),'保持按住',BOOK,31)
        val=f'{p*3:.2f}'
        right=L.text(d,(x+196,yy-7),val,MONO,42,LIME)
        L.text(d,(right+10,yy+2),'/ 3.00 s',MONO,26,MUTED)
        gauge(d,x,yy+63,424 if tall else 478,p,LIME)
        reticle(d,track.get('key'),fmt,LIME,p,'key')
    elif role=='waist':
        L.header(d,x,y,'FOLLOW','追腰已启动',LIME)
        L.text(d,(x-2,y+64),'三分区腰托',CN,79 if tall else 91)
        L.under(d,x,y+(167 if tall else 190),'随姿态贴合')
        yy=y+(240 if tall else 282)
        # Three position indicators follow the three supports visible in the same shot.
        for i,key in enumerate(('lumbarL','lumbarCenter','lumbarR')):
            xx=x+i*(110 if tall else 129)
            a=ease((local-3-i*3)/10);color=LIME if a>.4 else MUTED
            rect(d,(xx,yy,xx+(87 if tall else 106),yy+3),color)
            L.text(d,(xx,yy+15),['左翼','中央','右翼'][i],BOOK,24,color)
            if a>0:reticle(d,track.get(key),fmt,rgb(LIME,max(a,.3)),a,'waist')
    elif role=='foot':
        split=(218 if tall else 312)-cuts[stage]; flip=local>=split
        L.header(d,x,y,'MANUAL','手动脚托',LIME)
        L.text(d,(x-3,y+66),'翻起托面' if flip else '抽出脚托',CN,80 if tall else 91)
        yy=y+(182 if tall else 208)
        for k,name in enumerate(('抽出','翻起')):
            xx=x+k*(177 if tall else 205);active=k==int(flip)
            c=LIME if active else MUTED
            if active:rect(d,(xx,yy,xx+131,yy+3),c)
            L.text(d,(xx,yy+18),f'0{k+1}',MONO,29,c)
            L.text(d,(xx+52,yy+15),name,BOOK,30,c)
        p=clamp((local-split)/(14 if tall else 27)) if flip else clamp((local-(4 if tall else 8))/(24 if tall else 46))
        manual_icon(d,x,y+(271 if tall else 308),flip,p)
        reticle(d,track.get('foot'),fmt,rgb(LIME,.8),p,'foot')
    elif role=='receipt':
        L.header(d,x,y,'DELIVERED','项目回执',LIME)
        L.text(d,(x-2,y+70),'终版已送达',CN,90)
        L.under(d,x,y+211,'收件人已签收')
        yy=y+302
        line(d,[(x,yy),(x+390,yy)],rgb(MUTED,.65),2)
        line(d,[(x+1,yy+35),(x+10,yy+45),(x+29,yy+24)],LIME,4)
        L.text(d,(x+51,yy+23),'交付完成',CN,32,LIME)
    else:
        if tall:
            # The receipt resolves into the same title area as the horizontal ending.
            line(d,[(x,y+12),(x+8,y+20),(x+23,y+3)],LIME,4)
            L.text(d,(x+40,y),'交付完成',CN,27,LIME)
            by=y+60
        else:
            by=y
        L.text(d,(x,by),'黑白调',CN,46 if tall else 49)
        L.text(d,(x-3,by+(62 if tall else 76)),'X7 Max',LAT,135 if tall else 163)
        L.text(d,(x,by+(212 if tall else 258)),'把工位切到主场',CN,52 if tall else 61)
        rect(d,(x,by+(292 if tall else 358),x+75,by+(297 if tall else 363)),LIME)
    # Match cuts are answered by a short rule travelling through the empty gutter.
    # The brand lockup then holds without any continuing UI or glints.
    if 0<=local<11:
        u=local/10; reach=360 if tall else 445
        begin=x+round(reach*ease((u-.18)/.82))
        end=x+round(reach*ease(u/.74))
        line(d,[(begin,y-19),(max(begin+1,end),y-19)],RED if role=='clock' else LIME,3)
    submit(d,L,n)
    gesture(paint,fmt,n,L.boxes)
    layer.alpha_composite(paint)
    return layer, L.boxes,role
