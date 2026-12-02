"""Editable staged debris with first motion driven by the actual moving rotor geometry."""
def add_debris_fx(robot):
    import bpy, math, random
    from mathutils import Vector
    rng=random.Random(481)
    sc=bpy.context.scene
    first=sc.frame_current
    layer=bpy.data.collections.new('FX | Collection mechanics');sc.collection.children.link(layer)
    keys=(-1,1)
    points={s:[] for s in keys}; rollers={s:[] for s in keys};body=[]
    for f in range(193,289):
        sc.frame_set(f)
        body.append(robot.matrix_world.translation.copy())
        for s in keys:
            hub=bpy.data.objects['RF_SideBrushRotor_'+('L' if s<0 else 'R')]
            strips=[]
            for c in hub.children:
                if 'Side brush filament' in c.name and c.type=='CURVE':
                    sp=c.data.splines[0]; knots=sp.bezier_points if sp.type=='BEZIER' else sp.points
                    p=[c.matrix_world@Vector(pt.co[:3]) for pt in knots]
                    strips.extend(zip(p,p[1:]))
            points[s].append(strips)
            roll=bpy.data.objects['RF_Roller_'+('L' if s<0 else 'R')]
            rollers[s].append(roll.matrix_world.translation.copy())
    def dist(p,a,b):
        dx,dy=b.x-a.x,b.y-a.y
        q=min(1,max(0,((p.x-a.x)*dx+(p.y-a.y)*dy)/max(1e-9,dx*dx+dy*dy)))
        return math.hypot(p.x-a.x-q*dx,p.y-a.y-q*dy)
    mats=[]
    for n,rgb in [('Toast',(.28,.088,.016)),('Deep cereal',(.035,.018,.007)),('Oat',(.42,.22,.055)),('Cocoa',(.085,.033,.012))]:
        m=bpy.data.materials.new('DEBRIS_'+n);m.use_nodes=True;m.diffuse_color=(*rgb,1)
        bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*rgb,1);bs.inputs['Roughness'].default_value=.69
        mats.append(m)
    def grain(j,xyz,contact,exitf,s,radius):
        rx,ry,rz=radius*rng.uniform(.80,1.26),radius*rng.uniform(.68,1.08),radius*rng.uniform(.4,.72)
        n=9;vs=[(0,0,-rz)];fs=[]
        for i in range(1,6):
            u=i*math.pi/6;shift=.16*rng.random()
            for k in range(n):
                a=k*2*math.pi/n+shift;w=rng.uniform(.84,1.13)
                vs.append((rx*math.cos(a)*math.sin(u)*w,ry*math.sin(a)*math.sin(u)*w,-rz*math.cos(u)))
        vs.append((0,0,rz))
        for k in range(n):
            q=(k+1)%n;fs.append((0,1+q,1+k))
            for i in range(4):
                a=1+i*n;fs.append((a+k,a+q,a+q+n,a+k+n))
            a=1+4*n;fs.append((a+k,a+q,len(vs)-1))
        d=bpy.data.meshes.new('Crumb '+str(j));d.from_pydata(vs,[],fs);d.materials.append(mats[j%4]);o=bpy.data.objects.new('FX_Crumb '+str(j+1).zfill(2),d);layer.objects.link(o)
        for face in d.polygons:face.use_smooth=j%2==0
        start=Vector((xyz.x,xyz.y,rz+.00012))
        final=rollers[s][exitf-193].copy();final.x=6+s*(.046+.029*rng.random());final.z=.009
        for f in range(contact,exitf+1):
            t=(f-contact)/(exitf-contact);ease=t*t*(3-2*t)
            p=start.lerp(final,ease)
            p.y+=math.sin(t*math.pi)*.012
            p.z=rz+.00012+math.sin(t*math.pi)*.0028+t**4*(.008-rz)
            o.location=p;o.rotation_euler=(t*4.1,s*t*1.3,s*t*2.1);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
        for f,h in ((192,True),(193,False),(exitf,False),(exitf+1,True)):
            o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
            o.hide_viewport=h;o.keyframe_insert('hide_viewport',frame=f)
        o['brush_contact_frame']=contact;o['roller_intake_frame']=exitf;o['collection_mode']='Side-bristle sweep' if j<8 else 'Roller intake'
    for j in range(14):
        s=keys[j%2];radius=.0032+.00065*(j%4)
        if j<8:
            fi=[231,235,239,246,251,256,265,270][j]-193
            candidates=[b for a,b in points[s][fi] if s*(b.x-6)>.087 and .03<=b.y<=.24]
            if not candidates:candidates=[b for a,b in points[s][fi] if .03<=b.y<=.24]
            if not candidates:candidates=[b for a,b in points[s][fi]]
            p=candidates[7%len(candidates)].copy()
            hit=next((i+193 for i,lines in enumerate(points[s]) if any(dist(p,a,b)<radius*.80 for a,b in lines)),fi+193)
        else:
            p=Vector((6+[-.049,.026,.008,.053,-.019,-.066][j-8],[.065,.096,.120,.162,.184,.214][j-8],0))
            hit=next((i+193 for i,r in enumerate(rollers[s]) if r.y+.016>=p.y),281)
        gone=min(287,hit+(8 if j<8 else 3))
        grain(j,p,hit,gone,s,radius)
    sc.frame_set(first)
    return layer
