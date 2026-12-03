"""Read back the service pose against the DJI manual p.7 diagram. Run in Blender."""
from pathlib import Path
import hashlib
import json
import math
import bpy

root=Path(__file__).resolve().parents[1]
path=root/'model/ROMO-P2-V3.blend'
bpy.ops.wm.open_mainfile(filepath=str(path))
scene=bpy.context.scene
scene.frame_set(1)
robot=bpy.data.objects['RobotRoot']
robot.animation_data_clear()
for key in ('mop_swing','mop_lift','side_swing','foot_deploy','brush_spin','drive'):
    robot[key]=float(key=='mop_swing')
robot.update_tag()
bpy.context.view_layer.update()
graph=bpy.context.evaluated_depsgraph_get()
to_local=robot.evaluated_get(graph).matrix_world.inverted()
def xy(obj):
    point=to_local@obj.evaluated_get(graph).matrix_world.translation
    return [-point.x*1000,-point.y*1000]

anchors={
    'wheel left':('RF_Wheel_L',205,500), 'wheel right':('RF_Wheel_R',809,499),
    'caster swivel':('RF_Caster_Yaw',506.8,849.6),
    'side brush left':('RF_SideBrushRotor_L',220.7,764.2),
    'side brush right':('RF_SideBrushRotor_R',793.6,765.3),
    'mop left':('RF_Mop_L',336.3,249.6), 'mop right extended':('RF_Mop_R',1004.1,270.5)}
def radius(obj,centre):
    ev=obj.evaluated_get(graph); mesh=ev.to_mesh()
    try:
        transform=to_local@ev.matrix_world
        return max(math.hypot(-p.x*1000-centre[0],-p.y*1000-centre[1])
                   for p in (transform@v.co for v in mesh.vertices))
    finally:ev.to_mesh_clear()

items={}
for label,(name,u,v) in anchors.items():
    expected=[(u-507.0)*351/923.1,(v-500.6)*351/923.1]
    observed=xy(bpy.data.objects[name])
    items[label]=dict(object=name,manual_uv=[u,v],manual_xy_mm=[round(v,3) for v in expected],
                      blender_xy_mm=[round(v,3) for v in observed],distance_mm=round(math.dist(expected,observed),3))
widths={}
for sign,name in [(-1,'mop left'),(1,'mop right extended')]:
    mesh=bpy.data.objects['RF_Microfiber disk '+str(sign)]
    widths[name]=round(radius(mesh,items[name]['blender_xy_mm'])*2,3)
report={'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
        'reference':'https://manuals.romo.tech/b837a7b0f0e74b71a2a5d2b994507c0e/romo-2/UM/ROMO_P2_A2_UM_zh-cn.pdf#page=7',
        'manual_pdf_sha256':'d5a19d8e331ccb1495c74e386bc11877a3bc3c6003c15273bcc5453737406892',
        'reference_crop':'pdftoppm -f 7 -l 7 -singlefile -r 640 -x 860 -y 1050 -W 1220 -H 1000 -png p2.pdf bottom',
        'basis':'P7 circle centre (507.0,500.6) px and diameter 923.1 px, scaled to 351 mm. Coordinates are right and forward in the drawing. The product is read at full mop deployment, neutral brush extension and zero lift. The cleanable soft disk is measured excluding individual outer yarn loops.',
        'interpretation':'Read-back checks fidelity to the drawing used in construction. Diagram anchor-reading allowance approximately 3 pixels (1.14 mm). Actual dimensional and pose error is unknown.',
        'anchors':items,'max_anchor_delta_mm':max(x['distance_mm'] for x in items.values()),'modeled_fabric_diameters_mm':widths,
        'manual_scaled_pad_diameter_mm':[round(351.0/923.1*351,3),round(351.1/923.1*351,3)],
        'accessory_reference':'https://store.dji.com/cn/product/romo-2-series-cleaning-accessory-kit?set_region=CN'}
(root/'qa/underbody-layout.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(report['max_anchor_delta_mm'],widths)
