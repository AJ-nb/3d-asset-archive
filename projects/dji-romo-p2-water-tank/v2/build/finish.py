"""Finish ROMO P2. python finish.py --previs, --final, --audio or --test-encoders."""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
FPS=24
FULL_FRAMES=432
JPEG_TO_VIDEO="scale=iw:ih:in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1,format=yuv420p"
CUES=[
    (.40,1.90,"净，自有章法"),
    (2.12,3.30,"双目感知"),
    (3.75,7.75,"123° 拖布外摆，贴近柜边"),
    (8.30,10.96,"透明水箱基站"),
    (11.60,14.34,"自动回仓")]
SHORT_CUES=[(.16,4.30,"123° 外摆，贴边而行")]


def run(args, **kwargs):
    return subprocess.run([str(x) for x in args],check=True,**kwargs)


def ff(name):
    result=shutil.which(name)
    if not result:
        raise SystemExit(f"{name} must be on PATH")
    return result


def bootstrap():
    try:
        import numpy
        from PIL import Image
    except ImportError:
        bundled=(Path.home()/".cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe")
        if bundled.is_file() and not os.environ.get("ROMO_BUNDLED_PY"):
            env={**os.environ,"ROMO_BUNDLED_PY":"1"}
            raise SystemExit(subprocess.call([str(bundled),__file__,*sys.argv[1:]],env=env))
        raise SystemExit("Use a Python environment with numpy and Pillow installed.")


def dump(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def codec(which, quality=17):
    if which=="nvenc":
        return ["-c:v","h264_nvenc","-preset","p5","-rc","vbr","-cq",str(quality),"-b:v","0"]
    return ["-c:v","libx264","-preset","fast","-crf",str(quality),"-threads","5"]


def test_encoders(ffmpeg):
    results={}
    for label in ("software","nvenc"):
        args=[ffmpeg,"-nostdin","-hide_banner","-loglevel","error","-f","lavfi","-i",
              "color=c=black:size=320x240:rate=24","-frames:v","4",*codec(label),
              "-pix_fmt","yuv420p","-f","null","-"]
        proc=subprocess.run(args,capture_output=True,text=True,encoding="utf-8",errors="replace")
        results[label]={"pass":proc.returncode==0,"detail":proc.stderr.strip()[-450:]}
    return results


def stamp(t):
    cs=round(100*t)
    return f"{cs//360000}:{cs//6000%60:02d}:{cs//100%60:02d}.{cs%100:02d}"


def endboard_layout(w,h):
    if h>w:
        return [
            ("Model","DJI ROMO P2","Arial",.080,.049,.094*w,True,.00),
            ("Benefit","让边角也干净","Microsoft YaHei",.083,.109,.047*w,False,.15),
            ("Action","探索水箱版  →","Microsoft YaHei",.573,.108,.052*w,True,.24)]
    return [
        ("Model","DJI ROMO P2","Arial",.067,.107,.098*h,True,.00),
        ("Benefit","让边角也干净","Microsoft YaHei",.070,.232,.050*h,False,.15),
        ("Action","探索水箱版  →","Microsoft YaHei",.070,.323,.048*h,True,.25)]


def titles(root,name,w,h,short=False):
    # Modest shadow + outline keeps text legible against changing white/dark materials.
    # Move by a few pixels, with lateral and lower safe margins in actual output pixels.
    vertical=h>w
    size=round((w*.056 if vertical else h*.055))
    x=round(w*(.085 if vertical else .072))
    y=round(h*(.817 if vertical else .866))
    head=f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,Microsoft YaHei,{size},&H00F4F5F0,&H00F4F5F0,&H75302921,&H95302921,-1,0,0,0,100,100,{max(0,round(size*.015))},0,1,{max(1,round(size*.035))},{max(1,round(size*.045))},1,0,0,0,1
"""
    layout=endboard_layout(w,h)
    for style,_,font,_,_,font_size,bold,_ in layout:
        fill="&H00FAFAF6" if style!="Benefit" else "&H00E4E9DF"
        head+=f"Style: {style},{font},{round(font_size)},{fill},{fill},&H950E1712,&H98121D16,{-1 if bold else 0},0,0,0,100,100,0,0,1,{max(.5,font_size*.012):.2f},{max(.75,font_size*.015):.2f},7,0,0,0,1\n"
    head+="[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    slash=chr(92)
    explanatory=SHORT_CUES if short else CUES
    if name=="animatic":
        explanatory=CUES+[(15.20,16.44,"给边角，一次净扫"),(16.50,17.97,"DJI ROMO P2   探索水箱版")]
    for begin,end,line in explanatory:
        rise=round(h*.009)
        fx=f"{{{slash}move({x},{y+rise},{x},{y},0,180){slash}fad(85,85)}}"
        head+=f"Dialogue: 0,{stamp(begin)},{stamp(end)},Main,,0,0,0,,{fx}{line}\n"
    begin,end=(4.50,6.0) if short else (15.17,18.0)
    for style,line,_,xf,yf,_,_,delay in ([] if name=="animatic" else layout):
        x,y=round(w*xf),round(h*yf)
        rise=max(2,round(h*.006))
        fx=f"{{{slash}move({x},{y+rise},{x},{y},0,190){slash}fad(85,0)}}"
        head+=f"Dialogue: 1,{stamp(begin+delay)},{stamp(end)},{style},,0,0,0,,{fx}{line}\n"
    dest=root/"edit"/(name+".ass")
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(head,encoding="utf-8-sig")
    return "ass=edit/"+name+".ass"


def colors():
    return ["-pix_fmt","yuv420p","-colorspace","bt709","-color_primaries","bt709",
            "-color_trc","bt709","-color_range","tv","-bsf:v",
            "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0"]


def mux_options(enc,duration):
    return [*codec(enc),*colors(),"-c:a","aac","-b:a","256k","-ar","48000","-ac","2",
            "-t",str(duration),"-movflags","+faststart"]


def validate_movie(movie,expected_frames,w,h):
    raw=run([ff("ffprobe"),"-v","error","-show_streams","-show_format","-of","json",movie],
            capture_output=True,encoding="utf-8")
    streams=json.loads(raw.stdout)
    video=next(s for s in streams["streams"] if s["codec_type"]=="video")
    audio=next(s for s in streams["streams"] if s["codec_type"]=="audio")
    got=(video["codec_name"],video["pix_fmt"],int(video["nb_frames"]),video["r_frame_rate"],
         video["width"],video["height"],audio["codec_name"],audio["sample_rate"],audio["channels"])
    assert got==("h264","yuv420p",expected_frames,"24/1",w,h,"aac","48000",2), (movie,got)
    for field in ("color_space","color_transfer","color_primaries"):
        assert video[field]=="bt709",(field,video.get(field))
    for stream in [video,audio]:
        assert abs(float(stream["duration"])-expected_frames/FPS)<.03,stream
    return {"file":str(movie.name),"frames":expected_frames,"seconds":expected_frames/FPS,
            "size":[w,h],"video":"H.264 yuv420p BT.709 limited","audio":"AAC stereo 48000 Hz"}


def premix(root,ffmpeg,rebuild=False):
    from soundtrack import build
    directory=root/"audio"
    names=["mix.wav","music.wav","foley.wav","ambience.wav","mix-report.json"]
    if rebuild or not all((directory/n).exists() for n in names):
        dump(directory/"mix-report.json",build(directory,ffmpeg))
    return directory/"mix.wav"


def stage_dest(path):
    path.parent.mkdir(parents=True,exist_ok=True)
    return path.with_name(path.stem+".rendering.mp4")


def board(root,ffmpeg,enc):
    from PIL import Image
    mix=premix(root,ffmpeg)
    folder=root/"previs"/"wide"
    holds=[(1,1),(25,46),(49,64),(85,87),(101,118),(121,123),(151,170),
           (182,192),(193,194),(226,244),(271,273),(315,349),(351,391)]
    dest=root/"previs"/"animatic.mp4"
    temp=stage_dest(dest)
    frames={}
    for _,number in holds:
        with Image.open(folder/f"f_{number:04}.jpg") as src:
            W,H=src.size
            W,H=W-W%2,H-H%2
            frames[number]=src.crop((0,0,W,H)).convert("RGB").tobytes()
    filters="scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"+titles(root,"animatic",W,H)
    args=[ffmpeg,"-y","-hide_banner","-loglevel","error","-f","rawvideo","-pixel_format",
          "rgb24","-video_size",f"{W}x{H}","-framerate","24","-i","pipe:0","-i",str(mix),
          "-map","0:v:0","-map","1:a:0","-vf",filters,*mux_options(enc,18),str(temp)]
    with subprocess.Popen(args,stdin=subprocess.PIPE,cwd=root) as process:
        for index,(first,number) in enumerate(holds):
            last=holds[index+1][0]-1 if index+1<len(holds) else FULL_FRAMES
            for _ in range(first,last+1):
                process.stdin.write(frames[number])
        process.stdin.close()
        if process.wait():
            raise RuntimeError("Encoding the storyboard failed")
    report=validate_movie(temp,FULL_FRAMES,W,H)
    temp.replace(dest)
    report["file"]=dest.name
    dump(dest.parent/"validation.json",report)


def sequence(root,layout):
    from PIL import Image
    folder=root/"frames"/layout
    placeholders=[folder/f"f_{n:04}.jpg" for n in range(1,FULL_FRAMES+1)]
    missing=[p.name for p in placeholders if not p.is_file() or p.stat().st_size==0]
    if missing:
        raise SystemExit(f"{layout} lacks {len(missing)} required frames (first: {missing[:5]}).")
    size=None
    for p in placeholders:
        with Image.open(p) as img:
            if size is None:
                size=img.size
            if img.size!=size or img.format!="JPEG":
                raise ValueError(f"Size/format changed at {p}")
    w,h=size
    if any(z%2 for z in size) or ((layout=="wide") != (w>h)):
        raise ValueError(f"Expected an even-sized native {layout} image, got {size}")
    return folder/"f_%04d.jpg",size


def render_full(root,enc,seq,size,layout,mix,clean=False):
    w,h=size
    name="ROMO-P2-"+layout+("-clean" if clean else "")
    dest=root/"deliverables"/(name+".mp4")
    temp=stage_dest(dest)
    chain=JPEG_TO_VIDEO
    if not clean:
        chain+=","+titles(root,layout,w,h)
    args=[ff("ffmpeg"),"-y","-nostdin","-hide_banner","-loglevel","error","-xerror","-framerate","24",
          "-start_number","1","-i",seq,"-i",mix,"-map","0:v","-map","1:a","-vf",chain,
          *mux_options(enc,18),temp]
    run(args,cwd=root)
    report=validate_movie(temp,FULL_FRAMES,w,h)
    temp.replace(dest)
    report["file"]=dest.name
    return dest,report


def feature(root,enc,frames,size,mix):
    w,h=size
    dest=root/"deliverables"/"ROMO-P2-feature-6s.mp4"
    temp=stage_dest(dest)
    ass=titles(root,"feature",w,h,short=True)
    vf=(f"[0:v]trim=end_frame=108,setpts=PTS-STARTPTS[cut1];"
        f"[1:v]trim=end_frame=36,setpts=PTS-STARTPTS[cut2];"
        f"[cut1][cut2]concat=n=2:v=1:a=0,{JPEG_TO_VIDEO},{ass}[v];"
        "[2:a]asplit=2[aa][ab];[aa]atrim=start=3.5:end=8,asetpts=PTS-STARTPTS,"
        "afade=t=in:d=0.018,afade=t=out:st=4.482:d=0.018[a1];"
        "[ab]atrim=start=16.5:end=18,asetpts=PTS-STARTPTS,afade=t=in:d=0.018[a2];"
        "[a1][a2]concat=n=2:v=0:a=1[a]")
    run([ff("ffmpeg"),"-y","-nostdin","-hide_banner","-loglevel","error","-xerror",
         "-framerate","24","-start_number","85","-i",frames,"-framerate","24","-start_number","397","-i",frames,
         "-i",mix,"-filter_complex",vf,"-map","[v]","-map","[a]",*mux_options(enc,6),temp],cwd=root)
    report=validate_movie(temp,144,w,h)
    temp.replace(dest)
    report["file"]=dest.name
    return report


def final(root,ffmpeg,enc,wide_only,retitle=False):
    layouts=["wide"] if wide_only else ["wide","vertical"]
    seq={layout:sequence(root,layout) for layout in layouts}
    mix=premix(root,ffmpeg)
    wide,size=seq["wide"]
    def clean_report(layout,frames,dims):
        if retitle:
            return validate_movie(root/"deliverables"/f"ROMO-P2-{layout}-clean.mp4",FULL_FRAMES,*dims)
        return render_full(root,enc,frames,dims,layout,mix,clean=True)[1]
    report=clean_report("wide",wide,size)
    reports=[report]
    for layout,(frames,dims) in seq.items():
        reports.append(render_full(root,enc,frames,dims,layout,mix)[1])
        if layout=="vertical":
            reports.append(clean_report(layout,frames,dims))
    reports.append(feature(root,enc,wide,size,mix))
    dump(root/"deliverables"/"validation.json",{"encoder":enc,"sources":layouts,"exports":reports})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--audio",action="store_true")
    parser.add_argument("--previs",action="store_true")
    parser.add_argument("--final",action="store_true")
    parser.add_argument("--retitle",action="store_true",help="Rebuild only the three titled versions from native CG frames.")
    parser.add_argument("--test-encoders",action="store_true")
    parser.add_argument("--wide-only",action="store_true",help="Explicitly omit the native vertical ad.")
    parser.add_argument("--encoder",choices=["software","nvenc","auto"],default="software")
    args=parser.parse_args()
    if not any([args.audio,args.previs,args.final,args.retitle,args.test_encoders]):
        parser.error("Choose --previs, --final, --audio or --test-encoders.")
    bootstrap()
    root=args.root.resolve()
    ffmpeg=ff("ffmpeg")
    enc=args.encoder
    if args.test_encoders or enc!="software":
        tests=test_encoders(ffmpeg)
        if args.test_encoders:
            dump(root/"edit"/"encoder-tests.json",tests)
            print(json.dumps(tests,indent=2))
        if enc=="auto":
            enc="nvenc" if tests["nvenc"]["pass"] else "software"
        if not tests[enc]["pass"]:
            raise SystemExit(f"{enc} encoder did not pass: {tests[enc]}")
    if args.audio:
        premix(root,ffmpeg,rebuild=True)
    if args.previs:
        board(root,ffmpeg,enc)
    if args.final or args.retitle:
        final(root,ffmpeg,enc,args.wide_only,retitle=args.retitle)


if __name__=="__main__":
    main()
