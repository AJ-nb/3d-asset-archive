"""Check both uncropped native film sequences, their motion, sizes and the designed end hold."""
import hashlib
import json
import argparse
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--before-hashes',type=Path,help='Optional SHA256 manifest of the previously approved 864 frames.')
args=parser.parse_args()
before=json.loads(args.before_hashes.read_text(encoding='utf8')) if args.before_hashes else None
cuts=[1,43,85,115,160,193,241,289,331,361,385,433]
result={}
for layout,dimensions in (('wide',(1920,1080)),('vertical',(1080,1920))):
    folder=root/'frames'/layout
    entries=sorted(folder.glob('f_*.jpg'))
    spans={}
    previous=None
    fingerprints=[]
    faults=[]
    plate_change=None
    for n in range(1,433):
        path=folder/f'f_{n:04}.jpg'
        if not path.is_file():
            faults.append(f'Missing {path.name}');continue
        data=path.read_bytes()
        fingerprints.append(hashlib.sha256(data).hexdigest())
        with Image.open(path) as img:
            if img.size!=dimensions or img.format!='JPEG':faults.append(f'Wrong type or native dimensions {path.name}')
            img.draft('RGB',(200,200));img.load()
            sample=img.convert('RGB').resize((120,90),Image.Resampling.BOX)
        section=next(start for start,stop in zip(cuts,cuts[1:]) if start<=n<stop)
        score=spans.setdefault(section,[])
        if n==385 and previous is not None:
            plate_change=sum(ImageStat.Stat(ImageChops.difference(sample,previous)).mean)/3
        if n!=section and previous is not None:
            diff=ImageChops.difference(sample,previous)
            score.append(sum(ImageStat.Stat(diff).mean)/3)
        previous=sample
    if len(entries)!=432:faults.append(f'Found {len(entries)} f_*.jpg files, expected 432')
    if len(set(fingerprints[384:]))!=1:faults.append('Designed end hold is not stable')
    if plate_change is None or plate_change>1:faults.append('Visible discontinuity into the end hold')
    for f,values in spans.items():
        if f<385 and (not values or max(values)<.01):faults.append(f'No visible movement in shot {f}')
    changed={}
    if before:
        allowed=set(range(1,43))|set(range(193,241))|set(range(361,385))
        modified=[f for f,h in enumerate(fingerprints,1) if before[layout].get(f'f_{f:04}.jpg')!=h]
        unexpected=[f for f in modified if f not in allowed]
        if unexpected:faults.append(f'Unrequested historical frames changed: {unexpected}')
        changed={'approved_intervals':[[1,42],[193,240],[361,384]],
            'changed_frames_in_intervals':[sum(low<=f<=high for f in modified) for low,high in ((1,42),(193,240),(361,384))],
            'unaffected_frames_binary_identical':432-len(allowed)-len(unexpected),
            'unexpected_changes':unexpected,'original_hold_binary_identical':all(f<385 for f in modified)}
        if min(changed['changed_frames_in_intervals'])<12:faults.append('Camera revision is missing visible rendered changes')
    result[layout]={'pass':not faults,'frames':len(entries),'native_dimensions':dimensions,'fps':24,'duration_seconds':18,
        'distinct_binary_frames':len(set(fingerprints)),'final_static_range':[385,432],
        'endboard_384_to_385_mean_change_0_to_255':round(plate_change,5) if plate_change is not None else None,
        'shot_pixel_change_mean_0_to_255':{str(k):round(sum(v)/len(v),4) if v else None for k,v in spans.items()},
        'errors':faults}
    if before:result[layout]['camera_revision_check']=changed
result['pass']=all(result[k]['pass'] for k in ('wide','vertical'))
target=root/'film'/'frame-validation.json'
target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
print(json.dumps(result))
if not result['pass']:raise SystemExit(1)
