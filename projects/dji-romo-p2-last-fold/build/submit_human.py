"""Queue one archived image-to-video graph on an already running offline ComfyUI."""
import argparse
import json
from pathlib import Path
import shutil
import urllib.request

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shot",choices=("h1","h2","h3","h4"))
    parser.add_argument("--comfy-root",type=Path,required=True)
    parser.add_argument("--port",type=int,default=8188)
    args=parser.parse_args()
    plate=ROOT/"human"/(args.shot+".png")
    graph=json.loads((ROOT/"human/motion-source"/(args.shot+"-workflow.json")).read_text(encoding="utf8"))
    image_name=graph["5"]["inputs"]["image"]
    assert image_name=="last-fold-"+args.shot+".png"
    res=args.comfy_root/"input"/image_name
    if res.exists() and res.read_bytes()!=plate.read_bytes():
        raise FileExistsError(f"{res} already contains a different image")
    shutil.copyfile(plate,res)
    req=urllib.request.Request(f"http://127.0.0.1:{args.port}/prompt",json.dumps({"prompt":graph}).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=15) as response:print(response.read().decode("utf8"))

if __name__=="__main__":main()
