"""Two native-framing 18 s camera masters. Each visible product is the rebuilt mesh."""
import argparse
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import studio
from studio import BASE, aim, camera, gpu, item, light, mark, pose, save

def keys(obj, path, samples):
    for t,v in samples:
        if path.startswith("["):
            obj[path[2:-2]]=v
        else:
            setattr(obj,path,v)
        obj.keyframe_insert(data_path=path,frame=t)

def motion(ob):
    if not ob.animation_data or not ob.animation_data.action:return
    for layer in ob.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:
                        k.interpolation="BEZIER"
                        k.handle_left_type="AUTO_CLAMPED";k.handle_right_type="AUTO_CLAMPED"

def prop(name, xyz, size, color, rad):
    bpy.ops.mesh.primitive_cube_add(size=1,location=xyz)
    o=bpy.context.object
    o.name="Set | "+name
    for v in o.data.vertices:
        for i in range(3):v.co[i]*=size[i]
    b=o.modifiers.new("Manufactured corner","BEVEL");b.width=rad;b.segments=5
    n=o.modifiers.new("Surface normals","WEIGHTED_NORMAL");n.keep_sharp=True
    m=bpy.data.materials.new("Set | "+name);m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*color,1)
    bs.inputs["Roughness"].default_value=.42;o.data.materials.append(m)
    return o

def tea_trace(scene, robot):
    """Assign a wipe time to each stain vertex from the actual moving contact disc."""
    pad=next(o for o in robot.children_recursive if o.name=="RF_Mop_R")
    route=[]
    for f in range(121,193):
        scene.frame_set(f);route.append(pad.matrix_world.translation.copy())
    attrs=[];verts=[];faces=[]
    for i,(which,rx,ry,offset) in enumerate([(25,.012,.022,.033),(33,.011,.028,.039),(39,.007,.011,.045),
                                            (45,.005,.012,.041),(52,.004,.008,.036),(58,.0025,.004,.047)]):
        mid=route[which];base=len(verts);rings=9;sides=48
        for band in range(rings+1):
            rad=band/rings
            for j in range(1 if not band else sides):
                a=2*math.pi*j/sides
                edge=1+.11*math.sin(3*a+i)+.067*math.cos(7*a+i)
                x=mid.x-offset+rad*rx*edge*math.cos(a)
                y=mid.y+rad*ry*edge*math.sin(a)
                verts.append((x,y,.00012))
                dist=[math.hypot(x-c.x,y-c.y) for c in route]
                hit=next((n for n,gap in enumerate(dist) if gap<=.064),None)
                if hit is None: raise ValueError("Tea missed pad")
                frac=0 if hit==0 else (dist[hit-1]-.064)/max(1e-8,dist[hit-1]-dist[hit])
                attrs.append(121 if hit==0 else 120+hit+frac)
        for j in range(sides):faces.append((base,base+1+j,base+1+(j+1)%sides))
        for k in range(1,rings):
            first=base+1+(k-1)*sides
            for j in range(sides):
                n=(j+1)%sides;faces.append((first+j,first+sides+j,first+sides+n,first+n))
    mesh=bpy.data.meshes.new("Tea film | contact times")
    mesh.from_pydata(verts,[],faces);mesh.update()
    channel=mesh.attributes.new(name="contact_frame",type="FLOAT",domain="POINT")
    channel.data.foreach_set("value",attrs)
    stain=item("Set | edge tea stain",mesh)
    mat=bpy.data.materials.new("Tea | physical contact wipe");mat.use_nodes=True
    nt=mat.node_tree;bs=nt.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(.26,.092,.034,1);bs.inputs["Roughness"].default_value=.28
    hit=nt.nodes.new("ShaderNodeAttribute");hit.attribute_name="contact_frame"
    now=nt.nodes.new("ShaderNodeValue");now.outputs[0].driver_add("default_value").driver.expression="frame"
    delta=nt.nodes.new("ShaderNodeMath");delta.operation="SUBTRACT";delta.use_clamp=True
    nt.links.new(hit.outputs["Fac"],delta.inputs[0]);nt.links.new(now.outputs[0],delta.inputs[1])
    nt.links.new(delta.outputs[0],bs.inputs["Alpha"]);mesh.materials.append(mat)
    keys(stain,"hide_render",[(1,True),(120,True),(121,False),(192,False),(193,True)])
    studio.const_keys(stain)
    stain["contact_range_frames"]=[min(attrs),max(attrs)]

def edit(layout):
    bpy.ops.wm.open_mainfile(filepath=str(BASE/"model/ROMO-P2-V2.blend"))
    s,r,d=studio.scene_info()
    gpu()
    s.name="ROMO P2 | Film "+layout
    for o in (r,d,*studio.find_toe(d),bpy.data.objects["Stage | continuous sweep"]):
        o.animation_data_clear()
        o.hide_render=False
    for marker in list(s.timeline_markers):s.timeline_markers.remove(marker)
    for o in list(bpy.data.collections["PHOTO | Studio"].objects):
        if o.type=="CAMERA":bpy.data.objects.remove(o,do_unlink=True)
    s.frame_start=1;s.frame_end=432
    s["film_layout"]=layout
    wide=layout=="wide"
    s.render.resolution_x,s.render.resolution_y=(1920,1080) if wide else (1080,1920)
    s.cycles.samples=24
    # An inset plinth gives the extended pad a visible destination at skirting height.
    toe=prop("recessed cabinet plinth",(-.268,.17,.050),(.080,1.0,.100),(.092,.069,.052),.004)
    front=prop("floating cabinet front",(-.306,.17,.375),(.26,1.05,.45),(.235,.184,.142),.009)
    reveal=prop("cabinet shadowline",(-.312,.17,.143),(.24,1.016,.012),(.10,.077,.062),.003)
    for o in (toe,front,reveal):
        keys(o,"hide_render",[(1,True),(120,True),(121,False),(192,False),(193,True)])
        studio.const_keys(o)
    # The station and product occupy the same local stage in each sequence.
    parked=tuple(d.get("robot_docked_origin_m",(0,-.032,.012)))
    pair_d=(.08,.09,0); pair_r=(-.085,-.318,0)
    off=(3.5,0,0)
    keys(d,"location",[(1,off),(84,off),(85,off),(192,off),(193,(0,0,0)),(350,(0,0,0)),(351,pair_d),(432,pair_d)])
    studio.const_keys(d)
    keys(r,"location",[(1,(0,0,0)),(84,(0,0,0)),(85,(0,0,.100)),(120,(0,0,.100)),(121,(0,.170,0)),(192,(0,-.153,0)),
                       (193,off),(270,off),(271,(0,-.384,0)),(295,(0,-.253,0)),(316,(0,-.165,.005)),(350,parked),(351,pair_r),(432,pair_r)])
    keys(r,"rotation_euler",[(1,(0,0,0)),(84,(0,0,0)),(85,(math.pi,0,0)),(120,(math.pi,0,0)),(121,(0,0,0)),(432,(0,0,0))])
    keys(r,'["mop_swing"]',[(1,0.),(84,0.),(89,0.),(118,1.),(192,1.),(193,0.),(432,0.)])
    keys(r,'["drive"]',[(1,0.),(120,0.),(121,0.),(192,-9.0),(271,0.),(350,10.),(432,10.)])
    keys(r,'["brush_spin"]',[(1,0.),(84,0.),(120,8.),(121,8.),(192,29.),(193,29.),(432,29.)])
    from docking_motion import apply_approach
    apply_approach(s,r,d)
    motion(r)
    tea_trace(s,r)
    # Each shot has an independently chosen horizontal field of view on each channel.
    # Values are metres and camera travel has two eased pose keys.
    shots=[
      ("01 | Under the clear crown",1,48,(.11,-.28,.60),(-.01,-.006,.085),(.04,-.21,.68),(.002,.018,.08),.31,.252),
      ("02 | Front optical assembly",49,84,(.31,-.70,.17),(0,-.036,.051),(.19,-.68,.205),(0,-.045,.052),.47,.393),
      ("03 | Mop arm deployment",85,120,(-.21,.37,.60),(-.025,-.03,.087),(-.12,.33,.66),(-.018,-.03,.084),.45,.377),
      ("04 | Clean to the edge",121,192,(.48,-.54,.54),(-.065,.105,.036),(.42,-.77,.50),(-.052,-.175,.033),.70,.49),
      ("05 | Water tank station",193,270,(-.42,-.97,.38),(-.016,-.05,.267),(.17,-1.05,.42),(.008,-.01,.248),.57,.52),
      ("06 | Return to the station",271,350,(.49,-1.10,.43),(0,-.197,.149),(.35,-1.02,.39),(0,-.054,.167),1.20,.68),
      ("07 | Product pair",351,400,(.73,-1.37,.65),(-.025,-.032,.186),(.80,-1.45,.71),(-.025,-.022,.187),1.40,.99)]
    for label,a,b,eye,focus,end_eye,end_focus,sw,sv in shots:
        span=sw if wide else sv
        if not wide:
            eye=tuple(Vector(eye)+Vector((-.034,-.038,.047)))
            end_eye=tuple(Vector(end_eye)+Vector((-.034,-.038,.047)))
        target=Vector(focus); target_end=Vector(end_focus)
        if a==351:
            if wide:
                # Copy placed at screen-left; use a camera-local right offset to shift products right.
                right=(Vector(eye)-target).cross(Vector((0,0,1))).normalized()
                target+=.17*right;target_end+=.17*right
            else:
                target.z+=.045;target_end.z+=.045
        cam=camera(label,eye,target,span,perspective=True)
        cam.keyframe_insert("location",frame=a);cam.keyframe_insert("rotation_euler",frame=a)
        cam.location=end_eye;aim(cam,target_end)
        cam.keyframe_insert("location",frame=b);cam.keyframe_insert("rotation_euler",frame=b)
        motion(cam)
        mark(label,a,cam)
    for name,power in (("Rim | left back strip",1.9),("Ceiling | crown strip",3.5),("Rim | slim right strip",8)):
        data=bpy.data.lights[name]
        keys(data,"energy",[(1,data.energy),(270,data.energy),(271,power),(432,power)])
        studio.const_keys(data)
    s.frame_set(1);s.camera=s.timeline_markers[0].camera
    s.render.filepath="//../frames/"+layout+"/f_"
    s.render.image_settings.file_format="JPEG";s.render.image_settings.quality=96
    studio.set_startup_view()
    save("film/ROMO-P2-V2-"+layout+".blend")

def render(layout, proof=False, first=1, last=432, output=None):
    import shutil
    from itertools import groupby
    from tempfile import TemporaryDirectory
    bpy.ops.wm.open_mainfile(filepath=str(BASE/("film/ROMO-P2-V2-"+layout+".blend")))
    s=bpy.context.scene
    gpu();s.cycles.samples=9 if proof else 24
    s.render.image_settings.file_format="JPEG";s.render.image_settings.color_mode="RGB";s.render.image_settings.quality=94
    s.render.resolution_percentage=38 if proof else 100
    folder=Path(output) if output else (BASE/"previs"/layout if proof else BASE/"frames"/layout)
    folder.mkdir(exist_ok=True,parents=True)
    marks=sorted(s.timeline_markers,key=lambda m:m.frame)
    if not proof:
        todo=[f for f in range(first,min(400,last)+1) if not (folder/f"f_{f:04}.jpg").is_file()]
        with TemporaryDirectory(prefix="tiles-",dir=folder) as scratch:
            s.render.filepath=str(Path(scratch)/"f_####")
            def commit_frame(scene,*unused):
                frame=scene.frame_current
                Path(scene.render.frame_path(frame=frame)).replace(folder/f"f_{frame:04}.jpg")
                print("FILM_FRAME",layout,frame,flush=True)
            bpy.app.handlers.render_write.append(commit_frame)
            try:
                for _,group in groupby(enumerate(todo),key=lambda pair:pair[1]-pair[0]):
                    frames=[f for index,f in group]
                    s.frame_start,s.frame_end=frames[0],frames[-1]
                    s.frame_set(frames[0])
                    s.camera=next(m.camera for m in reversed(marks) if m.frame<=frames[0])
                    bpy.ops.render.render(animation=True)
            finally:
                bpy.app.handlers.render_write.remove(commit_frame)
        for f in range(max(401,first),last+1):
            shutil.copyfile(folder/"f_0400.jpg",folder/f"f_{f:04}.jpg")
        return
    for f in [1,46,64,87,118,123,170,192,194,244,273,349,391]:
        path=folder/f"f_{f:04}.jpg"
        if path.is_file():continue
        s.frame_set(f)
        s.camera=next(m.camera for m in reversed(marks) if m.frame<=f)
        s.render.filepath=str(folder/f"tmp-{f:04}.jpg")
        bpy.ops.render.render(write_still=True)
        Path(s.render.filepath).replace(path)
        print("FILM_FRAME",layout,f,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["build","proof","render"]);p.add_argument("layout",choices=["wide","vertical"])
    p.add_argument("--first",type=int,default=1)
    p.add_argument("--last",type=int,default=432)
    p.add_argument("--output",type=Path,help="Override the rendering folder")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not 1 <= a.first <= a.last <= 432:
        p.error("Frame range must be within 1 to 432")
    if a.mode=="build":edit(a.layout)
    else:render(a.layout,a.mode=="proof",a.first,a.last,a.output)
