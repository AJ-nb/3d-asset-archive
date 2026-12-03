"""Reconstruct the editable rolling assembly from the service views.

All construction geometry below is in mm, relative to its named assembly frame.
Non-published bearing sections and running clearances are CG design estimates.
"""
import math

import bmesh
import bpy
from mathutils import Matrix


def object_ref(name):
    return bpy.data.objects["RF_" + name]


def new_object(name, parent, data=None):
    ob = bpy.data.objects.new("RF_" + name, data)
    parent.users_collection[0].objects.link(ob)
    ob.parent = parent
    return ob


def mm(pt):
    return tuple(v / 1000 for v in pt)


def set_mesh(ob, parent, loc, verts, faces, mat, smooth=False):
    for mod in list(ob.modifiers):
        ob.modifiers.remove(mod)
    mesh = bpy.data.meshes.new(ob.name + " | manufactured section")
    mesh.from_pydata([mm(v) for v in verts], [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if any(not e.is_manifold for e in bm.edges):
        raise ValueError("Open service mesh " + ob.name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    for p in mesh.polygons:
        p.use_smooth = smooth and len(p.vertices) == 4
    mesh.update()
    old = ob.data
    ob.data = mesh
    if old is not None and old.users == 0:
        bpy.data.meshes.remove(old)
    ob.parent = parent
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = Matrix.Identity(4)
    ob.location = mm(loc)
    return ob


def mesh_object(name, parent, loc, shape, mat, smooth=False):
    ob = bpy.data.objects.get("RF_" + name)
    if ob is None:
        ob = new_object(name, parent, bpy.data.meshes.new(name + " blank"))
    return set_mesh(ob, parent, loc, *shape, mat, smooth)


def sweep(rings, cyclic):
    count = len(rings[0])
    verts = [v for ring in rings for v in ring]
    faces = []
    for i in range(len(rings) if cyclic else len(rings) - 1):
        k = (i + 1) % len(rings)
        for j in range(count):
            n = (j + 1) % count
            faces.append((i*count+j, i*count+n, k*count+n, k*count+j))
    if not cyclic:
        faces.append(tuple(reversed(range(count))))
        faces.append(tuple((len(rings)-1)*count + j for j in range(count)))
    return verts, faces


def revolved(profile, axis, closed=True, n=80):
    rings = []
    for r, h in profile:
        ring = []
        for i in range(n):
            a = math.tau * i / n
            u, v = r*math.cos(a), r*math.sin(a)
            ring.append((h,u,v) if axis == "X" else (u,v,h))
        rings.append(ring)
    return sweep(rings, closed)


def arch(width, inner, outer, half_angle):
    rings = []
    for i in range(81):
        a = math.radians(half_angle) * (i/40-1)
        rings.append([(x, r*math.sin(a), r*math.cos(a)) for x,r in
                      [(-width/2,inner),(-width/2,outer),(width/2,outer),(width/2,inner)]])
    return sweep(rings, False)


def cheek(x1,x2):
    section = [(-1.5,5.15),(-1.2,7.9),(.8,8.1),(8.2,2.4),(9.1,1.15),
               (9.1,-.95),(8.2,-2.1),(6.3,-2.3),(5.35,-1.85)]
    return sweep([[(x,y,z) for y,z in section] for x in (x1,x2)],False)


def pivot(name,parent,loc,root,prop,axis,expr):
    p = new_object(name,parent)
    p.empty_display_size = .004
    p.location = mm(loc)
    curve = p.driver_add("rotation_euler",axis)
    d = curve.driver
    v = d.variables.new()
    v.name = "p"
    v.type = "SINGLE_PROP"
    v.targets[0].id = root
    v.targets[0].data_path = '["'+prop+'"]'
    d.expression = expr
    return p


def cut_bays(bottom, data):
    """Cut only the closed backing shells, using full service envelopes."""
    for name, loc, profile, axis, shell_names in data:
        ob = mesh_object("Service mould tool "+name,bottom,loc,revolved(profile,axis,False),object_ref("Caster cup").data.materials[0])
        bpy.context.view_layer.update()
        for shell_name in shell_names:
            shell = object_ref(shell_name)
            mod = shell.modifiers.new("Rotor clearance", "BOOLEAN")
            mod.operation = "DIFFERENCE"
            mod.solver = "EXACT"
            mod.object = ob
            with bpy.context.temp_override(object=shell,active_object=shell):
                bpy.ops.object.modifier_apply(modifier=mod.name)
        mesh = ob.data
        bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.meshes.remove(mesh)


def guide_relief(root, bottom, shells):
    """A single continuous detent separates a stowed lift from floor-level swing."""
    arm = object_ref("MopSwingPivot")
    for ob, channel, axis in [(arm,"location",2), (arm,"rotation_euler",2), (object_ref("Mop_L"),"location",2)]:
        fc=next(c for c in ob.animation_data.drivers if c.data_path==channel and c.array_index==axis)
        driver=fc.driver
        # Replace the original single-channel driver with the two shared controls.
        for v in list(driver.variables):
            driver.variables.remove(v)
        for name, prop in [("sw","mop_swing"), ("lf","mop_lift")]:
            v=driver.variables.new()
            v.name=name
            v.type="SINGLE_PROP"
            v.targets[0].id=root
            v.targets[0].data_path='["'+prop+'"]'
        detent="min(1,max(0,sw))-min(1,max(0,lf/0.016))"
        driver.expression=("2.14675497995*max(0,"+detent+")" if channel=="rotation_euler"
                           else "0.016*max(0,-("+detent+"))")
    root["pad_interlock"]="Continuous park detent: extension minus normalized lift. Seat the swivel before elevating the paired carriage."
    root.id_properties_ui("mop_lift").update(description="Requested paired lift in metres. Swing and lift share a neutral detent.")
    root.id_properties_ui("mop_swing").update(description="Requested right arm sweep. A lift request first returns the arm to its neutral detent.")
    cutters=[]
    for key, x, y in [("left",-65,-95),("right",arm.location.x*1000,arm.location.y*1000)]:
        post=object_ref(key+" pad carriage post")
        profile=[(4.06,8.20),(4.4,8.55),(4.4,48.65),(4.05,49.0)]
        mesh_object(key+" pad carriage post",post.parent,(0,0,0),revolved(profile,"Z",False),post.data.materials[0],True)
        sleeve=object_ref(key+" pad guide sleeve")
        sleeve.location.z=.0473
        cutters.extend([(key+" carriage bore",(x,y,0),[(4.74,9),(4.74,65.45)],"Z",shells),
                        (key+" guide seat",(x,y,0),[(7.84,40.68),(7.84,54.02)],"Z",shells)])
    cutters.append(("swing bearing",(arm.location.x*1000,arm.location.y*1000,0),[(14.85,0),(14.85,37.85)],"Z",(*shells,"Suspension bearing cheek (1, -1)")))
    for sg,cx in [(-1,-65),(1,69)]:
        targets=["Inboard wheel well "+str(sg),"Suspension bearing cheek "+str((sg,-1))]
        cutters.append(("stowed pad relief "+str(sg),(cx,-95,0),[(67.1,-1),(67.1,31.25)],"Z",targets))
    cut_bays(bottom,cutters)


def curved_outline(points, steps=5):
    loop=[]
    for j in range(len(points)):
        a,b,c,d=[points[(j+i)%len(points)] for i in (-1,0,1,2)]
        for k in range(steps):
            t=k/steps
            loop.append(tuple(.5*(2*v+(-u+w)*t+(2*u-5*v+4*w-z)*t*t+(-u+3*v-3*w+z)*t**3)
                              for u,v,w,z in zip(a,b,c,d)))
    return loop


def registered_loft(outline,z_scales):
    cx=sum(v[0] for v in outline)/len(outline)
    cy=sum(v[1] for v in outline)/len(outline)
    return sweep([[(cx+(x-cx)*scale,cy+(y-cy)*scale,z) for x,y in outline] for z,scale in z_scales],False)


def plastic(name,color,rough):
    mat=bpy.data.materials.get("RF_"+name)
    if mat:return mat
    mat=bpy.data.materials.new("RF_"+name)
    mat.diffuse_color=(*color,1)
    mat.use_nodes=True
    p=mat.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Roughness"].default_value=rough
    return mat


def apply_pad_pocket():
    """Frame-118 exposed moulding. Shell reliefs, liner and cover share no planes.
    The official extended-arm photograph sets the wall / pale cover / linkage
    arrangement. The unsupported hidden depths are fitted to the preset stroke.
    """
    root=bpy.data.objects["RobotRoot"]
    if root.get("mop_pocket_revision")==1:return
    bottom=object_ref("Undercarriage")
    arm=object_ref("MopSwingPivot")
    # Give each backing a distinct depth and radial register. Previously two large
    # opaque cap faces were mathematically coincident at z=33.750 mm.
    bays=[]
    for nm,rad,h in [("Lower pan underside",68.65,38.12),("Lower chassis wrap",68.96,38.52),
                     ("Underglass mounting tub",68.82,38.34)]:
        bays.append(("exposed pocket "+nm,(69,-95,0),[(rad,-3.5),(rad,h)],"Z",[nm]))
    cut_bays(bottom,bays)
    side=plastic("Moulded graphite pad recess",(.215,.235,.25),.48)
    plate=plastic("Satin grey pad transmission cover",(.58,.61,.63),.38)
    shadow=plastic("Pad-cover bore elastomer",(.07,.08,.088),.53)
    head=plastic("Pad-cover grey fastener",(.19,.205,.213),.43)
    # A turned open bowl with a real fillet at the back and a physical top wall.
    p=[(60.15,35.05),(61.6,34.9),(62.85,34.42),(63.95,33.50),(64.82,32.12),(65.62,30.32),
       (66.36,28.34),(66.98,26.70),(67.28,25.60),(67.43,24.1),(67.53,18.95),
       (67.64,17.95),(67.91,17.37),(68.30,17.12),(68.67,17.10),(68.72,18.1),
       (68.57,25.85),(67.98,29.0),(66.8,32.75),(65.38,34.94),(63.48,36.26),(60.70,36.66)]
    dish=mesh_object("Right mop moulded recess",bottom,(69,-95,0),revolved(p,"Z",False,144),side,True)
    # Follow the chassis perimeter where the pad projects past the fairing.
    cutter=mesh_object("Pocket contour gauge",bottom,(0,0,0),revolved([(161.0,-1),(162.8,16.0),(164.6,21.0),(168.0,25.7),(169.8,28.9),(170.35,38.9),(170.35,45)],"Z",False,192),side)
    bpy.context.view_layer.update()
    mod=dish.modifiers.new("Trim to rear chassis return","BOOLEAN")
    mod.operation="INTERSECT";mod.solver="EXACT";mod.object=cutter
    with bpy.context.temp_override(object=dish,active_object=dish):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    data=cutter.data;bpy.data.objects.remove(cutter,do_unlink=True);bpy.data.meshes.remove(data)
    outline=curved_outline([(19,-108),(22,-119),(34,-126),(55,-131),(79,-131),(101,-123),
                            (115,-113),(123,-101),(124,-91),(119,-83),(113,-75),(105,-70),(89,-67),
                            (68,-67),(48,-69),(31,-77),(22,-88),(18,-98)])
    cover=mesh_object("Right mop actuator service cover",bottom,(0,0,0),
            registered_loft(outline,[(33.24,.976),(33.30,.986),(33.53,.994),(33.94,1.),
                                     (35.0,1.),(35.42,.995)]),plate)
    for ob in (dish,cover):
        ob["reference"]="DJI ROMO P2 tank official extended-arm detail; hidden section reconstructed"
    # The pivot passes outside the motor cover but travels above the lower shell.
    # This opening excludes it from the closed backing at maximum elevation.
    xx=arm.location.x*1000;yy=arm.location.y*1000
    cut_bays(bottom,[("liner pivot sleeve",(xx,yy,0),[(23.0,8),(23.0,33.15),(15.05,33.55),(15.05,38.1)],"Z",["Right mop moulded recess","Right mop actuator service cover"])])
    cut_bays(bottom,[("adjacent pad rim",(-65,-95,0),[(67.10,7.5),(67.10,25.94),(66.67,26.25)],"Z",["Right mop moulded recess"])])
    # The old isolated bright fastener traversed empty space in the cutout.
    # Reuse it as a seated retaining head. All seven holes have a moulded lip.
    for i,(x,y,rad) in enumerate([(28,-101,1.85),(46,-119,1.05),(64,-113,1.3),
                                 (86,-112,1.82),(105,-101,1.15),(90,-79,1.65),(52,-79,1.03)]):
        cut_bays(bottom,[("cover bore "+str(i),(x,y,0),[(rad,31),(rad,34.32)],"Z",["Right mop actuator service cover"])])
        name="Underside screw (51, -57)" if i==0 else "Pad transmission cap screw "+str(i)
        mesh_object(name,bottom,(x,y,0),revolved([(rad*.83,33.72),(rad*.94,33.92),(rad*.94,34.39)],"Z",False,40),head if i in (0,3,5) else shadow,True)
    # Mildly flared, moulded heel on the hinge side of the swinging link. It
    # remains within the original pivot station throughout the right-arm sweep.
    profile=curved_outline([(-7.2,-8),(-1,-13),(5.7,-13.5),(12,-8.4),(16,-3),
                            (18.3,3.4),(18.6,7.6),(16.2,10.5),(11.5,11.8),(6.0,10.5),(-2,6.6),(-7.2,3.5)])
    pale=object_ref("Tapered underside of mop arm").data.materials[0]
    heel=mesh_object("Mop arm hinge heel",arm,(0,0,0),registered_loft(profile,[(9.95,.91),(10.28,.98),(10.8,1),(14.9,1),(15.7,.94)]),pale)
    yaw=math.atan2(95+yy,xx-69)
    heel.rotation_euler.z=yaw+math.pi
    for v in heel.data.vertices:
        v.co.x*=.68;v.co.y*=.68
    root["mop_pocket_revision"]=1
    bpy.context.view_layer.update()

def apply():
    root = bpy.data.objects["RobotRoot"]
    if root.get("rolling_revision") == 3:
        apply_pad_pocket()
        return root
    bottom = object_ref("Undercarriage")
    tyre = object_ref("Free front caster wheel")
    fork = object_ref("Caster fork")
    rubber = tyre.data.materials[0]
    mineral = fork.data.materials[0]
    ivory = object_ref("Caster cup").data.materials[0]
    steel = object_ref("Wheel axle cap 1").data.materials[0]
    root["caster_yaw"] = 0.0
    root.id_properties_ui("caster_yaw").update(min=-math.pi,max=math.pi,subtype='ANGLE',
        description="Front swivel heading, radians about local Z. Use 0 for the two straight rolling shots.")
    yaw = pivot("Caster_Yaw",bottom,(0,133,9),root,"caster_yaw",2,"p")
    axle = pivot("Caster_Axle",yaw,(0,7,0),root,"drive",0,"-4*p")
    yaw["assembly"] = "Free vertical swivel; CRR2P section and swivel range reconstructed for CG"
    axle["assembly"] = "Independent rigid axle; straight rolling radius 9 mm, drive tyres 36 mm"
    mesh_object("Free front caster wheel",axle,(0,0,0),
                revolved([(2.2,-7.7),(7.1,-7.7),(8.45,-7.05),(8.9,-5.8),
                          (9,-4.4),(9,4.4),(8.9,5.8),(8.45,7.05),(7.1,7.7),(2.2,7.7)],"X"),rubber,True)
    mesh_object("Caster fork",yaw,(0,0,0),cheek(-8.88,-8.05),mineral)
    mesh_object("Caster fork right cheek",yaw,(0,0,0),cheek(8.05,8.88),mineral)
    section=[(-1.5,7.30),(-1.5,7.85),(-.9,8.10),(.65,8.10),(.85,7.75),(.85,7.30)]
    mesh_object("Caster yoke crown",yaw,(0,0,0),sweep([[(x,y,z) for y,z in section] for x in (-8.78,8.78)],False),mineral)
    mesh_object("Caster axle pin",yaw,(0,7,0),revolved([(1.9,-8.86),(1.9,8.86)],"X",False),steel,True)
    mesh_object("Caster swivel journal",yaw,(0,0,0),revolved([(2.42,7.95),(2.42,13.05)],"Z",False),steel,True)
    mesh_object("Caster cup",bottom,(0,133,0),revolved([(2.56,19.65),(19.05,19.65),(22.15,18.70),
        (22.23,18.20),(22.23,16.55),(23.05,16.55),(23.1,20.9),(22.4,22.2),(2.56,22.2)],"Z"),ivory,True)
    mesh_object("Caster socket dark trim",bottom,(0,133,0),revolved(
        [(22.18,15.35),(23.2,15.35),(23.45,15.6),(23.45,16.65),(22.18,16.65)],"Z"),mineral,True)
    fairing = object_ref("Caster fork fairing")
    bpy.context.view_layer.update()
    world = fairing.matrix_world.copy()
    fairing.parent = yaw
    fairing.matrix_world = world
    for sg in (-1,1):
        name = "Wheel well upper bridge "+str(sg)
        mesh_object(name,bottom,(sg*115,0,36),arch(27.2,36.95,38.65,100),
                    object_ref(name).data.materials[0])
        mesh_object("Drive bearing sleeve "+str(sg),bottom,(sg*102.15,0,36),
                    revolved([(2.8,-2.8),(5.0,-2.8),(5.0,2.8),(2.8,2.8)],"X"),ivory,True)
        # The bearing housing bridges the inboard fixed well to the axle. Its
        # radial shoulder locates the sleeve and its lower foot seats on the well.
        sections=[]
        for x in (-1.15,1.15):
            outer=[];inner=[]
            for j in range(80):
                a=j*math.tau/80
                dz,dy=math.sin(a),math.cos(a)
                r=6.1+7.6*max(0,-dz)**3
                outer.append((x,r*dy,r*dz))
                inner.append((x,5.04*dy,5.04*dz))
            sections.extend([outer,inner] if x<0 else [inner,outer])
        mesh_object("Drive axle housing "+str(sg),bottom,(sg*100.5,0,36),sweep(sections,True),ivory,True)
        mesh_object("Drive axle journal "+str(sg),object_ref("Wheel_"+("L" if sg<0 else "R")),(sg*-11.7,0,0),
                    revolved([(2.62,-3.0),(2.62,3.0)],"X",False),steel,True)
    for name,w,ri,ro,half in [("Floating roller hood",188,18.28,20.1,101),
                               ("Brush chamber shadow",182,17.55,18.29,100)]:
        mesh_object(name,bottom,(0,39,18),arch(w,ri,ro,half),object_ref(name).data.materials[0])
    shells=("Lower pan underside","Lower chassis wrap","Underglass mounting tub")
    cutters=[("brush envelope",(0,39,18),[(20.22,-94.15),(20.22,94.15)],"X",shells),
             ("swivel socket",(0,133,0),[(23.13,-4),(23.13,22.15)],"Z",shells[:2])]
    for sg in (-1,1):
        cutters.append(("brush latch bearing seat "+str(sg),(sg*87.35,39,18),[(6.25,-2.40),(6.25,2.40)],"X",["Roller hood side latch "+str(sg*92)]))
        cutters.append(("drive crown "+str(sg),(sg*115,0,36),
                        [(38.76,-13.69),(38.76,13.69)],"X",shells))
    cut_bays(bottom,cutters)
    guide_relief(root,bottom,shells)
    apply_pad_pocket()
    root["rolling_revision"] = 3
    bpy.context.view_layer.update()
    return root

def sync_floor_roll(scene, robot, start=121, end=192):
    """Bake the signed rolling angle to the actual laboratory floor travel."""
    original=scene.frame_current
    scene.frame_set(start)
    initial_y=float(robot.location.y)
    for frame in range(start,end+1):
        scene.frame_set(frame)
        robot["drive"]=(initial_y-float(robot.location.y))/.036
        robot.keyframe_insert(data_path='["drive"]',frame=frame)
    scene.frame_set(original)
