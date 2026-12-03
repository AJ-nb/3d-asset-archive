"""Build before/after and cross-light comparisons from camera-identical native CG plates."""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]

def load(path):
    with Image.open(path) as im:
        a=im.convert('RGBA')
        bg=Image.new('RGBA',a.size,'#d5dadc');bg.alpha_composite(a)
        return bg.convert('RGB')
def font(size):
    file=next((p for p in [Path('C:/Windows/Fonts/segoeui.ttf'),Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')] if p.is_file()),None)
    return ImageFont.truetype(str(file),size) if file else ImageFont.load_default(size=size)
def board(path, title, columns, pairs):
    tw,th=720,345;gap=15;margin=38
    im=Image.new('RGB',(2*tw+gap+2*margin,145+len(pairs)*(th+55)), '#eceded')
    draw=ImageDraw.Draw(im)
    draw.text((margin,19),title,font=font(36),fill='#192b34')
    for c,cap in enumerate(columns):draw.text((margin+c*(tw+gap),85),cap,font=font(22),fill='#536671')
    for i,(caption,left,right,crop) in enumerate(pairs):
        y=130+i*(th+55)
        for c,img in enumerate((left,right)):
            w,h=img.size
            img=img.crop(tuple(round(a*b) for a,b in zip(crop,(w,h,w,h))))
            img.thumbnail((tw,th),Image.Resampling.LANCZOS)
            x=margin+c*(tw+gap);draw.rectangle((x,y,x+tw,y+th),fill='#d3d8da')
            im.paste(img,(x+(tw-img.width)//2,y+(th-img.height)//2))
        draw.text((margin,y+th+5),caption,fill='#263c48',font=font(21))
    im.save(path,quality=94,subsampling=0)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--previous',type=Path,required=True)
    a=p.parse_args()
    pairs=[]
    for n,cap,crop in [('02-Robot-top','Under-glass duct, filter and mouldings',(.135,.345,.865,.92)),
                        ('05-Robot-optics','Curved sensor glazing and twin lenses',(.10,.43,.77,.79)),
                        ('07-Underside','Roller assembly and caster',(.17,.37,.80,.92)),
                        ('09-Station-fascia','Front service housing',(.095,.08,.85,.63))]:
        pairs.append((cap,load(a.previous/'stills'/(n+'.png')),load(ROOT/'stills'/(n+'.png')),crop))
    board(ROOT/'qa/v2-v3-comparison.jpg','ROMO P2   /   Assembly revisions',['V2','V3'],pairs)
    left=load(ROOT/'stills/12-Window-macro.png');right=load(ROOT/'qa/cmf-raking.png')
    board(ROOT/'qa/cmf-crosslight.jpg','ROMO P2   /   Glazing and lens reflections',['Broad neutral studio','Warm grazing key + cool strip'],[('Identical camera, materials and assembled geometry',left,right,(0,0,1,1)),('Optical pocket at closer inspection',left,right,(.20,.29,.78,.72))])
if __name__=='__main__':main()
