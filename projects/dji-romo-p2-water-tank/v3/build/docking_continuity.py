"""Compare evaluated product motion in both layouts and check the final held pose."""
import hashlib
import json
from pathlib import Path

import bpy
import numpy as np

base = Path(__file__).resolve().parents[1]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def open_scene(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    return bpy.context.scene

def ornaments():
    obj=bpy.data.objects
    return sorted([obj[root] for root in ("RobotRoot","Dock_Root")] +
                  [child for root in ("RobotRoot","Dock_Root") for child in obj[root].children_recursive],key=lambda ob:ob.name)

def matrices(items):
    return np.asarray([ob.matrix_world for ob in items],dtype=np.float32)

master=base/"model/ROMO-P2-V3.blend"
scene=open_scene(master)
scene.frame_set(4)
products=ornaments()
names=[ob.name for ob in products]
parked=matrices(products)
control_points=["RobotRoot","Dock_Root","RF_Wheel_L","RF_Wheel_R","RF_Caster_Yaw","RF_Caster_Axle",
                "RF_MopSwingPivot","RF_SideBrushMount_R","RF_MechanicalFoot_L","RF_MechanicalFoot_R"]
indexes=[names.index(name) for name in control_points]
report={"master_sha256":sha(master),"inspected_product_nodes":len(products),"layouts":{},"comparison_anchors":control_points,
        "method":"Read actual, saved scenes. Compare the complete two-layout timeline frame by frame in each product's root space. Compare the complete last shot to its first frame in world space, and frame 350 to the parked component poses in the master. Cinematography/lighting may differ between layouts."}
baseline=None
ok=True
for layout in ("wide","vertical"):
    filename=base/"film"/("ROMO-P2-V3-"+layout+".blend")
    scene=open_scene(filename)
    items=ornaments()
    assert [ob.name for ob in items]==names
    camera_markers=sorted([m for m in scene.timeline_markers if m.camera],key=lambda m:m.frame)
    assert camera_markers and camera_markers[0].frame==1
    worlds=[]
    roots=[bpy.data.objects["RobotRoot"],bpy.data.objects["Dock_Root"]]
    parent_map={ob.name:i for i,root in enumerate(roots) for ob in [root,*root.children_recursive]}
    root_idx=np.array([parent_map[name] for name in names])
    relative=[]
    for f in range(1,433):
        scene.frame_set(f)
        w=matrices(items)
        worlds.append(w)
        inverse_roots=np.asarray([r.matrix_world.inverted_safe() for r in roots])
        relative.append(inverse_roots[root_idx]@w)
    worlds=np.stack(worlds)
    relative=np.stack(relative)
    held=float(np.max(np.abs(worlds[350:]-worlds[350])))
    aligned=float(np.max(np.abs(worlds[349,indexes]-parked[indexes])))
    independent=float(np.max(np.abs(worlds[349]-parked)))
    if baseline is None:baseline=relative
    layout_error=float(np.max(np.abs(relative-baseline)))
    pass_test=max(held,aligned,layout_error)<.00001
    ok=ok and pass_test
    report['layouts'][layout]={"film_sha256":sha(filename),"frames_visited":len(worlds),
                "named_cuts":{m.frame:m.name for m in camera_markers},"pass":pass_test,
                "held_product_world_matrix_max_abs_difference_frames_351_432":held,
                "master_parked_drive_and_carrier_matrix_max_abs_difference":aligned,
                "two_layouts_root_relative_product_matrix_max_abs_difference":layout_error,
                "full_parked_mesh_difference_including_free_brush_phase":independent}
report["pass"]=ok
out=base/"qa/docking-continuity.json"
out.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
if not ok:raise RuntimeError("Continuity regression "+str(out))
print("Continuity OK",out)
