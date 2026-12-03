"""Audit the editable and evaluated ROMO P2 shells and rigid interface meshes."""
from collections import Counter
import hashlib
import json
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

base=Path(__file__).resolve().parents[1];source=base/'model/ROMO-P2-V3.blend'
bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene;s.frame_set(1)
graph=bpy.context.evaluated_depsgraph_get()

groups={
    'robot exterior':('RF_One-piece porcelain U bumper','RF_Clear sculpted top cover','RF_Clear aft continuous wrap','RF_Cast optical cover edge','RF_Lower chassis wrap','RF_Lower pan underside','RF_Underglass mounting tub','RF_Fisheye coated glass','RF_Projector glass','RF_Flank dark aperture'),
    'front underside revision':('RF_Free front caster wheel','RF_Caster fork fairing','RF_Front service cover','RF_Main roller core','RF_Side brush socket'),
    'tank lid details':('D2.clean D-profile lid seam','D2.waste D-profile lid seam'),
    'robot pad carriage':('RF_left pad carriage post','RF_right pad carriage post','RF_left pad guide sleeve','RF_right pad guide sleeve','RF_Tapered underside of mop arm','RF_Snap-on mop backplate','RF_Mop arm pivot bearing','RF_Rigid right mop sweep link'),
    'robot rear interface':('RF_Nickel charging electrode','RF_Charging electrode recess','RF_Rear docking service carrier','RF_Dust cassette extraction mouth','RF_Dust cassette rear closure'),
    'dock shell and tanks':('D2.continuous front canopy','D2.satin side panel','D2.lower support rail','D2.rear structural spine','D2.clean shaped smoked tank lid','D2.waste shaped smoked tank lid','D2.clean reservoir body','D2.waste reservoir body','D2.service glazing'),
    'dock entrance and coupling':('D2.removable toeplate','D2.wash plate','D2.wash foundation','D2.bulkhead behind contacts','D2.black docking window','D2.floating contact seat','D2.contact recess','D2.gold spring contact','D2.dust duct surround','D2.dust port recessed mouth','D2.alignment pins','D2.waste coupling'),
    'single-sided surface graphics':('RF_Triangular plug index','RF_Shield diagonal inlay'),
}

def face_path(coords):
    # A cyclic polygon and the same polygon with inverted winding are identical.
    # Exact coordinate keys also detect coincident geometry with unwelded indices.
    if not coords:return ()
    def minimal(path):
        m=min(path)
        return min(tuple(path[i:]+path[:i]) for i,p in enumerate(path) if p==m)
    return min(minimal(coords),minimal(coords[::-1]))

def audit(mesh):
    bm=bmesh.new();bm.from_mesh(mesh);seen=set();dupes=0;zero=0
    # Local metric coordinates have only translation/rotation on these objects.
    for face in bm.faces:
        zero+=face.calc_area()<=1e-16
        key=face_path([tuple(v.co) for v in face.verts]);dupes+=key in seen;seen.add(key)
    incidence=Counter(len(e.link_faces) for e in bm.edges)
    winding=sum(len(e.link_faces)==2 and not e.is_contiguous for e in bm.edges)
    ans={'faces':len(bm.faces),'area_at_or_below_1e-16_m2':zero,'exact_coincident_faces':dupes,'loose_edges':incidence[0],'boundary_edges':incidence[1],'overconnected_edges':sum(count for n,count in incidence.items() if n>2),'inconsistent_winding_edges':winding}
    if not (ans['boundary_edges'] or ans['overconnected_edges'] or ans['loose_edges']):
        ans['nonpositive_signed_volume']=int(bm.calc_volume(signed=True)<=0)
    bm.free();return ans

details={};failures={};review={};open_graphics=[];open_cages=[];examined=set()
for group,prefixes in groups.items():
    for o in sorted(s.objects,key=lambda x:x.name):
        if o.type!='MESH' or not o.name.startswith(prefixes):continue
        examined.add(o.name);cage=audit(o.data)
        ev=o.evaluated_get(graph);me=ev.to_mesh();actual=audit(me);ev.to_mesh_clear()
        sheet=group=='single-sided surface graphics';solid=any(m.type=='SOLIDIFY' for m in o.modifiers)
        if sheet:open_graphics.append(o.name)
        if solid and cage['boundary_edges'] and not actual['boundary_edges']:open_cages.append(o.name)
        defects={k:v for k,v in actual.items() if k!='faces' and v and not (sheet and k=='boundary_edges')}
        if defects:failures[o.name]=defects
        base_issues={k:v for k,v in cage.items() if k!='faces' and v and not (k=='boundary_edges' and (solid or sheet))}
        if base_issues:review[o.name]=base_issues
        details[o.name]={'group':group,'source':cage,'evaluated':actual}

payload={'master_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'blender_version':bpy.app.version_string,'reproduce':'blender -b -P build/structural_mesh.py','checked_meshes':len(details),'evaluated_faces':sum(r['evaluated']['faces'] for r in details.values()),'scope':'Editable and evaluated polygon meshes of the listed exterior, docking and guide interfaces. Duplicate polygons use identical coordinate loops, ignoring winding and the first corner. Normal test checks consistent winding at two-face edges; it does not test every optical normal or intersections between arbitrary parts.','intentional_single_sided_graphics':open_graphics,'source_open_surfaces_closed_by_solidify':open_cages,'source_issues':review,'evaluated_issues':failures,'details':details}
reliefs={}
for label in ['clean','waste']:
    rim=bpy.data.objects['D2.'+label+' D-profile lid seam'];lid=rim.parent
    parent_is_lid=(lid.name=='D2.'+label+' shaped smoked tank lid'
                   and lid.parent.name=='Dock_'+label+'_tank_lid_hinge'
                   and lid.parent.parent.name=='Dock_'+label+'_tank_lift')
    evaluated=lid.evaluated_get(graph);offsets=[]
    # Both meshes share local coordinates. Probe all eight cross-section vertices
    # and their mean at each contour station, in the vertical direction.
    for i in range(0,len(rim.data.vertices),8):
        ring=[v.co for v in rim.data.vertices[i:i+8]]
        offsets_here=[]
        for p in [*ring,sum(ring,Vector())/8]:
            hit,xyz,normal,index=evaluated.ray_cast(p+Vector((0,0,.05)),(0,0,-1))
            if not hit:raise RuntimeError('Missed tank cap beneath '+rim.name)
            offsets_here.append((p.z-xyz.z)*1000)
        offsets.append(offsets_here)
    surface_contact=all(min(s[:8])<0<max(s[:8]) for s in offsets)
    reliefs[label]={'contour_samples':len(offsets),'parented_to_its_movable_lid':parent_is_lid,
        'all_sampled_sections_straddle_lid_surface':surface_contact,
        'mean_section_center_vertical_offset_range_mm':[round(min(s[-1] for s in offsets),3),round(max(s[-1] for s in offsets),3)]}
payload['water_tank_lid_contour_support']=reliefs
payload['pass']=not failures and not review and all(v['parented_to_its_movable_lid'] and v['all_sampled_sections_straddle_lid_surface'] for v in reliefs.values())
(base/'qa/structural-mesh.json').write_text(json.dumps(payload,indent=2),encoding='utf8')
print('STRUCTURAL',len(examined),payload['evaluated_faces'],'SRC',review,'EVALUATED',failures)
