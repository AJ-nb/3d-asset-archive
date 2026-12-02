"""Reopen both delivered film masters and verify cuts, physical trajectories and timing."""
from pathlib import Path
import bpy
import json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

def check_camera_moves(scene,marks,robot):
    details={}
    for index,frames in ((0,(1,2,21,22,41,42)),(5,(193,194,205,216,217,232,239,240)),(9,(361,362,372,373,383,384,385,432))):
        camera=marks[index].camera
        eye={}
        records=[]
        focus_checks=[]
        for frame in frames:
            scene.frame_set(frame)
            eye[frame]=camera.matrix_world.translation.copy()
            axis=camera.matrix_world.to_quaternion()@Vector((0,0,-1))
            record={'frame':frame,'eye_m':[round(x,6) for x in eye[frame]],
                    'heading':[round(x,6) for x in axis],'focus_m':round(camera.data.dof.focus_distance,5),
                    'exposure_ev':round(scene.view_settings.exposure,2)}
            target=None
            if index==5 and frame in (193,205):
                target=robot.matrix_world@Vector((0,.174,.054));record['focal_subject']='Front optical glass'
            if index==5 and frame in (232,240):
                target=bpy.data.objects['FX_Crumb 12'].matrix_world.translation;record['focal_subject']='FX_Crumb 12'
            if target is not None:
                ndc=world_to_camera_view(scene,camera,target)
                depth=(target-eye[frame]).dot(axis)
                record['focus_plane_error_mm']=round(1000*abs(camera.data.dof.focus_distance-depth),4)
                record['focus_subject_frame_xy_bottom_left']=[round(ndc.x,4),round(ndc.y,4)]
                focus_checks.append(0<ndc.x<1 and 0<ndc.y<1 and abs(camera.data.dof.focus_distance-depth)<.0001)
                if record['focal_subject']=='FX_Crumb 12':
                    ray=target-eye[frame]
                    hit,_,_,_,obj,_=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),eye[frame],
                                                  ray.normalized(),distance=ray.length+.0005)
                    record['first_geometry_from_lens']=obj.name if hit else None
                    focus_checks.append(hit and obj.name=='FX_Crumb 12')
            records.append(record)
        start,end={0:(1,42),5:(193,240),9:(361,384)}[index]
        mid={0:21,5:216,9:372}[index]
        step=lambda a,b:round((eye[b]-eye[a]).length*1000,5)
        traveled=step(start,end)
        start_step=step(start,start+1);mid_step=step(mid,mid+1);end_step=step(end-1,end)
        passed=traveled>25 and start_step<mid_step*.2 and end_step<mid_step*.2 and all(focus_checks)
        if index==9:passed=passed and step(384,432)==0 and not camera.data.dof.use_dof
        details[camera.name]={'pass':passed,'shot_frames':[start,end],'lens_mm':round(camera.data.lens,3),
            'sensor_width_mm':camera.data.sensor_width,'depth_of_field_enabled':camera.data.dof.use_dof,
            'f_stop':camera.data.dof.aperture_fstop if camera.data.dof.use_dof else None,
            'camera_translation_mm':traveled,'first_middle_last_step_mm':[start_step,mid_step,end_step],
            'operator':camera['operator_move'],'focus_direction':camera['focus_note'],'samples':records}
    return details

folder=Path(__file__).resolve().parents[1]/'film'
report={}
origins={}
for layout,expected in (('Wide',(1920,1080)),('Vertical',(1080,1920))):
    file=folder/('ROMO-P2-Film-'+layout+'.blend')
    bpy.ops.wm.open_mainfile(filepath=str(file))
    scene=bpy.context.scene
    robot=bpy.data.objects['RobotRoot']
    marks=sorted(scene.timeline_markers,key=lambda m:m.frame)
    cameras=[{'frame':m.frame,'name':m.camera.name,'horizontal_lens_mm':round(m.camera.data.lens,3),
              'camera_world_m':[round(x,4) for x in m.camera.matrix_world.translation]} for m in marks]
    origins[layout]=[v['camera_world_m'] for v in cameras]
    tea=next(o for o in scene.objects if 'contact_radius_m' in o)
    stain_times=list(tea['contact_range_frames'])
    crumbs=sorted((o for o in scene.objects if 'brush_contact_frame' in o),key=lambda o:o.name)
    timing=[{'object':o.name,'start':o['brush_contact_frame'],'collected':o['roller_intake_frame'],'type':o['collection_mode']} for o in crumbs]
    jets=[o for o in scene.objects if 'connected_nozzle' in o]
    wash_frames={}
    for f in (330,331,345,360,361):
        scene.frame_set(f);wash_frames[str(f)]=sum(not o.hide_render for o in jets)
    scene.frame_set(330)
    dock=[round(x,5) for x in robot.matrix_world.translation]
    scene.frame_set(288)
    clean=all(o.hide_render for o in crumbs)
    scene.frame_set(193)
    placed=all(not o.hide_render for o in crumbs)
    scene.frame_set(114)
    mop=[round(x,5) for x in bpy.data.objects['RF_Mop_R'].matrix_world.translation]
    status=tuple((scene.render.resolution_x,scene.render.resolution_y))==expected and scene.render.fps==24 and scene.frame_end==432 and len(marks)==10 and len(crumbs)==14 and placed and clean and abs(mop[0]-3.189)<.001 and dock==[0.0,.026,.012] and wash_frames=={'330':0,'331':4,'345':4,'360':4,'361':0}
    motion=check_camera_moves(scene,marks,robot)
    status=status and all(v['pass'] for v in motion.values())
    report[layout]={'pass':status,'file':file.name,'dimensions':expected,'product_root_docked_m':dock,
        'extended_mop_center_world_m_at_114':mop,'tea_contact_range_frames':stain_times,'dynamic_jets_per_frame':wash_frames,
        'all_visible_at_193':placed,'all_collected_at_288':clean,'debris':timing,'cameras':cameras,'camera_motion':motion}
report['all_ten_camera_origins_differ_across_aspects']=all(a!=b for a,b in zip(origins['Wide'],origins['Vertical']))
report['pass']=report['all_ten_camera_origins_differ_across_aspects'] and all(report[v]['pass'] for v in origins)
(folder/'scene-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print('SCENE VALIDATION',report['pass'])
if not report['pass']:raise RuntimeError('See film/scene-validation.json')
