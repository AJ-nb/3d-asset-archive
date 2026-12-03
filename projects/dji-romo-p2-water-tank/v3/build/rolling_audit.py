"""Evaluate the assembly directly in Blender at matched V2/V3 poses."""
import argparse
import hashlib
import bmesh
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
args = argparse.ArgumentParser()
args.add_argument("--before",required=True)
args.add_argument("--after",required=True)
args.add_argument("--output",type=Path,default=ROOT/"qa/rolling-assembly.json")
arg = args.parse_args(sys.argv[sys.argv.index("--")+1:])
output = arg.output


def audit(filename):
    bpy.ops.wm.open_mainfile(filepath=str(filename))
    root=bpy.data.objects['RobotRoot']
    revised=root.get("rolling_revision",0)==3
    obj=lambda name:bpy.data.objects['RF_'+name]
    pairs=set()
    def cross(moving,fixed):
        pairs.update((a,b) for a in moving for b in fixed if a!=b)
    shells=['Lower pan underside','Lower chassis wrap','Underglass mounting tub']
    for sg in (-1,1):
        tire=['Suspension tire '+str(sg),'Broken-chevron wheel tread '+str(sg)]
        cross(tire,['Wheel well upper bridge '+str(sg)]+shells)
        roller=['Main roller core '+str(sg),'Helical sweeper fins '+str(sg)]
        cross(roller,['Floating roller hood','Brush chamber shadow','Roller cage transverse rail 18',
                      'Roller cage transverse rail 60']+shells)
        if bpy.data.objects.get("RF_Stationary roller end-yoke "+str(sg)):
            ferrules=['Brush ferrule '+str((s,sg)) for s in (-42.5,42.5)]
            cross(roller+ferrules,['Stationary roller end-yoke '+str(sg),'Stationary roller bearing '+str(sg)])
            cross(['Stationary roller bearing '+str(sg)],['Roller hood side latch '+str(sg*92)])
    caster=['Free front caster wheel','Caster fork fairing','Caster fork']
    cross(caster,['Caster cup','Caster socket dark trim','Lower pan underside','Lower chassis wrap',
                  'Front service cover L panel','Front service cover R panel'])
    cross(caster[:1],caster[1:])
    if revised:
        for sg in (-1,1):
            cross(['Suspension tire '+str(sg),'Broken-chevron wheel tread '+str(sg)],['Drive axle housing '+str(sg),'Drive bearing sleeve '+str(sg)])
        cross(['Caster fork right cheek','Caster yoke crown'],['Free front caster wheel','Caster fork fairing','Caster cup','Caster socket dark trim','Lower pan underside'])
        cross(['Caster axle pin'],['Free front caster wheel'])
        cross(['Caster swivel journal'],['Caster cup','Free front caster wheel'])
    deps=bpy.context.evaluated_depsgraph_get()
    data={}
    for name in set(n for pair in pairs for n in pair):
        ob=obj(name).evaluated_get(deps)
        mesh=ob.to_mesh()
        mesh.calc_loop_triangles()
        data[name]=([v.co.copy() for v in mesh.vertices],
                    [tuple(f.vertices) for f in mesh.loop_triangles])
        ob.to_mesh_clear()
    cache={}
    hit={}
    slip=0
    yaw_error=0
    n=73
    for i in range(n):
        t=i/(n-1)
        angle=(-1+2*t)*math.pi
        root['drive']=math.tau*t
        root['brush_spin']=math.tau*t
        if revised:root['caster_yaw']=angle
        root.update_tag();bpy.context.view_layer.update()
        if revised:
            yaw_error=max(yaw_error,abs(obj('Caster_Yaw').evaluated_get(deps).rotation_euler.z-angle))
            phase=obj('Caster_Axle').evaluated_get(deps).rotation_euler.x
        else:
            phase=0.
        slip=max(slip,abs((phase*.009+root['drive']*.036)*1000))
        trees={}
        for name,(vs,ts) in data.items():
            mat=obj(name).evaluated_get(deps).matrix_world
            signature=tuple(round(x,8) for row in mat for x in row)
            if name not in cache or cache[name][0]!=signature:
                cache[name]=(signature,BVHTree.FromPolygons([mat@v for v in vs],ts,all_triangles=True))
            trees[name]=cache[name][1]
        for a,b in pairs:
            if trees[a].overlap(trees[b]):
                hit.setdefault(a+' / '+b,[]).append(i)
    return {'source':Path(filename).name,'poses':n,'pairs':len(pairs),
            'pose_pair_tests':n*len(pairs),'intersecting_pair_count':len(hit),
            'intersecting_pose_count_by_pair':{k:len(v) for k,v in sorted(hit.items())},
            'caster_relative_straight_rolling_error_mm_per_drive_revolution':round(slip,6),
            'max_caster_yaw_error_deg':round(math.degrees(yaw_error),6) if revised else None,
            'test_scope':'Rigid evaluated triangle-surface pairs. One complete drive-wheel revolution, 1.5 brush revolutions, full caster swivel sampled in 5 degree increments. Bearings, clamped mounting fits and textile fibres are excluded.'}


def mop_audit(filename):
    bpy.ops.wm.open_mainfile(filepath=str(filename))
    root=bpy.data.objects["RobotRoot"]
    deps=bpy.context.evaluated_depsgraph_get()
    obj=lambda name:bpy.data.objects["RF_"+name]
    moving=["Snap-on mop backplate 1","Snap-on mop backplate -1","Tapered underside of mop arm","Mop arm pivot bearing",
            "right pad carriage post","left pad carriage post","Microfiber disk 1","Microfiber disk -1"]
    fixed=["Lower pan underside","Lower chassis wrap","Underglass mounting tub","left pad guide sleeve","right pad guide sleeve"]
    for sg in (-1,1):
        fixed.extend(["Inboard wheel well "+str(sg),"Suspension bearing cheek "+str((sg,-1)),
                      "Wheel well upper bridge "+str(sg),"Suspension tire "+str(sg)])
    if bpy.data.objects.get("RF_Right mop moulded recess"):
        moving.append("Mop arm hinge heel")
        fixed.extend(["Right mop moulded recess","Right mop actuator service cover","Underside screw (51, -57)"] + ["Pad transmission cap screw "+str(i) for i in range(1,7)])
    def get_tree(name):
        ob=obj(name).evaluated_get(deps)
        mesh=ob.to_mesh()
        mesh.calc_loop_triangles()
        tree=BVHTree.FromPolygons([ob.matrix_world@v.co for v in mesh.vertices],[tuple(t.vertices) for t in mesh.loop_triangles],all_triangles=True)
        ob.to_mesh_clear()
        return tree
    fixed_trees={n:get_tree(n) for n in fixed}
    intersections={}
    min_engaged=1e9
    max_engaged=0
    max_divergence=0
    for h in range(9):
        for k in range(17):
            root["mop_lift"]=h*.002
            root["mop_swing"]=k/16
            root.update_tag()
            bpy.context.view_layer.update()
            scale=abs(obj("Mop_L").evaluated_get(deps).matrix_local.translation.z-obj("MopSwingPivot").evaluated_get(deps).matrix_local.translation.z)
            max_divergence=max(max_divergence,1000*scale)
            for key in ("left","right"):
                def z_interval(name):
                    ob=obj(name).evaluated_get(deps)
                    return sorted((ob.matrix_world@v.co).z for v in ob.data.vertices)
                post=z_interval(key+" pad carriage post")
                sleeve=z_interval(key+" pad guide sleeve")
                engaged=1000*(min(post[-1],sleeve[-1])-max(post[0],sleeve[0]))
                min_engaged=min(min_engaged,engaged)
                max_engaged=max(max_engaged,engaged)
            for a in moving:
                tree=get_tree(a)
                for b in fixed:
                    if tree.overlap(fixed_trees[b]):
                        label=a+" / "+b
                        intersections[label]=intersections.get(label,0)+1
    return {"poses":153,"pairs":len(moving)*len(fixed),"pair_pose_tests":153*len(moving)*len(fixed),
            "poses_with_crossings_per_pair":intersections,"guide_axial_engagement_range_mm":[round(min_engaged,4),round(max_engaged,4)],
            "maximum_left_right_elevation_divergence_mm":round(max_divergence,5),
            "method":"Cartesian grid of 9 lift requests (0–16 mm) and 17 swing requests (0–1). Raw evaluated closed surfaces. A single continuous park detent resolves simultaneous lift and swing commands. Post/guide axial overlap is measured from evaluated extrema; microfiber tufts are excluded."}

def section_topology():
    prefixes=("RF_Caster", "RF_Free front caster wheel", "RF_Drive axle", "RF_Drive bearing", "RF_Suspension bearing cheek",
              "RF_Wheel well upper bridge", "RF_Brush chamber shadow", "RF_Floating roller hood", "RF_Inboard wheel well",
              "RF_Roller hood side latch", "RF_Lower pan underside","RF_Lower chassis wrap","RF_Underglass mounting tub",
              "RF_left pad carriage post","RF_right pad carriage post","RF_left pad guide sleeve","RF_right pad guide sleeve", "RF_Right mop moulded recess","RF_Right mop actuator service cover","RF_Mop arm hinge heel","RF_Pad transmission cap screw","RF_Underside screw (51, -57)")
    defects={}
    count=0
    for ob in bpy.context.scene.objects:
        if ob.type!="MESH" or not ob.name.startswith(prefixes):
            continue
        bm=bmesh.new()
        bm.from_mesh(ob.data)
        e=sum(not x.is_manifold for x in bm.edges)
        f=sum(x.calc_area()<1e-15 for x in bm.faces)
        volume=bm.calc_volume(signed=True)
        if e or f or volume<=0:
            defects[ob.name]={"nonmanifold_edges":e,"area_under_1e-15_m2":f,"signed_volume_m3":volume}
        bm.free()
        count+=1
    return {"parts":count,"exceptions":defects}

result={'before':audit(arg.before),'after':audit(arg.after)}
result['before']['mops']=mop_audit(arg.before)
result['after']['mops']=mop_audit(arg.after)
result['after']['sha256']=hashlib.sha256(Path(arg.after).read_bytes()).hexdigest()
result['after']['solid_section_topology']=section_topology()
output.write_text(json.dumps(result,indent=2),encoding='utf8')
print(result)
if result['after']['solid_section_topology']['exceptions'] or result['after']['mops']['poses_with_crossings_per_pair'] or result['after']['intersecting_pair_count'] or result['after']['caster_relative_straight_rolling_error_mm_per_drive_revolution']>.001:
    raise RuntimeError("Assembly regression "+str(output))
