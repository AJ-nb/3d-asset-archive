"""Standalone master audit and matched Cycles lighting comparisons. Does not save the master."""
from pathlib import Path
import math, sys, json, hashlib
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from itertools import combinations
here=Path(__file__).resolve().parent
base=here.parent
sys.path.insert(0,str(base/'build'))
import studio, surface_revision, rig_revision
sys.path.insert(0,str(here))
import surface_clearance
s=bpy.context.scene
studio.gpu()
s.render.resolution_x,s.render.resolution_y=780,405
s.render.resolution_percentage=100
s.cycles.samples=64
s.cycles.use_denoising=True
s.render.use_file_extension=True
s.use_nodes=False
s.render.film_transparent=False
for marker in list(s.timeline_markers):
    s.timeline_markers.remove(marker)
r=bpy.data.objects['RobotRoot']
r.animation_data_clear()
r.location=(0,0,0)
r.rotation_euler=(0,0,0)
for ob in list(s.objects):
    if ob.name=='Dock_Root':
        ob.animation_data_clear()
        ob.location=(5,5,0)
floor=bpy.data.objects.get('Stage | continuous sweep')
if floor: floor.hide_render=True
s.view_layers[0].use_pass_cryptomatte_object=False
f=studio.camera('Surface QA | frontal',(.06,-.53,.105),(0,-.162,.056),.170,perspective=True)
u=studio.camera('Surface QA | roller pair',(.035,.115,.62),(0,.039,.082),.207,perspective=True)
bar=studio.light('Surface QA | tall card',(-.23,-.37,.19),(0,-.162,.055),(.04,.38),4.5,(.90,.94,1))
under=studio.light('Surface QA | undercarriage diffuse',(-.12,.14,.46),(0,.04,.082),(.35,.35),2.2,(1,.98,.95))
second=studio.light('Surface QA | moving check card',(.22,-.39,.11),(0,-.162,.055),(.019,.32),5.5,(1,.96,.92))
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
arg=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else None
out=arg if arg else here/'surface_work'
out.mkdir(exist_ok=True)
def render(phase):
    for tag,camera in [('sensor',f),('sensor-strip',f),('brush',u)]:
        r.location=(0,0,.100 if tag=='brush' else 0)
        r.rotation_euler=(math.pi if tag=='brush' else 0,0,0)
        s.camera=camera
        bar.hide_render=(tag=='sensor-strip')
        second.hide_render=(tag!='sensor-strip')
        under.hide_render=(tag!='brush')
        s.render.filepath=str(out/(phase+'-'+tag+'.png'))
        bpy.ops.render.render(write_still=True)
def stats(ob):
    graph=bpy.context.evaluated_depsgraph_get()
    ev=ob.evaluated_get(graph)
    mesh=ev.to_mesh()
    bm=bmesh.new();bm.from_mesh(mesh)
    vol=bm.calc_volume(signed=True)
    faces=[tuple(p.vertices) for p in mesh.polygons]
    tree=BVHTree.FromPolygons([v.co for v in mesh.vertices],faces)
    self_crossings=sum(a<b and not set(faces[a]).intersection(faces[b])
                       for a,b in tree.overlap(tree))
    data={'vertices':len(bm.verts),'faces':len(bm.faces),'volume_mm3':round(vol*1e9,3),
          'boundary_or_overconnected_edges':sum(not e.is_manifold for e in bm.edges),
          'inconsistent_winding':sum(not e.is_contiguous for e in bm.edges if e.is_manifold),
          'nonadjacent_face_crossings':self_crossings,
          'zero_area':sum(f.calc_area()<=1e-16 for f in bm.faces)}
    bm.free();ev.to_mesh_clear()
    if self_crossings or data['boundary_or_overconnected_edges'] or data['zero_area'] or data['inconsistent_winding'] or vol<=0:
        raise ValueError(str((ob.name,data)))
    return data
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
if not r.get('surface_revision'):
    render('before')
    (out/'baseline-hash.txt').write_text(sha(bpy.data.filepath))
    print('Generated V2 baseline')
    raise SystemExit(0)
assert bpy.data.objects.get('RF_Optical diaphragm seat 1')
assert r.get('surface_revision')=='P2-V3.4', 'This master predates the final roller fit'
objects_before=len(bpy.data.objects)
names=surface_revision.apply()
assert names==surface_revision.apply() and len(bpy.data.objects)==objects_before and len(names)==33
data={name:stats(bpy.data.objects[name]) for name in names}
roller_pairs={}
for sign in (-1,1):
    ob=surface_revision.part('Helical sweeper fins '+str(sign))
    radius=max(math.hypot(v.co.y,v.co.z) for v in ob.data.vertices)
    assert abs(radius-.0169)<1e-7
    group=[ob,surface_revision.part('Main roller core '+str(sign))]
    group.extend(surface_revision.part('Brush ferrule '+str((x,sign))) for x in (-42.5,42.5))
    trees={}
    for obj in group:
        ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh=ev.to_mesh()
        trees[obj.name]=BVHTree.FromPolygons([ev.matrix_world@v.co for v in mesh.vertices],
                                             [tuple(p.vertices) for p in mesh.polygons])
        ev.to_mesh_clear()
    for a,b in combinations(trees,2):
        crossings=len(trees[a].overlap(trees[b]))
        roller_pairs[a+' / '+b]=crossings
        assert not crossings,(a,b,crossings)
survey=surface_clearance.check(set(names))
render('after')
report={'source':Path(bpy.data.filepath).name,'master_sha256':sha(bpy.data.filepath),'surface_script_sha256':sha(base/'build/surface_revision.py'),'blender':bpy.app.version_string,'shader':'Cycles / AgX',
        'evaluated_mesh_checks':data,'all_renderable_product_neighbours':survey,'reapplied_idempotently':True,'roller_rotating_part_crossings':roller_pairs,'comparison':'The updated underside includes the companion rig_revision pocket and open keeper.','scenes_rendered':['front neutral softbox','front grazing strip','roller underside'],
        'official_sources':['https://store.dji.com/cn/product/romo-2-series-cleaning-accessory-kit','https://store.dji.com/si/product/romo-rubber-roller-brush','https://www.mynewsdesk.com/uk/dji/images/romo-p2-anti-tangle-performance-dot-png-3531519'],
        'limits':'Photo-derived fascia tooling, lens cross-section, diaphragm and rubber wing thickness are estimates. Accessory dimensions refer to the pair with mounts, not to one rotor. Rig clearance is checked by the separate assembly audit.'}
((arg if arg else here)/'surface-qa.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('SURFACE OK',len(names),flush=True)
