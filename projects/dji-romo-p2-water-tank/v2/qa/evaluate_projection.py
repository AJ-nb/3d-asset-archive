"""Compare a frontal station or a top-view robot with the two DJI detached-product plates.

Use Pillow and NumPy. Inputs under research/private-refs are never bundled for redistribution.
Run:
    python evaluate_projection.py path/to/matte-folder path/to/private-refs
Optional hand-picked neutral-render landmark samples:
    --observed observations.json
Observed values are [u,v] relative to the V2 render ALPHA bounding box.
No rotation, independent stretch, optimisation, mirroring, or colour matching is applied.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

QA = Path(__file__).resolve().parent
PLATES = {
    'robot-top': ('part-c64c219.png', [
        ('buttons_center',(495,207)),('perforated_shield_center',(359,306)),
        ('rear_dustbin_center',(402,547)),('ribbed_filter_insert_center',(398,571)),
        ('right_striped_cover_center',(549,440)),('right_orange_ring_center',(621,533)),
        ('right_rear_disc_center',(593,670)),('left_duct_screw',(241,442)),
        ('arc_left_end',(49,417)),('arc_right_end',(748,417))
    ]),
    'station-front': ('part-3749506.png', [
        ('upper_round_cap_center',(251,158)),('upper_striped_inset_center',(506,198)),
        ('service_window_upper_left',(123,244)),('service_window_lower_right',(652,465)),
        ('bay_arch_center',(385,515)),('left_charging_pad',(241,618)),
        ('right_charging_pad',(513,618)),('center_lower_port',(375,698)),
        ('left_optical_patch_center',(225,556)),('middle_optical_patch_center',(375,552)),
        ('right_optical_patch_center',(529,555)),('window_release_center',(385,463))
    ])
}
# Detail-sheet coordinates were marked on an aspect-preserving preview of the alpha bounding
# box (threshold 100) plus 40 px source padding on all sides, long side resized to 800.
RES = 768
WIDTH = 640
def bbox(im, threshold=128):
    alpha = im.convert('RGBA').getchannel('A')
    arr = np.array(alpha)
    out = Image.fromarray(((arr >= threshold) * 255).astype('uint8'))
    b = out.getbbox()
    if not b:raise ValueError('Empty foreground')
    return out,b
def register(im, b):
    w,h=b[2]-b[0],b[3]-b[1]
    size=(WIDTH,round(h*WIDTH/w))
    pos=((RES-size[0])//2,(RES-size[1])//2)
    result=Image.new('L',(RES,RES),0)
    result.paste(im.crop(b).resize(size,Image.Resampling.LANCZOS),pos)
    return np.array(result)>=128
def delta(report, fit_ref, fit_render):
    inter = np.count_nonzero(fit_ref & fit_render); union = np.count_nonzero(fit_ref | fit_render)
    report['silhouette_iou']=round(inter/union,5)
    report['official_area_omitted_pct']=round(100*np.count_nonzero(fit_ref & ~fit_render)/np.count_nonzero(fit_ref),3)
    report['render_area_outside_pct']=round(100*np.count_nonzero(fit_render & ~fit_ref)/np.count_nonzero(fit_render),3)
def extract_landmarks(im, b, named):
    _,origin=bbox(im,100)
    full=(origin[0]-40,origin[1]-40,origin[2]+40,origin[3]+40)
    fw=full[2]-full[0];fh=full[3]-full[1]
    scale=800/max(fw,fh);sx=fw/round(fw*scale);sy=fh/round(fh*scale)
    selected={}
    for name,(x,y) in named:
        rx=full[0]+x*sx;ry=full[1]+y*sy
        selected[name]={'pixel':[round(rx,1),round(ry,1)],'bbox_uv':[round((rx-b[0])/(b[2]-b[0]),5),round((ry-b[1])/(b[3]-b[1]),5)]}
    return selected
def write_observations(typed, marks, reference_aspect, render_aspect):
    matched={}
    for name,xy in typed.items():
        if name not in marks or xy is None:continue
        u,v=marks[name]['bbox_uv']
        dy=(xy[1]-.5)*render_aspect-(v-.5)*reference_aspect
        matched[name]={'observed_bbox_uv':xy,'reference_bbox_uv':[u,v],
          'offset_pct_of_product_width':round(100*np.hypot(xy[0]-u,dy),2)}
    return matched
def main():
    p=argparse.ArgumentParser();p.add_argument('mattes',type=Path);p.add_argument('references',type=Path)
    p.add_argument('--observed',type=Path);p.add_argument('--annotation-out',type=Path)
    args=p.parse_args()
    observed=json.loads(args.observed.read_text(encoding='utf-8-sig')) if args.observed else {}
    result={'method':'Opaque Blender geometry, official source alpha >=128. Uniform width normalization, bounding-box center registration, no aspect warp. Camera framing is intentionally factored out. Scores concern only the outer shape. Manually picked feature coordinates are assessed separately.','views':{}}
    annotation={}
    for key,(src,names) in PLATES.items():
        source=args.references/src;photo=Image.open(source);raw_ref,rbox=bbox(photo)
        candidate=args.mattes/(key+'-matte.png');im=Image.open(candidate);raw_mat,mbox=bbox(im)
        rf=register(raw_ref,rbox);rm=register(raw_mat,mbox)
        w,h=rbox[2]-rbox[0],rbox[3]-rbox[1];mw,mh=mbox[2]-mbox[0],mbox[3]-mbox[1]
        report={'reference_source':src,'reference_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
          'render_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'reference_bbox_native':rbox,'render_bbox_native':mbox,
          'height_per_width_reference':round(h/w,6),'height_per_width_render':round(mh/mw,6),'aspect_ratio_delta_pct':round(100*((mh/mw)/(h/w)-1),3)}
        delta(report,rf,rm);rgb=np.zeros((RES,RES,3),'uint8')+245;rgb[rf & rm]=(110,120,132);rgb[rf & ~rm]=(213,84,52);rgb[rm & ~rf]=(24,139,172)
        Image.fromarray(rgb).save(args.mattes/(key+'-uniform-fit.png'))
        marks=extract_landmarks(photo,rbox,names);annotation[key]={'official_landmarks':marks}
        if key in observed:
            report['visually_located_landmarks']=write_observations(observed[key],marks,h/w,mh/mw)
            report['present_count']=sum(x is not None for x in observed[key].values())
            report['visually_absent_or_unidentifiable']=[n for n,v in observed[key].items() if v is None]
        result['views'][key]=report
    (args.mattes/'geometry-fit.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    if args.annotation_out:args.annotation_out.write_text(json.dumps(annotation,indent=2),encoding='utf8')
    print(json.dumps({n:{k:r[k] for k in ['silhouette_iou','aspect_ratio_delta_pct']} for n,r in result['views'].items()},indent=2))
if __name__=='__main__':main()
