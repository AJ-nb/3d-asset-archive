"""DJI ROMO P2 water-tank edition, editable robot asset. Public interface in RobotRoot.
Source lengths in millimetres, Blender units in metres. The hand-drawn nonpublished
curves and kinematic pivots approximate the official manual and product photographs.
"""
def rf_create_robot():
    import bpy
    import math
    from mathutils import Vector
    from math import sin, cos, pi, radians, sqrt, atan2
    if bpy.data.objects.get("RobotRoot"):
        raise RuntimeError("RobotRoot already exists in this scene.")
    col = bpy.data.collections.new("RF_Robot | ROMO P2")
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
    carrier=group("BodyCarrier",root)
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
    pearl=mat("Satin pearl white",(.73,.77,.78),.28,.08,noise=6900)
    bone=mat("Warm frost inner fittings",(.68,.69,.67),.33,.06)
    grey=mat("Mineral grey inner deck",(.37,.40,.41),.35,.11)
    titanium=mat("Pale metal heat spreader",(.55,.59,.60),.25,.62)
    chrome=mat("Exposed fasteners",(.62,.68,.69),.20,.83)
    seam=mat("Graphite gaskets",(.052,.061,.065),.43,.10)
    black=mat("Optical cavity",(.006,.008,.012),.29,.13)
    rubber=mat("TPE wheels and paddles",(.030,.037,.038),.64,noise=4900)
    tread=mat("Tire tread ridges",(.056,.060,.058),.65,noise=4300)
    smoke=mat("Smoked optical mask",(.026,.032,.037),.12,.13,.56,.52)
    clear=mat("Clear molded shell",(.92,.96,.97),.075,0,.92,.81)
    edgeclear=mat("Clear polished lips",(.78,.85,.87),.13,.08,.55,.30)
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
        o=obj("RF_"+name,data,parent,loc); o.rotation_euler.z=pi
        return o
    # Low circular chassis sits above the roller, suspension and pads.
    lathe("Molded lower chassis",(0,0,0),[(145,16),(158,18),(168,21.8),(172.8,27.1),(173.9,31.5),(173.2,39),(166,43)],grey,housing,144)
    lathe("Perimeter baseline",(0,0,0),[(169,25.7),(174,27.6),(174.4,30.3),(173.5,32.3)],seam,housing,144)
    lathe("Inner equipment platform",(0,0,0),[(162,31),(166,38),(166,64),(161,73),(145,74)],grey,top,144)
    ann("Molded internal perimeter ledge",(0,0,75.2),155,140,3.8,bone,top,144)
    # White U-shaped bumper around the front and clear wrap on the rear. The sensor bay
    # is an open break between the bottom/top lips, not black geometry over a solid disc.
    arc("Bumper lower sill",[(173.2,29.2),(175.2,33),(175.5,38),(175.2,40),(170,41),(165.5,37),(166,30)],-23.2,23.2,pearl,housing,48)
    arc("Bumper upper lip",[(175.15,66.8),(175.45,68.5),(174.6,75),(172.1,82.4),(168.2,86.5),(161.9,89.4),(159.5,88.8),(160.8,85.7),(166,80),(170,69)],-23.2,23.2,pearl,housing,48)
    for side in (-1,1):
        a0,a1=(-103,-23.24) if side<0 else (23.24,103)
        arc(("L" if side<0 else "R")+" bumper cheek",[(173.2,29.2),(175.2,33),(175.5,38),(175.5,55),(175.45,68.5),(174.6,75),(172.1,82.4),(168.2,86.5),(161.9,89.4),(159.5,88.8),(160.8,85.7),(166,80),(170,69),(165.5,37),(166,30)],a0,a1,pearl,housing,53)
    arc("Rear smoked crystal fascia",[(174.25,36.95),(175,73),(174,82),(171,87),(167.8,87.2),(171.5,81.9),(172.25,36.95)],103.4,256.6,clear,housing,107)
    arc("Rear fender rub rail",[(173.2,31),(175,33),(175,35),(173.2,36.8),(171.8,33)],103.4,256.6,edgeclear,housing,102)
    # Monolithic clear lid is a closed thin optical shell including the rear perimeter.
    lidprof=[(0,96.5),(32,96.1),(80,94.85),(128,93.55),(151,91.7),(161.3,88.7),(165.1,85.9),(166.1,84),(166.4,85.1),(165,88.2),(161.2,91),(153,93.15),(127,94.75),(80,96.0),(32,97.65),(0,98.0)]
    lathe("Transparent crown", (0,0,0),lidprof,clear,housing,160)
    ann("Cover gasket",(0,0,88.15),163,161.6,1.15,seam,housing,144)
    ann("Polished clear lid edge",(0,0,89.4),163.1,160.9,1.9,edgeclear,housing,144)
    # Visible internal components, placed from the official elevated oblique photograph.
    block("Forward thermal carrier",(0,58,85),(148,57,10),10,grey,top,2.6)
    block("Forward silver heat spreader",(0,60,90),(140,52,3.6),8,titanium,top,1.05)
    fins=[]
    for j in range(-44,45):
        x=j*1.44; h=42-max(0,abs(x)-57)*.55
        fins.append((x,60,92.1,.46,h,.80,0))
    bars("89 milled heat spreader ribs",fins,grey,top)
    for x in (-63,63):
        for y in (39.5,80): bolt("Heatsink fastener %d %d"%(x,y),(x,y,91.8),2.4,top)
    # The elongated dust duct, its raised frame and triangular internal baffles.
    block("Transparent dust channel cradle",(0,-35,83),(79,111,12),7,titanium,top,2.3)
    block("Graphite dust channel recess",(0,-35,89),(67,97,3.2),5,seam,top,1)
    block("Translucent dust bin panel",(0,-35,91.2),(60,89,2),4,smoke,top,.8)
    for i in range(3):
        yy=-69+i*31
        for sign in (-1,1):
            brace=block("Angular filter brace "+str((i,sign)),(13.4*sign,yy+10.5,92.3),(30,1.85,1.85),.8,grey,top,.42)
            brace.rotation_euler.z=-sign*.68
    for x in (-35.8,35.8):
        block("Bin long rim "+str(x),(x,-35,92),(3.4,103,3),1.5,edgeclear,top)
    block("Bin thumb latch",(0,18.3,92.4),(26,9,4.5),3.7,bone,top,1.1)
    for sg in (-1,1):
        tube("Rear molded channel "+str(sg),[(sg*140,-22,75),(sg*128,-55,76),(sg*108,-83,77),(sg*72,-113,77),(sg*42,-126,77)],5.8,bone,top)
        block("Rear chamber boss "+str(sg),(sg*36,-106,79),(39,23,11),8,bone,top,2.8)
        block("Ribbed chamber lid "+str(sg),(sg*109,-64,76.5),(33,43,4.5),8,bone,top,1)
        for j in range(4):
            rib=block("Molded side rib "+str((sg,j)),(sg*(111-j*1.25),-52-j*8,78.7),(17,1.5,1.4),.65,grey,top,.4)
            rib.rotation_euler.z=sg*.50
    block("Forward underglass chassis plate",(0,109,84),(115,34,9),13,bone,top,2.3)
    for sg in (-1,1):
        bolt("Foredeck countersunk fastener "+str(sg),(sg*46,116,88.8),2.2,top)
    block("Left turbine housing",(-76,-25,79.5),(59,78,18),22,bone,top,4)
    rib=[(-76+j*.1,-48+j*4.8,89.2,36,1.7,1.0,-23) for j in range(10)]
    bars("Turbine cap ribs",rib,grey,top)
    tube("Left curved air return",[(-39,42,79),(-76,38,80),(-108,14,80.4),(-109,-31,80),(-101,-59,78)],7.1,bone,top)
    block("Opposite molded duct",(66,-15,80),(48,78,14),17,bone,top,3.5)
    block("Opposite grille recess",(65,-14,87.8),(38,60,2.2),12,seam,top)
    bars("Intake grille louvers",[(64,-36+i*5.3,89.0,28-abs(i-4)*1.2,2.0,1.3,-24) for i in range(9)],titanium,top)
    for sign in (-1,1):
        for idx,(x,y) in enumerate([(116,33),(103,-69),(75,-112),(42,109)]):
            xx=sign*x
            cyl("Fastener plinth "+str((sign,idx)),(xx,y,78),4.0,6.4,bone,top,32,.8)
            bolt("Underlid fastener "+str((sign,idx)),(xx,y,81.5),2.3,top)
    for x,y,r in [(-53,-105,10),(93,-78,7)]:
        cyl("Rear visible service cup "+str(x),(x,y,80),r+4,8,bone,top)
        cyl("Rear visible service cup inlet "+str(x),(x,y,84),r,2.7,seam,top)
    # Front view buttons on the lid edge, offset to one side as in manual p6.
    block("Key island",(-40,103,92.9),(49,15.5,3.0),7,grey,control,1)
    for x,n in [(-51.5,"Start"),(-29.3,"Home")]:
        block(n+" porcelain button",(x,103,94.7),(20,11.6,2.4),5.3,pearl,control,.8)
    block("Luminous status bar",(-51.5,103,96.08),(13.2,2.05,.45),.9,led,control,.16)
    tube("Return to base glyph",[(-32.5,102.3,96),(-29.3,99.9,96),(-26.2,102.3,96),(-26.2,105,96),(-32.5,105,96),(-32.5,102.3,96)],.36,seam,control)
    for x in (-17,3.7):
        cyl("Pinhole "+str(x),(x,102.5,93.8),1.13,.5,black,control,24,.12)
    textmark("Small molded wordmark","ROMO",(0,-62,92.5),5.2,chrome,top)
    # Curved recessed front aperture, twin wide-angle lenses and central projector.
    arc("Optics bay interior",[(168.2,36.8),(169.0,40),(169.0,66),(167.5,69),(165.0,65),(165.0,39)],-23.8,23.8,black,optics,65)
    arc("Front optical window",[(173.25,40.1),(174,41.8),(174,64.9),(173.2,66.9),(172.8,65),(172.8,42)],-22.8,22.8,smoke,optics,66)
    for sign in (-1,1):
        deg=sign*13.8; a=radians(deg)
        frame=group("Fisheye "+str(sign),optics,(169.65*sin(a),169.65*cos(a),54))
        frame.rotation_euler=(radians(-90),0,-a)
        cyl("Fisheye outer bezel "+str(sign),(0,0,0),9.1,2.8,seam,frame,64,.6)
        ann("Fisheye polished rim "+str(sign),(0,0,1.35),7.55,6.85,.85,titanium,frame,60)
        lathe("Convex lens "+str(sign),(0,0,1.55),[(6.8,-.4),(6.85,0),(5.3,.7),(3.2,1.05),(0,1.28)],lens,frame,64)
        cyl("Fisheye pupil "+str(sign),(0,0,2.85),2.3,.15,iris,frame,40,.04)
    block("Central lidar module",(0,169.6,53.2),(28,4.2,17),2.0,black,optics)
    for xx in (-5.8,4.5):
        block("Lidar emitter port "+str(xx),(xx,171.95,53.2),(7,.7,6.5),.3,lens,optics,.15)
    for sg in (-1,1):
        a=radians(72*sg)
        frame=group("Flank sensor frame "+str(sg),housing,(175.55*sin(a),175.55*cos(a),50.5)); frame.rotation_euler.z=-a
        block("Along wall window "+str(sg),(0,0,0),(16,1.35,9),.5,smoke,frame,.3)
        if sg>0:
            for j in range(4):
                block("Speaker slot "+str(j),(j*2.1-3,-.62,0),(.8,1.7,5),.25,black,frame,.1)
    for x in (-61,61):
        y=-sqrt(173**2-x*x)
        a=atan2(x,y)
        frame=group("Rear contact frame "+str(x),rear,(x,y,48)); frame.rotation_euler.z=-a
        block("Charging contact "+str(x),(0,0,0),(15.7,3.1,7.3),1.3,chrome,frame,.8)
    block("Rear emptying mouth",(0,-172.4,49),(51,5,31),2.2,seam,rear,1.4)
    block("Dust port spring door",(0,-174.85,49),(43,1.3,22),.6,grey,rear,.3)
    for j in range(5):
        block("Rear exhaust grille "+str(j),(-106,-135.5,39+j*4.2),(27,3.8,1.8),1.0,seam,rear,.5).rotation_euler.z=-.69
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
        for j,deg in enumerate((34,154) if sg>0 else (146,26)):
            # At park, each pair points back/in and sideways according to the manual.
            a=radians(deg+(-46 if sg>0 else 46)+180)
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
        # Thick heather ring with concentric raised loops for oblique and underside shots.
        lathe("Microfiber disk "+str(sg),(0,0,0),[(17,.7),(19,.75),(61.8,.75),(64.4,1.0),(66.5,2.5),(66.5,5.3),(65.3,8.5),(61.8,9.5)],felt,mp,104)
        cyl("Mop centre textile patch "+str(sg),(0,0,.2),17.1,.4,silk,mp,64,.1)
        vs=[];fs=[]
        # Staggered yarn tufts on face and outside edge. One efficient mesh per pad.
        for band in range(12):
            rr=19.6+3.82*band; num=round(2*pi*rr/4.45)
            for j in range(num):
                a=2*pi*(j+.43*(band%2))/num
                h0=.42+.36*sin(j*4.27+band*2)
                ix=len(vs)
                for q in range(7):
                    t=q/6; rad=rr+1.0*sin(pi*t); u=a+(t-.5)*2.6/rr
                    zz=.82-h0*sin(pi*t)
                    for w in (-.37,.37):
                        vs.append(((rad+w)*cos(u),(rad+w)*sin(u),max(.03,zz)))
                for q in range(6):
                    f=ix+q*2; fs.append((f,f+1,f+3,f+2))
        mesh("Raised spun microfiber loops "+str(sg),vs,fs,yarn,mp,smooth=True)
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
    root["geometry_basis"]="P2 CRR2P; chassis 351 x 351 x 98 mm; underside based on user manual page 7; engineering details inferred."
    root["axis_convention"]="+X robot right, +Y forward, +Z up; origin at ground-centre"
    return root

rf_create_robot()

