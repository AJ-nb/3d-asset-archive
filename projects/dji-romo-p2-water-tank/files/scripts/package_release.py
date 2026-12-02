"""Build a portable project ZIP and verify its contents. Invoke after the masters are frozen."""
import argparse
import hashlib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256(source):
    digest = hashlib.sha256()
    while chunk := source.read(2**20):
        digest.update(chunk)
    return digest.hexdigest()


def members():
    for p in sorted(ROOT.rglob('*')):
        if not p.is_file() or any(x in ('__pycache__','.git','node_modules') for x in p.parts):
            continue
        if p.name in ('SHA256SUMS.txt', '.DS_Store', 'Thumbs.db') or p.suffix in ('.blend1','.tmp','.pyc'):
            continue
        yield p


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=ROOT.parent/'DJI-ROMO-P2-Water-Tank-CG.zip')
    args = parser.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(ROOT):
        raise ValueError('Place the archive outside the project directory.')
    output.parent.mkdir(parents=True,exist_ok=True)
    stage = output.with_suffix('.partial')
    sums = {}
    with zipfile.ZipFile(stage,'w',compresslevel=4,allowZip64=True) as bundle:
        for item in members():
            key = item.relative_to(ROOT).as_posix()
            with item.open('rb') as file:
                sums[key] = sha256(file)
            # Media and compressed Blender files may be read without an additional inflate step.
            method = zipfile.ZIP_STORED if item.suffix.lower() in ('.jpg','.png','.webp','.blend','.mp4','.pdf','.exr') else zipfile.ZIP_DEFLATED
            bundle.write(item,key,compress_type=method)
        manifest = ''.join(digest+'  '+name+'\n' for name,digest in sums.items())
        bundle.writestr('SHA256SUMS.txt',manifest,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(stage) as bundle:
        if len(bundle.namelist()) != len(sums)+1:
            raise ValueError('Archive member count changed during packaging.')
        for name,digest in sums.items():
            with bundle.open(name) as file:
                if sha256(file) != digest:
                    raise ValueError('Archive member mismatch: '+name)
        if bundle.read('SHA256SUMS.txt').decode('utf-8') != manifest:
            raise ValueError('Archive manifest mismatch.')
    stage.replace(output)
    with output.open('rb') as file:
        archive_hash = sha256(file)
    print(f'{output}: {len(sums)} payload files; {output.stat().st_size:,} bytes; SHA-256 {archive_hash}')


if __name__=='__main__':
    main()
