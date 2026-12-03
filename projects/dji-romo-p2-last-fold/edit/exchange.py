"""Generate the 24 fps cutting lists and handoff timelines, then read them with OpenTimelineIO."""
import importlib.metadata
import json
import re
import subprocess
import sys
from pathlib import Path

import opentimelineio as otio

ROOT = Path(__file__).resolve().parents[1]
EDIT = ROOT / "edit"
sys.path.insert(0, str(ROOT / "build"))
from timeline import BRIDGES, FPS, SHOTS

STEMS = ("music", "paper", "machine", "spaces")
END_FRAME = SHOTS[-1][2] * FPS
RATE = otio.opentime.RationalTime
SPAN = otio.opentime.TimeRange


def tc(frame):
    hours, remain = divmod(frame, 3600*FPS)
    minutes, remain = divmod(remain, 60*FPS)
    seconds, frames = divmod(remain, FPS)
    return f"{hours:02}:{minutes:02}:{seconds:02}:{frames:02}"


def media(name, layout):
    if name.startswith("h"):
        return f"../human/motion/{name}.mp4"
    section = "virtual" if name.startswith("v") else "product"
    return f"../{section}/{name}-{layout}.mp4"


def stream_for(relative_path, kind):
    path = (EDIT / relative_path).resolve()
    assert path.is_file() and path.is_relative_to(ROOT), relative_path
    result = subprocess.check_output(["ffprobe","-v","error","-select_streams",kind+":0",
                                     "-show_streams","-of","json",str(path)])
    return json.loads(result)["streams"][0]


def make_edl(layout):
    title = f"THE LAST FOLD {layout.upper()} 24FPS"
    lines = [f"TITLE: {title}","FCM: NON-DROP FRAME",""]
    for i, (shot, start, end, _) in enumerate(SHOTS, 1):
        path = media(shot, layout)
        reel = shot.upper()+("V" if layout == "vertical" else "W")
        lines.extend([
            f"{i:03}  {reel:<8} V     C        00:00:00:00 {tc((end-start)*FPS)} {tc(start*FPS)} {tc(end*FPS)}",
            f"* FROM CLIP NAME: {Path(path).name}",
            f"* FROM FILE: {path}",
        ])
        if start in BRIDGES:
            before, after, mode = BRIDGES[start]
            lines.append(f"* ORIGINAL COMPOSITE: {mode.upper()}  REC {tc(start*FPS-before)} TO {tc(start*FPS+after)} EXCLUSIVE; SEE INTERCHANGE.md")
        lines.append("")
    output = EDIT/f"The-Last-Fold-{layout}.edl"
    output.write_bytes(("\r\n".join(lines)+"\r\n").encode("ascii"))
    return output


def check_edl(path,layout):
    tl = otio.adapters.read_from_file(str(path),adapter_name="cmx_3600",rate=FPS)
    tracks = list(tl.video_tracks())
    assert len(tracks)==1
    clips = list(tracks[0])
    assert len(clips)==len(SHOTS)
    for clip, (shot, start, end, _) in zip(clips, SHOTS):
        reference = media(shot,layout)
        assert clip.media_reference.target_url == reference
        assert clip.source_range.start_time == RATE(0,FPS)
        assert clip.source_range.duration == RATE((end-start)*FPS,FPS)
        assert clip.range_in_parent().start_time == RATE(start*FPS,FPS)
        meta = stream_for(reference,"v")
        assert meta["avg_frame_rate"]=="24/1" and int(meta["nb_frames"]) == (end-start)*FPS
        # The CMX adapter reconstructs the timeline clock; source files begin at zero.
        assert abs(float(meta.get("start_time",0)))<.001
    assert tl.duration() == RATE(END_FRAME,FPS)
    return tl


def make_otio(tl,layout):
    tl.global_start_time = RATE(0,FPS)
    picture = tl.video_tracks()[0]
    picture.name = "V1 | Source picture assembly"
    for clip, (shot, _start, _end, title) in zip(picture,SHOTS):
        clip.name=f"{shot.upper()} | {title}"
        clip.media_reference.available_range=clip.source_range
    for start, (before, after, mode) in BRIDGES.items():
        marker = otio.schema.Marker(name=f"{mode} | baked artwork",
            marked_range=SPAN(RATE(start*FPS-before,FPS), RATE(before+after,FPS)),
            color=otio.schema.MarkerColor.ORANGE)
        picture.markers.append(marker)
    for idx,stem in enumerate(STEMS,1):
        track = otio.schema.Track(name=f"A{idx} | {stem}",kind=otio.schema.TrackKind.Audio)
        span = SPAN(RATE(0,FPS),RATE(END_FRAME,FPS))
        url = f"../audio/{stem}.wav"
        reference = otio.schema.ExternalReference(target_url=url,available_range=span)
        track.append(otio.schema.Clip(name=stem,media_reference=reference,source_range=span))
        tl.tracks.append(track)
    target = EDIT/f"The-Last-Fold-{layout}.otio"
    otio.adapters.write_to_file(tl,str(target))
    result=otio.adapters.read_from_file(str(target))
    assert len(result.video_tracks()) == 1 and len(result.audio_tracks())==4
    assert len(result.video_tracks()[0]) == 13 and len(result.video_tracks()[0].markers)==7
    assert result.global_start_time==RATE(0,FPS) and result.duration()==RATE(END_FRAME,FPS)
    for clip,shot in zip(result.video_tracks()[0],SHOTS):
        assert clip.media_reference.target_url==media(shot[0],layout)
        assert clip.range_in_parent().start_time==RATE(shot[1]*FPS,FPS)
    for track,stem in zip(result.audio_tracks(),STEMS):
        assert len(track)==1 and track[0].media_reference.target_url==f"../audio/{stem}.wav"
        assert track[0].range_in_parent()==SPAN(RATE(0,FPS),RATE(END_FRAME,FPS))
        meta=stream_for(track[0].media_reference.target_url,"a")
        assert meta["channels"]==2 and int(meta["sample_rate"])==48000 and int(meta["duration_ts"])==2304000
    return target


def main():
    audit = {"cmx3600_reader":importlib.metadata.version("otio-cmx3600-adapter"),
        "opentimelineio":otio.__version__,"fps":FPS,"start_tc":tc(0),"record_out_exclusive_tc":tc(END_FRAME),
        "duration_frames":END_FRAME,"layouts":{},"bridges":{}}
    for layout in ("wide","vertical"):
        edl=make_edl(layout)
        timeline=check_edl(edl,layout)
        native=make_otio(timeline,layout)
        audit["layouts"][layout]={"edl":edl.name,"otio":native.name,"picture_events":len(SHOTS),
            "otio_audio_tracks":list(STEMS),"native_reader_roundtrip":"passed",
            "source_extents_verified_with_ffprobe":True}
    for start,(before,after,mode) in BRIDGES.items():
        audit["bridges"][mode]=[tc(start*FPS-before),tc(start*FPS+after)]
    (EDIT/"exchange-check.json").write_text(json.dumps(audit,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(audit,indent=2))

if __name__=="__main__":
    main()
