"""DJI CRB2P water tank station.  Local -Y is the front, dimensions in metres.

Front elevation reconstructed from the 2560 px DJI Store in-box packshot
37495063999245faad8563bd41765330; Y contours from diagonal DJI press shot
3531474 and installation image. Lids and hatch operation from manual pp.8–9,15–16.
Component sections, wall gauges, mounts and optical finish are visual estimates.
"""
import math
import bpy
from mathutils import Vector


def build_dock():
    scene = bpy.context.scene
    mm = .001
    def collection(name, parent):
        c = bpy.data.collections.new(name)
        parent.children.link(c)
        return c
    station = collection('Dock | CRB2P', scene.collection)
    shell = collection('Dock | 01 mouldings', station)
    crown = collection('Dock | 02 visible upper housings', station)
    service = collection('Dock | 03 bottles and dust bag', station)
    bay = collection('Dock | 04 docking and wash deck', station)
    tanks = collection('Dock | 05 lift-out reservoirs', station)
    rear = collection('Dock | 06 rear service', station)
    toe = collection('Dock_Toeplate', station)
    positions = {}
    def link(o, coll, parent, origin):
        coll.objects.link(o)
        o.parent = parent
        positions[o] = Vector(origin)
        o.location = (positions[o] - positions.get(parent, Vector((0,0,0)))) * mm
        if coll == toe and o.type != 'EMPTY':
            o['qa_hide_for_isolated_front'] = True
        return o
    def ctrl(name, coll, parent=None, origin=(0,0,0)):
        o=link(bpy.data.objects.new(name,None),coll,parent,origin)
        o.empty_display_size=.015
        return o
    root=ctrl('Dock_Root',station)
    root['manufacturer_envelope_mm']=[425.,453.,440.]
    root['robot_docked_origin_m']=[0.,-.048,.012]
    root['manufacturer']='DJI ROMO P2 CRB2P, China water tank version'
    deck_ctrl=ctrl('Dock_Toeplate_CTRL',toe,root)
    def material(name,rgb,rough=.34,metal=0):
        mat=bpy.data.materials.new('D2 | '+name); mat.use_nodes=True
        mat.diffuse_color=(*rgb,1)
        bs=mat.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(*rgb,1)
        bs.inputs['Roughness'].default_value=rough
        bs.inputs['Metallic'].default_value=metal
        return mat
    def glazing(name,hue,rough,f0,edge):
        m=material(name,hue,rough)
        n=m.node_tree.nodes; links=m.node_tree.links
        out=n.get('Material Output'); bs=n.get('Principled BSDF')
        bs.inputs['Metallic'].default_value=.24
        bs.inputs['Coat Weight'].default_value=.6
        bs.inputs['Coat Roughness'].default_value=.075
        bs.inputs['Transmission Weight'].default_value=.28
        inv=n.new('ShaderNodeBsdfTransparent'); inv.inputs[0].default_value=(*hue,1)
        mix=n.new('ShaderNodeMixShader')
        # Both faces of a thin optical shell catch the studio at grazing angles.
        # Absolute cosine avoids total-internal-reflection artefacts in this
        # thin-wall lookdev approximation when viewing several nested covers.
        geo=n.new('ShaderNodeNewGeometry')
        dot=n.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT'
        links.new(geo.outputs['Incoming'],dot.inputs[0]);links.new(geo.outputs['Normal'],dot.inputs[1])
        absdot=n.new('ShaderNodeMath');absdot.operation='ABSOLUTE';links.new(dot.outputs['Value'],absdot.inputs[0])
        invdot=n.new('ShaderNodeMath');invdot.operation='SUBTRACT';invdot.inputs[0].default_value=1
        links.new(absdot.outputs[0],invdot.inputs[1])
        grazing=n.new('ShaderNodeMath');grazing.operation='POWER';grazing.inputs[1].default_value=3.2
        links.new(invdot.outputs[0],grazing.inputs[0])
        fac=n.new('ShaderNodeMath'); fac.operation='MULTIPLY_ADD'
        fac.inputs[1].default_value=edge; fac.inputs[2].default_value=f0
        links.new(grazing.outputs[0],fac.inputs[0]); links.new(fac.outputs[0],mix.inputs[0])
        links.new(inv.outputs[0],mix.inputs[1]); links.new(bs.outputs[0],mix.inputs[2])
        links.new(mix.outputs[0],out.inputs['Surface'])
        m.diffuse_color=(*hue,max(.18,f0))
        return m
    chalk=material('warm moulded white',(.82,.825,.815),.31)
    snow=material('warm satin white',(.92,.92,.90),.29)
    bone=material('mechanism grey',(.56,.565,.56),.32)
    mid=material('gasket warm grey',(.30,.30,.295),.39)
    silver=material('satin metallic insert',(.47,.48,.48),.27,.50)
    dark=material('port shadow',(.038,.041,.043),.42)
    black=material('black IR transmissive windows',(.010,.012,.014),.19,.10)
    window_bs=black.node_tree.nodes.get('Principled BSDF')
    window_bs.inputs['Base Color'].default_value=(.003,.0034,.004,1)
    window_bs.inputs['IOR'].default_value=1.45
    gold=material('spring contact plating',(.68,.50,.27),.23,.73)
    clear=glazing('clear injection moulded PC',(.995,.997,1),.10,.032,.76)
    glassedge=glazing('polished moulded edge',(.98,.987,1),.12,.21,.76)
    arch_tint=material('edge-on smoked clear PC',(.095,.104,.107),.19,.22)
    arch_bs=arch_tint.node_tree.nodes.get('Principled BSDF')
    arch_bs.inputs['Transmission Weight'].default_value=.24
    arch_bs.inputs['Coat Weight'].default_value=.47
    frosted=glazing('translucent side shell',(.975,.979,.985),.29,.31,.45)
    smoked=glazing('smoked reservoir lids',(.92,.935,.95),.21,.18,.66)
    apricot=material('cartridge indicator',(.81,.33,.16),.41)
    fabric=material('nonwoven bag',(.74,.742,.724),.88)
    n=fabric.node_tree.nodes; links=fabric.node_tree.links
    tc=n.new('ShaderNodeTexCoord')
    no=n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=2300.
    no.inputs['Detail'].default_value=2.
    links.new(tc.outputs['Object'],no.inputs['Vector'])
    bump=n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=.19
    bump.inputs['Distance'].default_value=.000085
    n.get('Principled BSDF').inputs['Sheen Weight'].default_value=.24
    links.new(no.outputs['Fac'],bump.inputs['Height']); links.new(bump.outputs[0],n.get('Principled BSDF').inputs['Normal'])

    def mesh(name,points,faces,mat,coll,parent=None,origin=(0,0,0),smooth=False,bevel=0):
        data=bpy.data.meshes.new('D2.'+name)
        data.from_pydata([tuple((Vector(p)-Vector(origin))*mm) for p in points],[],faces)
        data.update()
        o=link(bpy.data.objects.new('D2.'+name,data),coll,parent or root,origin)
        if mat: data.materials.append(mat)
        if smooth:
            for f in data.polygons: f.use_smooth=True
        if bevel:
            b=o.modifiers.new('Mould radius','BEVEL'); b.width=bevel*mm;b.segments=4;b.harden_normals=True
            no=o.modifiers.new('Weighted normals','WEIGHTED_NORMAL'); no.keep_sharp=True
        return o
    def cube(name,center,size,mat,coll,parent=None,r=1.2):
        x,y,z=center
        v=[(x+i*size[0]/2,y+j*size[1]/2,z+k*size[2]/2) for k in (-1,1) for j in (-1,1) for i in (-1,1)]
        return mesh(name,v,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)],mat,coll,parent,center,bevel=min(r,min(size)*.46))
    def curve(name,lines,r,mat,coll,parent=None,closed=False):
        d=bpy.data.curves.new('D2.'+name,'CURVE'); d.dimensions='3D'; d.resolution_u=1
        d.bevel_depth=r*mm; d.bevel_resolution=3;d.use_fill_caps=True
        for line in lines:
            s=d.splines.new('POLY');s.points.add(len(line)-1)
            for pt,co in zip(s.points,line): pt.co=(*[v*mm for v in co],1)
            s.use_cyclic_u=closed
        d.materials.append(mat);return link(bpy.data.objects.new('D2.'+name,d),coll,parent or root,(0,0,0))
    def ring2(w,h,r,corners=None,n=10):
        pts=[]; corners=corners or [r]*4
        for i,(dx,dy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
            rr=min(corners[i],w/2-.01,h/2-.01)
            for j in range(n+1):
                a=(90*i+90*j/n)*math.pi/180
                pts.append((dx*(w/2-rr)+rr*math.cos(a),dy*(h/2-rr)+rr*math.sin(a)))
        return pts
    def loft(name,rings,mat,coll,parent=None,cap=True,smooth=True,bevel=0):
        count=len(rings[0]); fs=[]
        for k in range(len(rings)-1):
            for i in range(count):
                j=(i+1)%count
                fs.append((k*count+i,k*count+j,(k+1)*count+j,(k+1)*count+i))
        if cap:
            fs.extend([tuple(reversed(range(count))),tuple(range((len(rings)-1)*count,len(rings)*count))])
        obj=mesh(name,[p for ring in rings for p in ring],fs,mat,coll,parent,smooth=smooth,bevel=bevel)
        if smooth and cap:
            # A planar optical cap must not borrow side-wall corner normals.
            # That would put spurious strip reflections across the service glass.
            obj.data.polygons[-1].use_smooth=False
            obj.data.polygons[-2].use_smooth=False
        return obj
    def xy_loft(name,levels,mat,coll,parent=None,corner=None,bevel=0):
        return loft(name,[[(x+a,y+b,z) for a,b in ring2(w,h,r,corner)] for x,y,z,w,h,r in levels],mat,coll,parent,bevel=bevel)
    def xz_prism(name,x,z,w,h,r,y0,y1,mat,coll,parent=None,bevel=.6):
        pts=ring2(w,h,r)
        return loft(name,[[(x+a,y,z+b) for a,b in pts] for y in (y1,y0)],mat,coll,parent,bevel=bevel)
    def profile(name,outline,y0,y1,mat,coll,parent=None,r=1):
        return loft(name,[[(x,y,z) for x,z in outline] for y in (y1,y0)],mat,coll,parent,smooth=False,bevel=r)
    def cylinder(name,a,b,r,mat,coll,parent=None,n=64,r2=None):
        axis=(Vector(b)-Vector(a)).normalized()
        u=axis.cross(Vector((0,0,1)) if abs(axis.z)<.9 else Vector((0,1,0))).normalized()
        v=axis.cross(u)
        return loft(name,[[tuple(Vector(p)+rad*(u*math.cos(2*math.pi*j/n)+v*math.sin(2*math.pi*j/n))) for j in range(n)] for p,rad in [(a,r),(b,r2 if r2 is not None else r)]],mat,coll,parent,bevel=min(r*.12,.8))
    def surf(name,rows,mat,coll,thick=0,parent=None):
        ny=len(rows); nx=len(rows[0])
        fs=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]
        o=mesh(name,[p for row in rows for p in row],fs,mat,coll,parent,smooth=True)
        if thick:
            mod=o.modifiers.new('Injection wall','SOLIDIFY');mod.thickness=thick*mm;mod.offset=-1
        return o
    def emboss(name,body,co,height,mat,coll,angle=90,parent=None):
        d=bpy.data.curves.new('D2.'+name,'FONT'); d.body=body; d.size=height*mm
        d.align_x='CENTER';d.align_y='CENTER';d.extrude=.00005;d.bevel_depth=0
        d.materials.append(mat)
        o=link(bpy.data.objects.new('D2.'+name,d),coll,parent or root,co)
        o.rotation_euler.x=math.radians(angle);return o
    def interp(xs,p):
        if p<=xs[0][0]:return xs[0][1]
        if p>=xs[-1][0]:return xs[-1][1]
        for i in range(len(xs)-1):
            x0,y0=xs[i];x1,y1=xs[i+1]
            if x0<=p<=x1:
                def slope(k):
                    if k==0:return (xs[1][1]-xs[0][1])/(xs[1][0]-xs[0][0])
                    if k==len(xs)-1:return (xs[-1][1]-xs[-2][1])/(xs[-1][0]-xs[-2][0])
                    a=(xs[k][1]-xs[k-1][1])/(xs[k][0]-xs[k-1][0]);b=(xs[k+1][1]-xs[k][1])/(xs[k+1][0]-xs[k][0])
                    return 2*a*b/(a+b) if a*b>0 else 0.
                t=(p-x0)/(x1-x0); s=1-t
                return (1+2*t)*s*s*y0+(x1-x0)*t*s*s*slope(i)+(3-2*t)*t*t*y1+(x1-x0)*t*t*(t-1)*slope(i+1)

    top_profile=[(0,440),(57,439.8),(94,438.7),(122,435.6),(143,428.6),(159,417.1),(173,396),(184,367),(193,331)]
    fy=[(0,-151),(.22,-141),(.48,-128),(.66,-117),(.80,-98),(.90,-74),(.965,-43),(.990,-12),(1,17)]
    def glazing_co(u,t):
        a=abs(u);x=u*(211.5-18.5*(t**1.55))
        z0=17+137*(max(0,1-a**3.9)**.49)
        z=z0+(interp(top_profile,193*a)-z0)*t
        y=interp(fy,t)+(1-t)*74*(1-max(0,1-a**4)**.50)
        return (x,y,z)
    us=[math.sin((j/112-.5)*math.pi) for j in range(113)]
    ts=sorted(set([j/42 for j in range(43)]+[.98,.99,.995,.998]))
    glazing_obj=surf('continuous front canopy',[[glazing_co(u,t) for u in us] for t in ts],clear,shell,2.05)
    # Rounded, through-cut aperture for the outward-opening service hatch.
    cutter=xz_prism('hatch production cutter',0,245.4,310.5,135.0,16.5,-230,-10,None,shell,bevel=0)
    boolean=glazing_obj.modifiers.new('Service access opening','BOOLEAN')
    boolean.operation='DIFFERENCE';boolean.object=cutter;boolean.solver='EXACT'
    bpy.context.view_layer.objects.active=glazing_obj
    for m in list(glazing_obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(cutter,do_unlink=True)
    curve('flame polished docking arch',[[glazing_co(u,0) for u in us]],.98,glassedge,shell)
    arch_inner=[(x*.996,y-.50,z+1.12) for x,y,z in [glazing_co(u,0) for u in us]]
    curve('smoked lower edge of canopy',[arch_inner],1.34,arch_tint,shell)
    curve('crown break at front of tanks',[[(x,y,z-.98) for x,y,z in [glazing_co(u,1) for u in us]]],.95,glassedge,shell)
    # The side body goes almost to the back wall. Each section has a rounded
    # rear radius and a slight outward crown. X narrows gently towards the lids.
    for sign in (-1,1):
        rows=[]
        for t in ts:
            x0,y0,z0=glazing_co(sign,t)
            row=[]
            for j in range(33):
                h=j/32
                # Rear corner in the horizontal plane, plus moulded sidewall draft.
                y=y0+(224-17*t-y0)*h
                retreat=(1-t)*(12*h*h+20*(max(0.,h-.80)/.2)**2)+t*(14*h+15*h**5)
                z=z0+11*(1-t)*math.sin(h*math.pi/2)-t*(5*h+20*h**5)
                row.append((x0-sign*retreat,y,z))
            if sign<0: row.reverse()
            rows.append(row)
        surf('satin side panel '+str(sign),rows,frosted,shell,2.15)
        shoe=[]
        for j in range(41):
            h=j/40; y=-77+301*h
            x=sign*(211.5-12*h*h-20*(max(0.,h-.80)/.2)**2)
            z=17+11*math.sin(h*math.pi/2)
            shoe.append((x,y,z))
        if sign<0: shoe.reverse()
        surf('lower support rail '+str(sign),[[(x,y,4.2) for x,y,z in shoe],shoe],frosted,shell,3.1)
        cube('front canopy locating foot '+str(sign),(sign*208.5,-75,13.5),(5.1,10,9.4),bone,shell,r=1.5)
        for k,z in enumerate([55,94,136,201,244,306]):
            width=interp([(12,210),(80,208),(160,205),(245,201),(333,193)],z)
            curve('inside side tooling rib %s %s'%(sign,k),[[(sign*(width-5),-53,z),(sign*(width-5),22,z+.9),(sign*(width-9),139,z+1.6),(sign*(width-16),195,z+1.2)]],1.65,chalk,shell)
        curve('side vertical canopy seal '+str(sign),[[glazing_co(sign,t) for t in ts]],.96,glassedge,shell)
    # Fixed rear structural spine and moulded opaque lower tail; the volume in front
    # of the docking contacts is open all the way to the wash deck.
    xy_loft('rear structural spine',[(0,181,8,352,76,32),(0,179,31,374,89,31),(0,180,149,373,88,26),(0,191,167,370,65,22),(0,216.5,200,358,15,5),(0,217,284,357,14,5),(0,217,318,340,13,5)],chalk,rear)
    xy_loft('rear lower bumper',[(0,173,4,342,90,37),(0,171,9,364,109,38),(0,174,28,364,103,33),(0,177,40,357,95,29)],chalk,rear)
    for side in [-1,1]:
        # Flared internal upright visible behind the PC wall.
        cube('inner column '+str(side),(side*192,71,178),(15,103,307),chalk,shell,r=6)
        cube('crossmember mount '+str(side),(side*175,31,168),(23,59,33),bone,service,r=5)
        for z in (107,206,286):
            cube('rear moulded shelf '+str((side,z)),(side*182,100,z),(19,147,4),chalk,shell,r=1.4)
    # Twin reservoirs behind the front canopy. Half-lids meet in the middle,
    # then follow the bowed crown and the rearward drop of the product.
    for side,label in [(-1,'waste'),(1,'clean')]:
        cx=side*84
        tankctl=ctrl('Dock_'+label+'_tank_lift',tanks,root,(cx,122,217))
        tankctl['mechanism']='lift vertically, reference manual p.16'
        cl=tankctl.constraints.new('LIMIT_LOCATION');cl.owner_space='LOCAL'
        for a in 'xyz':
            b=getattr(tankctl.location,a)
            setattr(cl,'use_min_'+a,True);setattr(cl,'use_max_'+a,True)
            setattr(cl,'min_'+a,b);setattr(cl,'max_'+a,b+(.255 if a=='z' else 0))
        xy_loft(label+' reservoir body',[(cx,132,211,145,131,17),(cx,131,222,155,141,18),(cx,126,357,162,156,21),(cx,126,375,162,156,22)],frosted,tanks,tankctl)
        def lid_point(u,v,offset=0):
            # u=0 at centre seam; u=1 follows front crown outboard. Rear corners
            # are pulled in to give the rectangular top view its broad radii.
            ex=193-(14*v+15*v**5)
            x=side*(.8+u*(ex-.8))
            y=18+v*(205-16*u**6)
            z=interp(top_profile,193*u)-5*v-20*v**5+offset
            return x,y,z
        uv=[j/42 for j in range(43)]; vv=[j/24 for j in range(25)]
        lid_rows=[[lid_point(u,v) for u in uv] for v in vv]
        if side<0: lid_rows=[r[::-1] for r in lid_rows]
        surf(label+' shaped smoked tank lid',lid_rows,smoked,tanks,2.1,tankctl)
        rim=[lid_point(u,0,-.3) for u in uv]+[lid_point(1,v,-.3) for v in vv[1:]]+[lid_point(u,1,-.3) for u in reversed(uv[:-1])]+[lid_point(0,v,-.3) for v in reversed(vv[1:-1])]
        curve(label+' moulded lid edge',[[(x,y,z-.55) for x,y,z in rim]],.85,glassedge,tanks,tankctl,True)
        # Vertical skirts join the reservoir sides to the upper lid. The actual
        # reservoir wall is visible at the exterior instead of a floating panel.
        sidewall=[lid_point(1,v,-2) for v in vv]
        lower=[(x-.8*side,y,z-5.1) for x,y,z in sidewall]
        surf(label+' lid side moulding',[lower,sidewall],frosted,tanks,1.7,tankctl)
        tail=[lid_point(u,1,-2) for u in uv]
        surf(label+' rear moulding',[[(x,y,310) for x,y,z in tail],tail],frosted,tanks,1.7,tankctl)
        x,y,z=lid_point(.44,.65)
        outline=[(x+a,y+b,z-.028*b+.10*side*a+.1) for a,b in ring2(21,9,4)]
        curve(label+' inset release outline',[outline],.62,silver,tanks,tankctl,True)
        for j in range(3):
            curve(label+' latch thumb rib '+str(j),[[(x-4,y+j-1,z+.38),(x+4,y+j-1,z+.38)]],.32,chalk,tanks,tankctl)
    # Transverse front modules, profiled with their respective cable/air ports.
    cube('upper mounting plate',(0,-1,335),(325,15,143),chalk,crown,r=9)
    for s in [-1,1]:
        cube('upper mounting end '+str(s),(s*159,-24,327),(16,45,107),chalk,crown,r=6)
    cylinder('left scroll barrel',(-77,14,360),(-77,-60,360),50,chalk,crown)
    cylinder('left chamber raised circumference',(-77,-60,360),(-77,-66,360),51,glassedge,crown)
    cylinder('nested chamber facing',(-77,-65,360),(-77,-69,360),48,silver,crown)
    cylinder('elliptic cap in face',(-77,-69.2,360),(-77,-70.7,360),45.7,chalk,crown)
    # The front elevation resolves a thin bright lip around the outer chamber.
    rim=[(-77+50.40*math.cos(k*math.tau/144),-66.25,
           360+50.40*math.sin(k*math.tau/144)) for k in range(144)]
    curve('scroll edge retaining bead',[rim],.60,silver,crown,closed=True)
    for start in (16,165):
        curve('scroll registration arc '+str(start),[[(-77+35*math.cos(math.radians(a)),-71,360+36*math.sin(math.radians(a))) for a in range(start,start+50,2)]],.55,mid,crown)
    # Perforated, arched intake neck is a separate saddle in front of the circle.
    scoop=[(-106,312),(-106,329),(-103,345),(-99,363),(-96,371),(-91,378),(-84,382),(-77,383),(-70,382),(-63,378),(-58,371),(-55,361),(-51,342),(-49,326),(-49,312)]
    profile('curved intake elbow neck',list(reversed(scoop)),-101,-54,chalk,crown,r=5.7)
    # Real circular recessed mouths, as a shared mesh rather than separate objects.
    def dots(name,coords,axis,r,mat,coll):
        points=[];faces=[]; axis=Vector(axis).normalized()
        u=axis.cross(Vector((0,0,1)) if abs(axis.z)<.9 else Vector((0,1,0))).normalized();v=axis.cross(u)
        for co in coords:
            base=len(points)
            points.extend([tuple(Vector(co)+r*(math.cos(i*math.tau/12)*u+math.sin(i*math.tau/12)*v)) for i in range(12)])
            faces.append(tuple(base+i for i in range(12)))
        return mesh(name,points,faces,mat,coll)
    holes=[]
    for j in range(17):
        z=318+j*3.2
        for i in range(-7,8):
            x=-77+i*3.45+(j%2)*1.725
            if ((x+77)/21.4)**2+((z-339)/35)**2<.99: holes.append((x,-101.13,z))
    dots('intake perforation field',holes,(0,-1,0),1.11,mid,crown)
    # Stepped upper-right assembly: low front snout, raised rear shoulder, distinct
    # sloped top face for the ROMO marque. Source side shot shows a round end port.
    face=[(-24,327),(-10,321),(127,321),(149,334),(149,366),(137,376),(120,389),(-16,389),(-24,381)]
    profile('stepped upper service housing',face,-83,-6,snow,crown,r=5.2)
    # Shoulder made of rounded horizontal sections with a raked front face.
    xy_loft('raised shoulder',[(55,-24,372,128,78,10),(55,-25,388,124,72,10),(55,-17,417,110,56,9),(55,-12,427,105,45,9)],chalk,crown,bevel=1.55)
    emboss('ROMO marque','ROMO',(55,-51.3,410),15.0,dark,crown,angle=58.3)
    xz_prism('inset grille coaming',68,336,102,42,11,-89,-79,bone,crown,bevel=1.6)
    xz_prism('grille silver face',68,336,94,34,8,-90,-88,silver,crown)
    bars=[]
    for i in range(-3,12):
        x0=24+i*10.0
        seg=[]
        for j in range(101):
            z=320+j*.31;x=x0+(z-320)*.78
            dx=max(0,abs(x-68)-39);dz=max(0,abs(z-336)-10)
            if dx*dx+dz*dz<6.3**2:seg.append((x,-90.45,z))
        if len(seg)>1:bars.append((seg[0],seg[-1]))
    curve('diagonal grille ribs',bars,1.68,chalk,crown)
    cylinder('housing side stub',(144,-30,332),(164,-30,332),13,bone,crown)
    for x in (-14,134):
        cylinder('housing screw '+str(x),(x,-44,384),(x,-44,385.1),2.1,mid,crown)
    for x in (-135,-38,4,115,143):
        cylinder('carrier clinch '+str(x),(x,0,408),(x,-3.7,408),2.4,bone,crown)
    xz_prism('status lens under crown',94,426,17,5,2.4,-.5,3.5,snow,crown)
    # Wash bay, with three separate dark optical baffles above the actual contacts.
    xz_prism('bulkhead behind contacts',0,84,342,128,17,128,154,chalk,bay,bevel=3)
    for i,x in enumerate((-89,0,88)):
        xz_prism('black docking window '+str(i),x,132,40 if i==1 else 45,38,2.3,123.2,127.5,black,bay)
    for side in (-1,1):
        x=side*79
        xz_prism('floating contact seat '+str(side),x,91,44,30,12,119,130,bone,bay,bevel=1)
        xz_prism('contact recess '+str(side),x,91,33,21,9,117.9,119.7,dark,bay)
        xz_prism('gold spring contact '+str(side),x,91,23,12,5,116.8,118.7,gold,bay)
        for k in (-1,0,1):
            xz_prism('contact emboss '+str((side,k)),x+k*5,91,1.2,6,.58,116.3,116.9,silver,bay,bevel=.14)
        xz_prism('fluid coupler plate '+str(side),side*42,84,17,31,3,121,128,bone,bay)
        for dz in [-6,6]:
            cylinder('mating socket '+str((side,dz)),(side*42,122,84+dz),(side*42,120.3,84+dz),3.7,mid,bay)
    xz_prism('dust duct surround',0,89,58,46,6,115,129,chalk,bay,bevel=1.1)
    xz_prism('dust port recessed mouth',0,89,47,35,4,114.7,115.4,bone,bay,bevel=.2)
    cylinder('waste coupling',(0,129,49),(0,124,49),7.9,mid,bay)
    for side in (-1,1):cylinder('alignment pins '+str(side),(side*29,126,49),(side*29,120,49),3.6,bone,bay)
    # Opaque tub and removable toe plate share a known step near Y=-90.
    xy_loft('wash foundation',[(0,61,0,400,315,28),(0,60,3,425,321,30),(0,61,10.6,421,320,31)],chalk,bay)
    xy_loft('wash plate',[(0,65,10.7,381,303,22),(0,65,12,383,302,23)],snow,bay)
    for s in (-1,1):
        # Raised curved scrubbing ribs, offset on either side to expose the trough.
        strands=[]
        for ring in range(5):
            pts=[]; r=21+ring*7
            for a in range(-140,135,4):
                t=math.radians(a);pts.append((s*81+r*math.cos(t),52+r*.84*math.sin(t),13.0+ring*.3))
            strands.append(pts)
        curve('mop wash ribs '+str(s),strands,1.28,chalk,bay)
        for j in range(2):
            cylinder('wash nozzle '+str((s,j)),(s*(62+j*37),96,12),(s*(62+j*37),96,16),3.2,mid,bay)
    curve('drain channel edge',[[(-121,87,13),(-63,92,13),(0,101,13),(66,92,13),(127,87,13)]],1.5,bone,bay)
    cylinder('wash tub drain',(0,99,12.2),(0,99,12.6),8,dark,bay)
    # Top-view outline of the separate DJI toeplate (454e0f8). Its front corners
    # sweep to a short straight central land. Two wheel tracks stop at the curved edge.
    outline=[(-199,-72),(-184,-74),(-179,-89),(-171,-96),(171,-96),(179,-89),(184,-74),(199,-72),(210,-76)]
    for j in range(57):
        a=j*math.pi/112
        outline.append((69+143.45*math.cos(a),-80-146.5*math.sin(a)))
    outline.append((-69,-226.5))
    for j in range(1,58):
        a=math.pi/2+j*math.pi/114;outline.append((-69+143.45*math.cos(a),-80-146.5*math.sin(a)))
    # Avoid doubled vertices at either end, orient footprints counter-clockwise.
    outline.reverse()
    def deck_z(y):return 2.4+9.5*min(1,max(0,(y+226.5)/134))
    loft('removable toeplate',[[ (x,y,.48) for x,y in outline],[(x,y,deck_z(y)) for x,y in outline]],snow,toe,deck_ctrl,bevel=.7)
    for side in [-1,1]:
        tracks=[]
        for j in range(24):
            y=-217+j*5.25
            if y<-80:
                xmax=69+143.45*max(0,1-((y+80)/146.5)**2)**.5
            else:xmax=207
            xa,xb=103,min(154,xmax-7)
            if xb>xa:tracks.append([(side*xa,y,deck_z(y)+.12),(side*xb,y,deck_z(y)+.12)])
        curve('toeplate wheel tread '+str(side),tracks,.54,chalk,toe,deck_ctrl)
    # Lower service hatch rotates towards the floor, on the bottom horizontal axis.
    hinge_z=166.0;hinge_y=-150.5
    hatch=ctrl('Dock_Hatch_lower_hinge_X',service,root,(0,hinge_y,hinge_z))
    hatch['motion']='positive local X opens forward and down; in manual p.15 a level open tray'
    limit=hatch.constraints.new('LIMIT_ROTATION');limit.owner_space='LOCAL'
    limit.use_limit_x=limit.use_limit_y=limit.use_limit_z=True;limit.min_x=0.;limit.max_x=math.radians(100)
    def door_y(z):return hinge_y+(z-hinge_z)*.171
    def hatch_frame(name,w,h,rad,offset,r,mat,parent,zmid=245.4):
        ring=[(a,door_y(zmid+b)+offset,zmid+b) for a,b in ring2(w,h,rad,n=14)]
        return curve(name,[ring],r,mat,service,parent,True)
    hatch_frame('fixed service seal',309,134,15.8,4,2.1,mid,root)
    hatch_frame('polished aperture flange',317,141,17.5,2.0,2.6,glassedge,root)
    hatch_frame('door outer clear bead',308,132.5,15,-2.4,3.15,glassedge,hatch)
    hatch_frame('door inside polished bead',298,123,12.4,-2.8,1.4,silver,hatch)
    hatch_frame('door moulding behind handle',289,115,11.4,-1.4,1.2,chalk,hatch)
    hatch_glass=ring2(303,128,13,n=12)
    loft('service glazing',[[(a,door_y(245.4+b)+off,245.4+b) for a,b in hatch_glass] for off in [1,-1.3]],clear,service,hatch)
    curve('top release pull',[[(x,door_y(z)-2.6,z) for x,z in [(-27,309),(-27,315),(-26,317),(-24,318.5),(-21,319),(21,319),(24,318.5),(26,317),(27,315),(27,309)]]],2.15,glassedge,service,hatch)
    for sign in (-1,1):
        cylinder('hinge knuckle '+str(sign),(sign*47-8,hinge_y,hinge_z),(sign*47+8,hinge_y,hinge_z),4.,glassedge,service,hatch)
    cylinder('lower hinge pin',(-54,hinge_y,hinge_z),(54,hinge_y,hinge_z),1.9,silver,service)
    for sign in (-1,1):
        cube('lower hinge bracket '+str(sign),(51*sign,-143.2,170),(6,16,21),glassedge,service,r=2.1)
    for i in range(8):
        cylinder('hatch segmented centre knuckle '+str(i),(-44+i*11,hinge_y,hinge_z),(-34+i*11,hinge_y,hinge_z),3.22,glassedge,service,hatch)
    xz_prism('latch paddle',0,180,69,10,3,-151,-146,bone,service,hatch)
    # Shelves are joined to the back without occupying the removable consumables.
    cube('service back wall',(0,-35,241),(305,7,113),bone,service,r=5)
    cube('service tray lower shelf',(0,-81,180),(308,99,7),chalk,service,r=3)
    for s in [-1,1]:
        cube('service compartment side '+str(s),(s*151,-75,238),(7,86,111),chalk,service,r=2)
        cube('hatch landing '+str(s),(s*110,-106,163),(40,26,10),bone,service,r=3)
        xz_prism('hatch landing front insert '+str(s),s*110,164,35.5,6.4,1.7,
                 -119.45,-118.75,mid,service,bevel=.28)
    # The DJI isolated in-box photo shows the cartridge mounting sockets before
    # installing either bottle. The press photograph shows the fitted white bottles.
    # Both states use the same rear plates, fixed to the shelf and back moulding.
    socketmat=material('empty grey cartridge socket',(.235,.237,.231),.45)
    socketrim=material('socket connector collar',(.15,.151,.145),.36)
    for cx,w,label in [(-108.8,55.5,'detergent'),(-59.8,36.8,'disinfectant')]:
        xz_prism(label+' socket backplate',cx,243.1,w,96,5.4,-44,-36.5,socketmat,service,bevel=1.0)
        for dz,rad,coat,y0,y1 in [(0,6.25,dark,-44,-44.7),(0,4.8,socketrim,-44.7,-45.3),(0,2.15,black,-45.3,-45.7)]:
            cylinder(label+' low socket '+str(rad),(cx,y0,206.5+dz),(cx,y1,206.5+dz),rad,coat,service)
        for px in ([cx+20.6] if label=='detergent' else [cx-8.2,cx+6]):
            xz_prism(label+' oval coupler recess '+str(px),px,242.7,5.8,14.1,2.8,-44.8,-44,black,service,bevel=.28)
            xz_prism(label+' inside lip '+str(px),px-.33,244,2.55,6.9,1.26,-45.05,-44.7,dark,service,bevel=.13)
        for px in [cx-6.7,cx+5.5]:
            cylinder(label+' locating recess '+str(px),(px,-44,281),(px,-44.35,281),1.12,dark,service)
    # Two distinctly shaped, labelled white refill cartridges. Recesses on the
    # outer edges and diagonal stripes reproduce the packaging close-up.
    for x,w,label in [(-104,56,'detergent'),(-57,38,'disinfectant')]:
        ctl=ctrl('Dock_'+label+'_cartridge',service,root,(x,-84,239))
        q=[(-.5,-.49),(.45,-.49),(.5,-.46),(.5,-.32),(.28,-.24),(.28,.13),(.49,.23),(.49,.42),(.42,.49),(-.40,.49),(-.5,.41)]
        outline=[(x+a*w,239+b*104) for a,b in q]
        profile(label+' keyed case',outline,-119,-52,snow,service,ctl,r=2.1)
        stripes=[]
        for j in range(5):
            z=218+j*9;stripes.append([(x-w*.28,-119.2,z-6),(x+w*.17,-119.2,z+4)])
        curve(label+' silver diagonal graphics',stripes,.95,bone,service,ctl)
        cube(label+' orange code',(x,-119.5,277),(7,.4,2),apricot,service,ctl,r=.15)
        emboss(label+' cartridge print','Cleaning Solution' if label=='detergent' else 'Disinfectant',(x,-119.5,201),3.2,mid,service,parent=ctl)
        for ob in ctl.children_recursive:
            ob['qa_hide_for_isolated_front']=True
            ob['optional_installed_consumable']=True
    # Soft dust bag with mild broad sewing puckers and a central vertical weld.
    bagctl=ctrl('Dock_Dust_bag',service,root,(49,-71,238))
    outline=ring2(176,67,12,n=9)
    border=[]
    for j,start in enumerate(outline):
        end=outline[(j+1)%len(outline)]
        count=max(1,math.ceil(math.dist(start,end)/2.4))
        for k in range(count):
            f=k/count
            border.append(tuple((1-f)*c0+f*c1 for c0,c1 in zip(start,end)))
    def bag_face(a,b,t):
        ro=.918+.082*math.sin(math.pi*t)**.68
        depth=.89+.11*math.sin(math.pi*t)**.55
        y=-76+b*depth
        front=max(0,min(1,(-b-12)/19))
        if front:
            centre=math.exp(-((a+2)/2.35)**2)
            # The weld holds the middle, while the two webs puff independently.
            pressure=math.sin(math.pi*t)**.72
            web=(.6+.4*math.sin(math.pi*min(1,abs(a)/84)))*math.cos(math.pi*a/194)**.72
            y-=5.2*front*web*(.36+.64*pressure)
            y+=front*(2.2*centre+.76*math.cos(a*.112+3.2*t)*pressure)
            hems=math.exp(-(t/.16)**2)+math.exp(-((1-t)/.19)**2)
            for origin,slant in [(-59,12),(-32,-7),(18,9),(48,-11),(72,-11)]:
                ridge=a-origin-slant*(t-.5)
                y+=front*hems*1.9*math.exp(-(ridge/3.4)**2)
        return (50+a*ro,y,183+110*t)
    rings=[[bag_face(a,b,k/42) for a,b in border] for k in range(43)]
    bag=loft('nonwoven dust bag',rings,fabric,service,bagctl)
    bag['surface_basis']='Shallow gathering and central weld follow the visible cloth envelope in the isolated DJI station elevation; fold depths are inferred.'
    for x in [-1,1]:
        path=[]
        for k in range(45):
            a,y,z=bag_face(-2+x*.77,-33.5,.025+.95*k/44)
            path.append((a,y-.18,z))
        curve('bag seam '+str(x),[path],.31,fabric,service,bagctl)
    # Rear handhold and visible electrical, fan intake and discharge interfaces.
    xz_prism('carry handhold',0,203,91,20,6,221,225.4,bone,rear,bevel=1.)
    xz_prism('handhold recess',0,204,81,12,4,225.4,225.9,dark,rear,bevel=.2)
    xz_prism('rear electrical bay',-74,103,98,99,6,220.5,225.5,bone,rear)
    xz_prism('power lead recess',-74,85,76,38,3,225.5,226,dark,rear)
    xz_prism('power lead socket',-97,86,16,20,3,225.8,226.5,mid,rear,bevel=.2)
    xz_prism('vent output grille',101,90,84,56,5,220,225.4,bone,rear)
    coords=[(101+x*4.5,225.53,90+z*4.4) for z in range(-5,6) for x in range(-8,9)]
    coords += [(10+x*4.15,225.53,87+z*4.15) for z in range(-4,5) for x in range(-4,5) if x*x+z*z<18]
    dots('rear ventilation perforations',coords,(0,1,0),1.37,dark,rear)
    for x in (-142,0,145):
        cylinder('rear securing screw '+str(x),(x,224.5,138),(x,226,138),2.35,mid,rear)
    sync_tank_lid_reliefs()
    return root


def sync_tank_lid_reliefs():
    """Place the mirrored closed D contours on the actual saved tank-lid surfaces.

    Manual p. 9 gives the outlines in plan. The depth and edge bead are a
    visual estimate. The centre track sits in the existing lid material.
    The local grid is read from each parent lid so upstream changes to the
    crown curvature propagate into both details.
    """
    # Cubic path in normalised (centre-to-outboard, front-to-rear) coordinates.
    segments = [
        ((.052,.615),(.052,.604),(.055,.602),(.066,.602)),
        ((.066,.602),(.25,.602),(.47,.602),(.586,.608)),
        ((.586,.608),(.668,.614),(.722,.633),(.738,.670)),
        ((.738,.670),(.765,.732),(.704,.816),(.600,.854)),
        ((.600,.854),(.509,.884),(.335,.889),(.069,.889)),
        ((.069,.889),(.056,.889),(.052,.885),(.052,.873)),
        ((.052,.873),(.052,.796),(.052,.689),(.052,.615)),
    ]
    uv=[]
    for a,b,c,d in segments:
        for i in range(16):
            t=i/16; q=1-t
            uv.append(tuple(q*q*q*a[k]+3*t*q*q*b[k]+3*t*t*q*c[k]+t*t*t*d[k] for k in (0,1)))
    objects=[]
    for side,label in ((-1,'waste'),(1,'clean')):
        lid=bpy.data.objects['D2.'+label+' shaped smoked tank lid']
        vertices=lid.data.vertices
        nx,ny=43,25
        if len(vertices)!=nx*ny:
            raise ValueError('Unexpected source grid for '+lid.name)
        def surface(u,v):
            x=(u if side>0 else 1-u)*(nx-1); y=v*(ny-1)
            i=min(int(x),nx-2);j=min(int(y),ny-2)
            p=x-i;q=y-j
            return sum((vertices[(j+dj)*nx+i+di].co*w for di,dj,w in (
                (0,0,(1-p)*(1-q)),(1,0,p*(1-q)),(1,1,p*q),(0,1,(1-p)*q))),Vector())
        # The small release sits ahead of the D, as seen in the same top view.
        latch= bpy.data.objects['D2.'+label+' inset release outline']
        latch_parts=[latch]+[bpy.data.objects['D2.'+label+' latch thumb rib '+str(j)] for j in range(3)]
        coords=[v.co.xyz.copy() for v in latch.data.splines[0].points]
        centre=Vector([(max(v[k] for v in coords)+min(v[k] for v in coords))/2 for k in range(3)])
        offset=surface(.44,.500)+Vector((0,0,.0001))-centre
        for part in latch_parts:
            for spline in part.data.splines:
                for pt in spline.points:
                    pt.co=(*(pt.co.xyz+offset),1)
        path=[surface(u,v) for u,v in uv]
        points=[];faces=[];edges=8
        for i,(u,v) in enumerate(uv):
            tu=surface(u+.0001,v)-surface(u-.0001,v)
            tv=surface(u,v+.0001)-surface(u,v-.0001)
            normal=tu.cross(tv).normalized()
            if normal.z<0:normal.negate()
            tangent=(path[(i+1)%len(path)]-path[i-1]).normalized()
            lateral=tangent.cross(normal).normalized()
            for j in range(edges):
                a=2*math.pi*j/edges
                points.append(path[i]+lateral*(.00073*math.cos(a))+normal*(.00006+.00028*math.sin(a)))
            for j in range(edges):
                n=(i+1)%len(path)
                faces.append((i*edges+j,i*edges+(j+1)%edges,n*edges+(j+1)%edges,n*edges+j))
        name='D2.'+label+' D-profile lid seam'
        ob=bpy.data.objects.get(name)
        if ob:
            mesh=ob.data
            mesh.clear_geometry()
        else:
            mesh=bpy.data.meshes.new(name)
            ob=bpy.data.objects.new(name,mesh); lid.users_collection[0].objects.link(ob)
        mesh.from_pydata(points,[],faces);mesh.update()
        import bmesh
        bm=bmesh.new();bm.from_mesh(mesh)
        if bm.calc_volume(signed=True)<0:
            bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.to_mesh(mesh)
        bm.free()
        for f in mesh.polygons:f.use_smooth=True
        if not mesh.materials:mesh.materials.append(bpy.data.materials['D2 | gasket warm grey'])
        ob.parent=lid
        ob.location=(0,0,0);ob.rotation_euler=(0,0,0);ob.scale=(1,1,1)
        ob['source']='DJI ROMO P2/A2 User Manual v1.0 2026.06 p.9, water tank version top view'
        objects.append(ob)
    return objects
