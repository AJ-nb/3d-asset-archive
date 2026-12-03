"""Recheck fixed official landmarks against manually picked V3 neutral-render locations.

Usage: python qa/surface_landmarks.py qa/revision path/to/private-source-plates
Only geometry-fit-with-landmarks.json is written. Official images are not embedded.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from evaluate_projection import PLATES, bbox, delta, extract_landmarks, register, write_observations

# Picked on a 600-pixel-wide crop. The top-left is the matte bounding-box corner,
# positive Y points down and the picture retains its original aspect ratio.
PICKS = {
    "robot-top": {
        "buttons_center": (375,147), "perforated_shield_center": (268,227),
        "rear_dustbin_center": (300,417), "ribbed_filter_insert_center": (300,435),
        "right_striped_cover_center": (414,327), "right_orange_ring_center": (473,408),
        "right_rear_disc_center": (451,512), "left_duct_screw": (175,333),
        "arc_left_end": (29,317), "arc_right_end": (573,317),
    },
    "station-front": {
        "upper_round_cap_center": (193,113), "upper_striped_inset_center": (396,145),
        "service_window_upper_left": (81,181), "service_window_lower_right": (517,365),
        "bay_arch_center": (300,402), "left_charging_pad": (189,493),
        "right_charging_pad": (412,493),"center_lower_port": (300,552),
        "left_optical_patch_center": (174,435),"middle_optical_patch_center": (300,435),
        "right_optical_patch_center": (425,436),"window_release_center": (300,364),
    },
}
SOURCE_URLS = {
    "robot-top": "https://se-cdn.djiits.com/tpc/uploads/in_the_box/cover/c64c219de6023560c6ebd1844b4d839c@origin.png",
    "station-front": "https://se-cdn.djiits.com/tpc/uploads/in_the_box/cover/37495063999245faad8563bd41765330@origin.png",
}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def analyze(render_dir, refs, master, inspection=None):
    report = {
        "master": master.name, "master_sha256": sha(master),
        "method": "Official image alpha threshold 128. The isolated station excludes its separate toeplate. Normalize both projections to the same width, center the product boxes, retain aspect ratio. Observations were visually picked on the V3 beauty image against the feature definitions in official-landmarks.json, independently of geometry object pivots.",
        "units": "Relative displacement is the Euclidean image-plane distance, as percent of the visible product width. No calibration to a physical distance.",
        "timestamp_utc": "2026-12-03", "views": {},
        "limitations": [
            "Small fasteners and disc centers have sharper landmarks than release paddles, curved bumper ends, striped insets and the edges of transparent frames. Several pixels of picking ambiguity are plausible on a 600-pixel comparison. No confidence interval is inferred.",
            "The photographs do not identify the precise camera intrinsics. These two projections do not validate hidden dimensions or the full 3D exterior.",
            "The V3 robot still differs in the silhouettes of the projecting side-brush tips and in the optical depth and tonal separation of its under-lid components. The station reference shows stronger dark edges around the cap, black patches and transparent service bezel than this neutral render."
        ]
    }
    for name,(file,features) in PLATES.items():
        photo_path=refs/file; matte_path=render_dir/(name+"-matte.png")
        beauty_path=render_dir/(name+"-neutral.png")
        photo=Image.open(photo_path).convert("RGBA")
        mask=Image.open(matte_path).convert("RGBA")
        rm,rb=bbox(photo); mm,mb=bbox(mask)
        rw,rh=rb[2]-rb[0],rb[3]-rb[1]; mw,mh=mb[2]-mb[0],mb[3]-mb[1]
        r={
            "official_source": SOURCE_URLS[name],"source_sha256": sha(photo_path),
            "matte_sha256": sha(matte_path),"neutral_sha256": sha(beauty_path),
            "reference_bbox_native": rb, "render_bbox_native": mb,
            "height_per_width_reference":round(rh/rw,6), "height_per_width_render":round(mh/mw,6),
            "aspect_ratio_delta_pct":round(100*((mh/mw)/(rh/rw)-1),3),
        }
        if inspection:
            other=inspection/beauty_path.name
            other_matte=inspection/matte_path.name
            check=Image.open(other).convert("RGBA"); final=Image.open(beauty_path).convert("RGBA")
            av=np.abs(np.asarray(check,dtype="int16")-np.asarray(final,dtype="int16"))
            box=bbox(Image.open(other_matte))[1]
            assert box==mb and final.size==check.size and float(av.mean())<1.5, (name,box,mb,av.mean())
            r["final_vs_independent_inspection"]={"matte_bbox_identical":True,
                "neutral_rgba_mean_abs_difference_8bit":round(float(av.mean()),5),
                "inspection_neutral_sha256":sha(other), "inspection_matte_sha256":sha(other_matte)}
        delta(r,register(rm,rb),register(mm,mb))
        marks=extract_landmarks(photo,rb,features)
        obs={k:[round(x/600,6), round(y/(600*mh/mw),6)] for k,(x,y) in PICKS[name].items()}
        assert set(obs)==set(marks)
        measurements=write_observations(obs,marks,rh/rw,mh/mw)
        for k,mark in measurements.items():
            mark["observed_neutral_pixel"]=[round(mb[0]+obs[k][0]*mw,2),round(mb[1]+obs[k][1]*mh,2)]
            mark["official_source_pixel"]=marks[k]["pixel"]
        errors=[v["offset_pct_of_product_width"] for v in measurements.values()]
        r["visually_located_landmarks"]=measurements
        r["landmark_count"]=len(errors);r["median_offset_pct_of_product_width"]=round(float(np.median(errors)),3)
        r["max_offset_pct_of_product_width"]=max(errors)
        r["max_offset_feature"]=max(measurements,key=lambda k: measurements[k]["offset_pct_of_product_width"])
        report["views"][name]=r
    path=render_dir/"geometry-fit-with-landmarks.json"
    path.write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report

if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("renders",type=Path);a.add_argument("private_refs",type=Path)
    a.add_argument("--inspection",type=Path)
    a.add_argument("--master",type=Path,default=Path(__file__).resolve().parents[1]/"model/ROMO-P2-V3.blend")
    args=a.parse_args()
    report=analyze(args.renders,args.private_refs,args.master,args.inspection)
    for k,v in report["views"].items():
        print(k,v["landmark_count"],v["median_offset_pct_of_product_width"],v["max_offset_pct_of_product_width"],v["max_offset_feature"])
