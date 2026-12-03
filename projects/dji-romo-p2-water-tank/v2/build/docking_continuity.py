"""Check saved film closing poses and compare the edit in isolation to its former key."""
import hashlib
import json
from pathlib import Path
import bpy
import numpy as np

base=Path(__file__).resolve().parents[1]
def signature(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def scene_objects():
    robot=bpy.data.objects['RobotRoot'];dock=bpy.data.objects['Dock_Root']
    parts=sorted([robot,dock,*robot.children_recursive,*dock.children_recursive],key=lambda o:o.name)
    return robot,parts
def matrices(objects):return np.array([o.matrix_world for o in objects],dtype=np.float32)
def open_scene(path):
    bpy.ops.wm.open_mainfile(filepath=str(path));return bpy.context.scene
def pose_resource(scene,items,f):
    scene.frame_set(f);return matrices(items)

master=base/'model/ROMO-P2-V2.blend';s=open_scene(master);r,parts=scene_objects()
rest=pose_resource(s,parts,4);product_names=[o.name for o in parts]
record={'master_sha256':signature(master),'inspected_product_nodes':len(parts),'first_sequence_frames':350,'end_card_frames':82,'layouts':{},'method':'Open each final saved film. Compare evaluated product transforms at frames 351–432 against 351. Compare the same final film at frames 1–350 with an independent unsaved evaluation after restoring the one previously authored frame-432 drive value (+10 rad). Former film binaries were not retained. The counterfactual isolates the exact source change; this is not an encoded-video pixel comparison.'}
cross=None
for layout in ['wide','vertical']:
    path=base/'film'/('ROMO-P2-V2-'+layout+'.blend');s=open_scene(path);r,parts=scene_objects()
    assert product_names==[o.name for o in parts]
    cameras=sorted([o for o in s.objects if o.type=='CAMERA'],key=lambda o:o.name)
    light_obs=sorted([o for o in s.objects if o.type=='LIGHT'],key=lambda o:o.name)
    markers=sorted([m for m in s.timeline_markers if m.camera],key=lambda m:m.frame)
    all_o=parts+cameras+light_obs
    def state(f):
        s.frame_set(f)
        active=next(m.camera for m in reversed(markers) if m.frame<=f)
        return matrices(all_o),np.asarray([r[k] for k in ['drive','mop_lift','mop_swing','foot_deploy','side_swing','brush_spin']]+[o.data.energy for o in light_obs]+[active.data.lens],dtype=float)
    mats=[];vals=[]
    for f in range(1,351):
        m,v=state(f);mats.append(m);vals.append(v)
    immutable_mats=np.stack(mats);immutable_vals=np.stack(vals)
    last_approach=immutable_mats[349,:len(parts)]
    static_delta=float(np.abs(last_approach-rest).max())
    # The photographic service still parks the brushes at their neutral phase;
    # compare body attitude, drive wheels and articulated carriers independently.
    alignment_names=['RobotRoot','Dock_Root','RF_Wheel_L','RF_Wheel_R','RF_MopSwingPivot','RF_SideBrushMount_R','RF_MechanicalFoot_L','RF_MechanicalFoot_R']
    idx=[product_names.index(n) for n in alignment_names]
    alignment_delta=float(np.abs(last_approach[idx]-rest[idx]).max())
    if cross is None:cross=immutable_mats[:,:len(parts)].copy()
    cross_error=float(np.abs(immutable_mats[:,:len(parts)]-cross).max())
    neutral=pose_resource(s,parts,351);closing_delta=0.;phases=[]
    for f in range(351,433):
        closing_delta=max(closing_delta,float(np.abs(pose_resource(s,parts,f)-neutral).max()));phases.append(float(r['drive']))
    # The sole edited key. No saved file is changed by this audit.
    r['drive']=10.0;r.keyframe_insert(data_path='["drive"]',frame=432)
    mdelta=vdelta=0.
    for f in range(1,351):
        m,v=state(f);mdelta=max(mdelta,float(np.abs(m-immutable_mats[f-1]).max()));vdelta=max(vdelta,float(np.abs(v-immutable_vals[f-1]).max()))
    record['layouts'][layout]={'film_sha256':signature(path),'pre_cut_max_product_camera_light_matrix_component_difference':mdelta,'pre_cut_max_rig_properties_lighting_and_active_lens_difference':vdelta,'end_card_max_all_product_matrix_component_difference':closing_delta,'end_card_wheel_phase_range_rad':[min(phases),max(phases)],'master_still_04_chassis_wheels_carriage_pose_max_matrix_difference':alignment_delta,'master_vs_movie_unconstrained_decorative_rotor_phase_matrix_delta':static_delta,'two_layouts_first_350_product_pose_max_matrix_difference':cross_error,'tested_nodes_before_cut':len(all_o)}
    assert max(mdelta,vdelta,closing_delta,cross_error,alignment_delta)<1e-6
record['pass']=True
(base/'qa/docking-continuity.json').write_text(json.dumps(record,indent=2),encoding='utf8')
print(record)
