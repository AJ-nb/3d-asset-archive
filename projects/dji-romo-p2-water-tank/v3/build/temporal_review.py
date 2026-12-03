"""Find short, local brightness changes in the original Cycles frame sequences."""
import argparse
import json
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from film_review import SHOTS

ROOT = Path(__file__).resolve().parents[1]
BLOCK = 16
LIMIT = 4
OFFSETS = [(x,y) for x in (0,-2,2,-4,4) for y in (0,-2,2,-4,4)]


def blocks(array):
    h,w = array.shape
    return array.reshape(h//BLOCK, BLOCK, w//BLOCK, BLOCK).transpose(0,2,1,3)


def aligned(image, center):
    """Find a separate nearest patch in the neighbouring frame for every tile."""
    h,w = image.shape
    padded = np.pad(image, LIMIT, mode='edge')
    best = np.full(center.shape[:2], np.inf)
    pixels = np.empty_like(center)
    for dx,dy in OFFSETS:
        x,y = LIMIT+dx, LIMIT+dy
        candidate = blocks(padded[y:y+h,x:x+w])
        cost = np.mean(np.abs(candidate-center), axis=(2,3))
        improve = cost < best
        pixels[improve] = candidate[improve]
        best[improve] = cost[improve]
    return pixels


def measure(a, b, c):
    center = blocks(b)
    residual = np.abs(center - .5*(aligned(a,center)+aligned(c,center)))
    return residual.mean(axis=(2,3))


def self_test():
    rng = np.random.default_rng(78120)
    a = rng.uniform(40,150,(96,160)).astype(np.float32)
    b = np.roll(a,2,axis=1)
    c = np.roll(a,4,axis=1)
    assert measure(a,b,c)[1:-1,1:-1].max() == 0
    pulse = a.copy()
    pulse[32:48,48:64] += 70
    assert np.unravel_index(measure(a,pulse,a).argmax(),(6,10)) == (2,3)
    assert measure(a,a,a).max() == 0


def frame(folder, n):
    return folder/f'f_{n:04d}.jpg'


def audit(folder, layout):
    size = (384,208) if layout=='wide' else (208,384)
    with Image.open(frame(folder,1)) as img:
        w,h = img.size
    records = []
    for first,last,_,label in SHOTS:
        recent = deque(maxlen=3)
        peak = -1.
        global_peak = -1.
        for n in range(first,last+1):
            with Image.open(frame(folder,n)) as img:
                recent.append(np.asarray(img.convert('L').resize(size,Image.Resampling.BOX),dtype=np.float32))
            if len(recent)<3:
                continue
            residual = measure(*recent)
            y,x = np.unravel_index(residual.argmax(),residual.shape)
            if residual[y,x]>peak:
                peak = float(residual[y,x])
                event = dict(frame=n-1, mean_luma_error_8bit=round(peak,3),
                             native_box=[round(x*BLOCK*w/size[0]),round(y*BLOCK*h/size[1]),
                                         round((x+1)*BLOCK*w/size[0]),round((y+1)*BLOCK*h/size[1])])
            global_score = float(residual.mean())
            if global_score > global_peak:
                global_peak = global_score
                global_event = dict(frame=n-1,mean_luma_error_8bit=round(global_peak,3))
        records.append(dict(shot=label,frames=[first,last],triplets=last-first-1,
                            strongest_local_change=event,strongest_global_change=global_event))
    return records


def sheet(folder,records,destination):
    font_dir = Path('C:/Windows/Fonts')
    try:
        title_font = ImageFont.truetype(str(font_dir/'segoeui.ttf'),23)
        font = ImageFont.truetype(str(font_dir/'segoeui.ttf'),16)
    except OSError:
        title_font = ImageFont.load_default(size=23)
        font = ImageFont.load_default(size=16)
    page = Image.new('RGB',(960,92+len(records)*165),'#172129')
    draw = ImageDraw.Draw(page)
    draw.text((18,10), 'Motion continuity   /   '+folder.name.title(), font=title_font,fill='#ffffff')
    for x,word in [(18,'Shot and frame'),(265,'Location'),(490,'Previous'),(648,'Sample'),(806,'Following')]:
        draw.text((x,59),word,font=font,fill='#b9cad3')
    for i,shot in enumerate(records):
        y = 90+i*165
        event = shot['strongest_local_change']
        n = event['frame']
        x1,y1,x2,y2 = event['native_box']
        draw.text((18,y+9),shot['shot'],font=font,fill='white')
        draw.text((18,y+35),f"F{n:03d}  /  delta {event['mean_luma_error_8bit']:.2f}",font=font,fill='#b9cad3')
        with Image.open(frame(folder,n)) as original:
            overview = original.convert('RGB')
            w,h = overview.size
            overview.thumbnail((199,145),Image.Resampling.LANCZOS)
            ImageDraw.Draw(overview).rectangle([x1*overview.width/w,y1*overview.height/h,
                                              x2*overview.width/w,y2*overview.height/h],outline='#ffca78',width=2)
            page.paste(overview,(265,y))
        for d,xpos in [(-1,490),(0,648),(1,806)]:
            with Image.open(frame(folder,n+d)) as original:
                cx = min(max((x1+x2)//2,72),w-72)
                cy = min(max((y1+y2)//2,72),h-72)
                patch = original.convert('RGB').crop((cx-72,cy-72,cx+72,cy+72))
                page.paste(patch,(xpos,y))
    page.save(destination,quality=94,subsampling=0)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('layout',nargs='?',choices=['wide','vertical'])
    parser.add_argument('--self-test',action='store_true')
    args=parser.parse_args()
    if args.self_test:
        self_test()
        print('Passed static, translated texture, and local light pulse controls.')
    if args.layout:
        folder=ROOT/'frames'/args.layout
        shots=audit(folder,args.layout)
        target=ROOT/'qa'/('motion-continuity-'+args.layout)
        sheet(folder,shots,target.with_suffix('.jpg'))
        result={'layout':args.layout,'units':'Mean absolute difference in 8-bit luma levels.',
                'method':'Each 16x16 tile of the reduced middle frame is compared with the mean of the closest patches in the preceding and following frames. The search radius is four reduced pixels, sampled every two pixels. All three-frame windows within each shot are evaluated. The sheet shows native 144x144 crops at their original coordinates with no alignment applied.',
                'interpretation':'A high value can reflect an edge revealing another surface, rotation, a reflection moving across curved glass, or a real discontinuity. These are locations to inspect, not artifact classifications. Camera cuts are excluded.',
                'triplets':sum(r['triplets'] for r in shots),'shots':shots}
        target.with_suffix('.json').write_text(json.dumps(result,indent=2),encoding='utf8')
        print(args.layout,result['triplets'],flush=True)
