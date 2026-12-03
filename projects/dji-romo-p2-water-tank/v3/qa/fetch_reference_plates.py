"""Download the two DJI plates into a local reference cache for the projection check."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request

QA = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path,help='Private reference cache outside the published archive')
    args=parser.parse_args()
    records=json.loads((QA/'reference_manifest.json').read_text(encoding='utf8'))['views']
    measurements=json.loads((QA/'revision/geometry-fit.json').read_text(encoding='utf8'))['views']
    args.cache.mkdir(parents=True,exist_ok=True)
    for record in records:
        item=measurements.get(record['view'])
        if item is None:continue
        path=args.cache/item['reference_source']
        if path.exists():
            binary=path.read_bytes()
        else:
            req=urllib.request.Request(record['source'],headers={'User-Agent':'Mozilla/5.0'})
            with urllib.request.urlopen(req,timeout=45) as resp:binary=resp.read()
        if hashlib.sha256(binary).hexdigest()!=item['reference_sha256']:
            raise ValueError(f'{path.name} has different content from the measured reference')
        if not path.exists():path.write_bytes(binary)
        print(f'Verified {path.name} ({len(binary)} bytes)')

if __name__=='__main__':main()
