"""Form a through-opening above the original two-key tray and fit the finger to the key."""
import math
import bpy
from mathutils import Vector


def cut_key_window():
    cover=bpy.data.objects['RF_Clear sculpted top cover']
    if cover.get('formed_key_socket'):return
    trough=bpy.data.objects['RF_Soft-smoke key trough']
    # The transparent cover ends over the existing tray flange, leaving its perimeter supported.
    width,height,radius=.0506,.0163,.00805
    outline=[]
    for sx,sy,angle in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for j in range(21):
            a=math.radians(angle+90*j/20)
            outline.append((sx*(width/2-radius)+radius*math.cos(a),
                            sy*(height/2-radius)+radius*math.sin(a)))
    n=len(outline)
    pts=[trough.matrix_world@Vector((x,y,z)) for z in (-.009,.012) for x,y in outline]
    faces=[tuple(reversed(range(n))),tuple(range(n,n*2))]
    faces.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
    geometry=bpy.data.meshes.new('Control well forming tool')
    geometry.from_pydata(pts,[],faces);geometry.update()
    tool=bpy.data.objects.new(geometry.name,geometry);bpy.context.collection.objects.link(tool)
    mod=cover.modifiers.new('Form two-key tray opening','BOOLEAN')
    mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=tool
    bpy.context.view_layer.objects.active=cover
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool,do_unlink=True)
    if geometry.users==0:bpy.data.meshes.remove(geometry)
    cover['formed_key_socket']='50.6 × 16.3 mm; supported by the existing 52.2 × 17.8 mm tray flange. Scene reconstruction.'


def fit_pressure(sc,hand,parts):
    # Evaluate the unmodified ease and soft-tissue deformation before adding contact keys.
    poses=[]
    for tick in range(26*8,37*8+1):
        frame=tick/8
        sc.frame_set(int(frame),subframe=frame-int(frame));graph=bpy.context.evaluated_depsgraph_get()
        ev=hand.evaluated_get(graph)
        low=min((ev.matrix_world@v.co for v in ev.data.vertices),key=lambda q:q.z)
        location=hand.location.copy()
        if 27<=frame<=36:
            faces=[]
            for part in parts:
                key=part.evaluated_get(graph);inv=key.matrix_world.inverted()
                cast=inv@Vector((low.x,low.y,.15))
                axis=(inv.to_3x3()@Vector((0,0,-1))).normalized()
                hit,p,_,_=key.ray_cast(cast,axis)
                if hit:faces.append((key.matrix_world@p).z)
            if frame<=34:clearance=.000025
            elif frame<=35:clearance=.000025+(.00016-.000025)*(frame-34)**1.6
            else:clearance=.00016+(.000475-.00016)*(frame-35)**1.4
            location.z+=max(faces)+clearance-low.z
        poses.append((frame,location))
    for frame,location in poses:
        hand.location=location;hand.keyframe_insert('location',frame=frame)
    sc.frame_set(1)
