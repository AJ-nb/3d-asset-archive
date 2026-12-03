"""Read the distributed PNG pixels and OpenEXR header and create a photography contact sheet."""
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
VIEWS=[
    ("01-Assembly","Assembly",(1920,1380)),("02-Robot-top","Robot  /  top",(1400,1400)),
    ("03-Station-front","Station  /  sockets exposed",(1400,1400)),("04-Docked","Return position",(1536,1280)),
    ("05-Robot-optics","Optical window",(1620,960)),("06-Station-side","Station  /  profile",(1450,1320)),
    ("07-Underside","Underbody",(1500,1250)),("08-Robot-profile","Robot  /  profile",(1600,660)),
    ("09-Station-fascia","Service hatch",(1600,1050)),("10-Cutout","Assembly  /  alpha",(1920,1380)),
    ("11-Campaign","Campaign portrait",(2560,1856)),("12-Window-macro","Stereo window  /  close-up",(1920,1080)),
    ("13-Station-grille","Front housing  /  formed grille",(1800,1120)),("14-Rolling-assembly","Rolling assembly",(1800,1300)),
    ("15-Service-access","Access  /  animated service pose",(1800,1440)),
    ("16-Tank-hinge","Clean tank  /  hinged lid",(1800,1440)),
    ("17-Window-light","Residential window light",(2560,1720))]


def cstring(stream):
    text=bytearray()
    while True:
        b=stream.read(1)
        if b==b'\0':return text.decode('utf8')
        if not b:raise ValueError('Unexpected end of EXR header')
        text.extend(b)


def exr_header(path):
    from io import BytesIO
    boxes=[]
    result={}
    with path.open('rb') as f:
        magic,version=struct.unpack('<II',f.read(8))
        assert magic==20000630
        while True:
            header={}
            while (name:=cstring(f)):
                kind=cstring(f)
                size=struct.unpack('<I',f.read(4))[0]
                header[name]=(kind,f.read(size))
            if not header:break
            boxes.append(struct.unpack('<iiii',header['dataWindow'][1]))
            channels=BytesIO(header['channels'][1])
            while (name:=cstring(channels)):
                pxtype,lin,xs,ys=struct.unpack('<iB3xii',channels.read(16))
                result[name]={'pixel_type':['uint','half','float'][pxtype],'x_sampling':xs,'y_sampling':ys}
            if not version & 0x1000:break  # Single-part files have no extra empty header.
    assert boxes and len(set(boxes))==1
    layers=sorted(set(n.rsplit('.',1)[0] for n in result))
    for alternatives in [('Combined',),('Depth',),('Normal',),('Diffuse Direct','DiffDir'),('Glossy Direct','GlossDir'),('Transmission Direct','TransDir'),('CryptoObject',)]:
        assert any(wanted in layer for layer in layers for wanted in alternatives),(alternatives,layers)
    return {'data_window':boxes[0],'layers':layers,'channel_count':len(result),'file_bytes':path.stat().st_size}


def main():
    rows=[]
    font=next((str(p) for p in (Path('C:/Windows/Fonts/segoeui.ttf'),Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')) if p.exists()),None)
    def face(sz):return ImageFont.truetype(font,sz) if font else ImageFont.load_default(size=sz)
    board=Image.new('RGB',(1612,2093),'#e8ebeb')
    draw=ImageDraw.Draw(board)
    draw.text((33,18),'ROMO P2    /    Exterior studies',font=face(38),fill='#27343a')
    cols=4; tw,th=380,320
    for idx,(name,title,size) in enumerate(VIEWS):
        with Image.open(ROOT/'stills'/(name+'.png')) as image:
            image.load()
            assert image.size==size,(name,image.size,size)
            rgba=image.convert('RGBA')
            data=np.asarray(rgba)
            alpha=np.unique(data[:,:,3])
            transparent=name in ('07-Underside','10-Cutout','14-Rolling-assembly')
            assert alpha[-1]==255 and ((alpha[0]==0) if transparent else (alpha[0]==255)),(name,alpha)
            pixels=data[:,:,:3][data[:,:,3]>245]
            rows.append({'view':name,'pixels':size,'alpha_levels':len(alpha),
                         'opaque_pixels':len(pixels),'all_rgb_channels_at_255_fraction':round((pixels.min(1)==255).mean().item(),6)})
            x=32+(idx%cols)*(tw+10);y=96+(idx//cols)*395
            if name=='17-Window-light':
                for xoff,width,crop,caption in [
                    (32,740,None,'Residential window light'),
                    (782,380,(190,1025,1090,1700),'Front window  /  natural reflection'),
                    (1172,380,(1200,154,2200,1000),'Station  /  transmission')]:
                    detail=rgba.crop(crop) if crop else rgba.copy()
                    detail.thumbnail((width,th),Image.Resampling.LANCZOS)
                    board.paste(detail.convert('RGB'),(xoff+(width-detail.width)//2,y+(th-detail.height)//2))
                    draw.text((xoff+2,y+th+8),caption,font=face(21),fill='#2d3942')
                continue
            tile=Image.new('RGBA',(tw,th),'#bac3c6');rgba.thumbnail((tw,th),Image.Resampling.LANCZOS)
            tile.alpha_composite(rgba,((tw-rgba.width)//2,(th-rgba.height)//2))
            board.paste(tile.convert('RGB'),(x,y))
            draw.text((x+2,y+th+8),title,font=face(22),fill='#2d3942')
    qa=ROOT/'qa'
    board.save(qa/'stills-contact.jpg',quality=94,subsampling=0)
    exr=exr_header(ROOT/'passes/11-Campaign.exr')
    assert exr['data_window']==(0,0,2559,1855)
    (qa/'stills-review.json').write_text(json.dumps({'png':rows,'layered_exr':exr},indent=2)+'\n',encoding='utf8')


if __name__=='__main__':main()
