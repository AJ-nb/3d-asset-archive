"""Motion-compensated time sampling of the native per-aspect V3 Cycles plates.

Use this CPU path to match the edit while preserving the existing high-sample
Cycles textures and lighting. An optional native subframe render takes precedence.
"""
import argparse
from pathlib import Path
import cv2
import numpy as np
from action_inserts import BASE, SHOTS, source_at


def intermediate(left, right, phase, grid, estimator):
    def motion(a,b):
        # Run the optical solve at half scale, then reconstruct full-res displacements.
        flow=estimator.calc(a,b,None)
        return cv2.resize(flow,(left.shape[1],left.shape[0]),interpolation=cv2.INTER_LINEAR)*2
    small_a=cv2.resize(cv2.cvtColor(left,cv2.COLOR_BGR2GRAY),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
    small_b=cv2.resize(cv2.cvtColor(right,cv2.COLOR_BGR2GRAY),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
    forward=motion(small_a,small_b);back=motion(small_b,small_a)
    def warp(image, flow, amount):
        # Two inverse-field iterations reduce residual ghosting at disocclusions.
        points=grid-flow*amount
        inverse=cv2.remap(flow,points,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        points=grid-inverse*amount
        return cv2.remap(image,points,None,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    a=warp(left,forward,phase);b=warp(right,back,1-phase)
    return cv2.addWeighted(a,1-phase,b,phase,0)


def run(source,layout,shot):
    first,last,length=SHOTS[shot]
    folder=BASE/'work'/('retime-'+shot+'-'+layout)
    folder.mkdir(exist_ok=True,parents=True)
    width,height=(1920,1080) if layout=='wide' else (1080,1920)
    x,y=np.meshgrid(np.arange(width,dtype=np.float32),np.arange(height,dtype=np.float32))
    grid=np.dstack((x,y))
    estimator=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    estimator.setFinestScale(0)
    for n in range(length):
        time=source_at(shot,n);base=int(time);alpha=time-base
        if not alpha:continue
        dest=folder/f'f_{n+1:04}.jpg'
        if dest.is_file():continue
        a=cv2.imread(str(source/'frames'/layout/f'f_{base:04}.jpg'))
        b=cv2.imread(str(source/'frames'/layout/f'f_{base+1:04}.jpg'))
        assert a.shape==b.shape==(height,width,3)
        frame=intermediate(a,b,alpha,grid,estimator)
        temp=folder/'writing.jpg'
        assert cv2.imwrite(str(temp),frame,[cv2.IMWRITE_JPEG_QUALITY,96])
        temp.replace(dest)
    print('RETIME',layout,shot,length,flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--source',type=Path,required=True)
    ap.add_argument('--layouts',nargs='+',default=['wide','vertical'])
    ap.add_argument('--shots',nargs='+',default=list(SHOTS))
    args=ap.parse_args();cv2.setNumThreads(4)
    for layout in args.layouts:
        for shot in args.shots:run(args.source,layout,shot)
