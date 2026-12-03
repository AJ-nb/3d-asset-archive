"""Assemble the native V2 and V3 neutral renders for package inclusion."""
from pathlib import Path
from shutil import copyfile
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
SOURCE=HERE/'surface_work'
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)

def sheet(tags,labels,file):
    images=[[Image.open(SOURCE/(version+'-'+tag+'.png')).convert('RGB') for version in ('before','after')] for tag in tags]
    w,h=images[0][0].size
    page=Image.new('RGB',(2*w+28,(h+52)*len(tags)),(23,33,42))
    draw=ImageDraw.Draw(page)
    for i,row in enumerate(images):
        for j,im in enumerate(row):
            assert im.size==(w,h)
            x,y=10+j*(w+14),i*(h+52)
            draw.text((x,y+6),('V2' if j==0 else 'V3')+'   /   '+labels[i],font=FONT,fill=(240,243,246))
            page.paste(im,(x,y+43))
    page.save(HERE/file,quality=94,subsampling=0,optimize=True)

if __name__=='__main__':
    tags=['sensor','sensor-strip','brush']
    labels=['Front sensor / diffuse softbox','Front sensor / grazing strip','Twin rollers / undercarriage']
    sheet(tags,labels,'surface-comparison.jpg')
    sheet(tags[:2],labels[:2],'surface-optics.jpg')
    sheet(tags[2:],labels[2:],'surface-rollers.jpg')
    sheet(['tank'],['Extracted clean-water tank / closed assembly'],'surface-tanks.jpg')
    out=HERE/'surface-plates'
    out.mkdir(exist_ok=True)
    for src,dst in (('after-sensor','optics-cool-softbox'),('after-sensor-strip','optics-warm-strip'),
                    ('after-brush','roller-pair'),('after-tank','clean-tank-closed'),('after-tank-open','clean-tank-open')):
        copyfile(SOURCE/(src+'.png'),out/(dst+'.png'))

