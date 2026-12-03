"""Separate same-seed geometry differences from seed variation at pixels identified by native camera rays."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter

a=argparse.ArgumentParser();a.add_argument('--input',required=True,type=Path);a.add_argument('--out',required=True,type=Path)
args=a.parse_args()
rows=[]
for layout in ('wide','vertical'):
    for shot,f in [('p2',68),('p4',157),('p5',104)]:
        base=args.input
        mask=np.load(base/('old-'+layout)/f'mask_{f:04}.npy')
        def image(variant,extra):
            im=Image.open(base/(variant+'-'+layout+extra)/f'f_{f:04}.png').convert('L').filter(ImageFilter.GaussianBlur(1.5))
            mat=np.asarray(im,dtype=np.float64);assert mat.shape==mask.shape
            return mat[mask]
        o0,n0,o1,n1=[image(v,s) for s in ('','-seed73') for v in ('old','new')]
        x=n0-o0;y=n1-o1
        delta_material=(x+y)/2
        delta_noise=np.concatenate([o1-o0,n1-n0])
        def mae(ar):return round(float(np.abs(ar).mean()),3)
        rows.append({'layout':layout,'shot':shot,'native_frame':f,'full_frame_px':2073600,
            'native_pixel_centers_first_hit_removed_cover':int(mask.sum()),
            'first_hit_pct_full_frame':round(float(mask.sum())*100/2073600,5),
            'geometry_change_mean_abs_luma_seed_A':mae(x),'geometry_change_mean_abs_luma_seed_B':mae(y),
            'fixed_geometry_alternate_seed_mean_abs_luma':mae(delta_noise),
            'geometry_change_two_seed_average_mean_abs_luma':mae(delta_material),
            'geometry_change_two_seed_average_p95_abs_luma':round(float(np.percentile(np.abs(delta_material),95)),3),
            'signed_geometry_delta_correlation_between_two_seeds':round(float(np.corrcoef(x,y)[0,1]),3),
            'signed_geometry_delta_spatial_mean_two_seeds':round(float(delta_material.mean()),3)})
data={'method':'Full-resolution 32 spp CPU Cycles; old and new share each of two seeds, seeds differ by 73. Measurements use 8-bit luma after a 1.5 px Gaussian spatial filter. The direct mask counts original surface pixels at the center ray; it excludes reflections, refraction, partial edge coverage and secondary illumination.',
      'scope':'Representative frames measured before the full propagation. Four editable scenes use the same formed cover. P1 uses a fresh complete native render. All P2/P4/P5 native moments use the paired RGB optical correction in the final cut; P3 retains its underside render.',
      'results':rows}
args.out.write_text(json.dumps(data,indent=2))
print(json.dumps(rows,indent=1))
