"""Photograph the actual mechanical service pose and repeat the front close-up under grazing light."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'build'))
import studio

def service():
    bpy.ops.wm.open_mainfile(filepath=str(BASE/'model/ROMO-P2-V3-Service.blend'))
    s,r,d=studio.scene_info()
    studio.gpu();studio.make_stage()
    s.name='ROMO P2 | service photography'
    s.frame_set(31)
    for m in list(s.timeline_markers):s.timeline_markers.remove(m)
    target=(.235,.002,.224)
    cam=studio.camera('Service | opened hatch and lifting clean tank',(.68,-1.10,.66),target,.84,perspective=True)
    s.camera=cam;studio.mark('Open hatch / clean tank partially lifted',31,cam)
    s.cycles.samples=96;s.render.resolution_x,s.render.resolution_y=1800,1440
    s.render.filepath='//../stills/15-Service-access.png'
    # The second assembly is out of shot without altering its articulated rest transforms.
    for ob in r.children_recursive:ob.hide_render=True
    s['active_pose']='Service animation frame 31. Lid rotations and tank translation evaluated from the service rig.'
    studio.set_startup_view();studio.save('model/ROMO-P2-V3-Inspection.blend')
    s.render.filepath=str(BASE/'stills/15-Service-access.png');bpy.ops.render.render(write_still=True)

def crosslight():
    bpy.ops.wm.open_mainfile(filepath=str(BASE/'model/ROMO-P2-V3.blend'))
    s,r,d=studio.scene_info();studio.gpu()
    m=s.timeline_markers['12-Window-macro'];s.frame_set(m.frame);s.camera=m.camera
    s.world.node_tree.nodes['Background'].inputs[1].default_value=.12
    for ob in s.objects:
        if ob.type=='LIGHT':ob.data.energy*=.28
    studio.light('Raking softbox | upper left',(-.43,-.38,.26),(0,-.16,.055),(.12,.45),8.6,(1,.90,.77))
    studio.light('Narrow vertical reflection | outer right',(.36,-.32,.17),(0,-.15,.057),(.032,.21),2.2,(.77,.87,1))
    s.render.resolution_x,s.render.resolution_y=1920,1080;s.cycles.samples=96
    s.render.filepath=str(BASE/'qa/cmf-raking.png')
    bpy.ops.render.render(write_still=True)

def tank():
    bpy.ops.wm.open_mainfile(filepath=str(BASE/'model/ROMO-P2-V3-Service.blend'))
    s,r,d=studio.scene_info()
    studio.gpu()
    floor=studio.make_stage()
    s.frame_set(75)
    for m in list(s.timeline_markers):s.timeline_markers.remove(m)
    tank=bpy.data.objects['Dock_clean_tank_lift']
    keep=set(tank.children_recursive)
    for ob in [*r.children_recursive,*d.children_recursive]:
        if ob.type in ('MESH','FONT','CURVE','SURFACE') and ob not in keep:ob.hide_render=True
    pts=[]
    graph=bpy.context.evaluated_depsgraph_get()
    for ob in keep:
        if ob.type not in ('MESH','FONT','CURVE','SURFACE'):continue
        ev=ob.evaluated_get(graph);me=ev.to_mesh()
        pts.extend(ev.matrix_world@v.co for v in me.vertices)
        ev.to_mesh_clear()
    low=Vector([min(p[i] for p in pts) for i in range(3)])
    high=Vector([max(p[i] for p in pts) for i in range(3)])
    centre=(low+high)*.5
    floor.location.z=low.z+.0005
    for lamp in [o for o in s.objects if o.type=='LIGHT']:
        lamp.location+=centre-Vector((0,0,.16))
    cam=studio.camera('Service | open clean-water tank',centre+Vector((.46,-.78,.43)),centre,.5)
    right,up=(cam.rotation_euler.to_matrix()@v for v in (Vector((1,0,0)),Vector((0,1,0))))
    def limits(direction):
        values=[(p-centre).dot(direction) for p in pts]
        return min(values),max(values)
    a,b=limits(right);c,e=limits(up)
    cam.location+=right*(a+b)*.5+up*(c+e)*.5
    cam.data.ortho_scale=max((b-a)*1.20,(e-c)*1.25*1.17)
    s.camera=cam
    s.cycles.samples=96;s.render.resolution_x,s.render.resolution_y=1800,1440
    s.render.filepath=str(BASE/'stills/16-Tank-hinge.png')
    bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    if '--raking' in sys.argv:crosslight()
    else:
        service()
        tank()
