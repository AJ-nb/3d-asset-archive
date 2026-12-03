"""Render full-resolution new native shots, first covering both formats at half cadence."""
import argparse
import os
from pathlib import Path
import subprocess
from action_inserts import BASE

def render(blender,layout,mode,start=1,last=145):
    log=BASE/'work'/f'{mode}-{layout}-{start}.log'
    cmd=[str(blender),'-b','--python-exit-code','2','-P',str(BASE/'src'/'product_scene.py'),'--',mode,layout,
         '--first',str(start),'--last',str(last),'--step','2']
    with log.open('w',encoding='utf-8') as stream:
        subprocess.run(cmd,stdout=stream,stderr=subprocess.STDOUT,check=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--blender',type=Path,required=True)
    args=ap.parse_args()
    (BASE/'work').mkdir(parents=True,exist_ok=True)
    (BASE/'proof').mkdir(parents=True,exist_ok=True)
    (BASE/'work'/'native-owner.pid').write_text(str(os.getpid()))
    for layout in ('wide','vertical'):render(args.blender,layout,'proof')
    for first in (1,2):
        for layout in ('wide','vertical'):
            render(args.blender,layout,'final',first)
            print('NATIVE',first,layout,flush=True)
    (BASE/'work'/'native-complete').write_text('OK')
