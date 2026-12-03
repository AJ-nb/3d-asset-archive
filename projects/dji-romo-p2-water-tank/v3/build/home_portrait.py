"""Photograph the saved product in a residential corner. Run with Blender -b -P."""
import argparse
import hashlib
import math
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'build'))
import studio


def finish(name, base, roughness, texture=0.):
    material=bpy.data.materials.new('Room | '+name)
    material.use_nodes=True
    tree=material.node_tree
    shader=tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value=(*base,1)
    shader.inputs['Roughness'].default_value=roughness
    if texture:
        pos=tree.nodes.new('ShaderNodeNewGeometry')
        pore=tree.nodes.new('ShaderNodeTexNoise')
        pore.inputs['Scale'].default_value=texture
        pore.inputs['Detail'].default_value=2
        tree.links.new(pos.outputs['Position'],pore.inputs['Vector'])
        bump=tree.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.15
        bump.inputs['Distance'].default_value=.00013
        tree.links.new(pore.outputs['Fac'],bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'],shader.inputs['Normal'])
    return material


def panel(name, center, dimensions, mat, radius=0.):
    bpy.ops.mesh.primitive_cube_add(size=1,location=center)
    obj=bpy.context.object
    obj.name='Room | '+name
    obj.dimensions=dimensions
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    obj.data.materials.append(mat)
    if radius:
        bevel=obj.modifiers.new('Edge finish','BEVEL')
        bevel.width=radius
        bevel.segments=3
        obj.modifiers.new('Face normals','WEIGHTED_NORMAL')
    return obj


def photograph(proof, save_only):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'model/ROMO-P2-V3.blend'))
    scene,robot,dock=studio.scene_info()
    studio.gpu()
    scene.frame_set(1)
    for mark in list(scene.timeline_markers):
        scene.timeline_markers.remove(mark)
    for obj in (robot,dock):
        obj.animation_data_clear()
    for obj in scene.objects:
        if obj.type=='LIGHT':
            obj.hide_render=True
    bpy.data.objects['Stage | continuous sweep'].visible_camera=False
    bpy.data.objects['Stage | continuous sweep'].hide_render=True
    bpy.data.objects['Stage | continuous sweep'].animation_data_clear()
    room=bpy.data.collections.new('SET | Window and limestone interior')
    scene.collection.children.link(room)
    bpy.context.view_layer.active_layer_collection=bpy.context.view_layer.layer_collection.children[room.name]
    robot.location=(-.160,-.269,0)
    robot.rotation_euler=(0,0,-.065)
    dock.location=(.123,.100,0)
    dock.rotation_euler=(0,0,.025)

    floor=finish('satin grey limestone',(.26,.247,.220),.24,1250)
    joint=finish('limestone grout',(.168,.162,.148),.79)
    plaster=finish('large-format chalk plaster',(.455,.445,.413),.76,720)
    trim=finish('satin enamel',(.34,.332,.309),.44)
    oak=finish('smoked oak',(.119,.079,.045),.44,1100)
    dark=finish('joinery shadow',(.035,.040,.044),.63)
    panel('grout bed',(0,0,-.012),(6,6,.012),joint)
    # 90 x 60 cm stone slabs with inset 1.2 mm joints.
    for col in range(-2,4):
        for row in range(-3,3):
            panel(f'slab {col} {row}',(.9*col-.12,.6*row-.135,-.0075),
                  (.8988,.5988,.014),floor,.0005)
    panel('rear wall',(0,.456,1.12),(4,.12,2.24),plaster)
    panel('recessed base shadow',(0,.395,.023),(4,.012,.046),trim)
    panel('flush skirting',(0,.389,.022),(4,.009,.043),plaster,.001)
    # A shallow alcove and floating oak ledge behind the product.
    panel('alcove return',(-.785,.307,.62),(.190,.216,1.24),plaster,.005)
    panel('oak bench',(-1.215,.142,.405),(1.12,.34,.031),oak,.005)
    panel('bench support',(-.89,.245,.196),(.052,.14,.390),oak,.005)
    # Physical opening and mullions cast the separate bands of window light.
    panel('window sill',(-1.02,-.32,.085),(.09,2.1,.17),plaster)
    panel('outer jamb',(-1.02,.233,.78),(.08,.12,1.38),plaster)
    panel('inner mullion',(-1.02,-.69,.78),(.058,.045,1.38),trim)
    panel('dark room return',(1.51,.03,.82),(.08,2.5,1.64),dark)
    bg=scene.world.node_tree.nodes['Background']
    bg.inputs[0].default_value=(.74,.83,1,1)
    bg.inputs[1].default_value=.10
    studio.light('Room | window sky',(-1.29,-.44,.93),(.05,.0,.20),(.79,1.15),38,(.78,.87,1))
    studio.light('Room | bounce off opposite wall',(.65,-1.38,.70),(.05,.07,.19),(.67,.84),3.5,(1,.92,.80))
    sun=bpy.data.lights.new('Room | low winter sun','SUN')
    sun.energy=2.3
    sun.angle=math.radians(4.6)
    sun.color=(1,.907,.755)
    lamp=studio.item(sun.name,sun)
    lamp.location=(-2.7,-1.21,1.33)
    studio.aim(lamp,(0,.03,.12))
    camera=studio.camera('Room | low product pair',(.64,-1.84,.420),(-.035,-.016,.193),1.068,perspective=True)
    camera.data.dof.use_dof=True
    camera.data.dof.focus_distance=1.90
    camera.data.dof.aperture_fstop=16
    scene.camera=camera
    scene.name='ROMO P2 | Residential window light'
    scene.frame_end=1
    studio.mark('Residential window light',1,camera)
    scene.render.resolution_x,scene.render.resolution_y=2560,1720
    scene.render.resolution_percentage=37 if proof else 100
    scene.view_settings.exposure=-.24
    scene.cycles.samples=28 if proof else 224
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    if not proof:
        scene['master_sha256']=hashlib.sha256((ROOT/'model/ROMO-P2-V3.blend').read_bytes()).hexdigest()
        scene.render.filepath='//../stills/17-Window-light.png'
        studio.set_startup_view()
        studio.save('model/ROMO-P2-V3-Residential.blend')
    if save_only:
        return
    scene.render.filepath=str(ROOT/('work/window-light-test.png' if proof else 'stills/17-Window-light.png'))
    bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--proof',action='store_true')
    parser.add_argument('--save-only',action='store_true',help='Prepare the editable full-size scene without rendering.')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    photograph(args.proof,args.save_only)
