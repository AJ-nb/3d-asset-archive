"""Transfer paired native optical changes to the locked plates and preserve editorial timing."""
import argparse
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import cv2
import numpy as np
from action_inserts import BASE,source_at
from retime_plates import intermediate


def schedule(layout,shot,archive):
    stage=BASE/'work'/'socket-film'
    kind='ending' if shot=='p5' else 'actions'
    data=stage/'render'/layout/kind
    output=stage/'pictures'/layout/shot;output.mkdir(parents=True,exist_ok=True)
    w,h=(1920,1080) if layout=='wide' else (1080,1920)
    x,y=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32))
    grid=np.dstack((x,y))
    estimator=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);estimator.setFinestScale(0)
    native={};published={};rows=[]
    @lru_cache(maxsize=4)
    def plates(f):
        file=f'f_{f:04}'
        hero=archive/'hero'/layout
        path=((hero if hero.is_dir() else BASE/'work'/layout) if shot=='p5' else archive/'frames'/layout)/(file+'.jpg')
        original=cv2.imread(str(path))
        assert original.shape==(h,w,3)
        packed=data/'paired'/(file+'.npz')
        if packed.is_file():
            with np.load(packed,allow_pickle=False) as frame:
                l,t,r,b=map(int,frame['bounds_top_down']);delta=frame['delta_bgr_int16']
        else:
            before=cv2.imread(str(data/'old'/(file+'.png')));after=cv2.imread(str(data/'new'/(file+'.png')))
            old_box=json.loads((data/'old'/(file+'.json')).read_text())
            new_box=json.loads((data/'new'/(file+'.json')).read_text());assert old_box==new_box
            l,t,r,b=old_box['bounds_top_down'];delta=after.astype(np.int16)-before
        assert delta.shape==(b-t,r-l,3)
        hh,ww=delta.shape[:2]
        ix,iy=np.meshgrid(np.arange(ww),np.arange(hh))
        distance=np.minimum(np.minimum(ix,ww-1-ix),np.minimum(iy,hh-1-iy))
        feather=np.clip((distance-3)/16,0,1)
        feather=feather*feather*(3-2*feather)
        shift=np.rint(delta*feather[:,:,None]).astype(np.int16)
        corrected=original.copy();corrected[t:b,l:r]=np.clip(original[t:b,l:r].astype(np.int16)+shift,0,255)
        native[f]={'bounds_top_down':[l,t,r,b],'region_px':ww*hh,'guard_outer_6px_p99_abs_rgb':float(np.percentile(np.abs(delta[distance<6]),99)),
            'native_changed_pixels':int(np.any(shift!=0,axis=2).sum()),'changed_pixels_outside_box':0}
        return original,corrected,(l,t,r,b)
    for idx in range(72 if shot=='p2' else 96):
        f=min(73+idx,145) if shot=='p5' else source_at(shot,idx)
        last=int(f);sub=f-last
        file=output/f'f_{idx+1:04}.png'
        if f in published:
            if not file.exists():os.link(published[f],file)
            continue
        old_a,new_a,box_a=plates(last)
        if not sub:picture=new_a
        else:
            old_b,new_b,box_b=plates(last+1)
            prior=intermediate(old_a,old_b,sub,grid,estimator)
            fitted=intermediate(new_a,new_b,sub,grid,estimator)
            archived=archive/'retime'/shot/layout
            cached=(archived if archived.is_dir() else BASE/'work'/('retime-'+shot+'-'+layout))/f'f_{idx+1:04}.jpg'
            plate=cv2.imread(str(cached))
            assert plate.shape==(h,w,3)
            # The full-frame flow runs in the originally approved editorial time domain.
            # Limit its correction to the feathered guard surrounding both moving regions.
            lo=max(0,min(box_a[0],box_b[0])-3);up=max(0,min(box_a[1],box_b[1])-3)
            hi=min(w,max(box_a[2],box_b[2])+3);dn=min(h,max(box_a[3],box_b[3])+3)
            sl=np.s_[up:dn,lo:hi]
            displacement=fitted[sl].astype(np.int16)-prior[sl]
            picture=plate.copy();picture[sl]=np.clip(plate[sl].astype(np.int16)+displacement,0,255)
        assert cv2.imwrite(str(file),picture,[cv2.IMWRITE_PNG_COMPRESSION,1])
        published[f]=file
        rows.append({'output_frame':idx+1,'original_timeline':f})
    report={'shot':shot,'layout':layout,'native_pair_count':len(native),'distinct_editorial_poses':len(published),
            'output_frames':72 if shot=='p2' else 96,'same_seed_samples_per_pixel':32,
            'native_regions':dict(sorted(native.items())),'editorial_timing':rows,
            'render_guard_px':48,'outer_guard_zero_prefix_px':4,'outer_guard_fade_px':16}
    (stage/f'{shot}-{layout}-transfer.json').write_text(json.dumps(report,indent=2))
    print('GRADED',shot,layout,len(native),len(published),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--layout',choices=['wide','vertical'],required=True)
    ap.add_argument('--shot',choices=['p2','p4','p5'],required=True);ap.add_argument('--archive',type=Path,required=True)
    a=ap.parse_args();cv2.setNumThreads(4);schedule(a.layout,a.shot,a.archive)
