"""Form the visible under-glass mouldings and their local mounting seats from the top plate."""
import math
import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

def form_top(name, depth, ridge):
    ob=bpy.data.objects['RF_'+name]
    me=ob.data
    # The original control cage contains five rings and two end caps.
    top=max(me.polygons,key=lambda f:(len(f.vertices),f.center.z))
    ring=list(top.vertices)
    coords=[Vector(me.vertices[i].co[:2]) for i in ring]
    boundary=len(coords)
    edges=[(i,(i+1)%boundary) for i in range(boundary)]
    path=coords[:]
    xmin,ymin=(min(p[i] for p in path) for i in (0,1))
    xmax,ymax=(max(p[i] for p in path) for i in (0,1))
    step=.0028
    for j in range(1,math.ceil((ymax-ymin)/step)):
        for i in range(1,math.ceil((xmax-xmin)/step)):
            coords.append(Vector((xmin+step*(i+.23*(j%2)),ymin+j*step)))
    points,_,tris,_,_,origin=delaunay_2d_cdt(coords,edges,[list(range(boundary))],0,2e-9,True)
    used=[tri for tri,src in zip(tris,origin) if 0 in src]
    original=[v.co.copy() for v in me.vertices]
    sides=[tuple(f.vertices) for f in me.polygons if f!=top]
    smooth=[f.use_smooth for f in me.polygons if f!=top]
    z=me.vertices[ring[0]].co.z
    def shift(p):
        dist=float('inf')
        for i,a in enumerate(path):
            edge=path[(i+1)%boundary]-a
            frac=max(0,min(1,(p-a).dot(edge)/max(edge.length_squared,1e-13)))
            dist=min(dist,(p-a-frac*edge).length)
        u=(p.x-xmin)/(xmax-xmin); v=(p.y-ymin)/(ymax-ymin)
        shoulder=1-math.exp(-dist/.006)
        local=ridge(u,v)
        return depth*(shoulder*(.32+.68*local)-1)
    # Lower the shoulder perimeter and its supporting shelf together; both ends of
    # the large planar cap shared vertices with the walls.
    for ix in ring:original[ix].z-=depth
    top_floor=z-depth-.00035
    for v in original:
        if top_floor<v.z<z-depth+.0001:continue
        if z-depth<v.z<z-.00002:v.z=top_floor-(z-v.z)*.08
    original_end=len(original)
    newidx={}
    for tri in used:
        for i in tri:
            if i in newidx:continue
            p=points[i]
            q=next((k for k,val in enumerate(path) if (p-val).length_squared<1e-16),None)
            if q is not None:newidx[i]=ring[q]
            else:
                newidx[i]=len(original);original.append(Vector((p.x,p.y,z+shift(p))))
        sides.append(tuple(newidx[i] for i in tri));smooth.append(True)
    oldname=me.name
    new=bpy.data.meshes.new(oldname+' | formed')
    new.from_pydata(original,[],sides);new.update()
    for poly,s in zip(new.polygons,smooth):poly.use_smooth=s
    for m in me.materials:new.materials.append(m)
    ob.data=new
    if me.users==0:bpy.data.meshes.remove(me)
    new.name=oldname
    ob['surface_basis']='DJI P2 isolated top plate, under-lid profile. Heights and shoulder sections optically inferred.'

def shade(ob,description,rgb,rough,metal,coat=0):
    mat=ob.data.materials[0].copy()
    mat.name='RF_'+description
    mat.diffuse_color=(*rgb,1)
    bs=mat.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=(*rgb,1)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Coat Weight'].default_value=coat
    ob.data.materials[0]=mat
    return mat

def top_castings():
    # Distinct lobes around the dust cassette and motor are visible in the official still.
    def lobe(cx,cy,rx,ry):
        return lambda u,v: math.exp(-((u-cx)/rx)**2-((v-cy)/ry)**2)
    for name,mm,ridge in (
        ('Rear right motor housing',.0045,lobe(.53,.59,.44,.19)),
        ('Rear left cast manifold',.0040,lobe(.58,.44,.29,.30)),
        ('Right wall underlid',.0031,lobe(.67,.50,.30,.63)),
        ('Left wall underlid',.0028,lobe(.41,.54,.30,.60)),
        ('Left flared return elbow',.0025,lobe(.48,.62,.32,.6)),
        ('Front electronics shroud',.00185,lobe(.48,.58,.41,.50)),
        ('Dust bin aft mount',.0018,lobe(.57,.50,.55,.33)),
    ):form_top(name,mm,ridge)
    objs=bpy.data.objects
    for n in ('Rear left cast manifold','Rear right motor housing','Right wall underlid','Left wall underlid','Dust bin aft mount'):
        shade(objs['RF_'+n],n+' | silver grey moulding',(.37,.376,.382),.32,.10,.20)
    shade(objs['RF_Left flared return elbow'],'formed elbow | pearl grey',(.45,.46,.462),.32,.16,.28)
    shade(objs['RF_Air-cooling casting flange'],'cooler edge | cast alloy',(.23,.235,.242),.33,.57)
    shade(objs['RF_Machined cooling manifold'],'cooler crown | pale satin alloy',(.43,.435,.44),.26,.72)
    shade(objs['RF_Soft-smoke key trough'],'key surround | light mineral',(.48,.48,.485),.32,.17)
    shade(objs['RF_Key well gasket'],'key seat | grey elastomer',(.23,.23,.235),.43,.03)
    mats={}
    for ob in objs:
        if ob.name.startswith(('RF_Diagonal filter brace','RF_Filter retainer rail','RF_Filter transverse border')):
            if 'cage' not in mats:mats['cage']=shade(ob,'filter cage | graphite grey',(.235,.23,.225),.52,.06)
            else:ob.data.materials[0]=mats['cage']
    o=objs['RF_Closely spaced filter pleats']
    m=shade(o,'filter folds | grey paper',(.185,.18,.175),.84,0)
    # Vertical folds catch light on their slopes. Preserve the measured outline and spacing.
    for id in range(0,len(o.data.vertices),8):
        ring=o.data.vertices[id:id+8]
        centre=(ring[4].co.y+ring[6].co.y)*.5
        for v in ring[4:]:
            v.co.y=centre+(v.co.y-centre)*.32;v.co.z+=.00016
    o.data.update()

def flared_return():
    from mathutils.geometry import interpolate_bezier
    from mathutils import Vector
    def point(x,y):
        return Vector(((x/660*1148-574)*.000306,(573-y/660*1148)*.000306))
    path=interpolate_bezier(point(113,452),point(109,416),point(132,354),point(180,320),45)
    ob=bpy.data.objects['RF_Left flared return elbow']
    m=ob.data.materials[0]
    verts=[]; faces=[]; seam=[]
    rings=32
    for i,p in enumerate(path):
        t=i/(len(path)-1)
        direction=(path[min(len(path)-1,i+1)]-path[max(0,i-1)]).normalized()
        lateral=Vector((-direction.y,direction.x))
        halfwidth=.0065+.0100*(1-t)**2+.002*math.exp(-((t-.90)/.075)**2)
        foot=.0749+.0032*t
        rise=.0086+.0029*math.sin(math.pi*t)+.0017*t
        for j in range(rings):
            angle=j*math.tau/rings
            xy=p+halfwidth*math.cos(angle)*lateral
            z=foot+(rise if math.sin(angle)>0 else .0011)*math.sin(angle)
            verts.append((*xy,z))
        j=12
        angle=j*math.tau/rings
        xy=p+halfwidth*math.cos(angle)*lateral;seam.append((*xy,foot+rise*math.sin(angle)))
        if i:
            for j in range(rings):
                a=(i-1)*rings
                faces.append((a+j,a+(j+1)%rings,a+rings+(j+1)%rings,a+rings+j))
    faces.extend((tuple(reversed(range(rings))),tuple(range(len(verts)-rings,len(verts)))))
    data=bpy.data.meshes.new('Flared return elbow | mould');data.from_pydata(verts,[],faces)
    import bmesh
    bm=bmesh.new();bm.from_mesh(data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(data);bm.free()
    for face in data.polygons:face.use_smooth=len(face.vertices)==4
    data.materials.append(m);ob.data=data
    line=bpy.data.objects['RF_Air duct weld line']
    line.data.splines.clear()
    sp=line.data.splines.new('POLY');sp.points.add(len(seam)-1)
    for pt,val in zip(sp.points,seam):pt.co=(*val,1)
    line.data.bevel_depth=.00023
    # The visible top plate photo separates the recessed bolt drives, two button glyphs
    # and the interrupted vermilion service index from the surrounding grey moulding.
    for obj in bpy.data.objects:
        n=obj.name
        if 'Screen screw cross' in n:
            shade(obj,'captive drive | graphite '+n[-1],(.041,.039,.037),.37,.45)
            for v in obj.data.vertices:
                v.co.z+=.00016
        if n.startswith('RF_Screen screw ') and 'cross' not in n:
            shade(obj,'recessed screw | dark nickel '+n[-1],(.17,.16,.15),.30,.67)
    shade(bpy.data.objects['RF_Arm motor cap 03'],'motor insert | satin neutral alloy',(.195,.20,.202),.34,.54)
    shade(bpy.data.objects['RF_Start indicator slit'],'start key | printed warm grey',(.20,.20,.19),.45,0)
    shade(bpy.data.objects['RF_Return dock engraved icon'],'return key | printed warm grey',(.20,.20,.19),.45,0)
    shade(bpy.data.objects['RF_Cassette cavity visible around retainer'],'bin surround | smoke moulding',(.096,.098,.097),.30,.20,.28)
