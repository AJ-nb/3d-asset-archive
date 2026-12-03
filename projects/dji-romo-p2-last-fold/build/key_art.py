"""Create the editorial key art from the actual character, paper sea and product plates."""
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
from delivery import ROOT, font, sample

OUT=ROOT/'master'
OUT.mkdir(exist_ok=True)
W,H=1440,1920
ink='#102e3e'
stock='#efe9d8'
rust='#c9542e'
canvas=Image.new('RGB',(W,H),stock)
draw=ImageDraw.Draw(canvas)
display=font('simsun.ttc',135)
latin=font('times.ttf',48)
label=font('msyh.ttc',25)
image=Image.open(ROOT/'human'/'h1.png').convert('RGB')
mother=ImageOps.fit(image,(W,785),method=Image.Resampling.LANCZOS,centering=(.48,.36))
sea=sample(ROOT/'virtual'/'v4-wide.mp4',4.63)
sea=ImageOps.fit(sea,(770,485),method=Image.Resampling.LANCZOS,centering=(.44,.54))
machine=sample(ROOT/'product'/'p5-wide.mp4',2.9)
machine=ImageOps.fit(machine,(W,748),method=Image.Resampling.LANCZOS,centering=(.5,.72))
canvas.paste(mother,(0,0))
canvas.paste(machine,(0,1172))
# A corner of a physically separate paper page crosses the image and title rail.
# Put the boat on the revealed portion, maintaining its real shape in both worlds.
mask=Image.new('L',(770,485))
md=ImageDraw.Draw(mask)
md.polygon([(0,137),(770,0),(770,485),(88,485)],fill=255)
sx,sy=859,603
shadow=Image.new('RGBA',(W,H))
shadow.paste((15,28,27,110),(sx-6,sy+8,sx+764,sy+493),mask)
canvas=Image.alpha_composite(canvas.convert('RGBA'),shadow.filter(ImageFilter.GaussianBlur(9))).convert('RGB')
canvas.paste(sea,(sx,sy),mask)
draw=ImageDraw.Draw(canvas)
draw.text((59,825),'THE LAST FOLD',font=latin,fill=rust,stroke_width=0)
draw.text((51,905),'把海铺到墙边',font=display,fill=ink)
draw.line((62,1115,1378,1115),fill=ink,width=2)
draw.text((63,1127),'DJI ROMO P2  水箱版',font=label,fill=ink)
footer='独立产品 CG 短片    /    48 秒'
draw.text((1374,1128),footer,anchor='ra',font=label,fill=ink)
canvas.save(OUT/'film-poster.jpg',quality=96,subsampling=0)

