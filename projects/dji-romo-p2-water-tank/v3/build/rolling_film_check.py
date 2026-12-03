"""Check actual wheel rotation against the straight floor pass of each saved edit."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
import bpy

def check(file):
    path=Path(file)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene=bpy.context.scene
    obj=bpy.data.objects
    caster=obj.get("RF_Caster_Axle")
    trajectory=[]
    for f in range(121,193):
        scene.frame_set(f)
        y=obj["RobotRoot"].matrix_world.translation.y
        phase=obj["RF_Wheel_L"].rotation_euler.x
        cast=caster.rotation_euler.x if caster else 0.
        trajectory.append((y,phase,cast))
    base=trajectory[0]
    cumulative=[(1000*((y-base[0])-(wheel-base[1])*.036),
                 1000*((y-base[0])-(caster-base[2])*.009))
                for y,wheel,caster in trajectory]
    return {"file":path.name,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"frames":[121,192],
            "actual_signed_world_displacement_mm":round(1000*(trajectory[-1][0]-base[0]),5),
            "drive_relative_turn_rad":round(trajectory[-1][1]-base[1],7),
            "caster_relative_turn_rad":round(trajectory[-1][2]-base[2],7),
            "max_drive_roll_vs_translation_error_mm":round(max(abs(e[0]) for e in cumulative),6),
            "max_caster_roll_vs_translation_error_mm":round(max(abs(e[1]) for e in cumulative),6)}
if __name__=="__main__":
    root=Path(__file__).resolve().parents[1]
    p=argparse.ArgumentParser()
    p.add_argument("--before",required=True)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    result={"method":"Compare observed world translation to the evaluated rigid axle angle times design tread radius at all 72 frames. This level-floor test excludes the inclined docking cut.",
            "before":check(args.before),
            "wide":check(root/"film/ROMO-P2-V3-wide.blend"),
            "vertical":check(root/"film/ROMO-P2-V3-vertical.blend")}
    out=root/"qa/rolling-floor-travel.json"
    out.write_text(json.dumps(result,indent=2),encoding="utf8")
    for k in ("wide","vertical"):
        if max(v for p,v in result[k].items() if p.startswith("max_"))>.01:
            raise RuntimeError("Rolling distance deviates from stage translation")
    print(json.dumps(result))
