"""Neutral cross-object checks and sampled roller sweep in evaluated master space."""
from itertools import combinations
from math import radians
import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree


def snapshot(obj,graph):
    ev=obj.evaluated_get(graph)
    mesh=ev.to_mesh()
    vertices=[ev.matrix_world@v.co for v in mesh.vertices]
    faces=[tuple(p.vertices) for p in mesh.polygons]
    ev.to_mesh_clear()
    return vertices,faces


def broad_shape(verts,faces):
    if not faces:return None
    bounds=[(min(v[j] for v in verts),max(v[j] for v in verts)) for j in range(3)]
    return bounds,BVHTree.FromPolygons(verts,faces)


def hits(a,b):
    if not a or not b:return 0
    if all(x0<=y1 and y0<=x1 for (x0,x1),(y0,y1) in zip(a[0],b[0])):
        return len(a[1].overlap(b[1]))
    return 0


def check(revised):
    graph=bpy.context.evaluated_depsgraph_get()
    root=bpy.data.objects['RobotRoot']
    obs=[o for o in root.children_recursive if o.type in ('MESH','CURVE','FONT') and not o.hide_render]
    geometries={o.name:snapshot(o,graph) for o in obs}
    figures={n:broad_shape(*data) for n,data in geometries.items()}
    neutral=0
    for a,b in combinations(figures,2):
        if a not in revised and b not in revised:continue
        neutral+=1
        count=hits(figures[a],figures[b])
        if count:raise ValueError(('Neutral product intersection',a,b,count))
    sweeps=[]
    for side in ('RF_Roller_L','RF_Roller_R'):
        axis=bpy.data.objects[side]
        names=[o.name for o in axis.children_recursive if o.name in revised]
        assert len(names)==4
        fixed={n:shape for n,shape in figures.items() if n not in names}
        for angle in range(0,360,5):
            matrix=axis.matrix_world@Matrix.Rotation(radians(angle),4,'X')@axis.matrix_world.inverted()
            for name in names:
                verts,faces=geometries[name]
                moved=broad_shape([matrix@v for v in verts],faces)
                for n,shape in fixed.items():
                    count=hits(moved,shape)
                    if count:raise ValueError(('Rotating product intersection',name,n,angle,count))
        sweeps.append(dict(axis=side,rotating=names,targets=len(fixed),sampled_angles=72,degree_increment=5))
    return dict(renderable_robot_components=len(figures),neutral_revised_components=len(revised),neutral_pairs=neutral,
                sweeps=sweeps,detected_crossings=0,
                limits='Broad-phase axis-aligned bounds followed by triangle BVH. Finite samples detect observed surface crossings. They do not prove mechanical tolerance or continuous collision clearance.')
