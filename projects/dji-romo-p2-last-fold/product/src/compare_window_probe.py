"""Compare paired native region renders at normal pixel scale, including their actual guard regions."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter

ap=argparse.ArgumentParser();ap.add_argument('--input',required=True,type=Path);ap.add_argument('--proof',required=True,type=Path)
args=ap.parse_args()
all_rows=[];board=Image.new('RGB',(1056,6*161+27),(22,24,25));ctx=ImageDraw.Draw(board)
ctx.text((12,7),'Previously locked                                     Formed cover                                           Difference x6',fill='white')
for layout in ('wide','vertical'):
    for shot,frame in [('p2',68),('p4',157),('p5',104)]:
        name=f'f_{frame:04}.png'
        before=Image.open(args.input/('old-'+layout)/name).convert('RGB')
        after=Image.open(args.input/('new-'+layout)/name).convert('RGB')
        assert before.size==after.size
        a=np.asarray(before,dtype=np.float32);b=np.asarray(after,dtype=np.float32);diff=np.abs(a-b)
        w,h=before.size
        marg=40
        center=diff[marg:h-marg,marg:w-marg]
        if not center.size:center=diff
        def lum(im):return np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(1.5)),dtype=np.int16)
        filtered=np.abs(lum(before)-lum(after))
        compressed=filtered[marg:h-marg,marg:w-marg]
        if not compressed.size:compressed=filtered
        row={'layout':layout,'shot':shot,'native_frame':frame,'region_size_px':[w,h],
             'mean_absolute_rgb_8bit_central_region':round(float(center.mean()),3),
             'p95_absolute_rgb_8bit_central_region':round(float(np.percentile(center,95)),3),
             'p95_luma_difference_after_1_5px_blur_8bit':round(float(np.percentile(compressed,95)),3),
             'max_luma_difference_after_1_5px_blur_8bit':int(compressed.max()),
             'pixels_with_luma_difference_above_12_after_1_5px_blur':int(np.sum(filtered>12))}
        y=27+len(all_rows)*161
        ctx.text((12,y),f'{layout}  /  {shot.upper()}  /  F{frame}',fill='white')
        for i,im in enumerate((before,after,Image.fromarray(np.uint8(np.minimum(diff*6,255))))):
            if im.width>344 or im.height>134:
                im=im.crop((max(0,im.width//2-172),max(0,im.height//2-67),
                            min(im.width,im.width//2+172),min(im.height,im.height//2+67)))
            board.paste(im,(i*352+max(0,(352-im.width)//2),y+18))
        all_rows.append(row)
board.save(args.proof/'control-opening-pixel-review.jpg',quality=96)
(args.proof/'control-opening-pixel-review.json').write_text(json.dumps(all_rows,indent=2))
print(json.dumps(all_rows,indent=1))
