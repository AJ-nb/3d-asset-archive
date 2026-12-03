"""Render a matched neutral, extracted clean tank close-up from the opened master."""
from pathlib import Path
from math import radians
import sys
import bpy

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'build'))
import studio

s=bpy.context.scene
studio.gpu()
s.timeline_markers.clear()
for ob in s.objects:
    if ob.animation_data and ob.animation_data.action: ob.animation_data.action=None
s.frame_set(1)
args=sys.argv[sys.argv.index('--')+1:]
label='waste' if 'waste' in args[1:] else 'clean'
side=-1 if label=='waste' else 1
tank=bpy.data.objects['Dock_'+label+'_tank_lift']
dock=bpy.data.objects['Dock_Root']
dock.location=(0,0,0)
dock.rotation_euler=(0,0,0)
tank.location.z=.472
opened='open' in args[1:]
if opened:
    bpy.data.objects['Dock_'+label+'_tank_lid_hinge'].rotation_euler.x=-radians(85)
members=set(tank.children_recursive)
for ob in s.objects:
    if ob.type in ('MESH','CURVE','FONT','SURFACE'):
        ob.hide_render=ob not in members
    if ob.type=='LIGHT':
        ob.hide_render=True
s.render.resolution_x=840
s.render.resolution_y=620
s.render.resolution_percentage=100
s.cycles.samples=64
s.render.use_compositing=False
s.render.film_transparent=False
s.view_settings.exposure=-.40
s.world.node_tree.nodes['Background'].inputs[0].default_value=(.33,.39,.46,1)
s.world.node_tree.nodes['Background'].inputs[1].default_value=.47
target=(side*.083,.12,.577)
if opened:
    target=(side*.083,.149,.649)
    s.camera=studio.camera('QA | open reservoir',(side*-.43,-.52,.99),target,.606,perspective=True)
else:
    s.camera=studio.camera('QA | removable tank side',(side*-.48,-.79,.73),target,.396,perspective=True)
studio.light('QA | tank left softbox',(side*-.44,-.28,.94),target,(.38,.64),14,(.96,.98,1))
studio.light('QA | tank upper strip',(side*.66,.21,.94),target,(.12,.67),19,(.88,.94,1))
studio.light('QA | tank edge',(side*-.12,.62,.69),target,(.37,.42),8.5,(1,.95,.89))
s.render.image_settings.color_mode='RGB'
s.render.filepath=str(Path(args[0]).resolve())
bpy.ops.render.render(write_still=True)

