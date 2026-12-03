"""Assembly-specific manufacturing details for the editable P2 reconstruction (metres)."""
import math
import bpy
import bmesh
from mathutils import Vector

def trim_mould_radii(dock):
    for ob in dock.children_recursive:
        radius = None
        if ' low socket ' in ob.name:
            radius = .000105
        elif ob.name == 'D2.elliptic cap in face':
            radius = .00043
        elif ob.name == 'D2.power lead recess':
            radius = .00014
        elif ob.name.endswith(' keyed case'):
            radius = .00105
        if radius is not None:
            bevel = next(m for m in ob.modifiers if m.type == 'BEVEL')
            bevel.width = radius

def close_fibre_ends(robot):
    for ob in robot.children_recursive:
        if not ob.name.startswith('RF_Overlocked mop yarn outer edge'): continue
        bm=bmesh.new()
        bm.from_mesh(ob.data)
        caps=bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=4)['faces']
        if len(caps)!=424: raise ValueError((ob.name,len(caps)))
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()
    # The editable tube stays a curve. Weld only coincident cap/end-ring vertices
    # on evaluation, so the closed solid also travels correctly through glTF.
    for ob in bpy.context.scene.objects:
        if ob.type not in ('CURVE','FONT'): continue
        if ob.type=='CURVE' and not (ob.data.use_fill_caps and any(not s.use_cyclic_u for s in ob.data.splines)): continue
        if ob.type=='FONT' and not (ob.data.extrude or ob.data.bevel_depth):continue
        mod=ob.modifiers.new('Join evaluated cap rings','WELD')
        mod.merge_threshold=2e-7

def drill(blanks, field, axis):
    """Use the former field markings to locate individually recessed, bevelled mouths."""
    axis=Vector(axis)
    across=axis.cross(Vector((0,0,1))).normalized()
    up=axis.cross(across)
    coords=[]
    for face in field.data.polygons:
        points=[field.data.vertices[i].co for i in face.vertices]
        p=sum(points,Vector())/len(points)
        radius=(points[0]-p).length
        coords.append((p,radius))
    bpy.context.view_layer.update()
    for name,accept in blanks:
        ob=bpy.data.objects[name]
        verts=[]; faces=[]
        samples=[]
        for p,r in coords:
            if not accept(p): continue
            local=ob.matrix_world.inverted() @ (field.matrix_world @ p)
            graph=bpy.context.evaluated_depsgraph_get()
            ev=ob.evaluated_get(graph)
            hit,pos,normal,_=ev.ray_cast(local+axis*.005,-axis,distance=.016)
            if not hit: raise ValueError(('missing panel at vent',name,local))
            samples.append(pos.copy())
            start=len(verts)
            for dz,rad in ((-.0013,r*.81),(-.00115,r*.91),(-.00020,r*.91),(-.00006,r*.94),(.00006,r),(.0008,r)):
                for i in range(16):
                    t=math.tau*i/16
                    verts.append(pos+axis*dz+rad*(across*math.cos(t)+up*math.sin(t)))
            for j in range(5):
                for i in range(16):
                    a=start+j*16
                    faces.append((a+i,a+(i+1)%16,a+16+(i+1)%16,a+16+i))
            faces.extend((tuple(start+i for i in reversed(range(16))),tuple(start+80+i for i in range(16))))
        mesh=bpy.data.meshes.new('Vent boring tool');mesh.from_pydata(verts,[],faces);mesh.update()
        tool=bpy.data.objects.new(mesh.name,mesh);ob.users_collection[0].objects.link(tool)
        tool.matrix_world=ob.matrix_world.copy()
        mesh.materials.append(field.data.materials[0])
        m=ob.modifiers.new('Individual recessed grille mouths','BOOLEAN')
        m.operation='DIFFERENCE';m.solver='EXACT';m.material_mode='TRANSFER';m.object=tool
        # Material transfer and relief are baked into an ordinary editable mesh.
        bpy.context.view_layer.objects.active=ob
        for mod in list(ob.modifiers):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(tool,do_unlink=True);bpy.data.meshes.remove(mesh)
        bpy.context.view_layer.update()
        floor_depths=[]
        for p in samples:
            hit,pos,_,_=ob.ray_cast(p+axis*.003,-axis)
            if not hit: raise ValueError(('vent floor missing',name))
            floor_depths.append((p-pos).dot(axis)*1000)
        if min(floor_depths)<1.27 or max(floor_depths)>1.33: raise ValueError((name,min(floor_depths),max(floor_depths)))
        ob['relief_count']=len(samples)
        ob['modeled_relief_mm']=1.30
        ob['relief_basis']='Field arrangement from reference. Recess section and depth estimated for optical relief.'
    bpy.data.objects.remove(field,do_unlink=True)

def apply(robot,dock):
    from upper_castings import top_castings, flared_return
    top_castings()
    flared_return()
    trim_mould_radii(dock)
    close_fibre_ends(robot)
    drill([('D2.curved intake elbow neck',lambda p:True)],bpy.data.objects['D2.intake perforation field'],(0,-1,0))
    drill([('D2.vent output grille',lambda p:p.x>.05),('D2.rear structural spine',lambda p:p.x<=.05)],bpy.data.objects['D2.rear ventilation perforations'],(0,1,0))
