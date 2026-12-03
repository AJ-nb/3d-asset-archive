"""Macro index finger, short natural nail and measured pad compression for the Start key."""
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector


def make_surface(material):
    skin=material('Performer | warm skin, subsurface',(.46,.202,.125),.44)
    nt=skin.node_tree;nodes=nt.nodes;links=nt.links.new
    p=nodes['Principled BSDF']
    p.inputs['Subsurface Weight'].default_value=.24;p.inputs['Subsurface Scale'].default_value=.0012
    p.inputs['Subsurface Radius'].default_value=(1,.44,.24);p.inputs['Specular IOR Level'].default_value=.37
    tex=nodes.new('ShaderNodeTexCoord')
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=180
    noise.inputs['Detail'].default_value=3;links(tex.outputs['Object'],noise.inputs['Vector'])
    colors=nodes.new('ShaderNodeValToRGB')
    colors.color_ramp.elements[0].color=(.38,.140,.078,1);colors.color_ramp.elements[1].color=(.61,.303,.18,1)
    links(noise.outputs['Fac'],colors.inputs['Fac'])
    pigment=nodes.new('ShaderNodeTexImage')
    pigment.image=bpy.data.images.load(str(Path(__file__).with_name('skin-pigment.png')),check_existing=True)
    pigment.image.colorspace_settings.name='Non-Color';pigment.image.pack()
    links(tex.outputs['UV'],pigment.inputs['Vector'])
    tint=nodes.new('ShaderNodeMixRGB');tint.blend_type='OVERLAY';tint.inputs[0].default_value=.70
    links(colors.outputs[0],tint.inputs[1]);links(pigment.outputs[0],tint.inputs[2]);links(tint.outputs[0],p.inputs['Base Color'])
    image=bpy.data.images.load(str(Path(__file__).with_name('skin-relief.png')),check_existing=True)
    image.colorspace_settings.name='Non-Color';image.pack()
    relief=nodes.new('ShaderNodeTexImage');relief.image=image
    links(tex.outputs['UV'],relief.inputs['Vector'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.46;bump.inputs['Distance'].default_value=.00022
    links(relief.outputs['Color'],bump.inputs['Height']);links(bump.outputs[0],p.inputs['Normal'])
    return skin


def nail(hand,back,side,up,mesh,material):
    plate=material('Performer | unpolished natural nail',(.46,.22,.16),.32)
    tree=plate.node_tree;nodes=tree.nodes;p=nodes['Principled BSDF']
    p.inputs['Subsurface Weight'].default_value=.14;p.inputs['Subsurface Scale'].default_value=.00075
    p.inputs['Transmission Weight'].default_value=.10
    p.inputs['Coat Weight'].default_value=.20;p.inputs['Coat Roughness'].default_value=.24
    color=nodes.new('ShaderNodeVertexColor');color.layer_name='Nail bed, moon and edge';tree.links.new(color.outputs['Color'],p.inputs['Base Color'])
    tex=nodes.new('ShaderNodeTexCoord');striations=nodes.new('ShaderNodeTexWave')
    striations.wave_type='BANDS';striations.bands_direction='X';striations.inputs['Scale'].default_value=15
    striations.inputs['Distortion'].default_value=.28;tree.links.new(tex.outputs['UV'],striations.inputs['Vector'])
    relief=nodes.new('ShaderNodeBump');relief.inputs['Strength'].default_value=.16;relief.inputs['Distance'].default_value=.000026
    tree.links.new(striations.outputs['Fac'],relief.inputs['Height']);tree.links.new(relief.outputs[0],p.inputs['Normal'])
    values=[];verts=[];faces=[];num=32;levels=22
    bpy.context.view_layer.update()
    evaluated=hand.evaluated_get(bpy.context.evaluated_depsgraph_get())
    def surface(t,v):
        start=-.00465+.00165*abs(t)**2.7;end=.0089-.0029*abs(t)**2.55
        u=start*(1-v)+end*v
        width=.00455+.0012*(math.sin(math.pi*v)**.7)+.00027*(1-v)
        y=t*width+.00018*math.sin(v*math.pi)
        hit,pos,normal,_=evaluated.ray_cast(back*u+side*y+up*.035,-up)
        if not hit:raise ValueError(('nail point',t,v))
        return pos,normal.normalized()
    for j in range(levels+1):
        v=j/levels
        for i in range(num+1):
            t=2*i/num-1;pos,normal=surface(t,v)
            bulge=.000055+.00014*(1-t*t)*math.sin(math.pi*v)
            verts.append(tuple(pos+normal*bulge))
            edge=math.exp(-(v/.058)**4);moon=.28*math.exp(-((1-v)/(max(.025,.11*(1-.60*t*t))))**3)
            value=Vector((.76,.335,.25)).lerp(Vector((.81,.64,.47)),edge*.82).lerp(Vector((.81,.46,.34)),moon)
            value*=1+.023*math.cos(t*29+v*.72)-.035*abs(t)**2
            values.append((*value,1))
            if i and j:
                n=j*(num+1)+i;faces.append((n-num-2,n-num-1,n,n-1))
    obj=mesh('Performer | short translucent index nail',verts,faces,[plate]);obj.parent=hand
    attr=obj.data.color_attributes.new(name='Nail bed, moon and edge',type='FLOAT_COLOR',domain='POINT')
    for item,v in zip(attr.data,values):item.color=v
    uv=obj.data.uv_layers.new(name='Longitudinal growth lines')
    for face in obj.data.polygons:
        if face.normal.dot(up)<0:face.flip()
        face.use_smooth=True
        for ix in face.loop_indices:
            j,i=divmod(obj.data.loops[ix].vertex_index,num+1)
            uv.data[ix].uv=(i/num,j/levels)
    thick=obj.modifiers.new('Free keratin edge, 0.14 mm','SOLIDIFY');thick.thickness=.00014
    # Embed the cuticle and lateral nail folds in the surrounding skin.
    cuticle=material('Performer | proximal nail fold',(.45,.182,.115),.51)
    curve=bpy.data.curves.new('Nail fold around lateral walls','CURVE');curve.dimensions='3D';curve.resolution_u=4
    curve.bevel_depth=.000095;curve.bevel_resolution=2
    points=[(-1,j/22) for j in range(3,23)]+[(j/12,1) for j in range(-11,13)]+[(1,j/22) for j in range(21,2,-1)]
    spline=curve.splines.new('POLY');spline.points.add(len(points)-1)
    for i,(pt,(t,v)) in enumerate(zip(spline.points,points)):
        pos,n=surface(t,v);pt.co=(*(pos+n*.000035),1);pt.radius=min(1,.12+min(i,len(points)-1-i)/7)
    fold=bpy.data.objects.new('Performer | nail fold',curve);bpy.context.collection.objects.link(fold);curve.materials.append(cuticle);fold.parent=hand


def finger(center,mesh,material):
    back=Vector((-.69,.31,.64)).normalized()
    side=back.cross(Vector((0,0,1))).normalized();up=side.cross(back).normalized()
    up=(up*math.cos(.37)-side*math.sin(.37)).normalized();side=back.cross(up).normalized()
    profile=[(-8,.45,.5),(-7.65,2.0,2.1),(-6.8,4.2,3.45),(-5.1,6.2,4.9),(-2.7,7.8,5.9),
             (.2,8.1,6.4),(4.3,8.2,6.65),(8.1,7.85,6.5),(11.5,7.45,6.23),(14,7.48,6.35),
             (16.5,7.82,6.55),(19.5,7.63,6.45),(22,7.4,6.25),(28,7.7,6.45),(34,8.0,6.75),
             (38,8.55,7.45),(41,8.5,7.4),(46,8.1,7.0),(57,8.4,7.35),(73,9.25,8.15),(84,10,8.65)]
    from bisect import bisect_right
    base=profile[:]
    for mm in [12+i*.52 for i in range(21)]+[34+i*.60 for i in range(17)]:
        j=bisect_right([r[0] for r in base],mm)-1
        u1,w1,h1=base[j];u2,w2,h2=base[j+1]
        if abs(mm-u1)<.1 or abs(mm-u2)<.1:continue
        mix=(mm-u1)/(u2-u1);profile.append((mm,w1+(w2-w1)*mix,h1+(h2-h1)*mix))
    profile.sort();verts=[];faces=[];n=64
    for j,(mm,ry,rz) in enumerate(profile):
        u=mm*.001
        centerline=back*u+up*(-.0012*math.exp(-((mm-4)/8)**2)+.0031*math.exp(-((mm-38)/18)**2))
        for i in range(n):
            a=2*math.pi*i/n;s=math.sin(a);c=math.cos(a)
            palmar=(1-s)/2
            dorsal_z=rz*.001*math.copysign(abs(s)**.88,s)
            arc=(a-math.pi/2+math.pi)%(2*math.pi)-math.pi
            dorsal_z-=math.exp(-(arc/1.19)**4)*sum(depth*math.exp(-((mm-k-1.45*arc*arc)/.40)**2)
                         for k,depth in [(14.8,.00016),(16.2,.00028),(17.6,.00022),(37.8,.00025),(39.7,.00017)])
            fullness=.0006*palmar*math.exp(-((mm-1)/8)**2)
            verts.append(tuple(centerline+side*(c*ry*.001*(1+.035*c))+up*(dorsal_z-fullness)))
            if j:
                k=(i+1)%n;faces.append(((j-1)*n+i,j*n+i,j*n+k,(j-1)*n+k))
    faces.extend((tuple(range(n)),tuple(reversed(range((len(profile)-1)*n,len(profile)*n)))))
    skin=make_surface(material);hand=mesh('Performer | bare index finger',verts,faces,[skin])
    bm=bmesh.new();bm.from_mesh(hand.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(hand.data);bm.free();hand.data.update()
    uv=hand.data.uv_layers.new(name='Physical fingertip ridges')
    for face in hand.data.polygons:
        face.use_smooth=True
        ids=[hand.data.loops[ix].vertex_index%n for ix in face.loop_indices]
        seam=max(ids)-min(ids)>n//2
        for ix in face.loop_indices:
            v=hand.data.loops[ix].vertex_index;j,i=divmod(v,n)
            uv.data[ix].uv=((profile[j][0]+8)/92,1 if seam and i==0 else i/n)
    sub=hand.modifiers.new('Soft fingertip silhouette','SUBSURF');sub.levels=2;sub.render_levels=2
    hand.shape_key_add(name='Rest')
    squeeze=hand.shape_key_add(name='Pad compression against key')
    bottom=min(v[2] for v in verts)
    for i,(x,y,z) in enumerate(verts):
        squeeze.data[i].co.z+=.00059*math.exp(-((z-bottom)/.0018)**2)
    def low(value):
        squeeze.value=value;bpy.context.view_layer.update()
        ev=hand.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return min((v.co.copy() for v in ev.data.vertices),key=lambda p:p.z)
    rest=low(0);loaded=low(1);low(0)
    nail(hand,back,side,up,mesh,material)
    root=Vector(center)-rest
    for f,x,y,z,load in [(1,-.022,.008,.053,0),(9,-.017,.006,.040,0),(20,-.004,.001,.012,0),(26,0,0,.001,0),
                          (27,0,0,0,0),(30,0,0,-.00043,1),(34,0,0,-.00043,1),(36,0,0,.00025,0),
                          (43,-.004,.001,.015,0),(56,-.024,.004,.052,0),(72,-.041,.007,.076,0)]:
        hand.location=root+Vector((x,y,z))-(loaded-rest)*load;hand.keyframe_insert('location',frame=f)
        squeeze.value=load;squeeze.keyframe_insert('value',frame=f)
    return hand
