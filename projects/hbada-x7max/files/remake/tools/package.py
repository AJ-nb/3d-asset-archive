"""Write the complete local film release and re-read every archived entry."""
from pathlib import Path
from zipfile import ZipFile,ZIP_STORED,ZIP_DEFLATED
import hashlib
import json
import re
from urllib.parse import unquote

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT.parent
OUT=ROOT/'X7-Night-Shift.zip'
TEMP=ROOT/'X7-Night-Shift.building'
entries={}
def put(path,name=None):
    if not path.is_file():raise FileNotFoundError(path)
    entries[name or path.relative_to(BASE).as_posix()]=path
def tree(folder,suffixes=None,skip=()):
    for f in sorted(folder.rglob('*')):
        if not f.is_file() or any(x in {'__pycache__','.cache','node_modules','tmp','scratch'} for x in f.parts):continue
        if f.suffix.lower() in {'.pyc','.tmp','.log'} or f.name in skip:continue
        if suffixes and f.suffix.lower() not in suffixes:continue
        put(f)

for f in ('index.html','README.md','X7-Night-Shift.html'):put(ROOT/f)
for group in ('camera','design','sound','film','experience','stills','tools','verify','evidence'):
    tree(ROOT/group,skip={'release-check.json'})
for f in ('tracking-wide.json','tracking-tall.json','tall-hero-frame-bounds.json','wide-capture-manifest.json','tall-capture-manifest.json','final-camera-qa.json','wide.mp4','tall.mp4','wide-proof.jpg','tall-proof.jpg'):
    put(ROOT/'plates'/f)
for f in ('X7-Max.glb','X7-Max.html','compare.html','model.mjs','rig.mjs','caster-rig.mjs','weave.mjs','finish.mjs','slice-core.mjs','scripts/validate.mjs','scripts/export-sections.py','reference_manifest.json','package-lock.json','THREE-LICENSE.txt'):
    put(BASE/f)
tree(BASE/'modules')
tree(BASE/'assets/textures')
for f in ('sections-svg-1mm.zip','sections-1mm.bin.gz','section-index.csv','section-samples.svg','validation.json','rear-neutral-sections.json','appearance.jpg','rear-comparison.jpg','side-regression.jpg'):
    put(BASE/'evidence'/f)
def encoded(s):return s.encode('utf-8')
config=json.loads((BASE/'package.json').read_text('utf-8'))
config['scripts']={'build':'node remake/experience/build.mjs','camera':'node remake/camera/capture.mjs movie wide tall','qa':'node remake/tools/check-experience.mjs --film','validate':'node scripts/validate.mjs'}
entries['package.json']=encoded(json.dumps(config,ensure_ascii=False,indent=2)+'\n')
entries['index.html']=encoded('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=remake/index.html"><title>黑白调 X7 Max</title><p><a href="remake/index.html">打开广告放映室</a></p></html>')
entries['打开说明.md']=encoded('# 黑白调 X7 Max · 把工位切到主场\n\n[播放广告](remake/index.html) · [亲手操作](remake/X7-Night-Shift.html) · [完整交付与复现说明](remake/README.md)\n')
for f in ('film/wide.mp4','film/tall.mp4','film/wide-clean.mp4','film/tall-clean.mp4','verify/final-audit.json','evidence/cinema-check.json','evidence/interaction-check.json','evidence/pointer-check.json','stills/motion-preview.webp','sound/声音交付.md','design/layers/wide-graphics.mkv','design/layers/tall-graphics.mkv'):
    assert 'remake/'+f in entries,f
for name in ('remake/README.md','remake/index.html','remake/design/README.md','remake/sound/声音交付.md'):
    file=entries[name];raw=file.read_text('utf-8')
    for ref in (re.findall(r'\[[^\]]*\]\(([^)]+)\)',raw) if name.endswith('md') else re.findall(r'href="([^"]+)"',raw)):
        if not ref or ref.startswith(('http','#','mailto:')):continue
        target=(file.parent/unquote(ref)).resolve()
        assert target.exists(),(name,ref)
        if target.is_file():assert target.relative_to(BASE).as_posix() in entries,(name,ref,'not archived')
def sha(raw):return hashlib.sha256(raw).hexdigest()
locked=sha((ROOT/'camera/locked-film.js').read_bytes())
audit=json.loads((ROOT/'verify/final-audit.json').read_text('utf-8'))
assert not audit['failures'],audit['failures']
for fmt in ('wide','tall'):
    capture=json.loads((ROOT/f'plates/{fmt}-capture-manifest.json').read_text('utf-8'))
    assert capture['bundle_sha256']==locked
    assert sha((ROOT/'plates'/capture['plate']).read_bytes())==capture['video_sha256']
    for cut in (fmt,fmt+'-clean'):
        assert sha((ROOT/f'film/{cut}.mp4').read_bytes())==audit[cut]['sha256']
manifest={}
with ZipFile(TEMP,'w',allowZip64=True) as z:
    for name,value in sorted(entries.items()):
        data=value if isinstance(value,bytes) else value.read_bytes()
        manifest[name]=sha(data)
        kind=Path(name).suffix.lower()
        z.writestr(name,data,compress_type=ZIP_STORED if kind in {'.webp','.jpg','.png','.mp4','.mkv','.zip','.npz','.gz'} else ZIP_DEFLATED,compresslevel=6)
    z.writestr('SHA256SUMS.txt',''.join(f'{v}  {k}\n' for k,v in manifest.items()),compress_type=ZIP_DEFLATED)
with ZipFile(TEMP) as z:
    assert set(z.namelist())==set(manifest)|{'SHA256SUMS.txt'}
    for path,digest in manifest.items():assert sha(z.read(path))==digest,path
TEMP.replace(OUT)
with OUT.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
report={'archive':OUT.name,'files':len(manifest)+1,'bytes':OUT.stat().st_size,'sha256':digest,'decodedEntryDigests':len(manifest),'result':'all matched'}
(ROOT/'evidence/release-check.json').write_text(json.dumps(report,indent=2)+'\n','utf-8')
print(report)
