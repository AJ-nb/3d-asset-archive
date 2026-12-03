"""Rebuild the six optically corrected film inserts without overwriting the released encodes."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import zipfile
import cv2
from action_inserts import BASE
import apply_socket_grade
import encode_socket_color

ap=argparse.ArgumentParser();ap.add_argument('--layout',choices=['wide','vertical'],required=True)
ap.add_argument('--scratch',type=Path,default=BASE/'work'/'optical-rebuild')
a=ap.parse_args();layout=a.layout;scratch=a.scratch.resolve();scratch.mkdir(parents=True,exist_ok=True)
receipt=json.loads((BASE/'proof'/f'optical-inputs-{layout}.json').read_text())
archive=BASE/'plates'/receipt['archive']
def hash_file(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert hash_file(archive)==receipt['archive_sha256']
with zipfile.ZipFile(archive) as z:
    assert set(z.namelist())==set(receipt['inputs'])
    for member,details in receipt['inputs'].items():
        raw=z.read(member);assert len(raw)==details['bytes'] and hashlib.sha256(raw).hexdigest()==details['sha256']
        dest=(scratch/member).resolve();dest.relative_to(scratch)
        dest.parent.mkdir(exist_ok=True,parents=True)
        if not dest.is_file() or hash_file(dest)!=details['sha256']:dest.write_bytes(raw)
apply_socket_grade.BASE=scratch
expected={it['file']:it['sha256'] for it in json.loads((BASE/'proof'/'decode-validation.json').read_text())}
base=scratch/'work'/'optical-source';out=scratch/'rebuilt';cv2.setNumThreads(3)
def build(shot):
    apply_socket_grade.schedule(layout,shot,base)
    for proof in (False,True):encode_socket_color.encode(scratch,base,out,layout,shot,proof)
    file=f'{shot}-{layout}.mp4';actual=hash_file(out/file)
    return {'file':file,'reconstructed_sha256':actual,'released_sha256':expected[file],'bit_identical':actual==expected[file]}
with ThreadPoolExecutor(max_workers=3) as pool:
    result=list(pool.map(build,('p2','p4','p5')))
(out/f'reconstruction-{layout}.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2),flush=True)
assert all(row['bit_identical'] for row in result)
