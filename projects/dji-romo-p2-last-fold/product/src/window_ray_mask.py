"""Classify native pixel centers whose first un-refracted primary ray struck the removed surface."""
from pathlib import Path
import argparse
import json
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ap=argparse.ArgumentParser();ap.add_argument('--old',type=Path,required=True);ap.add_argument('--formed',type=Path,required=True)
ap.add_argument('--region',type=Path,required=True);ap.add_argument('--frames',type=int,nargs='+',required=True)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);region=a.region.resolve()
bpy.ops.wm.open_mainfile(filepath=str(a.old.resolve()))
sc=bpy.context.scene;name='RF_Clear sculpted top cover';shell=bpy.data.objects[name]
with bpy.data.libraries.load(str(a.formed.resolve()),link=False) as (src,dst):dst.meshes=[name]
def tree(mesh):return BVHTree.FromPolygons([p.co.copy() for p in mesh.vertices],[f.vertices[:] for f in mesh.polygons])
before=tree(shell.data);after=tree(dst.meshes[0])
trough=bpy.data.objects['RF_Soft-smoke key trough']
for f in a.frames:
    sc.frame_set(f);graph=bpy.context.evaluated_depsgraph_get();cam=sc.camera
    info=json.loads((region/f'f_{f:04}.json').read_text());left,top,right,bottom=info['bounds_top_down'];w,h=info['full_frame']
    mask=np.zeros((bottom-top,right-left),dtype=bool)
    coord=cam.data.view_frame(scene=sc);assert cam.data.type=='PERSP'
    xl=min(s.x for s in coord);xr=max(s.x for s in coord);yl=min(s.y for s in coord);yr=max(s.y for s in coord);z=coord[0].z
    eye=cam.matrix_world.translation;basis=cam.matrix_world.to_3x3()
    inverse=shell.matrix_world.inverted();eye_local=inverse@eye;basis_local=inverse.to_3x3()
    shell_to_tray=trough.matrix_world.inverted()@shell.matrix_world
    for j,y in enumerate(range(top,bottom)):
        sy=yl+(yr-yl)*(1-(y+.5)/h)
        for i,x in enumerate(range(left,right)):
            dx=xl+(xr-xl)*(x+.5)/w;direction=(basis@Vector((dx,sy,z))).normalized()
            ray=(basis_local@direction).normalized()
            former,_,_,dist=before.ray_cast(eye_local,ray)
            if former is None:continue
            q=shell_to_tray@former
            if abs(q.x)>.02531 or abs(q.y)>.00816:continue
            newer,_,_,current=after.ray_cast(eye_local,ray)
            if newer is not None and abs(dist-current)<.000015:continue
            sw=shell.matrix_world@former
            hit,loc,_,_,obj,_=sc.ray_cast(graph,eye,direction,distance=(sw-eye).length+.000035)
            if hit and obj.name==shell.name and (loc-sw).length<.00005:mask[j,i]=True
    np.save(region/f'mask_{f:04}.npy',mask)
    print('DIRECT_SHELL_COVERAGE',f,np.count_nonzero(mask),mask.shape,flush=True)
