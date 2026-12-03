"""Validate identical formed-cover geometry, through-opening and its projection in every edit."""
import hashlib
import json
import os
import struct
from pathlib import Path
import bmesh
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

root=Path(os.environ.get('PRODUCT_SHOT_ROOT',str(Path(__file__).resolve().parents[1]))).resolve()
result={}
for path in sorted((root/'scenes').rglob('*.blend')):
    bpy.ops.wm.open_mainfile(filepath=str(path));sc=bpy.context.scene
    cover=bpy.data.objects['RF_Clear sculpted top cover']
    mesh=cover.data
    digest=hashlib.sha256()
    for v in mesh.vertices:digest.update(struct.pack('fff',*v.co))
    for p in mesh.polygons:
        digest.update(struct.pack('I',len(p.vertices)))
        digest.update(struct.pack('I'*len(p.vertices),*p.vertices))
    b=bmesh.new();b.from_mesh(mesh)
    nonmanifold=sum(1 for edge in b.edges if not edge.is_manifold)
    signed_volume=b.calc_volume(signed=True);b.free()
    sc.frame_set(1);graph=bpy.context.evaluated_depsgraph_get()
    trough=bpy.data.objects['RF_Soft-smoke key trough']
    ev=cover.evaluated_get(graph);inv=ev.matrix_world.inverted()
    def ray_at(x,y):
        point=trough.matrix_world@Vector((x,y,.030))
        d=(trough.matrix_world.to_3x3()@Vector((0,0,-1))).normalized()
        hit,_,_,_=ev.ray_cast(inv@point,(inv.to_3x3()@d).normalized())
        return bool(hit)
    rays={name:ray_at(x,y) for name,x,y in [('center',0,0),('start',.011,0),('return',-.011,0),
          ('near_lip',0,-.0095),('far_lip',0,.0095)]}
    assert not nonmanifold and signed_volume>0,(path,nonmanifold,signed_volume)
    assert list(rays.values())==[False,False,False,True,True],(path,rays)
    samples={}
    regions={'p1':(1,72),'p5':(73,145)} if 'Last Fold' in path.name else {'p2':(49,84),'p3':(85,120),'p4':(121,192)}
    for shot,(start,end) in regions.items():
        max_extent=[0,0];intersecting=0;visible=0
        for f in range(start,end+1):
            sc.frame_set(f);gr=bpy.context.evaluated_depsgraph_get();camera=sc.camera
            # Sample the entire window including both cap silhouettes and both long lips.
            hits=[];occlusion_checks=[]
            for x in (-.024,-.020,-.014,-.010,0,.010,.014,.020,.024):
                for y in (-.0074,0,.0074):
                    if abs(x)>.020 and abs(y)>.004:continue
                    w=trough.matrix_world@Vector((x,y,.0042));p=world_to_camera_view(sc,camera,w)
                    hits.append(p)
                    if p.z>0 and 0<=p.x<=1 and 0<=p.y<=1:
                        eye=camera.matrix_world.translation;direction=(w-eye).normalized()
                        hit,loc,_,_,ob,_=sc.ray_cast(gr,eye,direction,distance=(w-eye).length+.002)
                        occlusion_checks.append(not hit or (loc-w).length<=.003)
            if any(p.z>0 and 0<=p.x<=1 and 0<=p.y<=1 for p in hits):
                intersecting+=1
                extents=[(max(p[i] for p in hits)-min(p[i] for p in hits))*r for i,r in enumerate((sc.render.resolution_x,sc.render.resolution_y))]
                max_extent=[max(a,b) for a,b in zip(max_extent,extents)]
            if any(occlusion_checks):visible+=1
        samples[shot]={'frames_sampled':end-start+1,'window_projects_inside_frame':intersecting,
                       'any_socket_probe_within_3mm_of_nearest_visible_surface':visible,
                       'maximum_projected_span_px':[round(v,2) for v in max_extent]}
    result[path.relative_to(root).as_posix()]={'mesh_sha256':digest.hexdigest(),'mesh_vertices':len(mesh.vertices),
            'nonmanifold_edges':nonmanifold,'signed_mesh_volume_m3':round(signed_volume,9),'rays_hit_shell':rays,'shot_projection':samples}
assert len(set(row['mesh_sha256'] for row in result.values()))==1
assert len(result)==4
(root/'proof'/'control-opening.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2))
