"""Illustrated motion board. Model silhouettes and motions are simplified."""
import math
import random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W,H=960,540
WHITE=(221,227,222)
METAL=(154,167,165)
DARK=(48,60,61)
INK=(13,22,24)
LIGHT=(157,236,210)
WATER=(109,198,212)
WARM=(210,160,106)


def ease(value):
    value=max(0,min(1,value))
    return value*value*(3-2*value)


def base():
    y,x=np.mgrid[0:H,0:W]
    lamp=np.exp(-((x-640)/430)**2-((y-220)/270)**2)
    rng=np.random.default_rng(731)
    grain=rng.normal(0,.80,x.shape)
    pix=np.clip(np.stack([12+23*lamp+grain,20+28*lamp+grain,22+30*lamp+grain],axis=-1),0,255)
    return Image.fromarray(pix.astype(np.uint8))


def rr(d,box,r,fill,edge=None,width=1):
    d.rounded_rectangle(box,radius=r,fill=fill,outline=edge,width=width)


def ellipse(d,cx,cy,rx,ry,fill,edge=None,w=1):
    d.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),fill=fill,outline=edge,width=w)


def station(d,x,y,s,glint=0):
    # Shoulder, dark rear reveal, translucent tank housing and internal modules.
    def b(a,c,e,f):
        return (x+s*a,y+s*c,x+s*e,y+s*f)
    rr(d,b(8,17,240,258),31*s,(66,79,79),METAL,2)
    rr(d,b(0,0,225,251),30*s,(109,125,124),WHITE,2)
    rr(d,b(9,9,216,238),24*s,(65,80,81),(180,195,190),1)
    for xx in [19,122]:
        rr(d,b(xx,17,xx+84,104),13*s,(143,157,151),WHITE)
        rr(d,b(xx+8,25,xx+74,90),9*s,(114,132,128))
        d.line(b(xx+14,31,xx+63,29),fill=(170,188,181),width=2)
    rr(d,b(21,111,205,167),12*s,(172,180,170),WHITE)
    rr(d,b(36,121,191,155),8*s,(137,150,140),(206,213,201))
    rr(d,b(12,175,214,247),22*s,(21,30,32),METAL,2)
    d.polygon([(x+3*s,y+237*s),(x+221*s,y+237*s),(x+249*s,y+257*s),
               (x+26*s,y+262*s)],fill=(142,152,146),outline=WHITE)
    if glint:
        pos=x+16*s+190*s*glint
        d.line((pos,y+13*s,pos+4*s,y+94*s),fill=(196,209,199))


def front_robot(d,cx,cy,r,eye=0):
    # Front three-quarter silhouette, transparent top reveal and front vision window.
    ellipse(d,cx,cy+16,r,r*.245,(7,15,15))
    d.rectangle((cx-r,cy-r*.18,cx+r,cy+r*.04),fill=(173,184,174))
    ellipse(d,cx,cy+r*.04,r,r*.24,(162,174,164),WHITE,2)
    d.rectangle((cx-r+2,cy-r*.18,cx+r-2,cy+r*.045),fill=(181,191,182))
    ellipse(d,cx,cy-r*.18,r,r*.25,(110,128,126),WHITE,2)
    ellipse(d,cx+3,cy-r*.19,r*.85,r*.19,(68,84,84),METAL)
    rr(d,(cx-.54*r,cy-.29*r,cx+.32*r,cy-.12*r),r*.06,(168,177,164))
    ellipse(d,cx+r*.54,cy-r*.18,r*.16,r*.13,(92,108,105),METAL)
    rr(d,(cx-r*.43,cy+r*.015,cx+r*.37,cy+r*.175),max(2,r*.055),INK)
    for dx in [-.27,.20]:
        ellipse(d,cx+r*dx,cy+r*.087,r*.061,r*.061,(59,76,76),(121,143,140))
        ellipse(d,cx+r*dx,cy+r*.087,r*.034,r*.034,INK)
        ellipse(d,cx+r*dx+2,cy+r*.07,max(1,r*.013),max(1,r*.013),LIGHT)
    if eye:
        d.line((cx-r*.06,cy+r*.083,cx+r*.035,cy+r*.083),fill=LIGHT,width=2)


def top_robot(d,cx,cy,r,phase=0):
    ellipse(d,cx,cy,r,r,(187,199,189),WHITE,2)
    ellipse(d,cx,cy,r*.945,r*.945,(90,107,104))
    ellipse(d,cx,cy,r*.84,r*.84,(65,81,79),METAL,2)
    rr(d,(cx-r*.53,cy-r*.26,cx+r*.09,cy+r*.57),r*.12,(154,169,157),(196,208,195),2)
    rr(d,(cx+r*.14,cy-r*.08,cx+r*.53,cy+r*.53),r*.1,(117,137,130),METAL)
    d.arc((cx-r*.85,cy-r*.83,cx+r*.85,cy+r*.79),199,340,fill=WHITE,width=2)
    rr(d,(cx-r*.44,cy-r*.91,cx+r*.44,cy-r*.70),r*.075,INK)
    for dx in [-.26,.25]:
        ellipse(d,cx+dx*r,cy-.81*r,r*.046,r*.046,METAL)
    d.line((cx-r*.5,cy+r*.39,cx-r*.18,cy+r*.39),fill=(212,220,208),width=2)


def pad(d,cx,cy,r,phase):
    ellipse(d,cx,cy,r,r,(97,111,104),METAL,2)
    for j in range(12):
        a=j*math.tau/12+phase
        d.line((cx+.38*r*math.cos(a),cy+.38*r*math.sin(a),
                cx+.87*r*math.cos(a+.18),cy+.87*r*math.sin(a+.18)),fill=(189,197,179),width=2)


class Board:
    def __init__(self):
        self.bg=base()
        self.rng=random.Random(16)
        self.edge_soil=[(self.rng.uniform(725,750),self.rng.uniform(39,370),
                         self.rng.randrange(2,6)) for _ in range(83)]
        self.grains=[(self.rng.uniform(-160,170),self.rng.uniform(3,93),self.rng.random()) for _ in range(43)]
        try:
            self.font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",13)
        except OSError:
            self.font=ImageFont.load_default()

    def frame(self,t):
        im=self.bg.copy()
        d=ImageDraw.Draw(im)
        if t<3.5 or t>=15:
            landing=t>=15
            p=ease((t-15)/2.55) if landing else ease(t/3.1)
            floor=335 if landing else 355
            d.line((142,floor+39,898,floor+39),fill=(64,81,78))
            for j in range(4):
                d.line((299+j*133,floor+40,233+j*158,531),fill=(39,53,52))
            s=1.02+.04*p if landing else .9+.07*p
            sx=513+9*p if landing else 520+25*(1-p)
            sy=floor-240*s
            station(d,sx,sy,s,(.13+.58*p))
            cx=(452 if landing else 470)+(15 if landing else 36)*(1-p)
            front_robot(d,cx,floor-10,133+7*p,True)
        elif t<8:
            u=t-3.5
            d.rectangle((753,0,960,540),fill=(38,50,50))
            d.line((751,0,751,540),fill=(161,176,159),width=3)
            cy=335-181*ease((u-.45)/3.53)
            cx=599
            extent=ease(u/.76)*(1-ease((u-3.67)/.55))
            ex=cx+83+40*extent; ey=cy+37
            for x,y,sz in self.edge_soil:
                if y < ey-12 or extent<.25 or y>390:
                    ellipse(d,x,y,sz,sz*.62,(143,125,91))
            d.line((cx+59,cy+33,ex,ey),fill=(164,181,170),width=16)
            pad(d,ex,ey,30,u*4)
            top_robot(d,cx,cy,108,u)
            d.line((754,ey-31,754,ey+25),fill=LIGHT,width=3)
        elif t<12:
            u=t-8
            q=ease((u-.49)/1.16)
            cx=611; cy=219-10*q
            front_robot(d,cx,cy,200-39*q,True)
            scan=ease(u/.65)*(1-ease((u-1.10)/.8))
            for j in range(3):
                radius=38+((u*62+j*35)%111)
                color=tuple(int(a+(b-a)*scan*.6) for a,b in zip((35,49,51),LIGHT))
                d.arc((cx-radius,cy+15-radius*.16,cx+radius,cy+15+radius*.37),9,170,fill=color,width=2)
            for xx,yy,offset in self.grains:
                k=ease((u-.95-offset*1.22)/1.2)
                if k<.97:
                    x=cx+xx*(1-k); y=cy+45+(yy+22)*((1-k)**1.25)
                    ellipse(d,x,y,3.4-1.6*k,2.4-1.2*k,WARM)
        elif t<13.75:
            p=ease((t-12)/1.66)
            station(d,497,72,1.01,.42)
            front_robot(d,523+93*p,374-77*p,145-41*p,True)
        else:
            u=t-13.75
            rr(d,(383,110,835,344),72,(89,107,102),METAL,3)
            rr(d,(402,127,817,327),56,(45,64,62),(155,172,162),2)
            for xx in [530,697]:
                ellipse(d,xx,228,76,60,(57,76,72),METAL,2)
                for j in range(4):
                    d.arc((xx-62+j*9,181+j*6,xx+62-j*9,275-j*6),35,315,fill=(96,123,113),width=1)
            for j,(ox,oy) in enumerate([(421,162),(797,162),(421,295),(797,295)]):
                tx,ty=[(548,218),(678,218),(548,251),(678,251)][j]
                k=ease(u/.16)
                px=ox+(tx-ox)*k; py=oy+(ty-oy)*k
                d.line((ox,oy,px,py),fill=WATER,width=3)
                for n in range(6):
                    frac=((u*2.6+n/6+j*.12)%1)*k
                    qx=ox+(tx-ox)*frac; qy=oy+(ty-oy)*frac
                    ellipse(d,qx,qy,2.1,1.7,(187,238,225))
        d.text((34,22),"DJI ROMO P2   /   动作预演",fill=(162,178,167),font=self.font)
        d.text((870,22),f"{int(t*24)+1:03d} / 432",fill=(142,159,149),font=self.font)
        return im
