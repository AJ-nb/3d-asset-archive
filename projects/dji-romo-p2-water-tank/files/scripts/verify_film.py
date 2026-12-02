"""Production QA: decode outputs end-to-end, compare to native CG frames and the audio master."""
import argparse
import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path
import finish

SHOTS=[(1,42,"外壳透光"),(43,84,"套装揭示"),(85,114,"接近柜边"),(115,159,"拖布沿边"),
       (160,192,"擦过的边缘"),(193,240,"前部感知窗"),(241,288,"收拢颗粒"),
       (289,330,"后退回仓"),(331,360,"清洗盘示意"),(361,384,"主视觉光线"),(385,432,"片尾定格")]
SAMPLES=[(23,"外壳透光"),(64,"套装揭示"),(95,"接近柜边"),(132,"拖布沿边"),
         (177,"清洁轨迹"),(213,"前部感知窗"),(263,"收拢颗粒"),(308,"后退回仓"),
         (345,"四路冲洗"),(412,"片尾主视觉")]


def ff_read(args):
    return subprocess.run([finish.ff("ffmpeg"),"-nostdin","-v","error","-xerror",*map(str,args)],
                          capture_output=True,check=True).stdout


def decode_rgb(path,dims,selected=None):
    import numpy as np
    w,h=dims
    vf=f"scale={w}:{h}:flags=area"
    if selected:
        pick="+".join(f"eq(n\\,{n-1})" for n in selected)
        vf=f"select={pick},"+vf
    data=ff_read(["-i",path,"-map","0:v","-an","-vf",vf,"-fps_mode","passthrough",
                  "-threads","2","-pix_fmt","rgb24","-f","rawvideo","-"])
    return np.frombuffer(data,dtype=np.uint8).reshape(-1,h,w,3)


def longest_run(mask,offset=1):
    start=0
    best=None
    for i,on in enumerate([*mask, False]):
        if on:
            continue
        if i>start and (best is None or i-start>best[1]-best[0]+1):
            best=(offset+start,offset+i-1)
        start=i+1
    return list(best) if best else []


def native(root,layout):
    import numpy as np
    from PIL import Image
    size=(192,108) if layout=="wide" else (108,192)
    folder=root/"frames"/layout
    digest=hashlib.sha256()
    samples=[]
    identifiers=[]
    dims=None
    for frame in range(1,433):
        src=folder/f"f_{frame:04}.jpg"
        data=src.read_bytes()
        filehash=hashlib.sha256(data).digest()
        digest.update(filehash)
        identifiers.append(filehash)
        with Image.open(io.BytesIO(data)) as im:
            assert im.format=="JPEG" and (dims is None or dims==im.size),src
            dims=im.size
            im.draft("RGB",(size[0]*2,size[1]*2))
            samples.append(np.asarray(im.convert("RGB").resize(size,Image.Resampling.BOX)))
    rgb=np.array(samples)
    luma=np.einsum("...c,c->...",rgb,[.2126,.7152,.0722],dtype=np.float32,casting="unsafe")
    means=luma.mean(axis=(1,2))
    q995=np.percentile(luma,99.5,axis=(1,2))
    q005=np.percentile(luma,.5,axis=(1,2))
    black=np.flatnonzero((means<8)&(q995<28))+1
    flat=np.flatnonzero(q995-q005<5)+1
    delta=np.abs(np.diff(luma,axis=0))
    mean=delta.mean(axis=(1,2))
    top=np.percentile(delta,99,axis=(1,2))
    unexpected=[]; candidates=[]; transitions=[]
    for begin,end,label in SHOTS:
        segment=mean[begin-1:end-1]
        local_top=top[begin-1:end-1]
        exact=[identifiers[i]==identifiers[i-1] for i in range(begin,end)]
        longest_exact=longest_run(exact,begin+1)
        quiet=longest_run(local_top<1.25,begin+1)
        field={"frames":[begin,end],"shot":label,"median_adjacent_luma_mae":round(float(np.median(segment)),3),
               "max_adjacent_luma_mae":round(float(max(segment)),3),"p99_change_median":round(float(np.median(local_top)),3),
               "longest_exact_duplicate_interval":longest_exact,"longest_near_static_interval":quiet}
        if begin>1:
            field["cut_luma_mae"]=round(float(mean[begin-2]),2)
        if begin<385:
            if longest_exact and longest_exact[1]-longest_exact[0]+1>=5:
                unexpected.append({"kind":"identical frames inside a moving shot","frames":longest_exact})
            if quiet and quiet[1]-quiet[0]+1>=18:
                candidates.append({"kind":"low visual change for at least 0.75 s","frames":quiet})
            # Use only neighbours in this shot so an intended editorial cut does not flag.
            for i,d in enumerate(segment):
                context=np.concatenate((segment[max(0,i-3):i],segment[i+1:i+4]))
                if len(context)>=2 and d>max(6.,8*float(np.median(context))):
                    candidates.append({"kind":"large within-shot change","frame":begin+i+1,"mae":round(float(d),2)})
        transitions.append(field)
    frozen_ok=len(set(identifiers[384:]))==1
    if not frozen_ok: candidates.append({"kind":"planned final still has differences","frames":[385,432]})
    info={"layout":layout,"native_pixels":dims,"sequence_sha256_of_ordered_frame_hashes":digest.hexdigest(),
          "frames":432,"black_frames":black.tolist(),"flat_frames":flat.tolist(),
          "mean_luma_range_0_to_255":[round(float(means.min()),2),round(float(means.max()),2)],
          "planned_hold_frames":[385,432],"planned_hold_byte_identical":frozen_ok,
          "unexpected_duplicate_runs":unexpected,"motion_review_candidates":candidates,"shots":transitions}
    return rgb,info


def stereo(path):
    import numpy as np
    data=ff_read(["-i",path,"-vn","-ac","2","-ar","48000","-f","f32le","-"])
    return np.frombuffer(data,dtype="<f4").reshape(-1,2)


def short_mix(source):
    import numpy as np
    rate=48000; n=round(.018*rate)
    left=source[round(3.5*rate):8*rate].copy()
    right=source[round(16.5*rate):18*rate].copy()
    fade=np.arange(n)/n
    left[:n]*=fade[:,None]; left[-n:]*=fade[::-1,None]; right[:n]*=fade[:,None]
    return np.vstack([left,right])


def score_output(path,layout,source,ref_audio,dimensions,srcnums):
    import numpy as np
    from soundtrack import meter
    report=finish.validate_movie(path,len(srcnums),*dimensions)
    dims=tuple(reversed(source.shape[1:3]))
    decoded=decode_rgb(path,dims)
    assert len(decoded)==len(srcnums)
    expected=source[np.asarray(srcnums)-1]
    # Exclude the lower text band for titled masters when comparing to the CG source.
    # Clean masters use the full frame.
    roi=decoded.shape[1] if "-clean." in path.name else int(decoded.shape[1]*.69)
    differences=np.abs(decoded.astype(np.int16)-expected)
    means=differences[:,:roi].mean(axis=(1,2,3))
    if "-clean." not in path.name:
        first_end=108 if len(srcnums)==144 else 360
        keep_y=round(decoded.shape[1]*(.17 if layout=="vertical" else .44))
        means[first_end:]=differences[first_end:,keep_y:].mean(axis=(1,2,3))
    report.update({"fully_decoded_video_frames":len(decoded),"source_frame_mapping":(
        "85–192 + 397–432" if len(srcnums)==144 else "1–432"),
        "source_roi_height_fraction_before_endboard":round(roi/decoded.shape[1],3),
        "endboard_image_comparison":"full image for clean masters, below the upper title area for titled versions",
        "source_to_decoded_rgb_mae":{"mean":round(float(means.mean()),3),"worst":round(float(means.max()),3),
        "worst_output_frame":int(np.argmax(means)+1)}})
    audio=stereo(path)
    count=len(ref_audio)
    assert len(audio)>=count,(path,len(audio),count)
    audio=audio[:count]
    correlation=[float(np.corrcoef(audio[:,j],ref_audio[:,j])[0,1]) for j in (0,1)]
    maxdiff=float(np.max(np.abs(audio-ref_audio)))
    db=-240 if maxdiff==0 else round(20*np.log10(maxdiff),1)
    windows=np.array_split(audio,max(1,count//24000))
    lowest_db=20*np.log10(max(1e-12,min(float(np.sqrt(np.mean(win*win))) for win in windows)))
    loud,peak=meter(path,finish.ff("ffmpeg"))
    report["audio_check"]={"program_samples_per_channel":count,"original_mix_correlation_lr":[round(x,5) for x in correlation],
                           "worst_aac_sample_error_dbfs":db,"quietest_half_second_rms_dbfs":round(lowest_db,1),
                           "integrated_lufs":loud,"true_peak_dbtp":peak}
    report["sha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
    report["bytes"]=path.stat().st_size
    report["checks_passed"]=bool(means.max()<10 and min(correlation)>.985 and lowest_db>-65 and peak<0)
    return report,decoded


def make_contact(path,out,layout):
    from PIL import Image,ImageDraw,ImageFont
    vertical=layout=="vertical"
    dims=(216,384) if vertical else (480,270)
    cols=5 if vertical else 2
    rows=2 if vertical else 5
    space=14; margin=22; text_h=31; head=55
    w=2*margin+dims[0]*cols+space*(cols-1)
    h=head+margin+rows*(dims[1]+text_h+space)
    canvas=Image.new("RGB",(w,h),(24,29,30))
    d=ImageDraw.Draw(canvas)
    try:
        titlefont=ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc",22)
        font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",15)
    except OSError:
        font=titlefont=ImageFont.load_default()
    d.text((margin,14),"DJI ROMO P2   /   "+("竖版" if vertical else "横版")+"成片镜头联系表",font=titlefont,fill=(234,237,233))
    pictures=decode_rgb(path,dims,[f for f,_ in SAMPLES])
    assert len(pictures)==len(SAMPLES)
    for i,((f,label),pixels) in enumerate(zip(SAMPLES,pictures)):
        x=margin+(i%cols)*(dims[0]+space); y=head+(i//cols)*(dims[1]+text_h+space)
        canvas.paste(Image.fromarray(pixels),(x,y))
        tc=f"{(f-1)//24:02d}s + {(f-1)%24:02d}f"
        d.text((x,y+dims[1]+4),f"{tc}   {label}",font=font,fill=(219,227,219))
    canvas.save(out,"JPEG",quality=92,subsampling=0,optimize=True)


def check_titles(titled,clean,layout,short=False):
    import numpy as np
    small=np.abs(titled.astype(np.int16)-clean)
    changed=(small>18).any(axis=-1)
    h,w=changed.shape[1:]
    def count(frame,box):
        x0,y0,x1,y1=box
        return int(changed[frame-1,round(y0*h):round(y1*h),round(x0*w):round(x1*w)].sum())
    before=[49] if short else [48,123,229,303,345]
    result=[{"frame":i,"text":"说明字幕","changed_pixels":count(i,(0,.73,1,.94))} for i in before]
    boxes=({"型号":(.075,.019,.70,.078),"利益点":(.075,.080,.48,.126),"CTA":(.54,.078,.95,.13)}
           if layout=="vertical" else {"型号":(.053,.093,.416,.211),"利益点":(.059,.216,.320,.310),"CTA":(.055,.309,.290,.412)})
    for frame in ([123,142] if short else [379,412,430]):
        for label,region in boxes.items():
            result.append({"frame":frame,"text":label,"changed_pixels":count(frame,region)})
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=finish.ROOT)
    args=parser.parse_args()
    root=args.root.resolve()
    dest=root/"deliverables"; qa=dest/"qa"; qa.mkdir(parents=True,exist_ok=True)
    native_facts={}; outputs=[]; passing=True; hashes={}; cue_visibility={}
    mix=stereo(root/"audio/mix.wav")
    for layout in ["wide","vertical"]:
        source,data=native(root,layout); native_facts[layout]=data
        passing&=not (data["black_frames"] or data["flat_frames"] or data["unexpected_duplicate_runs"])
        hashes[layout]=data["sequence_sha256_of_ordered_frame_hashes"]
        decoded={}
        for tag in ["","-clean"]:
            path=dest/f"ROMO-P2-{layout}{tag}.mp4"
            report,decoded[tag]=score_output(path,layout,source,mix,data["native_pixels"],range(1,433))
            passing&=report["checks_passed"]; outputs.append(report)
        cue_visibility[layout]=check_titles(decoded[""],decoded["-clean"],layout)
        passing&=all(q["changed_pixels"]>=6 for q in cue_visibility[layout])
        make_contact(dest/f"ROMO-P2-{layout}.mp4",qa/f"contact-{layout}.jpg",layout)
        from PIL import Image
        dims=(405,720) if layout=="vertical" else (960,540)
        screen=decode_rgb(dest/f"ROMO-P2-{layout}.mp4",dims,[412])[0]
        Image.fromarray(screen).save(qa/f"endboard-{layout}.jpg",quality=94,subsampling=0)
        if layout=="wide":
            import numpy as np
            order=[*range(85,193),*range(397,433)]
            feat,feature_frames=score_output(dest/"ROMO-P2-feature-6s.mp4",layout,source,short_mix(mix),
                                data["native_pixels"],order)
            cue_visibility["feature"]=check_titles(feature_frames,decoded["-clean"][np.array(order)-1],layout,True)
            passing&=all(q["changed_pixels"]>=6 for q in cue_visibility["feature"])
            passing&=feat["checks_passed"]; outputs.append(feat)
    passing&=hashes["wide"]!=hashes["vertical"]
    report={"all_technical_checks_passed":bool(passing),"method":"Decoded every delivered video/audio stream. Compared low-resolution RGB samples of each decoded frame with the corresponding native Blender JPEG. Checked step changes and exact repeats within each planned shot. Compared each AAC program to its PCM source. Contact sheets extracted from titled H.264 masters.",
            "planned_shot_starts":[s[0] for s in SHOTS],"source_motion":native_facts,
            "source_layouts_have_distinct_hashes":hashes["wide"]!=hashes["vertical"],
            "title_visibility":cue_visibility,"outputs":outputs}
    finish.dump(qa/"production-qa.json",report)
    print(json.dumps({"pass":bool(passing),"files":len(outputs),"source_motion_candidates":
                      {x:v["motion_review_candidates"] for x,v in native_facts.items()}},ensure_ascii=False))
    return 0 if passing else 1


if __name__=="__main__":
    try:
        import numpy
        from PIL import Image
    except ImportError:
        import os
        py=Path.home()/".cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
        if not py.is_file() or os.environ.get("ROMO_QA_BUNDLED"):
            raise SystemExit("Install numpy and pillow to run film QA.")
        raise SystemExit(subprocess.call([str(py),__file__,*sys.argv[1:]],env={**os.environ,"ROMO_QA_BUNDLED":"1"}))
    raise SystemExit(main())
