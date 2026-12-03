"""Make a PRIVATE source comparison and independent public before/after geometry plate.
The input neutral PNGs must show only the product on transparent film, matching the
orientation in render_comparison.py. Each column uses its own uniform scale and bounding-box
center. Photo is not used anywhere in the product scene."""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from evaluate_projection import PLATES, bbox

def ft(s):return ImageFont.load_default(size=s)

def compose(options,output,head):
    tile=500;h=566;w=64+len(options)*tile
    sheet=Image.new('RGB',(w,2*h+112),'#e9ebe8');d=ImageDraw.Draw(sheet)
    d.text((32,24),head,font=ft(25),fill='#162b29')
    for index,(name,path,official) in enumerate(options):
        x=32+index*tile; d.text((x,73),name,font=ft(18),fill='#31504a')
        for row,(key,(src,_)) in enumerate(PLATES.items()):
            y=115+row*h
            im=Image.open(path/(src if official else key+'-neutral.png')).convert('RGBA')
            mask=im if official else Image.open(path/(key+'-matte.png'))
            _,b=bbox(mask,128)
            cut=im.crop(b);s=446/cut.width;cut=cut.resize((446,round(s*cut.height)),Image.Resampling.LANCZOS)
            panel=Image.new('RGBA',(484,492),'#d8dcd9');panel.alpha_composite(cut,((484-cut.width)//2,(492-cut.height)//2))
            sheet.paste(panel.convert('RGB'),(x,y))
            d.text((x,y+500), 'CRR2P  /  TOP' if row==0 else 'CRB2P  /  FRONT',font=ft(14),fill='#455851')
    sheet.save(output,quality=94)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('references',type=Path);p.add_argument('baseline',type=Path);p.add_argument('revision',type=Path)
    a=p.parse_args()
    collect=[('Published V1',a.baseline,False),('Rebuilt V2',a.revision,False)]
    compose([('DJI Store / mainland SKU',a.references,True)]+collect,a.references/'official-v1-v2.jpg','Geometry and visible product architecture')
    compose(collect,a.revision/'v1-v2-neutral.jpg','Visible assembly / two orthographic views')
if __name__=='__main__':main()
