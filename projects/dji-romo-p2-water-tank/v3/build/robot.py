"""DJI ROMO P2 water-tank edition, editable robot asset. Public interface in RobotRoot.
Source lengths in millimetres, Blender units in metres. The hand-drawn nonpublished
curves and kinematic pivots approximate the official manual and product photographs.
"""
def build_robot():
    import bpy
    import math
    from mathutils import Vector
    from math import sin, cos, pi, radians, sqrt, atan2
    if bpy.data.objects.get("RobotRoot"):
        raise RuntimeError("RobotRoot already exists in this scene.")
    col = bpy.data.collections.new("Robot | CRR2P | reference reconstruction")
    bpy.context.scene.collection.children.link(col)
    def obj(name,data=None,parent=None,loc=(0,0,0)):
        o=bpy.data.objects.new(name,data)
        col.objects.link(o)
        if parent is not None: o.parent=parent
        o.location=tuple(x*.001 for x in loc)
        return o
    root=obj("RobotRoot")
    root.empty_display_type='PLAIN_AXES'; root.empty_display_size=.035
    for key,desc,low,high in [
            ("mop_swing","Right mop arm from parked to the illustrated extended pose",0,1),
            ("drive","Wheel rotation in radians",-100000,100000),
            ("brush_spin","Brush rotation phase in radians",-100000,100000),
            ("foot_deploy","Illustrative support foot deployment",0,1),
            ("mop_lift","Reconstructed rigid pad lift in metres for return-to-station clearance",0,.016),
            ("side_swing","Right edge-brush carrier deployment",0,1)]:
        root[key]=0.0
        root.id_properties_ui(key).update(min=low,max=high,description=desc)
    def group(name,parent,loc=(0,0,0)):
        o=obj("RF_"+name,None,parent,loc)
        o.empty_display_type='PLAIN_AXES'; o.empty_display_size=.008
        return o
    def driver(o,axis,index,key,expression):
        curve=o.driver_add(axis,index)
        d=curve.driver; d.type='SCRIPTED'
        var=d.variables.new(); var.name="p"; var.type='SINGLE_PROP'
        var.targets[0].id=root; var.targets[0].data_path='["'+key+'"]'
        d.expression=expression
    orientation=group("AssemblyFrame",root)
    orientation.rotation_euler.z=pi
    carrier=group("BodyCarrier",orientation)
    driver(carrier,"location",2,"foot_deploy","max(0,(57*sin(0.70*p)+5*cos(0.70*p)-20.2)*0.001)")
    def mat(name,colr,rough=.38,metal=0,trans=0,transparent=0,emit=0,noise=0):
        m=bpy.data.materials.new("RF_"+name)
        m.diffuse_color=(*colr,1); m.use_nodes=True
        tree=m.node_tree; p=tree.nodes.get("Principled BSDF")
        p.inputs["Base Color"].default_value=(*colr,1)
        p.inputs["Metallic"].default_value=metal
        p.inputs["Roughness"].default_value=rough
        p.inputs["IOR"].default_value=1.49
        if trans: p.inputs["Transmission Weight"].default_value=trans
        if emit:
            p.inputs["Emission Color"].default_value=(*colr,1)
            p.inputs["Emission Strength"].default_value=emit
        if transparent:
            tr=tree.nodes.new("ShaderNodeBsdfTransparent"); mix=tree.nodes.new("ShaderNodeMixShader")
            mix.inputs[0].default_value=transparent
            tree.links.new(p.outputs["BSDF"],mix.inputs[1]); tree.links.new(tr.outputs[0],mix.inputs[2])
            tree.links.new(mix.outputs[0],tree.nodes.get("Material Output").inputs["Surface"])
            m.surface_render_method='DITHERED'
            m.diffuse_color=(*colr,1-transparent)
        if noise:
            n=tree.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value=noise; n.inputs["Detail"].default_value=2
            tex=tree.nodes.new("ShaderNodeTexCoord"); tree.links.new(tex.outputs['Object'],n.inputs['Vector'])
            b=tree.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value=.22
            b.inputs["Distance"].default_value=.0003
            tree.links.new(n.outputs['Fac'],b.inputs['Height']); tree.links.new(b.outputs[0],p.inputs['Normal'])
        return m
    pearl=mat("Satin pearl white",(.78,.78,.77),.255,.07)
    bone=mat("Warm frost inner fittings",(.69,.69,.69),.39,.05)
    grey=mat("Mineral grey inner deck",(.44,.45,.46),.36,.12)
    titanium=mat("Pale metal heat spreader",(.47,.49,.50),.28,.67)
    chrome=mat("Exposed fasteners",(.62,.68,.69),.20,.83)
    seam=mat("Graphite gaskets",(.052,.061,.065),.43,.10)
    black=mat("Optical cavity",(.006,.008,.012),.29,.13)
    rubber=mat("TPE wheels and paddles",(.030,.037,.038),.64,noise=4900)
    tread=mat("Tire tread ridges",(.056,.060,.058),.65,noise=4300)
    smoke=mat("Smoked optical mask",(.032,.037,.041),.12,.12,.65,.65)
    clear=mat("Clear molded shell",(.94,.95,.955),.071,0,.97,.90)
    edgeclear=mat("Clear polished lips",(.75,.78,.80),.15,.06,.83,.40)
    lens=mat("Coated fisheye",(.027,.052,.073),.075,.52,.12)
    iris=mat("Lens iris coating",(.046,.105,.141),.14,.66)
    felt=mat("Heather grey mop pile",(.27,.285,.28),.91,noise=6600)
    yarn=mat("Mop loop highlights",(.37,.39,.37),.88,noise=5200)
    noise_node=next(n for n in felt.node_tree.nodes if n.type=='TEX_NOISE')
    ramp=felt.node_tree.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=.28
    ramp.color_ramp.elements[0].color=(.10,.115,.11,1)
    ramp.color_ramp.elements[1].position=.71
    ramp.color_ramp.elements[1].color=(.49,.50,.47,1)
    felt.node_tree.links.new(noise_node.outputs["Fac"],ramp.inputs[0])
    felt.node_tree.links.new(ramp.outputs[0],felt.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
    silk=mat("Pale central textile",(.74,.72,.68),.81,noise=8800)
    red=mat("Copper red elastomer",(.49,.090,.042),.42)
    led=mat("White indicator diffuser",(.81,.93,1),.28,emit=1.3)
    groups={k:group(k,carrier) for k in ["Housing","VisibleInternals","FrontOptics","RearService","Undercarriage","Controls"]}
    housing,top,optics,rear,bottom,control=groups.values()
    def mesh(name,verts,faces,m,parent,loc=(0,0,0),smooth=False):
        data=bpy.data.meshes.new("RF_"+name)
        data.from_pydata([tuple(c*.001 for c in v) for v in verts],[],faces); data.update()
        data.materials.append(m)
        for poly in data.polygons: poly.use_smooth=smooth
        return obj("RF_"+name,data,parent,loc)
    def rounded_loop(w,h,r,n=7):
        r=min(r,w/2-.001,h/2-.001); pts=[]
        for x,y,off in [(w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)]:
            for j in range(n+1):
                a=radians(off+90*j/n)
                pts.append((x+r*cos(a),y+r*sin(a)))
        return pts
    def loft(name,loops,m,parent,loc=(0,0,0),cap=True):
        n=len(loops[0]); vs=sum(loops,[]); faces=[]
        for j in range(len(loops)-1):
            for i in range(n):
                k=(i+1)%n; faces.append((j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i))
        if cap:
            faces.append(tuple(range(n-1,-1,-1))); faces.append(tuple((len(loops)-1)*n+i for i in range(n)))
        o=mesh(name,vs,faces,m,parent,loc,True)
        if cap:
            o.data.polygons[-1].use_smooth=False; o.data.polygons[-2].use_smooth=False
        return o
    def block(name,loc,size,r,m,parent,edge=.8):
        w,h,z=size; e=min(edge,z*.42,w*.10,h*.10); p=[]
        for t,zz in [(e,-z/2),(.29*e,-z/2+.29*e),(0,-z/2+e),(0,z/2-e),(.29*e,z/2-.29*e),(e,z/2)]:
            p.append([(x,y,zz) for x,y in rounded_loop(w-2*t,h-2*t,max(.04,r-t))])
        return loft(name,p,m,parent,loc)
    def lathe(name,loc,profile,m,parent,n=80):
        if profile[0][0]<=0 or profile[-1][0]<=0:
            vertices=[]; faces=[]; rings=[]
            for radius,z in profile:
                first=len(vertices)
                if radius<=0:
                    vertices.append((0,0,z)); rings.append([first])
                else:
                    vertices.extend((radius*cos(2*pi*i/n),radius*sin(2*pi*i/n),z) for i in range(n))
                    rings.append(list(range(first,first+n)))
            for a,b in zip(rings,rings[1:]):
                for i in range(n):
                    j=(i+1)%n
                    if len(a)==1:faces.append((a[0],b[j],b[i]))
                    elif len(b)==1:faces.append((a[i],a[j],b[0]))
                    else:faces.append((a[i],a[j],b[j],b[i]))
            if len(rings[0])>1:faces.append(tuple(reversed(rings[0])))
            if len(rings[-1])>1:faces.append(tuple(rings[-1]))
            return mesh(name,vertices,faces,m,parent,loc,True)
        return loft(name,[[(r*cos(2*pi*i/n),r*sin(2*pi*i/n),z) for i in range(n)] for r,z in profile],m,parent,loc)
    def cyl(name,loc,r,h,m,parent,n=48,edge=.4):
        e=min(h*.34,r*.18,edge)
        return lathe(name,loc,[(r-e,-h/2),(r,-h/2+e),(r,h/2-e),(r-e,h/2)],m,parent,n)
    def ann(name,loc,ro,ri,z,m,parent,n=90):
        p=[(ri,-z/2),(ro,-z/2),(ro,z/2),(ri,z/2)]
        pts=[[(v*cos(2*pi*i/n),v*sin(2*pi*i/n),h) for i in range(n)] for v,h in p]
        n0=len(pts[0]); vs=sum(pts,[]); fs=[]
        for j in range(4):
            for i in range(n0):
                fs.append((j*n0+i,j*n0+(i+1)%n0,((j+1)%4)*n0+(i+1)%n0,((j+1)%4)*n0+i))
        return mesh(name,vs,fs,m,parent,loc,True)
    def arc(name,profile,a0,a1,m,parent,n=100):
        # Cross section travels from outer low to outer high then inner high and inner low.
        vs=[]
        for j in range(n+1):
            a=radians(a0+(a1-a0)*j/n)
            for r,z in profile: vs.append((r*sin(a),r*cos(a),z))
        k=len(profile); fs=[]
        for i in range(n):
            for j in range(k):
                fs.append((i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j))
        fs.append(tuple(range(k-1,-1,-1))); fs.append(tuple(n*k+j for j in range(k)))
        o=mesh(name,vs,fs,m,parent,smooth=True)
        o.data.polygons[-1].use_smooth=o.data.polygons[-2].use_smooth=False
        return o
    def tube(name,points,r,m,parent):
        c=bpy.data.curves.new("RF_"+name,'CURVE'); c.dimensions='3D'; c.resolution_u=8
        c.bevel_depth=r*.001; c.bevel_resolution=2; c.use_fill_caps=True
        s=c.splines.new('BEZIER'); s.bezier_points.add(len(points)-1)
        for b,xyz in zip(s.bezier_points,points):
            b.co=tuple(x*.001 for x in xyz); b.handle_left_type='AUTO'; b.handle_right_type='AUTO'
        c.materials.append(m)
        return obj("RF_"+name,c,parent)
    def bolt(name,loc,rr,parent):
        cyl(name+"_head",loc,rr,.90,titanium,parent,24,.2)
        slot=block(name+"_drive",(loc[0],loc[1],loc[2]+.48),(1.18*rr,.38*rr,.15),.12,seam,parent,.035)
        return slot
    def bars(name,rects,m,parent):
        # Single mesh for repeated vents, ribs or applied print. Each rect = centre, extents, yaw.
        vs=[];fs=[]
        for x,y,z,w,h,d,ang in rects:
            a=radians(ang); ca,sa=cos(a),sin(a); q=len(vs)
            for v in (-d/2,d/2):
                for u,t in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]:
                    vs.append((x+u*ca-t*sa,y+u*sa+t*ca,z+v))
            fs.extend(tuple(q+j for j in f) for f in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        return mesh(name,vs,fs,m,parent)
    def textmark(name,body,loc,size,m,parent):
        data=bpy.data.curves.new("RF_"+name,'FONT'); data.body=body; data.size=size*.001
        data.align_x='CENTER'; data.align_y='CENTER'; data.space_character=1.15
        data.extrude=.00006; data.materials.append(m)
        o=obj("RF_"+name,data,parent,loc); o.rotation_euler.z=0
        return o

    def cross_mark(name,x,y,z,length,width,depth,yaw,m,parent):
        a,b=length*.5,width*.5
        path=[(-a,-b),(-b,-b),(-b,-a),(b,-a),(b,-b),(a,-b),
              (a,b),(b,b),(b,a),(-b,a),(-b,b),(-a,b)]
        ca,sa=cos(radians(yaw)),sin(radians(yaw))
        return loft(name,[[(x+u*ca-v*sa,y+u*sa+v*ca,z+h) for u,v in path]
                         for h in (-depth*.5,depth*.5)],m,parent)


    # All drawing coordinates below follow the officially published isolated top view,
    # with the nose up. The assembly parent turns this frame to project -Y forward.
    from mathutils.geometry import delaunay_2d_cdt
    import bmesh
    def smoothstep(a,b,x):
        t=max(0,min(1,(x-a)/(b-a)))
        return t*t*(3-2*t)
    def at(x,y):
        return (x-574)*.306,(573-y)*.306
    def sculpt(name,points,z0,z1,m,parent=top,lip=2.,n=6,limit_tangents=False):
        """Injection-moulded shell patch with a rounded shoulder; points in plate pixels."""
        pts=[at(*p) for p in points]; path=[]
        for i in range(len(pts)):
            a,b,c,d=[pts[(i+k)%len(pts)] for k in (-1,0,1,2)]
            for j in range(n):
                t=j/n
                if limit_tangents:
                    # At the narrow return the neighbouring long edge must not pull
                    # the rounded tip back through itself.
                    h0=Vector(c)-Vector(a);h1=Vector(d)-Vector(b)
                    h0=h0.normalized()*min(math.dist(a,b),math.dist(b,c))
                    h1=h1.normalized()*min(math.dist(b,c),math.dist(c,d))
                    point=tuple((1+2*t)*(1-t)**2*b[q]+t*(1-t)**2*h0[q]+t*t*(3-2*t)*c[q]-t*t*(1-t)*h1[q] for q in range(2))
                else:
                    point=tuple(.5*((2*b[q])+(-a[q]+c[q])*t+(2*a[q]-5*b[q]+4*c[q]-d[q])*t*t+(-a[q]+3*b[q]-3*c[q]+d[q])*t*t*t) for q in range(2))
                path.append(point)
        if sum(x*y1-x1*y for (x,y),(x1,y1) in zip(path,path[1:]+path[:1]))<0:
            path.reverse()
        cx=sum(q[0] for q in path)/len(path); cy=sum(q[1] for q in path)/len(path)
        loops=[]
        for zz,s in [(z0,.92),(z0+min(1.,(z1-z0)*.20),.98),(z1-min(lip,(z1-z0)*.39),1),(z1-.48,.985),(z1,.945)]:
            loops.append([(cx+(x-cx)*s,cy+(y-cy)*s,zz) for x,y in path])
        return loft(name,loops,m,parent)
    def imagepath(name,points,z,r,m,parent=top):
        return tube(name,[(*at(x,y),z) for x,y in points],r,m,parent)
    def ring_mesh(name,profiles,num,m,parent):
        verts=[]; faces=[]
        for j in range(num):
            t=2*pi*j/num; prof=profiles(t); k=len(prof)
            for rad,z in prof:
                verts.append((rad*sin(t),rad*cos(t),z))
        for i in range(num):
            for j in range(k):
                faces.append((i*k+j,i*k+(j+1)%k,((i+1)%num)*k+(j+1)%k,((i+1)%num)*k+j))
        return mesh(name,verts,faces,m,parent,smooth=True)
    def join_profile(name,loops,m,parent=optics):
        vs=sum(loops,[]); n=len(loops[0]); fs=[]
        for j in range(len(loops)):
            nj=(j+1)%len(loops)
            for i in range(n):
                fs.append((j*n+i,j*n+(i+1)%n,nj*n+(i+1)%n,nj*n+i))
        return mesh(name,vs,fs,m,parent,smooth=True)
    def cut(target,cutter):
        for ob in (target,cutter):
            build_bm=bmesh.new(); build_bm.from_mesh(ob.data)
            bmesh.ops.recalc_face_normals(build_bm,faces=list(build_bm.faces))
            build_bm.to_mesh(ob.data);build_bm.free();ob.data.update()
        bpy.context.view_layer.update()
        mod=target.modifiers.new('Mould opening','BOOLEAN'); mod.operation='DIFFERENCE' 
        mod.solver='EXACT'; mod.object=cutter
        bpy.context.view_layer.objects.active=target
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cutter,do_unlink=True)

    # Recessed underside and flank. The front trim rises and rolls inward, forming a
    # wide porcelain horseshoe, whereas the aft wall belongs to the clear upper lid.
    lathe("Lower pan underside",(0,0,0),[(138,14.8),(149,15),(160,19.0),(167.6,23.8),(171,29),(169.8,36),(164,39)],grey,housing,192)
    lathe("Lower chassis wrap",(0,0,0),[(157,20),(167.3,23.6),(172.5,26),(173,29.5),(172.1,50),(169,64),(161,72)],bone,housing,192)
    lathe("Underglass mounting tub",(0,0,0),[(158,36),(169.3,40),(169,66),(166.2,73),(158,76.5)],grey,top,192)
    # The dark horizontal line belongs to the rear pan, not an all-around dark band.
    arc("Rear pan parting seam",[(172.7,27.6),(173.1,28),(172.9,28.9),(171.8,28.8)],96,264,seam,housing,100)
    n=164; vs=[]; fs=[]
    for j in range(n+1):
        a=-93.3+186.6*j/n; th=radians(a)
        # Raised localized clearances above both edge-brush carriers are visible in
        # low frontal images. Include the rounded transition to the low bumper skirt.
        notch=10.5*smoothstep(23,26,abs(a))*(1-smoothstep(49,52,abs(a)))
        bottom_z=17.5+notch+3.5*smoothstep(82,93,abs(a))
        end=smoothstep(89.8,93.3,abs(a))
        # Plateau extending from the white outer baseline to the distinct inner seat.
        prof=[(173,bottom_z+.2),(175,bottom_z+1.2),(175.5,bottom_z+3.5),
              (175.5,58.5),(175.25,70),(174.45,77),(172.75,83.3),
              (170.4,87.9),(167.2,91.5),(163.1,93.7),(157.8,95.05),
              (152.1,95.9),(148.2+end*3,96.0-end*1.5),
              (146.7+end*4,95.6-end*1.6),(146.2+end*4,94.6-end*1.6),
              (146.6+end*4,92.3-end*1.6),(150.5+end*3,91.0-end*1.6),
              (163.0,88),(169.2,82),(172.0,72),(172.6,bottom_z+3)]
        for r,z in prof: vs.append((r*sin(th),r*cos(th),z))
    k=len(prof)
    for i in range(n):
        for j in range(k): fs.append((i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j))
    fs+=[tuple(range(k-1,-1,-1)),tuple(n*k+j for j in range(k))]
    fascia=mesh("One-piece porcelain U bumper",vs,fs,pearl,housing,smooth=True)
    # Optical mould tool extends through the front skin but stops ahead of the internals.
    def xz_tool(name,x,y,z,w,h,depth,r):
        cross=rounded_loop(w,h,r,14)
        return loft(name,[[(xx,yy,zz) for xx,zz in cross] for yy in (-depth/2,depth/2)],black,optics,(x,y,z))
    for layer in ["One-piece porcelain U bumper","Lower chassis wrap","Underglass mounting tub","Lower pan underside"]:
        shell=bpy.data.objects["RF_"+layer]
        cutter=xz_tool("Optical opening tool",0,169,54.8,144,46.3,67,7.5)
        cut(shell,cutter)
    # Angled side aperture behind the leading cheek.
    for sg in (-1,1):
        a=radians(76*sg)
        cutter=xz_tool("Flank port tool",175*sin(a),175*cos(a),43,21,23,21,5.5)
        cutter.rotation_euler.z=-a
        cut(fascia,cutter)
        flank=group("Flank recess "+str(sg),housing,(174.4*sin(a),174.4*cos(a),43))
        flank.rotation_euler=(-pi/2,0,-a)
        block("Flank moulded bevel "+str(sg),(0,0,1),(21.4,23.6,4.5),5.4,grey,flank,.8)
        block("Flank dark aperture "+str(sg),(0,0,2.9),(16.9,19,1.2),4.4,black,flank,.45)
        if sg<0:
            for j in range(4):
                block("Speaker vent "+str(j),(-5+j*3.4,0,3.68),(1.1,14,.33),.45,seam,flank,.13)
    # The moulded section already includes its rim fillets. Limit the secondary
    # edge roll to the two exposed ends, clear of the densely cut optical seats.
    bm=bmesh.new();bm.from_mesh(fascia.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00001)
    bm.to_mesh(fascia.data);bm.free();fascia.data.update()
    weights=fascia.data.attributes.new('bevel_weight_edge','FLOAT','EDGE')
    for edge in fascia.data.edges:
        points=[fascia.data.vertices[i].co for i in edge.vertices]
        end_face=all(abs(abs(math.degrees(atan2(p.x,p.y)))-93.3)<.001 for p in points)
        weights.data[edge.index].value=float(end_face)
    mod=fascia.modifiers.new("Rolled ends of the bumper moulding","BEVEL")
    mod.width=.00062; mod.segments=3; mod.limit_method='WEIGHT'
    norm=fascia.modifiers.new("Flat top and continuous face normals","WEIGHTED_NORMAL")
    norm.keep_sharp=True
    # Clear acrylic wraps down at the rear; the horseshoe exposes an independently
    # tooled central window whose boundary follows the horseshoe and its two shoulders.
    def rim(t):
        deg=abs((math.degrees(t)+180)%360-180)
        return 145.4+27.95*smoothstep(90.2,97,deg)
    def crown(t):
        r=rim(t); aft=(r-145.4)/27.95
        return [(0,96.6),(r*.49,96.35),(r*.81,95.6),(r-3,94.35-aft*.25),
                (r-.7,93.75-aft*.45),(r,92.95-aft*.35),(r,92.2-aft*.35),
                (r-1.4,92.25-aft*.25),(r-3.2,93.0),(r*.81,94.22),(r*.49,94.95),(0,95.15)]
    # Centre poles are single points, avoiding degenerate triangles and duplicate rings.
    def cover_cap():
        count=240; vs=[(0,0,98)]; faces=[]; rings=[]
        for k in range(1,11):
            ring=[]
            for j in range(count):
                theta=2*pi*j/count
                r,z=crown(theta)[k]; ring.append(len(vs))
                vs.append((r*sin(theta),r*cos(theta),z+1.4))
            rings.append(ring)
        p=len(vs); vs.append((0,0,96.55))
        for j in range(count):
            q=(j+1)%count
            faces.append((0,rings[0][q],rings[0][j]))
            for ra,rb in zip(rings,rings[1:]): faces.append((ra[j],ra[q],rb[q],rb[j]))
            faces.append((rings[-1][j],rings[-1][q],p))
        return mesh("Clear sculpted top cover",vs,faces,clear,housing,smooth=True)
    cover_cap()
    ring_mesh('Cast optical cover edge',lambda t:[(rim(t)-.9,93.45),(rim(t),93.5),(rim(t),94.75),(rim(t)-.9,94.78)],240,edgeclear,housing)
    arc("Front cover black hairline",[(145.6,93.45),(146.3,93.7),(146.35,94.5),(145.65,94.45)],-89.8,89.8,seam,housing,95)
    arc("Clear aft continuous wrap",[(171.7,23.8),(173.55,25),(175.0,33),(175.25,70),(175,79),(174.3,86),(173.25,92.85),(171.9,94.1),(171.3,92.9),(172.3,85.5),(173.4,77),(173.6,35),(171.9,27)],94.5,265.5,clear,housing,150)
    # Radius decreases into the large front reveal. Rounding is present in both X and Z.
    def surface_loop(w,h,r,rad,zc):
        return [(x,sqrt(max(1,rad*rad-x*x)),z+zc) for x,z in rounded_loop(w,h,r,14)]
    loop_spec=[(144.6,46.9,7.55,175.25,54.8),(143.8,46.2,7.6,175.55,54.8),
               (141.3,44.1,7.1,174.0,55.1),(131,38.4,6.25,169.2,55.75),
               (113,33.1,5.3,165.7,56.1),(110.5,31.3,5,165.4,56.1),
               (108.2,29.75,4.5,164.5,56.1),(108.2,29.75,4.5,162,56.1),
               (144.6,46.9,7.55,172.2,54.8)]
    join_profile("Sculpted optical window reveal",[surface_loop(*p) for p in loop_spec],pearl)
    join_profile("Optics black window gasket",[surface_loop(*p) for p in [(111.2,32.2,5.2,165.2,56.1),(109.5,31.4,5.2,165.75,56.1),(106.2,29.7,4.9,165.95,56.1),(105.9,29.4,4.9,163,56.1)]],seam)
    def front_plate(name,w,h,r,rad1,rad2,zc,m):
        vs=[];fs=[]; cols=53
        for rad in (rad1,rad2):
            for i in range(cols):
                xx=-w/2+.02+(w-.04)*i/(cols-1)
                zhalf=h/2
                if abs(xx)>w/2-r:
                    zhalf=h/2-r+math.sqrt(max(0.0,r*r-(abs(xx)-w/2+r)**2))
                yy=sqrt(rad*rad-xx*xx)
                vs.extend([(xx,yy,zc-zhalf),(xx,yy,zc+zhalf)])
        side=2*cols
        for i in range(cols-1):
            q=2*i
            fs.extend([(q,q+1,q+3,q+2),(side+q,side+q+2,side+q+3,side+q+1),
                       (q,q+2,side+q+2,side+q),(q+1,side+q+1,side+q+3,q+3)])
        fs.extend([(0,side,side+1,1),(side-2,side-1,2*side-1,2*side-2)])
        return mesh(name,vs,fs,m,optics,smooth=True)
    front_plate("Recessed dark optical cavity",107.5,30.4,4.8,159.6,160,56.1,black)
    front_plate("Optical hardcoat window",107.2,30.2,4.8,165,165.6,56.1,smoke)
    for sg in (-1,1):
        xx=sg*27.8
        theta=math.asin(xx/162.4)
        frame=group("Calibrated camera axis "+str(sg),optics,(xx,162.45*cos(theta),57.5))
        frame.rotation_euler=(-pi/2,0,-theta)
        cyl("Fisheye recess "+str(sg),(0,0,-.60),8.45,1.65,black,frame,56,.7)
        ann("Lens retaining threads "+str(sg),(0,0,.24),7.65,5.9,.6,seam,frame,56)
        ann("Barrel chamfer "+str(sg),(0,0,.65),6.25,5.5,.45,grey,frame,52)
        lathe("Fisheye coated glass "+str(sg),(0,0,.75),[(5.65,-.3),(5.65,0),(4.8,.39),(3.1,.72),(0,.82)],lens,frame,56)
        cyl("Iris "+str(sg),(0,0,1.57),1.9,.12,iris,frame,36)
    lidar=group("Projector optical bed",optics,(0,162,55.3))
    lidar.rotation_euler.x=-pi/2
    block("Centre lidar saddle",(0,0,0),(28,21.5,3),4.3,black,lidar,1.)
    for xx in (-6.4,6.1):
        block("Projector lens well "+str(xx),(xx,0,1.65),(8.2,11.6,1.2),2.2,seam,lidar,.35)
        block("Projector glass "+str(xx),(xx,0,2.23),(5.3,8.2,.5),1.05,lens,lidar,.16)

    # Exact image-space landmarks in the isolated P2 CRR2P top image. The under-lid
    # impression comes from discrete cast masses, hoses, hardware and visible air gaps.
    # All thicknesses and hidden supports are estimates for visualization.
    pale=mat("Frosted inner toolings",(.55,.56,.57),.40,.09)
    frost=mat("Translucent grey bin walls",(.46,.48,.50),.21,.05,.54,.33)
    filt=mat("Dust filter paper",(.24,.24,.245),.67,.05)
    deep=mat("Recess graphite",(.054,.057,.061),.42,.12)
    foil=mat("Punched aluminium",(.56,.56,.56),.31,.72)
    hose=mat("Pale braided duct sleeves",(.73,.72,.71),.57,noise=3500)
    orange=mat("Service registration vermilion",(.76,.099,.028),.39)
    ink=mat("Fine neutral lettering",(.68,.69,.69),.38,.18)
    sculpt("Front electronics shroud",[(201,320),(233,227),(334,167),(467,134),(612,123),(798,157),(907,223),(952,308),(900,348),(796,351),(650,342),(514,334),(380,329),(265,329)],76,88.1,pale,lip=4)
    sculpt("Right wall underlid",[(939,246),(1012,371),(1031,494),(1043,595),(1089,640),(1064,675),(1005,670),(939,646),(923,585),(917,429)],75.3,83.2,pale,lip=3)
    sculpt("Left wall underlid",[(212,273),(244,297),(239,465),(240,546),(213,611),(174,678),(105,713),(86,640),(119,567),(130,449)],75.2,82.8,pale,lip=4)
    sculpt("Rear left cast manifold",[(107,696),(158,657),(208,640),(196,719),(157,760),(204,789),(298,796),(352,834),(406,838),(431,889),(434,956),(415,1014),(361,1057),(288,1031),(224,983),(156,899),(107,815)],75.4,82.3,pale,lip=3.8)
    sculpt("Rear right motor housing",[(739,735),(798,690),(874,665),(984,680),(1029,698),(1048,723),(1011,825),(966,904),(926,926),(870,928),(833,975),(817,1032),(735,1067),(701,1055),(707,972),(714,831)],75.4,84.1,pale,lip=5)
    sculpt("Dust bin aft mount",[(425,962),(455,954),(693,960),(730,963),(796,967),(818,1000),(786,1066),(678,1098),(558,1105),(449,1085),(417,1060)],75.5,81.0,bone)
    # Braided double-run on the striped cover side and the flared moulded air duct on the other.
    imagepath("White fabric hose | return",[(767,395),(818,386),(844,365),(850,339)],83.4,7.9,hose)
    imagepath("White fabric hose | inlet",[(761,453),(830,450),(874,475),(902,520),(902,589),(911,660),(947,690)],82.2,8.35,hose)
    sculpt("Left flared return elbow",[(149,764),(176,703),(198,654),(236,603),(269,573),(308,557),(339,553),(355,574),(347,595),(309,617),(279,644),(246,699),(225,745),(253,771),(280,790),(267,812),(208,802),(153,785)],76.5,86.5,bone,lip=3.8)
    imagepath("Air duct weld line",[(153,758),(182,688),(211,645),(244,606),(283,581),(319,566)],85.65,.66,grey)
    def img_bolt(name,px,py,z,r=2.05):
        x,y=at(px,py)
        cyl(name+" sunk radius",(x,y,z-.12),r+.51,.45,grey,top,28,.14)
        cyl(name+" fastener",(x,y,z+.1),r,.55,titanium,top,28,.20)
        cross=cross_mark(name+" tool impression",x,y,z+.40,r*1.23,r*.36,.16,36,deep,top)
        return cross
    for k,(x,y,z) in enumerate([(291,565,86.4),(301,804,85.4),(438,939,86.2),(457,546,87.5),(336,636,87.5),(267,856,82.4),(435,1035,81.2),(714,1028,81.2),(1093,670,80.7),(217,361,83),(921,359,87.8),(479,159,88.15),(656,158,88.15),(568,311,88.15)]):
        img_bolt("Under-lid captive screw %02d"%k,x,y,z,1.6 if k>8 else 2.)
    # Motor identification and the orange interrupted registration mark.
    def img_cyl(name,px,py,z,rad,h,m):
        return cyl(name,(*at(px,py),z),rad,h,m,top,60, min(.8,h/3))
    for i,(rad,z,h,material) in enumerate([(17.7,83.7,5.8,bone),(15.,86.3,2.6,pale),(11.6,87.5,1.8,grey),(9.7,88.2,.8,titanium)]):
        img_cyl("Arm motor cap %02d"%i,907,780,z,rad,h,material)
    mx,my=at(907,780)
    for j in range(3):
        ob=arc("Orange indexing arc "+str(j),[(6.15,88.66),(7.28,88.66),(7.28,88.85),(6.15,88.85)],j*120+7,j*120+98,orange,top,16); ob.location=(mx*.001,my*.001,0)
    rx,ry=at(864,980)
    img_cyl("Aft circular maintenance plug",864,980,84.5,11.9,4.5,seam)
    img_cyl("Plug grey central insert",864,980,87.,9.45,1.0,deep)
    ann("Plug polished index ring",(rx,ry,87.7),8.35,7.72,.29,ink,top,56)
    cyl("Plug central punch mark",(rx,ry,87.74),.68,.20,black,top,24,.05)
    for k in range(5):
        aa=radians(-39+14.8*k)
        tick=block("Plug lock graduation "+str(k),(rx+6.9*cos(aa),ry+6.9*sin(aa),87.77),(.43,1.03,.20),.15,ink,top,.06)
        tick.rotation_euler.z=aa
    for j in range(2):
        tr=mesh("Triangular plug index "+str(j),[(-1.8,-4.6,0),(1.8,-4.6,0),(0,-7.55,0)],[(0,1,2)],ink,top,(rx,ry,87.85))
        tr.rotation_euler.z=pi*j
    for k,(x,y,z,w,h,yaw) in enumerate([(252,953,82.2,13.5,16,-32),(988,915,82.1,7.5,13,-39)]):
        o=block("Aft service window "+str(k),(*at(x,y),z),(w,h,1.9),3.2,grey,top,.6);o.rotation_euler.z=radians(yaw)
    # Raised ribbed cooling casting and its offset, kinked set of parallel channels.
    sculpt("Air-cooling casting flange",[(300,810),(258,754),(257,695),(282,653),(329,623),(347,555),(367,528),(450,528),(462,541),(456,935),(438,946),(424,920),(418,859),(395,830),(348,812)],76.8,85.8,deep,lip=3.)
    sculpt("Machined cooling manifold",[(294,747),(290,701),(304,673),(338,652),(357,620),(376,545),(446,538),(454,546),(451,920),(438,913),(433,852),(409,820),(358,799),(323,778)],84.0,88.25,titanium,lip=1.7,limit_tangents=True)
    for j in range(8):
        xx=337+14.4*j
        imagepath("Cooler elbow channel %02d"%j,[(xx,658),(xx,695+j*3.8),(xx-3.0,710+j*3.4),(xx-32.5,738+j*5.0)],88.47,.43,deep)
    for j in range(5):
        xx=378+j*15.9
        imagepath("Cooler straight cut %02d"%j,[(xx,544),(xx-3.2,595),(xx-4.3,608)],88.28,.52,deep)
    # Filter body extends almost to the rear lid. Two translucent end walls surround a
    # pleated panel and its one-piece zig-zag retainer, as seen in the top photograph.
    bx,by=at(574,800)
    block("Removable smoke dust cassette",(*at(574,794),83),(74.,164.,13.2),4.1,frost,top,2.1)
    block("Cassette cavity visible around retainer",(*at(574,798),89.1),(67.6,152.6,2.2),2.85,mat("Smoked cassette flange",(.17,.175,.18),.34,.16),top,.68)
    block("Filter leading lip",(*at(574,559),90.6),(56,2.4,2.2),1.05,grey,top,.5)
    block("Filter frame back plate",(*at(574,823),88.05),(55.4,123.8,5.4),4.3,grey,top,1.2)
    block("Pleated paper recessed face",(*at(574,831),90.52),(40.,109.,1.2),1.7,deep,top,.45)
    bars("Closely spaced filter pleats",[(bx,at(574,659+i*9.17)[1],91.40,38.1,1.35,.78,0) for i in range(39)],mat("Dust filter pleat crowns",(.355,.36,.36),.82,.02),top)
    # The pleat strips have connecting troughs; side rails and zigzag are one visual cage.
    fpts=[(520,661),(622,747),(521,827),(621,913),(525,1005)]
    for i,(a,b) in enumerate(zip(fpts,fpts[1:])):
        x0,y0=at(*a);x1,y1=at(*b); x=(x0+x1)/2;y=(y0+y1)/2
        ob=block("Diagonal filter brace "+str(i),(x,y,91.95),(math.hypot(x1-x0,y1-y0)+2.4,2.8,2.05),1.3,pale,top,.48)
        ob.rotation_euler.z=atan2(y1-y0,x1-x0)
    for j,x in enumerate((503,642)):
        block("Filter retainer rail "+str(j),(*at(x,831),91.8),(2.9,115.,2.35),1.42,pale,top,.5)
    for j,yy in enumerate((644,1016)):
        block("Filter transverse border "+str(j),(*at(574,yy),91.7),(43.6,3.,2.25),1.43,pale,top,.5)
    for j,x in enumerate((457,692)):
        block("Cassette visible side flange "+str(j),(*at(x,797),89.15),(2.15,156.5,5.9),.93,frost,top,.75)
    # Rear border tab and fine type appear below the translucent rear lip.
    textmark("Bin label","Dust Bin",(*at(574,1042),90.05),2.85,ink,top)
    textmark("Cooling label","Air Cooling System",(*at(460,701),89.4),2.05,ink,top).rotation_euler.z=-pi/2
    textmark("Motor label","Arm Motor",(*at(803,772),85.25),2.85,ink,top).rotation_euler.z=.15
    # Six inset bright diagonal silk-screen stripes are clipped inside the irregular tooling.
    sculpt("Striped motor shield",[(707,549),(730,533),(852,532),(872,546),(877,564),(877,679),(865,700),(813,718),(790,722),(765,715),(706,696),(697,682),(698,576)],80,88.4,mat("Striped shield satin shell",(.415,.426,.435),.33,.32),lip=2.5)
    def polygon_stripes():
        # Convex clip polygon in image coordinates. Intersect each strip with that
        # polygon analytically so the printed ends follow the outline of the mould.
        poly=[(732,549),(850,549),(864,559),(865,684),(855,698),(803,709),(728,692),(728,561)]
        vf=[]; ff=[]
        def clip(points,sg,val):
            out=[]
            for a,b in zip(points,points[1:]+points[:1]):
                u=(a[0]*.72+a[1]-val)*sg;v=(b[0]*.72+b[1]-val)*sg
                if u>=0: out.append(a)
                if (u>=0)!=(v>=0):
                    t=u/(u-v);out.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
            return out
        for n in range(9):
            start=1066+n*26
            p=clip(clip(poly,1,start),-1,start+11)
            if len(p)<3:continue
            off=len(vf);vf.extend([(*at(*q),88.46) for q in p]);ff.append(tuple(reversed(range(off,off+len(p)))))
        return mesh("Shield diagonal inlay",vf,ff,mat('Silver diagonal inlay',(.86,.87,.88),.21,.46),top)
    polygon_stripes()
    # Large oblong perforated screen with four captive screws in the forward-left
    # quadrant. Each hole is an opening in the surface above a darker cavity.
    sx,sy=at(511,434); ww,hh=146.8,61.8
    block("Perforated module housing",(sx,sy,85.6),(150.6,65.2,12.4),10.7,grey,top,3.0)
    block("Screen raised rolled rim",(sx,sy,91.15),(149.,64.1,5.2),10.,titanium,top,1.9)
    block("Black acoustic screen backing",(sx,sy,93.5),(143.9,57.9,1.15),8.2,deep,top,.42)
    def perforated():
        w,h,cr=142.2,56.4,7.85
        points=rounded_loop(w,h,cr,9); outer_count=len(points)
        edges=[(i,(i+1)%len(points)) for i in range(len(points))]
        centers=[]; rings=[]; pitch=2.65; ystep=pitch*math.sqrt(3)/2; rad=.91
        def sd(x,y):
            qx=abs(x)-w/2+cr;qy=abs(y)-h/2+cr
            return math.hypot(max(qx,0),max(qy,0))+min(max(qx,qy),0)-cr
        screw=[(dx,dy) for dx in (-61.2,61.2) for dy in (-19.0,19.)]
        for row in range(-13,14):
            yy=row*ystep
            for column in range(-29,30):
                xx=(column+.5*(row%2))*pitch
                if sd(xx,yy)>-rad-.42 or any(math.hypot(xx-u,yy-v)<4.0 for u,v in screw): continue
                centers.append((xx,yy)); start=len(points); count=8
                rings.append(list(range(start,start+count)))
                for j in range(count):
                    ang=j*2*pi/count;points.append((xx+rad*cos(ang),yy+rad*sin(ang)))
                    edges.append((start+j,start+(j+1)%count))
        faces_in=[list(range(outer_count))]+rings
        vertices,outedges,triangles,_,_,provenance=delaunay_2d_cdt([Vector(p) for p in points],edges,faces_in,0,1e-5,True)
        vs=[(p.x,p.y,0.) for p in vertices]
        fs=[tuple(t) for t,ids in zip(triangles,provenance) if 0 in ids and len(ids)==1]
        deck=mesh("Punched aluminium screen - "+str(len(centers))+" real holes",vs,fs,foil,top,(sx,sy,94.17))
        deck["hole_count"]=len(centers)
        # Very shallow formed edge is necessary at grazing angles and remains a black
        # silhouette within the through holes in studio lighting.
        solid=deck.modifiers.new("Punched sheet thickness","SOLIDIFY"); solid.thickness=.00046
        for idx,(dx,dy) in enumerate(screw):
            cyl("Screen captive bezel "+str(idx),(sx+dx,sy+dy,94.22),2.95,.66,titanium,top,36,.23)
            cyl("Screen screw "+str(idx),(sx+dx,sy+dy,94.60),1.73,.35,foil,top,32,.12)
            cross_mark("Screen screw cross "+str(idx),sx+dx,sy+dy,94.81,1.9,.48,.12,34,deep,top)
    perforated()
    # Oval two-key island accurately offset to the right of the front shroud. Overset
    # return glyph is a break in the line, as in the manual button callout.
    cx,cy=at(718,281)
    block("Soft-smoke key trough",(cx,cy,92.1),(52.2,17.8,3.6),8.8,grey,control,.85)
    block("Key well gasket",(cx,cy,93.8),(49.1,15.25,1.8),7.45,deep,control,.5)
    for xx,wwid,label in [(677,18.2,"Return"),(755,23.3,"Start")]:
        block(label+" soft silver key",(*at(xx,281),94.98),(wwid,11.3,2.1),5.4,pearl,control,.72)
    block("Start indicator slit",(*at(755,281),96.04),(14.3,1.6,.23),.79,grey,control,.07)
    cp=at(674,281)
    tube("Return dock engraved icon",[(cp[0]-2.9,cp[1]+2.15,96.07),(cp[0]+2.55,cp[1]+2.15,96.07),(cp[0]+2.55,cp[1]-.8,96.07),(cp[0],cp[1]-2.7,96.07),(cp[0]-2.9,cp[1]-.8,96.07),(cp[0]-2.9,cp[1]+.6,96.07),(cp[0]-.3,cp[1]+.6,96.07)],.28,grey,control)
    for i,p in enumerate([(478,159),(657,159),(570,311)]):
        cyl("Microphone aperture "+str(i),(*at(*p),88.60),.83,.21,black,control,20,.04)
    # Charging pads and rear service tower are visible through the wrapping rear wall.
    for xx in (-82,82):
        yy=-sqrt(172**2-xx*xx); ang=atan2(xx,yy)
        frame=group("Rear contact mount "+str(xx),rear,(xx,yy,57));frame.rotation_euler.z=-ang
        frame2=group("Rear contact facing "+str(xx),frame);frame2.rotation_euler.x=-pi/2
        block("Charging electrode recess "+str(xx),(0,0,0),(24,14,3.5),6.4,seam,frame2,1.1)
        block("Nickel charging electrode "+str(xx),(0,0,1.85),(18.6,8.,1.15),3.8,chrome,frame2,.35)
    service=group("Rear accessible connector bed",rear,(0,-161.1,53));service.rotation_euler.x=pi/2
    block("Rear docking service carrier",(0,0,0),(125,47.5,6),6.0,bone,service,1.6)
    block("Dust cassette extraction mouth",(0,-1,3.0),(63,37,3),3.8,deep,service,.9)
    block("Dust cassette rear closure",(0,-1,4.2),(45.6,29,2.1),3.1,grey,service,.78)
    for idx,(xx,zz,rr) in enumerate([(-45,-10,5.0),(44,9,6.1),(46,-11,4.5)]):
        cyl("Aft service seal "+str(idx),(xx,zz,3.6),rr+2.4,2.4,grey,service,36,.75)
        cyl("Aft service inlet "+str(idx),(xx,zz,5.),rr,1.,seam,service,36,.35)
    for j in range(7):
        block("Rear air outlet louvre "+str(j),(-126,-119.5,39+j*4.35),(32,3.6,1.8),.8,seam,rear,.5).rotation_euler.z=-.83
    # Wheel tires, chevron tread bands and wheel well suspension.
    def tire_treads(name,parent):
        vs=[];fs=[]
        for j in range(32):
            for side in (-1,1):
                theta=j*2*pi/32
                i=len(vs)
                for radius in (35.0,36.0):
                    for ax,dt in [(side*.35,-.046),(side*8.2,-.072),(side*8.2,.010),(side*.35,.039)]:
                        vs.append((ax,radius*sin(theta+dt),radius*cos(theta+dt)))
                for face in [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]:
                    fs.append(tuple(i+q for q in (reversed(face) if side>0 else face)))
        return mesh(name,vs,fs,tread,parent)
    for sg in (-1,1):
        wh=group("Wheel_"+("L" if sg<0 else "R"),bottom,(sg*115,0,36))
        driver(wh,"rotation_euler",0,"drive","-p")
        tire=lathe("Suspension tire "+str(sg),(0,0,0),[(27,-10),(32,-9.7),(34.7,-8.3),(35.4,-5.5),(35.4,5.5),(34.7,8.3),(32,9.7),(27,10)],rubber,wh,80)
        tire.rotation_euler.y=pi/2; tire_treads("Broken-chevron wheel tread "+str(sg),wh)
        h=cyl("Wheel hub "+str(sg),(sg*9.65,0,0),18,1.5,grey,wh); h.rotation_euler.y=pi/2
        h=cyl("Wheel axle cap "+str(sg),(sg*10.6,0,0),7,1,chrome,wh); h.rotation_euler.y=pi/2
        block("Wheel well upper bridge "+str(sg),(sg*115,0,34),(30,86,12),7,seam,bottom,2.8)
        # Foot pivot and rigid arm, parked alongside the corresponding wheel.
        foot=group("MechanicalFoot_"+("L" if sg<0 else "R"),bottom,(sg*140,-10,21))
        driver(foot,"rotation_euler",0,"foot_deploy","-0.70*p")
        block("Rigid climbing foot casting "+str(sg),(0,24,0),(10,59,7),4,grey,foot,1.25)
        block("Climbing foot tread "+str(sg),(0,51,-2.5),(12,13,4.4),4.5,rubber,foot,1.0)
        boss=cyl("Foot pivot bushing "+str(sg),(0,0,0),8,13,titanium,foot); boss.rotation_euler.y=pi/2
        pin=cyl("Foot pivot pin "+str(sg),(sg*6.4,0,0),3.7,.75,chrome,foot,32); pin.rotation_euler.y=pi/2
    # Swiveling caster at the measured front socket, with the tire offset forward.
    cyl("Caster cup",(0,133,19.2),23.1,6,bone,bottom)
    ann("Caster socket dark trim",(0,133,15.6),21.6,17.4,2.8,seam,bottom,64)
    block("Caster fork",(0,137,14),(24,24,12),7.5,rubber,bottom,2.0)
    o=cyl("Free front caster wheel",(0,140,9),9,15.4,grey,bottom,48,1.4); o.rotation_euler.y=pi/2
    # Two short rollers on the same axis, not two full-width parallel cylinders.
    block("Floating roller hood",(0,33,22.7),(204,64,14),8,grey,bottom,2.6)
    block("Brush chamber shadow",(0,39,15.4),(184,39,3.6),6,black,bottom,1)
    for yy in (18,60):
        block("Roller cage transverse rail "+str(yy),(0,yy,14.2),(180,4.1,5.1),1.7,bone,bottom,1)
    for xx in (-92,92):
        block("Roller hood side latch "+str(xx),(xx,38,15.5),(7,49,8),3,bone,bottom,1.5)
    for sg,base,fin in [(-1,grey,seam),(1,red,rubber)]:
        roll=group("Roller_"+("L" if sg<0 else "R"),bottom,(sg*44,39,18.0))
        driver(roll,"rotation_euler",0,"brush_spin","-p*1.5")
        barrel=cyl("Main roller core "+str(sg),(0,0,0),13.1,84,base,roll,64,.8)
        barrel.rotation_euler.y=pi/2
        # Swept solid rubber spirals with domed leading edges.
        vs=[]; fs=[]
        for blade in range(4):
            start=len(vs); count=29; section=[(-.12,12.9),(-.068,16.15),(.024,16.0),(.115,13.0)]
            for j in range(count):
                t=j/(count-1); a=(2*pi*blade/4)+sg*.92*t
                for da,rr in section:
                    vs.append((-40+t*80,rr*cos(a+da),rr*sin(a+da)))
            for j in range(count-1):
                for i in range(4):
                    fs.append((start+j*4+i,start+(j+1)*4+i,start+(j+1)*4+(i+1)%4,start+j*4+(i+1)%4))
            fs.append(tuple(start+i for i in range(4))); fs.append(tuple(start+(count-1)*4+i for i in (3,2,1,0)))
        mesh("Helical sweeper fins "+str(sg),vs,[tuple(reversed(f)) for f in fs],fin,roll,smooth=True)
        for xx in (-42.5,42.5):
            cap=cyl("Brush ferrule "+str((xx,sg)),(xx,0,0),14,2.4,bone,roll,36)
            cap.rotation_euler.y=pi/2
    for sg in (-1,1):
        # Offset twin bundles subtend 120 degrees. Right carrier can extend separately.
        pivot=group("SideBrushMount_"+("L" if sg<0 else "R"),bottom,(sg*109,100,10))
        if sg>0:
            driver(pivot,"location",0,"side_swing","0.109+0.012*p")
        hub=group("SideBrushRotor_"+("L" if sg<0 else "R"),pivot)
        driver(hub,"rotation_euler",2,"brush_spin","p" if sg<0 else "-p")
        cyl("Side brush socket "+str(sg),(0,0,2.9),12,5,bone,hub,40)
        cyl("Side brush screw "+str(sg),(0,0,-1),4.2,2.4,seam,hub,24)
        for j,deg in enumerate((68,188) if sg>0 else (112,-8)):
            # At park, each pair points back/in and sideways according to the manual.
            a=radians(deg)
            ex,ey=cos(a),sin(a); nx,ny=-ey,ex
            tube("Side brush curved neck "+str((sg,j)),[(ex*5,ey*5,1),(ex*12+nx*2,ey*12+ny*2,0),(ex*26+nx*6,ey*26+ny*6,-1.5)],2.15,bone,hub)
            for k in range(12):
                q=(k-5.5)*.37
                rr=62+(k%3)*1.25
                tube("Side brush filament "+str((sg,j,k)),[(ex*22+nx*(5+q),ey*22+ny*(5+q),-1.4),(ex*40+nx*(7+q*1.4),ey*40+ny*(7+q*1.4),-4),(ex*rr+nx*(10+q*1.8),ey*rr+ny*(10+q*1.8),-7.3)],.42,seam,hub)
    # Right rigid link is solved from the 123-degree arc and the p7 endpoint; its
    # parked position and hinge are estimates, its measured extended coordinate persists.
    sx,sy,ex,ey=69,-95,189,-87
    theta=radians(123); dx,dy=ex-sx,ey-sy
    factor=1/(2*math.tan(theta/2))
    hx,hy=(sx+ex)/2-dy*factor,(sy+ey)/2+dx*factor
    arm=group("MopSwingPivot",bottom,(hx,hy,0))
    driver(arm,"rotation_euler",2,"mop_swing","2.14675497995*p")
    cyl("Mop arm pivot bearing",(0,0,18),14.4,7,grey,arm,60)
    vx,vy=sx-hx,sy-hy; length=sqrt(vx*vx+vy*vy)
    armbar=block("Rigid right mop sweep link",(vx/2,vy/2,14.2),(length+16,20,6.2),9,bone,arm,2)
    armbar.rotation_euler.z=atan2(vy,vx)
    outline=block("Right mop arm underside insert",(vx*.50,vy*.50,10.9),(length-3,10.2,1.7),4.8,grey,arm,.6)
    outline.rotation_euler.z=atan2(vy,vx)
    for sg,par,xy in [(-1,bottom,(-65,-95)),(1,arm,(vx,vy))]:
        mp=group("Mop_"+("L" if sg<0 else "R"),par,(xy[0],xy[1],0))
        driver(mp,"rotation_euler",2,"brush_spin","0.48*p" if sg<0 else "-0.48*p")
        cyl("Snap-on mop backplate "+str(sg),(0,0,11.8),60.5,5.7,bone,mp,96,2)
        # The tuft field follows the raised microfiber carrier with a separate centre pad.
        # Each yarn bundle has a rounded cut tip, bent axis and subtly varied tone.
        import random
        rng=random.Random(2108+sg)
        lathe("Microfiber disk "+str(sg),(0,0,0),[(17,2.85),(20,2.85),(62,2.85),(65.2,3.0),(66.5,4.2),(66.45,6.5),(64.9,8.6),(61.8,9.5)],felt,mp,120)
        cyl("Mop centre textile patch "+str(sg),(0,0,.80),16.2,1.15,silk,mp,80,.38)
        vs=[];faces=[];tone_ids=[]
        for band in range(20):
            rr=17.9+band*2.45; num=round(2*pi*rr/2.68)
            for j in range(num):
                ang=2*pi*(j+.40*(band%2)+rng.uniform(-.075,.075))/num
                radius=rr+rng.uniform(-.15,.15); xx=radius*cos(ang); yy=radius*sin(ang)
                # Adjacent cut tips share the lay of the pile while retaining
                # individual direction, height and section.
                lx=.38*sin(.041*xx+.026*yy)+rng.uniform(-.12,.12)
                ly=.34*cos(.030*xx-.043*yy)+rng.uniform(-.12,.12)
                rx=rng.uniform(.66,.86);ry=rng.uniform(.64,.84)
                tip=rng.uniform(.02,.76);yaw=rng.uniform(0,2*pi);start=len(vs);n=6
                for z,sz,bend in [(tip,.36,1),(tip+.27,.89,.90),(tip+.83,1.0,.65),(2.6,.91,.23),(3.35,.63,0)]:
                    for k in range(n):
                        theta=2*pi*k/n+yaw;u=rx*sz*cos(theta);v=ry*sz*sin(theta)
                        vs.append((xx+lx*bend+u,yy+ly*bend+v,z))
                ci=0 if rng.random()<.52 else 1 if rng.random()<.72 else 2
                faces.append(tuple(start+i for i in reversed(range(n))));tone_ids.append(ci)
                for row in range(4):
                    for k in range(n):
                        l=start+n*row
                        faces.append((l+k,l+(k+1)%n,l+n+(k+1)%n,l+n+k));tone_ids.append(ci)
                faces.append(tuple(start+4*n+k for k in range(n)));tone_ids.append(ci)
        fiber=mesh("Cut pile chenille yarn bundles "+str(sg),vs,faces,mat("Silver-grey strand "+str(sg),(.30,.305,.30),.94,noise=4300),mp,smooth=True)
        for nm,color in [("Darker strands",(.194,.201,.202)),("Lighter strands",(.43,.43,.421))]:
            existing=bpy.data.materials.get("RF_"+nm)
            fiber.data.materials.append(existing or mat(nm,color,.95,noise=4600))
        fiber.data.polygons.foreach_set("material_index",tone_ids)
    # Underside service features and cliff detection. Coordinates are drawn references.
    for j,(x,y) in enumerate([(-154,34),(154,34),(-66,139),(66,139),(-121,-78),(121,-78)]):
        panel=block("Cliff detection bezel "+str(j),(x,y,19),(18,8,3.0),3.7,seam,bottom,.7)
        panel.rotation_euler.z=atan2(-x,y)
        inner=block("Cliff detection lens "+str(j),(x,y,17.35),(11.8,4.2,.65),1.6,lens,bottom,.2)
        inner.rotation_euler.z=panel.rotation_euler.z
    cyl("Ultrasonic carpet sensor",(31,148,15.8),7.0,2.2,seam,bottom,48)
    cyl("Ultrasonic polished face",(31,148,14.4),5.0,.9,titanium,bottom,40)
    block("Underbody fill light",(9,160,20),(6.1,3.3,1.4),1.4,led,bottom,.4)
    for x,y in [(-87,64),(86,61),(78,22),(-73,-28),(51,-57),(17,88),(-142,7),(139,-3)]:
        cyl("Underside screw "+str((x,y)),(x,y,16),2.85,1.8,seam,bottom,24,.4)

    # Open the wheel wells into the lower pan, so the suspension bridges and foot
    # castings read as separate serviceable assemblies in the underside shot.
    lower_names=("Lower pan underside","Lower chassis wrap","Underglass mounting tub")
    for sg in (-1,1):
        for nm in lower_names:
            shell=bpy.data.objects["RF_"+nm]
            cutter=block("Wheel bay mould", (sg*115,0,18),(29,93,90),11,black,bottom,2.0)
            cut(shell,cutter)
            cutter=block("Foot bay mould", (sg*139,8,14),(18,84,68),6.,black,bottom,2.0)
            cut(shell,cutter)
        block("Inboard wheel well "+str(sg),(sg*99.5,0,21),(5.8,78,13.6),2.55,bone,bottom,1.6)
        for j in (-1,1):
            block("Suspension bearing cheek "+str((sg,j)),(sg*114,j*41,22),(25,7.4,13.8),3.2,bone,bottom,1.7)
        block("Foot housing runner "+str(sg),(sg*150.5,6,21.5),(5.2,77,9.7),2.3,bone,bottom,1.4)
        for j in (-1,1):
            cyl("Foot support collar "+str((sg,j)),(sg*145,j*28,15.9),2.9,2.,grey,bottom,28,.55)
            cyl("Foot collar drive "+str((sg,j)),(sg*145,j*28,14.8),1.2,.48,seam,bottom,20,.12)
    # Low paired service rails bracket the split brush lid and pick out the paired
    # release catches seen ahead of the carrier on the official bottom drawing.
    for sg in (-1,1):
        block("Brush-carrier release plinth "+str(sg),(sg*64,10.,14.0),(14,12,5.7),2.3,bone,bottom,.94)
        block("Brush-carrier release detent "+str(sg),(sg*64,8.4,11.1),(7.8,4.7,1.55),1.32,grey,bottom,.43)
        for j in range(3):
            block("Release grip rib "+str((sg,j)),(sg*64,7.1+j*1.2,10.32),(6,.42,.31),.21,bone,bottom,.08)
    block("Front sensor bed inset",(0,78.7,14.5),(105,22,3.5),5.7,pale,bottom,1.05)
    for ob in col.objects:
        if ob.name.startswith("RF_Underside screw"):
            ob.location.z=.0139
        elif ob.name.startswith("RF_Cliff detection bezel"):
            ob.location.z=.01565
        elif ob.name.startswith("RF_Cliff detection lens"):
            ob.location.z=.01392
    # Thick moulded linkage cover follows the actual teardrop arm envelope; the
    # hinge, front bridge and pad seat are rigidly attached to the driven swing.
    def rounded_link():
        u,v=vx/length,vy/length; nx,ny=-v,u
        path=[(-8,0),(-6,-8),(3,-11),(length*.30,-15),(length*.66,-17),(length+4,-13),(length+12,-7),(length+14,0),(length+12,8),(length+3,14),(length*.58,17),(length*.26,13),(0,8)]
        loops=[]
        for z,s in [(10.4,.93),(10.85,.99),(11.7,1.),(15.4,1.),(16.5,.93)]:
            loops.append([(u*a+nx*b*s,v*a+ny*b*s,z) for a,b in path])
        link=loft("Tapered underside of mop arm",loops,bone,arm)
        for idx,(s,t) in enumerate([(.16,-.7),(.47,.75),(.71,-.77)]):
            cyl("Arm cover screw "+str(idx),(vx*s+nx*t*10,vy*s+ny*t*10,10.3),1.24,.48,seam,arm,24)
    rounded_link()
    # A docking pose retracts the two pad assemblies along their local Z guides.
    # The rotor and the right swing link move on a carriage, with drawn clearance
    # and retained overlap in the guide at both ends of the illustrated stroke.
    left_pad=bpy.data.objects['RF_Mop_L']
    driver(left_pad,'location',2,'mop_lift','min(max(p,0),0.016)')
    driver(arm,'location',2,'mop_lift','min(max(p,0),0.016)')
    for part in ('Lower pan underside','Lower chassis wrap'):
        shell=bpy.data.objects['RF_'+part]
        for ux,uy,rr in [(-65,-95,67.8),(69,-95,67.8),(hx,hy,21.5)]:
            cut(shell,cyl('Pad lift pocket tool',(ux,uy,10.4),rr,46.7,black,bottom,112,.6))
    for name,member,x,y in [('left',left_pad,-65,-95),('right',arm,hx,hy)]:
        cyl(name+' pad carriage post',(0,0,21.9),4.4,27.4,titanium,member,48,.3)
        ann(name+' pad guide sleeve',(x,y,35.7),7.8,4.66,13.0,grey,bottom,64)
    for j,xx in enumerate((-22,22)):
        block("Rear underside vent "+str(j),(xx,-24,14.75),(34,7.3,1.7),2.8,seam,bottom,.65)
    # A field of individually profiled, slightly curled yarns gives the mops a
    # broken silhouette in side and underside shots without alpha textures.
    for sg in (-1,1):
        par=bpy.data.objects["RF_Mop_"+("L" if sg<0 else "R")]
        pts=[];faces=[]
        for j in range(212):
            a=(j+.25*sg)*2*pi/212; radius=65.25+.49*sin(j*12.63)
            delta=.014+.003*sin(j*4.1); origin=len(pts)
            for i in range(5):
                t=i/4; angle=a+delta*t; r=radius+1.05*sin(t*pi)
                zz=1.4+5.5*t
                for k in range(4):
                    off=2*pi*k/4; ra=r+.52*cos(off)
                    pts.append((ra*cos(angle)-.56*sin(off)*sin(angle),ra*sin(angle)+.56*sin(off)*cos(angle),zz))
            for i in range(4):
                for k in range(4):
                    l=origin+i*4; faces.append((l+k,l+(k+1)%4,l+4+(k+1)%4,l+4+k))
        mesh("Overlocked mop yarn outer edge "+str(sg),pts,faces,yarn,par,smooth=True)
    # Fix winding independently for each disconnected closed mesh island; this also
    # gives the Boolean-cut cheek and optical port reveal consistent reflection normals.
    for ob in col.objects:
        if ob.type!='MESH' or len(ob.data.polygons)==0: continue
        bm=bmesh.new(); bm.from_mesh(ob.data)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
    refresh_underside_details(root)
    root["geometry_basis"]="CRR2P | 351 mm diameter, 98 mm high. Exterior drawn from the isolated top catalogue photo and front/oblique DJI images. Hidden surfaces, thickness, optics and pivot locations estimated."
    root["axis_convention"]="World -Y forward, +Z up, origin at centre of ground contact; actuated mop extends toward -X."
    return root


def refresh_underside_details(root=None):
    """Install the same photo-based front service panels on native and baked assemblies.

    Panel seams and tyre colour follow the P2 underside photographs. The backs of
    panels, their small reliefs and the caster shroud section are visual estimates.
    All coordinates here are undercarriage-local millimetres. No pivots are moved.
    """
    import bpy
    import bmesh
    from math import cos, sin, pi, hypot, radians
    root=root or bpy.data.objects["RobotRoot"]
    bottom=bpy.data.objects["RF_Undercarriage"]
    collection=bottom.users_collection[0]
    body=bpy.data.materials["RF_Warm frost inner fittings"]
    mineral=bpy.data.materials["RF_Mineral grey inner deck"]
    gasket=bpy.data.materials["RF_Graphite gaskets"]
    elastomer=bpy.data.materials["RF_TPE wheels and paddles"]

    def solid_material(name,color,roughness):
        key="RF_"+name
        material=bpy.data.materials.get(key)
        if material is None:
            material=bpy.data.materials.new(key)
            material.diffuse_color=(*color,1)
            material.use_nodes=True
            shader=material.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Base Color"].default_value=(*color,1)
            shader.inputs["Roughness"].default_value=roughness
        return material
    roller=solid_material("Charcoal brush barrel",(.088,.097,.103),.46)
    cap_material=solid_material("Ash grey side-brush socket",(.28,.29,.295),.45)
    objects={"RF_Free front caster wheel":elastomer,"RF_Caster socket dark trim":mineral,
             "RF_Caster fork":mineral,"RF_Main roller core -1":roller,
             "RF_Side brush socket -1":cap_material,"RF_Side brush socket 1":cap_material}
    for key,material in objects.items():
        bpy.data.objects[key].data.materials[0]=material

    def mesh(name,vertices,faces,material,smooth=False):
        name="RF_"+name
        previous=bpy.data.objects.get(name)
        if previous is not None: return previous
        data=bpy.data.meshes.new(name)
        data.from_pydata([(x*.001,y*.001,z*.001) for x,y,z in vertices],[],faces)
        data.materials.append(material)
        b=bmesh.new();b.from_mesh(data)
        bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
        if any(not e.is_manifold for e in b.edges):
            b.free()
            raise ValueError("Open service part: "+name)
        b.to_mesh(data);b.free();data.update()
        if smooth:
            for poly in data.polygons: poly.use_smooth=True
        ob=bpy.data.objects.new(name,data)
        collection.objects.link(ob);ob.parent=bottom
        return ob
    def profile(r):
        p=[(0,14.8),(138,14.8),(149,15),(160,19),(167.6,23.8),(171,29)]
        for a,b in zip(p,p[1:]):
            if a[0]<=r<=b[0]:return a[1]+(b[1]-a[1])*(r-a[0])/(b[0]-a[0])
        return 29
    def cover(name,ring,depth_low,depth_high,material):
        """Conform five concentric mesh rings to the pan's turned bottom section."""
        cx=sum(x for x,y in ring)/len(ring);cy=sum(y for x,y in ring)/len(ring)
        radii=(.22,.45,.68,.87,1.)
        n=len(ring);vs=[];fs=[]
        for side,depth in enumerate((depth_low,depth_high)):
            first=len(vs)
            vs.append((cx,cy,profile(hypot(cx,cy))-depth))
            for k,r in enumerate(radii):
                for x,y in ring:
                    xx=cx+r*(x-cx);yy=cy+r*(y-cy)
                    vs.append((xx,yy,profile(hypot(xx,yy))-depth))
                start=first+1+k*n
                for j in range(n):
                    a=start+j;b=start+(j+1)%n
                    fs.append((first,a,b) if not k else (a-n,b-n,b,a))
        a=1+(len(radii)-1)*n;b=1+len(radii)*n+a
        fs.extend((a+i,a+(i+1)%n,b+(i+1)%n,b+i) for i in range(n))
        return mesh(name,vs,fs,material,True)
    def ring_interp(control,steps=6):
        # Closed Chaikin subdivision retains the hand-traced service-panel curvature.
        poly=control
        for _ in range(steps):
            new=[]
            for (x,y),(u,v) in zip(poly,poly[1:]+poly[:1]):
                new.extend(((.75*x+.25*u,.75*y+.25*v),(.25*x+.75*u,.25*y+.75*v)))
            poly=new
        return poly
    def disk(name,x,y,rx,ry,depth,thickness,mat):
        points=[(x+rx*cos(j*2*pi/24),y+ry*sin(j*2*pi/24)) for j in range(24)]
        return cover(name,points,depth,depth-thickness,mat)
    def aperture(ob,name,points):
        n=len(points)
        verts=[(x,y,z) for z in (8.,26.) for x,y in points]
        fs=[tuple(range(n)),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
        cutter=mesh("Front service cover aperture tool "+name,verts,fs,gasket)
        bpy.context.view_layer.update()
        mod=ob.modifiers.new("Preserve factory sensor opening","BOOLEAN")
        mod.solver="EXACT";mod.operation="DIFFERENCE";mod.object=cutter
        with bpy.context.temp_override(object=ob,active_object=ob,selected_objects=[ob]):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        cutterdata=cutter.data;bpy.data.objects.remove(cutter,do_unlink=True)
        if not cutterdata.users:bpy.data.meshes.remove(cutterdata)
    def slot(x,y,width,height,angle=0):
        rr=height*.5
        pts=[]
        for side in (1,-1):
            for i in range(13):
                a=pi*i/12+(-pi/2 if side>0 else pi/2)
                u=side*(width/2-rr)+rr*cos(a);v=rr*sin(a)
                pts.append((x+u*cos(angle)-v*sin(angle),y+u*sin(angle)+v*cos(angle)))
        return pts

    # Broad straight rear edge, short inside turn and long curved outer edge.
    # The unequal inner return on the sensor side wraps the ultrasound transducer.
    for sg,label in [(-1,"L"),(1,"R")]:
        controls=[(17,158.5),(21,161.5),(42,158.7),(68,149.5),(87,140.2),(98,132),
                  (99,128.5),(92,123),(73,116.8),(49,112),(36,111.5),(29,115),
                  (29.8,120.3),(28,126.3),(25.2,128),(25,137.5),(22,145),(19.8,150.5)]
        contour=ring_interp([(x*sg,y) for x,y in controls],3)
        cx=sg*53;cy=135
        panel_ring=[(cx+(x-cx)*.975,cy+(y-cy)*.969) for x,y in contour]
        for suffix,outline,z1,z2,ma in [("joint",contour,.60,-.25,gasket),("panel",panel_ring,1.02,.57,body)]:
            key="Front service cover "+label+" "+suffix
            if bpy.data.objects.get("RF_"+key):continue
            slab=cover(key,outline,z1,z2,ma)
            from math import atan2
            aperture(slab,label+suffix+"-cliff",slot(sg*66,139,19.2,9.1,atan2(-sg*66,139)))
            if sg==1:
                aperture(slab,label+suffix+"-sonic",[(31+8*cos(i*pi/24),148+8*sin(i*pi/24)) for i in range(48)])
        for i,(x,y) in enumerate([(36,116.6),(93.5,128.5)]):
            disk("Front service cover "+label+" screw socket "+str(i),sg*x,y,1.7,1.7,1.22,.24,gasket)
            disk("Front service cover "+label+" screw head "+str(i),sg*x,y,1.10,1.10,1.29,.12,mineral)
        cover("Front service cover "+label+" lower release slot",slot(sg*56.5,117.35,14,2.5,sg*.20),1.15,1.00,gasket)
        for i,(x,y,a) in enumerate([(44,157.1,-.31),(78,145.0,-.51)]):
            cover("Front service cover "+label+" rim catch "+str(i),slot(sg*x,y,4.1,1.5,sg*a),1.15,1.0,gasket)

    # Dome with an actual opening for the original rolling tyre. Both sides have
    # physical thickness. The outer flange seats inside the existing caster collar.
    n=96
    verts=[];faces=[]
    for t,z in [(0,4.55),(.14,5.15),(.37,6.65),(.62,9.1),(.82,12.1),(.98,16.25),
                (1,17.25),(.97,17.8),(.83,13.45),(.59,10.25),(.34,7.55),(.12,6.15),(0,5.45)]:
        for j in range(n):
            a=2*pi*j/n;u=cos(a);v=sin(a)
            inner_r=((abs(u)/8.95)**4+(abs(v)/10.0)**4)**(-.25)
            x=(1-t)*u*inner_r+t*22.0*u
            y=(1-t)*(140+v*inner_r)+t*(133+22.0*v)
            verts.append((x,y,z))
    rows=len(verts)//n
    for row in range(rows):
        for j in range(n):
            a=row*n+j;b=row*n+(j+1)%n;c=((row+1)%rows)*n+(j+1)%n;d=((row+1)%rows)*n+j
            faces.append((a,b,c,d))
    mesh("Caster fork fairing",verts,faces,body,True)
    return bottom

