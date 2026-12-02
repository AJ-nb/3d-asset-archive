"""Editable ROMO P2 commercial effects. Call add_function_fx(robot, station) after motion is keyed."""

def add_function_fx(robot, station):
    import math
    import random
    import bpy
    from mathutils import Vector

    scene = bpy.context.scene
    original_frame = scene.frame_current
    original_subframe = scene.frame_subframe
    if bpy.data.collections.get("FX | Cleaning functions"):
        raise RuntimeError("Cleaning effects have already been added.")
    all_fx = bpy.data.collections.new("FX | Cleaning functions")
    scene.collection.children.link(all_fx)
    tea = bpy.data.collections.new("FX | Tea and mop contact")
    wash = bpy.data.collections.new("FX | Wash flow")
    all_fx.children.link(tea)
    all_fx.children.link(wash)
    rng = random.Random(1274)
    pi = math.pi

    def material(name, rgb, roughness, transmission=0, coat=0, ior=1.333):
        m = bpy.data.materials.new("FX_" + name)
        m.diffuse_color = (*rgb, 1)
        m.use_nodes = True
        bs = m.node_tree.nodes.get("Principled BSDF")
        for socket, value in (("Base Color", (*rgb, 1)), ("Roughness", roughness),
                              ("IOR", ior), ("Transmission Weight", transmission), ("Coat Weight", coat),
                              ("Coat Roughness", .065), ("Coat IOR", 1.333)):
            bs.inputs[socket].default_value = value
        return m, bs

    def mesh(name, verts, faces, mat, collection, parent=None):
        data = bpy.data.meshes.new("FX_" + name)
        data.from_pydata(verts, [], faces)
        data.update()
        obj = bpy.data.objects.new("FX_" + name, data)
        collection.objects.link(obj)
        obj.parent = parent
        data.materials.append(mat)
        for f in data.polygons:
            f.use_smooth = True
        return obj

    def scene_clock(nt):
        clock = nt.nodes.new("ShaderNodeValue")
        clock.label = "Current frame"
        clock.outputs[0].driver_add("default_value").driver.expression = "frame"
        return clock.outputs[0]

    def math_node(nt, operation, a, b=None, c=None, clamp=False):
        node = nt.nodes.new("ShaderNodeMath")
        node.operation = operation
        node.use_clamp = clamp
        for i, val in enumerate((a, b, c)):
            if val is None: continue
            if isinstance(val, (int, float)): node.inputs[i].default_value = val
            else: nt.links.new(val, node.inputs[i])
        return node.outputs[0]

    # Each mesh vertex stores the first physical overlap frame with the right pad.
    # It remains wiped on subsequent frames even if the mop continues down the track.
    mop = next(o for o in robot.children_recursive if o.name == "RF_Mop_R")
    pad_radius = .0650
    trajectory = []
    for f in range(85,193):
        scene.frame_set(f)
        trajectory.append(tuple(mop.matrix_world.translation))

    def first_overlap(x, y):
        for i, (p, q) in enumerate(zip(trajectory, trajectory[1:])):
            dx, dy = q[0]-p[0], q[1]-p[1]
            u, v = p[0]-x, p[1]-y
            c = u*u+v*v-pad_radius*pad_radius
            if c <= 0:
                return 85.0+i
            a = dx*dx+dy*dy
            b = u*dx+v*dy
            discriminant = b*b-a*c
            if a>1e-16 and discriminant>=0:
                t=(-b-math.sqrt(discriminant))/a
                if 0 <= t <= 1: return 85.0+i+t
        return 10000.

    stain, bs = material("Half-dry tea | amber meniscus", (.24,.075,.017), .245, 0, .34)
    nt = stain.node_tree
    def attribute(name):
        n = nt.nodes.new("ShaderNodeAttribute")
        n.attribute_name = name
        return n.outputs["Fac"]
    radial = attribute("FX_radial")
    contact = attribute("FX_first_contact")
    # Rough, weak central deposit and concentrated amber coffee-ring edge.
    pigment = nt.nodes.new("ShaderNodeValToRGB")
    stops = pigment.color_ramp.elements
    stops[0].color=(.32,.136,.049,1)
    stops[1].position=.93
    stops[1].color=(.13,.039,.009,1)
    stops.new(.71).color=(.40,.187,.066,1)
    nt.links.new(radial, pigment.inputs[0]); nt.links.new(pigment.outputs[0], bs.inputs["Base Color"])
    rough = math_node(nt,"MULTIPLY_ADD",radial,-.22,.46)
    nt.links.new(rough, bs.inputs["Roughness"])
    hold = math_node(nt,"SUBTRACT",contact,scene_clock(nt))
    hold = math_node(nt,"MULTIPLY_ADD",hold,.70,1,clamp=True)
    concentration = math_node(nt,"MULTIPLY_ADD",radial,.55,.27,clamp=True)
    soft_edge = math_node(nt,"MULTIPLY_ADD",radial,-45,45,clamp=True)
    alpha = math_node(nt,"MULTIPLY",math_node(nt,"MULTIPLY",concentration,soft_edge),hold)
    nt.links.new(alpha,bs.inputs["Alpha"])
    if hasattr(stain,"surface_render_method"): stain.surface_render_method="DITHERED"
    # Each patch is asymmetrical; the weakly joined lobes and satellites share a wipe field.
    shapes = [(.207,-.071,.014,.036,.4),(.207,-.020,.017,.031,1.2),
              (.213,.042,.013,.021,4.0),(.203,.081,.007,.012,2.7),
              (.225,.104,.005,.008,.2),(.218,.121,.0032,.0042,1.5),
              (.190,.009,.0035,.0042,4.5),(.231,.069,.0025,.0036,.3),
              (.224,-.092,.0028,.0042,3.5),(.194,.095,.0017,.0023,5.1),
              (.225,-.041,.0028,.0039,5.7)]
    vs, fs, times, radii = [], [], [], []
    for cx,cy,rx,ry,phase in shapes:
        sides, rings = 64, 14
        base = len(vs)
        for band in range(rings+1):
            r=band/rings
            for k in range(1 if band==0 else sides):
                t=2*pi*k/sides
                edge=1+.09*math.sin(3*t+phase)+.065*math.sin(5*t-phase*.7)+.035*math.cos(9*t+phase)+.022*math.sin(14*t)
                x=3+cx+rx*r*edge*math.cos(t)+rx*.16*r*r*math.sin(2*t+phase)
                y=cy+ry*r*edge*math.sin(t)
                vs.append((x-3,y,.0001+.000035*(1-r*r)))
                times.append(first_overlap(x,y)); radii.append(r)
        for k in range(sides): fs.append((base,base+1+k,base+1+(k+1)%sides))
        for band in range(1,rings):
            pos=base+1+(band-1)*sides
            for k in range(sides):
                kn=(k+1)%sides
                fs.append((pos+k,pos+sides+k,pos+sides+kn,pos+kn))
    stain_obj=mesh("Tea | spill, tide marks and satellites",vs,fs,stain,tea)
    stain_obj.location.x=3
    for name, vals in (("FX_first_contact",times),("FX_radial",radii)):
        attr=stain_obj.data.attributes.new(name,"FLOAT","POINT")
        attr.data.foreach_set("value",vals)
    stain_obj["coverage"] = "First overlap of the actual animated RF_Mop_R path, sampled frames 85–192 with continuous segment-circle entry. Cosmetic wipe develops over 1.43 frames."
    stain_obj["contact_radius_m"]=pad_radius
    stain_obj["contact_range_frames"]=[min(times),max(times)]

    scene.frame_set(331)
    tray=next(o for o in station.children_recursive if o.name=="ST_WashTray_Remove")
    wash_root=bpy.data.objects.new("FX_Wash | local flow assembly",None)
    wash.objects.link(wash_root)
    wash_root.parent=tray
    wash_root.matrix_world=station.matrix_world.copy()
    wash_root.empty_display_size=.01
    wash_root["animation"]="Visible during frames 331–360. Jet profiles and fluid speeds are artistic reconstructions."
    station_inverse=station.matrix_world.inverted()
    def component(s):
        return next(o for o in tray.children_recursive if s in o.name)
    def center_mm(ob):
        p=sum((Vector(v) for v in ob.bound_box),Vector())/8.
        return (station_inverse@ob.matrix_world@p)*1000
    mouth=center_mm(component("16 mm opening"))
    plate=component("Scalloped twin wash plate")
    evaluated=plate.evaluated_get(bpy.context.evaluated_depsgraph_get())
    dic=plate.matrix_world.inverted()@station.matrix_world
    od=station_inverse@plate.matrix_world
    def deck(x,y):
        result=evaluated.ray_cast(dic@Vector((x*.001,y*.001,.06)),Vector((0,0,-1)))
        return (od@result[1]).z*1000 if result[0] else 6.

    water, wb = material("Clear wash water | rippled dielectric",(.80,.94,.98),.085,.86,.32)
    foam, fb = material("Entrained air | cool specular",(.84,.94,.98),.15,.48,.26)
    film, wf = material("Shallow runoff | moving surface",(.63,.84,.87),.15,.80,.40)
    # Travelling normals suggest moving water; modeled filaments and beads carry the larger movement.
    for m, shader, strength, stride in ((water,wb,.065,1.8),(film,wf,.19,1.3)):
        nt=m.node_tree
        tex=nt.nodes.new("ShaderNodeTexCoord")
        noise=nt.nodes.new("ShaderNodeTexNoise"); noise.noise_dimensions="4D"
        noise.inputs["Scale"].default_value=2.1
        noise.inputs["Detail"].default_value=2
        nt.links.new(tex.outputs["Generated"],noise.inputs["Vector"])
        nt.links.new(math_node(nt,"MULTIPLY",scene_clock(nt),stride/24),noise.inputs["W"])
        bump=nt.nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=strength
        bump.inputs["Distance"].default_value=.0004
        nt.links.new(noise.outputs["Fac"],bump.inputs["Height"]);nt.links.new(bump.outputs["Normal"],shader.inputs["Normal"])

    def visible(ob):
        for f,hidden in ((330,True),(331,False),(360,False),(361,True)):
            for flag in ("hide_render","hide_viewport"):
                setattr(ob,flag,hidden);ob.keyframe_insert(data_path=flag,frame=f)

    def tapered_tube(name, points, radii, mat, pulsate=False):
        verts,faces=[],[]; n=10
        for j,p in enumerate(points):
            tangent=(points[min(j+1,len(points)-1)]-points[max(0,j-1)]).normalized()
            e1=tangent.cross(Vector((1,0,0))).normalized(); e2=tangent.cross(e1)
            for k in range(n):
                a=2*pi*k/n
                verts.append(tuple((p+radii[j]*(math.cos(a)*e1+math.sin(a)*e2))*.001))
            if j:
                for k in range(n):
                    a=(j-1)*n+k;b=(j-1)*n+(k+1)%n
                    faces.append((a,b,b+n,a+n))
        faces.append(tuple(reversed(range(n))));faces.append(tuple(range(len(verts)-n,len(verts))))
        ob=mesh(name,verts,faces,mat,wash,wash_root)
        if pulsate:
            ob.shape_key_add(name="Nominal")
            key=ob.shape_key_add(name="Turbulent crest")
            phase=rng.uniform(0,2*pi)
            for j in range(1,len(points)-1):
                t=j/(len(points)-1); env=math.sin(t*pi)
                for k in range(n):
                    pt=key.data[j*n+k].co
                    pt.x+=.00075*env*math.sin(6*t+phase)
                    pt.z+=.0014*env*math.sin(4*t+phase)
            key.driver_add("value").driver.expression=f"0.5+0.48*sin(frame*0.71+{phase:.5f})"
        visible(ob)
        return ob

    def film_strip(name,route,width):
        vs,faces=[],[]
        for j,p in enumerate(route):
            t=j/(len(route)-1)
            direction=route[min(j+1,len(route)-1)]-route[max(j-1,0)]
            side=Vector((-direction.y,direction.x,0)).normalized()
            for k in (-1,0,1):
                q=p+side*width*(.62+.38*math.sin(pi*t))*(1+.11*math.sin(38*t+k))*k
                q.z=deck(q.x,q.y)+.46+(.26 if k==0 else 0) if p.z<11 else p.z+(.20 if k==0 else 0)
                vs.append(tuple(q*.001))
            if j:
                a=j*3
                faces.extend(((a-3,a,a+1,a-2),(a-2,a+1,a+2,a-1)))
        ob=mesh(name,vs,faces,film,wash,wash_root);visible(ob)

    def drop_mesh():
        # One shared geometry for the highlights traveling down the actual flow routes.
        seg,bands=10,7
        vertices=[(0,0,-1)]; faces=[]
        for j in range(1,bands):
            b=-pi*.5+j*pi/bands
            vertices.extend([(math.cos(b)*math.cos(i*2*pi/seg),math.cos(b)*math.sin(i*2*pi/seg),math.sin(b)) for i in range(seg)])
        vertices.append((0,0,1))
        for i in range(seg):
            q=(i+1)%seg
            faces.append((0,1+q,1+i))
            for j in range(bands-2):
                a=1+j*seg
                faces.append((a+i,a+q,a+q+seg,a+i+seg))
            z=1+(bands-2)*seg
            faces.append((z+i,z+q,len(vertices)-1))
        me=bpy.data.meshes.new("FX_Droplet | shared shape")
        me.from_pydata(vertices,[],faces); me.materials.append(foam)
        for f in me.polygons:f.use_smooth=True
        return me
    drop_data=drop_mesh()

    def polyline(anchors,step=2.4):
        # Corner cutting keeps thin moving films continuous through gutter junctions.
        for _ in range(2):
            rounded=[anchors[0]]
            for a,b in zip(anchors,anchors[1:]):
                rounded.extend((a.lerp(b,.25),a.lerp(b,.75)))
            anchors=[*rounded,anchors[-1]]
        path=[anchors[0]]
        for a,b in zip(anchors,anchors[1:]):
            count=max(1,math.ceil((b-a).length/step))
            path.extend(a.lerp(b,k/count) for k in range(1,count+1))
        return path

    def animated_drop(name,route,period,phase,radius,stretch):
        ob=bpy.data.objects.new("FX_"+name,drop_data)
        wash.objects.link(ob);ob.parent=wash_root
        for f in range(331,361):
            t=((f-331+phase)%period)/period
            fi=t*(len(route)-1);i=int(fi)
            pos=route[i].lerp(route[min(i+1,len(route)-1)],fi-i)
            ob.location=pos*.001
            fade=min(1,t*9,(1-t)*9)
            ob.scale=(radius*.001*fade,radius*.001*fade,stretch*radius*.001*fade)
            ob.keyframe_insert(data_path="location",frame=f);ob.keyframe_insert(data_path="scale",frame=f)
        visible(ob)

    def v(x,y,z):return Vector((x,y,z))
    def housed(route):
        for p in route:
            p.z=max(deck(p.x,p.y)+.68,p.z)
        return route

    join=v(0,-116.5,0)
    stem=housed(polyline([join,v(0,-118.0,8.4),v(0,-119.5,12.5),v(0,mouth.y+1,mouth.z-2),v(0,mouth.y-.1,mouth.z)]))
    film_strip("Final intake | merged suction film",stem,2.8)
    trunks={}
    for sign in (-1,1):
        trunks[sign]=housed(polyline([v(sign*37,-86,0),v(sign*21,-104,0),v(sign*13,-113,0),join]))
        film_strip(f"Gutter {sign:+d} | combined branch",trunks[sign],2.25)
    for j, (bank, q) in enumerate(((-1,-1),(-1,1),(1,-1),(1,1))):
        nozzle=component(f"Jet nozzle {bank} {q}")
        source=center_mm(nozzle);source.z+=.5
        sign=1 if source.x>0 else -1
        outer=abs(source.x)>70
        target_x=sign*(101 if outer else 49)
        target_y=-47 if outer else -57
        target=v(target_x,target_y,deck(target_x,target_y)+.72)
        path=[];radii=[]
        for k in range(40):
            t=k/39; p=source.lerp(target,t)
            p.z+=4*(25 if outer else 19)*t*(1-t)
            p.x+=.42*math.sin(5*pi*t+j)*math.sin(pi*t)
            path.append(p)
            radii.append((1.12-.35*t+.10*math.sin(11*t+j))*(1+.15*t*t))
        jet=tapered_tube(f"Jet {j+1} | continuous arc",path,radii,water,True)
        jet["connected_nozzle"]=nozzle.name
        jet["source_station_mm"]=list(source)
        # Traces follow the diagonal/centre gutters and finish inside the rear-facing suction opening.
        via_x=sign*(72 if outer else 41)
        via_y=-113+(abs(via_x)-13)*113/100
        anchors=[target,v(via_x,via_y,0),v(sign*37,-86,0)]
        branch=housed(polyline(anchors))
        film_strip(f"Runoff {j+1} | tributary film",branch,2.0 if outer else 1.65)
        route=branch+trunks[sign][1:]+stem[1:]
        # A broken low crown attaches the jet visually to its impact point.
        ripple_radius=3.7 if outer else 3.2
        splash=[]
        for h in range(27):
            a=.28+(2*pi-.9)*h/26
            x=target.x+ripple_radius*math.cos(a)
            y=target.y+.68*ripple_radius*math.sin(a)
            splash.append(v(x,y,deck(x,y)+.6+.44*math.sin(a*4+j)**4))
        tapered_tube(f"Jet {j+1} | impact ridge",splash,[.16+.33*max(0,math.sin(pi*h/26))**.65 for h in range(27)],water,True)
        for n in range(2):
            animated_drop(f"Channel {j+1} | moving glint {n+1}",route,15+j,3+7*n+j,.62+.09*n,.64)
        for n in range(3):
            a=rng.uniform(0,2*pi); length=rng.uniform(4.5,10); height=rng.uniform(2.1,5.8)
            airborne=[]
            for k in range(14):
                t=k/13; dx=math.cos(a)*length*t;dy=math.sin(a)*length*t
                z=deck(target.x+dx,target.y+dy)+.64+4*height*t*(1-t)
                airborne.append(v(target.x+dx,target.y+dy,z))
            animated_drop(f"Jet {j+1} | impact droplet {n+1}",airborne,9+n+j,4*n+j,rng.uniform(.42,.75),1.36)
    scene.frame_set(original_frame,subframe=original_subframe)
    return {"tea":stain_obj,"wash":wash_root,"wash_collection":wash}
