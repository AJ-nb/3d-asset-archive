"""Original two-colour linocut plate on a single concertina sheet."""
from pathlib import Path
import math
import random
from PIL import Image, ImageDraw

def make(path):
    w,h=2400,800
    random.seed(893)
    img=Image.new("RGB",(w,h),(229,225,207))
    draw=ImageDraw.Draw(img)
    navy=(28,60,76)
    def swell(x,k):
        return 32*math.sin(x/236+k*.026)+14*math.sin(x/97-k*.013)+9*math.sin(x/63+k*.033)
    for y in range(-50,h+100,8):
        points=[(x,y+swell(x,y)) for x in range(40,w-40,5)]
        width=3+int(1.6*(1+math.sin(y/41)))
        draw.line(points,fill=navy,width=width)
    for centerx,centery,size in ((333,330,1),(1020,390,1.36),(1810,278,1.14),(2120,605,.56)):
        for i in reversed(range(15)):
            pts=[]
            r=size*(21+7*i)
            for j in range(160):
                a=2*math.pi*j/159
                f=1+.14*math.cos(3*a)+.17*math.sin(2*a+.45)+.095*math.sin(7*a)
                pts.append((centerx+r*f*math.cos(a)*1.5,centery+r*f*math.sin(a)))
            draw.polygon(pts,fill=(225,224,210) if i%2 else navy)
    for x,y in ((695,301),(1590,535),(1980,377)):
        draw.polygon([(x-8,y+9),(x+9,y+9),(x,y-12)],fill=(193,73,36))
    for _ in range(18000):
        x=random.randrange(42,w-42);y=random.randrange(30,h-30)
        if random.random()<.58:
            draw.line((x,y,x+random.randrange(1,5),y),fill=(206,205,186))
    for off in (0,12):
        draw.rectangle((23+off,19+off,w-24-off,h-20-off),outline=(223,220,200),width=4 if off else 17)
    img.save(path)

if __name__=='__main__':
    make(Path(__file__).resolve().parent/'sea-print.png')
