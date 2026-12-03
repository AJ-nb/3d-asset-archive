"""Verify that the four cut-ready human plates can be rebuilt from the archived lossless pictures."""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np


ROOT=Path(__file__).resolve().parent.parent
SCENES={'h1':(96,False),'h2':(72,False),'h3':(72,True),'h4':(96,True)}


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def rebuild(shot):
    frames,reverse=SCENES[shot]
    plate=ROOT/'human'/(shot+'.png')
    source=ROOT/'human/motion-source'/(shot+'.mkv')
    approved=ROOT/'human/motion'/(shot+'.mp4')
    with tempfile.TemporaryDirectory(prefix='last-fold-rebuild-') as tmp:
        movie=Path(tmp)/(shot+'.mp4')
        command=[sys.executable,str(ROOT/'build/human_finish.py'),str(plate),str(source),str(movie),'--frames',str(frames)]
        if reverse:
            command.append('--reverse')
        subprocess.run(command,check=True)
        report=json.loads(movie.with_suffix('.json').read_text(encoding='utf8'))
        assert report['checked_lossless_full_rgb'] and int(report['decoded']['nb_read_frames'])==frames
        actual=digest(movie)
        expected=digest(approved)
        if actual!=expected:
            raise ValueError(f'{shot}: reconstructed file differs from the approved encoded source')
        return {'frames':frames,'fps':24,'source_pixels_sha256':report['raw_pixel_sha256'],'plate_sha256':digest(plate),'archived_motion_sha256':digest(source),'approved_and_rebuilt_mp4_sha256':actual,'identical_bytes':True}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('shots',nargs='*',help='h1, h2, h3 or h4. Defaults to all four shots.')
    parser.add_argument('--report',type=Path,default=ROOT/'proof/human-reproduction.json')
    args=parser.parse_args()
    shots=args.shots or list(SCENES)
    if set(shots)-set(SCENES):
        parser.error('Unknown shot ID')
    result={shot:rebuild(shot) for shot in shots}
    environment={'python':sys.version.split()[0],'opencv':cv2.__version__,'numpy':np.__version__,'ffmpeg':subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0]}
    output={'method':'Rebuild from each 1536x1024 source plate and archived 576x384 FFV1 sequence. Decode all native RGB samples and compare the rebuilt H.264 stream byte for byte.','tested_environment':environment,'shots':result}
    args.report.write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    main()
