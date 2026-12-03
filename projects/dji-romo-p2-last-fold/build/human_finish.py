"""Reconstruct a 24p film shot at the approved plate size from local I2V motion."""
import argparse
import hashlib
import json
import math
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np

def frame(path):
    obj=cv2.imdecode(np.fromfile(path,dtype=np.uint8),cv2.IMREAD_COLOR)
    if obj is None: raise OSError(str(path))
    return obj

def comp(plate, first, low, current_index, use_flow, transfer_texture=False):
    h,w=plate.shape[:2]
    gh,gw=low.shape[:2]
    current_gray=cv2.cvtColor(low,cv2.COLOR_BGR2GRAY)
    first_gray=cv2.cvtColor(first,cv2.COLOR_BGR2GRAY)
    flow=use_flow.calc(current_gray,first_gray,None)
    iy,ix=np.mgrid[:gh,:gw].astype(np.float32)
    lmapx=np.ascontiguousarray(ix+flow[...,0])
    lmapy=np.ascontiguousarray(iy+flow[...,1])
    first_warp=cv2.remap(first,lmapx,lmapy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT101)
    score=cv2.absdiff(first_warp,low).mean(2).astype(np.float32)
    score=cv2.GaussianBlur(score,(0,0),1.7)
    # Motion estimation is more stable in textured areas. Treat large
    # residuals as revealed surfaces and retain the generated plate there.
    coverage=np.clip((score-6.5)/27.0,0,1)
    coverage=coverage*coverage*(3-2*coverage)
    dx=cv2.resize(flow[...,0],(w,h),interpolation=cv2.INTER_LINEAR)*(w/gw)
    dy=cv2.resize(flow[...,1],(w,h),interpolation=cv2.INTER_LINEAR)*(h/gh)
    yy,xx=np.mgrid[:h,:w].astype(np.float32)
    plate_warp=cv2.remap(plate,xx+dx,yy+dy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT101)
    model=cv2.resize(low,(w,h),interpolation=cv2.INTER_LANCZOS4)
    fraction=cv2.resize(coverage,(w,h),interpolation=cv2.INTER_LINEAR)[...,None]
    film=plate_warp+(model.astype(np.float32)-plate_warp)*fraction
    if transfer_texture:
        # When the paper drops, the gray floor behind its upper rim is revealed.
        # Take color and large forms from the current frame; reuse only fine
        # plate texture where the source and target agree after registration.
        detail=plate_warp.astype(np.float32)-cv2.GaussianBlur(plate_warp,(0,0),1.8).astype(np.float32)
        textured=model.astype(np.float32)+np.clip(detail,-24,24)*(.86*(1-fraction))
        blend=min(1.0,current_index/5)
        film=film*(1-blend)+textured*blend
    return np.clip(film+.5,0,255).astype(np.uint8)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("plate",type=Path);p.add_argument("seq",type=Path)
    p.add_argument("dest",type=Path);p.add_argument("--frames",type=int,required=True)
    p.add_argument("--reverse",action="store_true")
    a=p.parse_args()
    cv2.setNumThreads(2)
    temp=None
    if a.seq.is_file():
        temp=tempfile.TemporaryDirectory(prefix="last-fold-frames-")
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-i",str(a.seq),"-pix_fmt","rgb24",str(Path(temp.name)/"frame_%05d.png")],check=True)
        files=sorted(Path(temp.name).glob("*.png"))
    else:
        files=sorted(a.seq.glob("*.png"))
    if len(files)<5: raise ValueError(f"Only {len(files)} frames rendered")
    plate=frame(a.plate); first=frame(files[0])
    out_h,out_w=plate.shape[:2]
    use_flow=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    use_flow.setFinestScale(0)
    a.dest.parent.mkdir(parents=True,exist_ok=True)
    command=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{out_w}x{out_h}","-r","24","-i","pipe:0","-an","-vf","scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p","-c:v","libx264","-preset","veryfast","-crf","16","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-movflags","+faststart",str(a.dest)]
    samples=np.linspace(len(files)-1 if a.reverse else 0,0 if a.reverse else len(files)-1,a.frames)
    if not a.reverse and a.plate.stem=="h2" and len(files)==73 and a.frames==72:
        # Approach the stain, check the movement while the rim is still raised,
        # then draw the paper slightly back. The rest of the take lowers too far.
        samples=np.interp(np.arange(72),[0,10,25,36,46,59,71],[0,5,19.5,24.4,25,23.5,21])
    if a.reverse and a.plate.stem=="h4" and len(files)==73 and a.frames==96:
        # Boat hull meets the page at global 00:00:42:01. The hand then opens.
        samples=np.interp(np.arange(96),[0,49,65,76,95],[72,38,10,3,0])
    cache={}
    proc=subprocess.Popen(command,stdin=subprocess.PIPE)
    boards=[]
    metrics=[]
    last=None
    for k,s in enumerate(samples):
        i,j=int(math.floor(s)),min(len(files)-1,int(math.floor(s))+1)
        for q in {i,j}:
            if q not in cache:
                cache[q]=plate if q==0 else comp(plate,first,frame(files[q]),q,use_flow,a.plate.stem=="h2")
        f=cv2.addWeighted(cache[i],1-(s-i),cache[j],s-i,0)
        if k in set(np.linspace(0,len(samples)-1,7,dtype=int)):
            tile=cv2.resize(f,(252,168),interpolation=cv2.INTER_AREA)
            cv2.putText(tile,str(k),(8,157),cv2.FONT_HERSHEY_SIMPLEX,.45,(255,255,255),1,cv2.LINE_AA)
            boards.append(tile)
        reduced=cv2.resize(f,(192,128),interpolation=cv2.INTER_AREA)
        if last is not None: metrics.append(round(float(cv2.absdiff(last,reduced).mean()),3))
        last=reduced
        proc.stdin.write(f.tobytes())
        cache={q:v for q,v in cache.items() if q in {i,j}}
    proc.stdin.close()
    if proc.wait()!=0:raise RuntimeError("ffmpeg encoding failed")
    pad=np.zeros_like(boards[0]); boards.append(pad)
    cv2.imwrite(str(a.dest.with_suffix(".jpg")),np.vstack([np.hstack(boards[:4]),np.hstack(boards[4:])]))
    report={"raw_frames":len(files),"raw_wh":list(first.shape[1::-1]),"out_wh":[out_w,out_h],"fps":24,"frames":a.frames,"reverse":a.reverse,"max_adjacent_192_mae":max(metrics),"median_adjacent_192_mae":float(np.median(metrics))}
    assets=a.plate.parent/"motion-source"
    work=assets/(a.plate.stem+"-workflow.json")
    source=assets/(a.plate.stem+".mkv")
    if work.is_file() and source.is_file():
        graph=json.loads(work.read_text(encoding="utf8"))
        rawsha=subprocess.check_output(["ffmpeg","-loglevel","error","-i",str(source),"-pix_fmt","rgb24","-f","hash","-hash","SHA256","-"],text=True).strip().split("=")[1]
        decoded=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_frames","-show_entries","stream=width,height,r_frame_rate,nb_read_frames,duration","-of","json",str(a.dest)],text=True))["streams"][0]
        assert int(decoded["nb_read_frames"])==a.frames and decoded["r_frame_rate"]=="24/1"
        report.update({"motion_model":"MiniMax H3 FL2VA (local native ComfyUI)","seed":graph["9"]["inputs"]["noise_seed"],"sampling_steps":graph["10"]["inputs"]["steps"],"raw_pixel_sha256":rawsha,"source_anchor":"end" if a.reverse else "start","decoded":decoded})
        for key,path in (("source_plate_sha256",a.plate),("motion_source_sha256",source),("output_sha256",a.dest)):
            with path.open("rb") as stream:report[key]=hashlib.file_digest(stream,"sha256").hexdigest()
        # Match every actual RGB pixel from the source sequence to the FFV1 archive.
        all_pixels=hashlib.sha256()
        for file in files:all_pixels.update(cv2.cvtColor(frame(file),cv2.COLOR_BGR2RGB).tobytes())
        report["checked_lossless_full_rgb"]=all_pixels.hexdigest()==rawsha
        assert report["checked_lossless_full_rgb"]
    a.dest.with_suffix(".json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    if temp is not None:temp.cleanup()
if __name__=="__main__":main()
