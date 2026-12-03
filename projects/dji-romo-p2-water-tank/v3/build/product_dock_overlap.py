"""Evaluate every robot product mesh against every station product mesh.

Run with Blender in the background. The model snapshots are read only.
Surfaces of the wheels, caster or flexible yarn contacting the drive surface
are recorded separately. Any other intersecting pair fails the check.
"""
import hashlib
import json
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

BASE=Path(__file__).resolve().parents[1]
FLOOR_NAMES={'D2.removable toeplate','D2.wash foundation','D2.wash plate'}

def running_contact(robot,station):
    on_floor=station in FLOOR_NAMES or station.startswith(('D2.toeplate wheel tread','D2.mop wash ribs','D2.wash nozzle','D2.drain channel edge'))
    compliant=robot=='RF_Free front caster wheel' or robot.startswith(('RF_Broken-chevron wheel tread','RF_Suspension tire','RF_Cut pile chenille yarn bundles'))
    return on_floor and compliant

class RigidParts:
    def __init__(self,root):
        self.objects=[o for o in bpy.data.objects[root].children_recursive if o.type in ('MESH','CURVE','SURFACE','FONT')]
        self.vertices=[];self.triangles=[];centers=[];radii=[]
        graph=bpy.context.evaluated_depsgraph_get()
        for obj in self.objects:
            ev=obj.evaluated_get(graph);m=ev.to_mesh();m.calc_loop_triangles()
            v=np.empty(3*len(m.vertices),np.float32);t=np.empty(3*len(m.loop_triangles),np.int32)
            m.vertices.foreach_get('co',v);m.loop_triangles.foreach_get('vertices',t)
            v=v.reshape(-1,3);self.vertices.append(v);self.triangles.append(t.reshape(-1,3));ev.to_mesh_clear()
            lo,hi=v.min(axis=0),v.max(axis=0)
            centers.append((lo+hi)*.5);radii.append((hi-lo)*.5)
        self.centers=np.asarray(centers);self.radii=np.asarray(radii)
        self.previous=[None]*len(self.objects);self.cached={}

    def pose(self):
        self.matrices=np.asarray([o.matrix_world for o in self.objects],dtype=np.float64)
        self.visible=np.asarray([not o.hide_render for o in self.objects],dtype=bool)
        linear=self.matrices[:,:3,:3]
        centers=1000*(np.einsum('nij,nj->ni',linear,self.centers)+self.matrices[:,:3,3])
        radii=1000*np.einsum('nij,nj->ni',np.abs(linear),self.radii)
        self.lo=centers-radii-.0001;self.hi=centers+radii+.0001

    def exact(self,index):
        m=self.matrices[index]
        if self.previous[index] is None or not np.array_equal(self.previous[index],m):
            v=(self.vertices[index]@m[:3,:3].T+m[:3,3])*1000
            self.cached[index]=[v.min(axis=0),v.max(axis=0),None,v]
            self.previous[index]=m.copy()
        return self.cached[index]

    def tree(self,i):
        v=self.exact(i)
        if v[2] is None:v[2]=BVHTree.FromPolygons(v[3].tolist(),self.triangles[i].tolist(),all_triangles=True)
        return v[2]

    def bounds(self):
        return self.lo[self.visible].min(axis=0),self.hi[self.visible].max(axis=0)

def inspect(scene,frames,robot,station):
    bad={};rolling={};rows=[];tested=0
    for f in frames:
        scene.frame_set(f);robot.pose();station.pose()
        rl,rh=robot.bounds();dl,dh=station.bounds()
        separation=float(np.linalg.norm(np.maximum(0,np.maximum(dl-rh,rl-dh))))
        row={'frame':f,'product_AABB_separation_lower_bound_mm':round(separation,3),'triangle_pairs':0,'unexpected':[]}
        if separation==0:
            for i,o in enumerate(robot.objects):
                if not robot.visible[i]:continue
                candidates=np.flatnonzero(station.visible & (robot.hi[i]>=station.lo).all(axis=1) & (robot.lo[i]<=station.hi).all(axis=1))
                if not candidates.size:continue
                low,high,*_=robot.exact(i)
                for j in candidates:
                    fixed_low,fixed_high,*_=station.exact(j)
                    if np.any(high<fixed_low) or np.any(low>fixed_high):continue
                    row['triangle_pairs']+=1
                    if not robot.tree(i).overlap(station.tree(j)):continue
                    fixed=station.objects[j].name
                    key=o.name+' / '+fixed
                    if running_contact(o.name,fixed):
                        rolling.setdefault(key,[]).append(f)
                    else:
                        bad.setdefault(key,[]).append(f);row['unexpected'].append(key)
        rows.append(row);tested+=row['triangle_pairs']
    return {'frames':list(frames),'narrow_phase_pairs':tested,'unexpected_surface_intersections':bad,
            'running_surface_contacts':rolling,'samples':rows,'pass':not bad}

def examine(path,groups):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    s=bpy.context.scene;s.frame_set(1)
    robot=RigidParts('RobotRoot');dock=RigidParts('Dock_Root')
    return {'source':str(path.relative_to(BASE)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'robot_geometry_count':len(robot.objects),'station_geometry_count':len(dock.objects),
            'groups':{k:inspect(s,frames,robot,dock) for k,frames in groups.items()}}

if __name__=='__main__':
    film_groups={'preceding_five_shots':range(1,271),'approach':range(271,351),'last_independent_pair':range(351,433)}
    result={'method':'Local evaluated rigid triangles, per-frame world matrices, transformed AABB broad phase and exact triangle BVH overlap. All dimensions in mm. Separate products only. AABB separation is a conservative lower bound on product distance. Coplanar contact is checked by the signed wheel/ground sampling in docking-path.json.',
            'frames_include_endpoints':True,'sources':{}}
    scenes=[('wide','film/ROMO-P2-V3-wide.blend',film_groups),('vertical','film/ROMO-P2-V3-vertical.blend',film_groups),
            ('master','model/ROMO-P2-V3.blend',{'all_studio_compositions':range(1,14)}),
            ('service','model/ROMO-P2-V3-Service.blend',{'full_service_cycle':range(1,122)})]
    for key,file,groups in scenes:
        result['sources'][key]=examine(BASE/file,groups)
    result['pass']=all(g['pass'] for s in result['sources'].values() for g in s['groups'].values())
    (BASE/'qa/product-to-station.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    if not result['pass']:raise RuntimeError('Unexpected product contacts: see product-to-station.json')
    print('No unintended inter-product intersections across both full films, studio compositions or service.')
