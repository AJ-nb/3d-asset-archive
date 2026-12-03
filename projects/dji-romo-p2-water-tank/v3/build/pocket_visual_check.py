"""Check the visible surface of the exposed pad pocket in the released wide scene."""
import hashlib
import json
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view

BASE = Path(__file__).resolve().parents[1]
source = BASE / "film/ROMO-P2-V3-wide.blend"
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
scene.frame_set(118)
camera = max((marker for marker in scene.timeline_markers if marker.camera and marker.frame <= 118),key=lambda m:m.frame).camera
scene.camera = camera
deps = bpy.context.evaluated_depsgraph_get()
bottom = bpy.data.objects["RF_Undercarriage"]
origin = camera.matrix_world.translation
width, height = scene.render.resolution_x, scene.render.resolution_y
from mathutils import Vector
# Landmarks were located by tracing the original black triangles in the wide frame.
# Reproject the coordinates to follow the production camera if its crop changes.
checks = [
    ((16.85,-120.87,35.05),"Right mop moulded recess"),
    ((34.52,-106.73,33.24),"Right mop actuator service cover"),
    ((51.61,-122.17,33.24),"Right mop actuator service cover"),
    ((66.22,-92.54,33.24),"Right mop actuator service cover"),
    ((55.95,-78.7,33.24),"Right mop actuator service cover"),
    ((92.51,-115.42,33.24),"Right mop actuator service cover"),
    ((67.34,-62.68,35.05),"Right mop moulded recess"),
    ((24.34,-87.4,33.24),"Right mop actuator service cover"),
    ((48.02,-69.81,33.24),"Right mop actuator service cover"),
    ((6.22,-110.35,32.4),"Right mop moulded recess"),
]
rays=[]
for local, expected in checks:
    target = bottom.matrix_world @ (Vector(local)*.001)
    uv = world_to_camera_view(scene,camera,target)
    hit, point, _, _, obj, _ = scene.ray_cast(deps,origin,(target-origin).normalized())
    actual = obj.name if hit else None
    rays.append({"target_mm":local,"camera_xy_px":[round(uv.x*width,2),round((1-uv.y)*height,2)],
                 "expected":"RF_"+expected,"first_hit":actual,
                 "first_hit_local_mm":[round(a*1000,3) for a in bottom.matrix_world.inverted()@point] if hit else None,
                 "match":actual=="RF_"+expected and 0<uv.x<1 and 0<uv.y<1})
result={"pass":all(ray["match"] for ray in rays),"scene":source.name,"film_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
        "camera":camera.name,"frame":scene.frame_current,"frame_size":[width,height],"source_reference":json.loads((BASE/"research/reference-urls.json").read_text(encoding="utf8"))["dots-4"],
        "basis":"The visible cover, bowl and arm follow the official extended-arm product image. Wall depths, screw seats and travel clearances are fitted to the CG assembly.","rays":rays}
(BASE/"qa/exposed-mop-pocket.json").write_text(json.dumps(result,indent=2),encoding="utf8")
if not result["pass"]:
    raise ValueError([ray for ray in rays if not ray["match"]])
