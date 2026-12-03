"""Camera-visibility screening for the repaired underside. Run with Blender in background:
blender -b film/ROMO-P2-V3-wide.blend -P build/underside_visibility.py -- --out qa/visibility-wide.json
The test samples real evaluated surfaces and also a conservative envelope for added service covers.
It uses an opaque rigid-body BVH, then traces surviving lines of sight through the live scene.
A hit selects its entire shot in the re-render recommendation. Secondary illumination is outside scope.
"""
import argparse, json, math, sys, hashlib, time
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

args=argparse.ArgumentParser(description=__doc__)
args.add_argument('--out',type=Path,required=True)
args.add_argument('--probe',action='store_true',help='Screen five frames per shot for a preliminary result')
args.add_argument('--stride',type=int,default=1)
a=args.parse_args(sys.argv[sys.argv.index('--')+1:])
s=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
root=s.objects['RobotRoot']
carrier=s.objects['RF_AssemblyFrame']
names=('RF_Free front caster wheel','RF_Caster fork','RF_Caster cup','RF_Caster socket dark trim','RF_Side brush socket','RF_Main roller core -1','RF_Front service cover')
targets=[o for o in root.children_recursive if o.type=='MESH' and o.name.startswith(names)]
marks=sorted(s.timeline_markers,key=lambda m:m.frame)
ranges=[(m.frame,(marks[i+1].frame-1 if i+1<len(marks) else s.frame_end),m) for i,m in enumerate(marks)]
r0=carrier.matrix_world.inverted()
def transparent(ob):
    for slot in ob.material_slots:
        mat=slot.material
        if not mat:continue
        if mat.diffuse_color[3]<.98:return True
        for n in (mat.node_tree.nodes if mat.use_nodes and mat.node_tree else ()):
            if n.type in {'BSDF_TRANSPARENT','BSDF_GLASS','BSDF_REFRACTION'}:return True
            if n.type=='BSDF_PRINCIPLED' and n.inputs.get('Transmission Weight') and n.inputs['Transmission Weight'].default_value>.02:return True
    return False
clear_names={o.name for o in s.objects if o.type in {'MESH','FONT','CURVE'} and transparent(o)}
def moving(ob):
    while ob!=carrier and ob is not None:
        if ob.name=='RF_BodyCarrier':return False
        if ob.animation_data and (ob.animation_data.drivers or ob.animation_data.action):return True
        ob=ob.parent
    return False
verts=[];polys=[];blockers=[]
for ob in root.children_recursive:
    if ob.type!='MESH' or ob in targets or ob.hide_render or ob.name in clear_names or moving(ob):continue
    ev=ob.evaluated_get(dg); mesh=ev.data; mat=r0@ev.matrix_world
    first=len(verts);verts.extend(mat@v.co for v in mesh.vertices)
    polys.extend(tuple(first+i for i in p.vertices) for p in mesh.polygons)
    blockers.append(ob.name)
tree=BVHTree.FromPolygons(verts,polys)
def samples(ob):
    ev=ob.evaluated_get(dg);m=ev.data
    # Vertices and polygon centres cover visible outer arcs and flat recessed faces.
    points=[v.co.copy() for v in m.vertices]+[p.center.copy() for p in m.polygons]
    by_cell={}
    for v in points:by_cell.setdefault(tuple(round(c/.00065) for c in v),v)
    return list(by_cell.values())
pointsets={o:samples(o) for o in targets}
# 0.008 m spacing inside the whole announced cover envelope. Old scenes do not yet contain these faces.
# This produces a conservative alert, independent of whether a particular ray will meet the final drawn seam.
has_covers=any(o.name.startswith('RF_Front service cover') for o in targets)
virtual=[]
if not has_covers:
    for sg in [-1,1]:
        for x in [22,30,38,46,54,62,70,78,86,94,100]:
            for y in [94,102,110,118,126,134,142,150,157,161]:
                for z in [12,16,20]:virtual.append(Vector((sg*x*.001,y*.001,z*.001)))
def ranges_for(values):
    groups=[]
    for n in values:
        if groups and groups[-1][-1]+1==n:groups[-1][-1]=n
        else:groups.append([n,n])
    return groups
counts={o.name:len(points) for o,points in pointsets.items()}
if virtual:counts['planned service cover envelope']=len(virtual)
rows=[];t0=time.time(); sample_counts={};results={}
for start,end,mark in ranges:
    cam=mark.camera;seen=[];counts_shot={}
    frames=sorted({start,round(start+.24*(end-start)),round((start+end)*.5),round(start+.76*(end-start)),end}) if a.probe else list(range(start,end+1,a.stride))
    for n in frames:
        s.frame_set(n);dg=bpy.context.evaluated_depsgraph_get();c=cam.evaluated_get(dg)
        fw=carrier.evaluated_get(dg).matrix_world;inv=fw.inverted(); eye_local=inv@c.matrix_world.translation
        mvp=c.calc_matrix_camera(dg,x=s.render.resolution_x,y=s.render.resolution_y,scale_x=s.render.pixel_aspect_x,scale_y=s.render.pixel_aspect_y)@c.matrix_world.inverted()@fw
        direct=set();through=set();possible=set();conservative=set()
        items=[]
        for ob,pts in pointsets.items():
            tf=inv@ob.evaluated_get(dg).matrix_world
            items.append((ob.name,pts,False,tf))
        if virtual:items.append(('planned service cover envelope',virtual,True,None))
        # The matrix is explicitly bound per row. Do not close over the outer loop’s last matrix.
        for label,pts,envelope,tf in items:
            for coord in pts:
                p=coord if envelope else tf@coord
                clip=mvp@p.to_4d()
                if clip.w<=0 or abs(clip.x)>clip.w or abs(clip.y)>clip.w:continue
                delta=p-eye_local;dist=delta.length
                if dist<=0:continue
                direct_line=delta/dist
                if tree.ray_cast(eye_local,direct_line,max(0,dist-.00008))[0] is not None:continue
                conservative.add(label)
                if envelope:
                    possible.add(label);break
                eye=c.matrix_world.translation.copy();world=fw@p;direction=(world-eye).normalized();transmitted=False
                for _ in range(32):
                    distance=(world-eye).dot(direction)
                    if distance<-.0001:break
                    hit,loc,norm,index,found,matrix=s.ray_cast(dg,eye,direction,distance=max(.0003,distance+.00025))
                    if not hit:break
                    if found.name==label:
                        (through if transmitted else direct).add(label)
                        break
                    if found.hide_render or found.name in clear_names:
                        transmitted|=found.name in clear_names
                        eye=loc+direction*.000025;continue
                    break
                if label in direct:break
        if direct or through or possible:seen.append(n)
        for lab in direct|through|possible:counts_shot[lab]=counts_shot.get(lab,0)+1
        rows.append({'frame':n,'direct':sorted(direct),'through_clear_straight_ray':sorted(through),'envelope_unblocked_by_rigid_shell':sorted(possible),'unblocked_by_rigid_shell':sorted(conservative)})
    results[mark.name]={'frames_reviewed':len(frames),'visible_frame_ranges':ranges_for(seen),'visible_objects_frame_counts':counts_shot}
    print('VISIBILITY',mark.name,results[mark.name],round(time.time()-t0,2),flush=True)
fp=Path(bpy.data.filepath);report={'blend':fp.name,'blend_sha256':hashlib.sha256(fp.read_bytes()).hexdigest(),'method':'Evaluated target vertex/polygon-center rays, including object motion and actual frame cameras. Exact intersections against opaque rigid mesh BVH, then live camera rays for survivors; through-clear rays are recorded conservatively using straight transmission. Entire shots with surviving hits are selected. Omitted deforming blockers in the first stage and the cover envelope can overselect. Subsampled surfaces and secondary paths may differ from beauty renders.','preliminary':a.probe,'stride':a.stride,'rigid_opaque_blockers':len(blockers),'all_target_point_counts':counts,'shots':results,'frames':rows}
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
