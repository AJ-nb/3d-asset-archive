"""Recover proof JPEGs from the exact locked movie frames and verify its identity."""
import hashlib
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLATES = ROOT / 'plates'
SAMPLES = {'wide': [8,56,78,131,162,202,250,297,341,366,411,450,473,538],
           'tall': [12,50,114,141,187,211,232,266]}


def verify(fmt):
    movie = PLATES / (fmt + '.mp4')
    manifest = json.loads((PLATES / (fmt+'-capture-manifest.json')).read_text())
    digest = hashlib.sha256(movie.read_bytes()).hexdigest()
    assert digest == manifest['video_sha256']
    probe = subprocess.check_output([
        'ffprobe', '-v','error','-select_streams','v:0','-show_entries',
        'stream=width,height,nb_frames,r_frame_rate,duration,color_range,color_space,color_transfer,color_primaries',
        '-of','json',str(movie)])
    stream = json.loads(probe)['streams'][0]
    assert stream['color_range']=='tv' and all(stream[k]=='bt709' for k in ['color_space','color_transfer','color_primaries'])
    assert stream['r_frame_rate']=='24/1' and int(stream['nb_frames'])==manifest['frames']
    samples = SAMPLES[fmt]
    select = 'select='+'+'.join('eq(n\\,'+str(index)+')' for index in samples)+',scale=iw/2:ih/2'
    with tempfile.TemporaryDirectory(dir=ROOT/'scratch') as scratch:
        subprocess.run(['ffmpeg','-xerror','-v','error','-i',str(movie),'-vf',select,'-fps_mode','vfr',
                        '-q:v','2',str(Path(scratch)/'%03d.jpg')],check=True)
        jpgs=sorted(Path(scratch).glob('*.jpg'))
        assert len(jpgs)==len(samples)
        for source,i in zip(jpgs,samples):
            source.replace(PLATES/f'{fmt}-{i:03d}.jpg')
    return {'movie':movie.name,'file_sha256':digest,'bundle_sha256':manifest['bundle_sha256'],
            'stream':stream,'decoded_to_eof':True,'proof_frame_indices_zero_based':samples}


with ThreadPoolExecutor(max_workers=2) as pool:
    results=list(pool.map(verify,SAMPLES))
subprocess.run([sys.executable,str(Path(__file__).with_name('contact.py'))], check=True)
(PLATES/'final-camera-qa.json').write_text(json.dumps(results,indent=2),encoding='utf8')
print(json.dumps(results,indent=2))

