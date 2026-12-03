"""Visible sensor fascia and opposed rubber rollers for the ROMO P2 visual model.

Dimensions below are millimetres in the existing part frames. Public photographs
show surface topology and assembly direction. Unpublished section sizes, fin
profiles, coatings and running clearances are visual reconstruction estimates.
"""
from math import atan2, cos, pi, sin, sqrt

import bmesh
import bpy
from mathutils import Vector

MM = 0.001
PREFIX = "RF_"


def part(name):
    return bpy.data.objects[PREFIX + name]


def material(name, rgb, roughness, metal=0, transmission=0, coat=0):
    name = PREFIX + name
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*rgb, 1)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    for socket, value in {"Base Color": (*rgb, 1), "Metallic": metal,
                          "Roughness": roughness, "IOR": 1.49,
                          "Transmission Weight": transmission,
                          "Coat Weight": coat, "Coat Roughness": .12}.items():
        shader.inputs[socket].default_value = value
    return mat


def geometry(name, vertices, faces, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(value * MM for value in point) for point in vertices], [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if any(not edge.is_manifold for edge in bm.edges) or bm.calc_volume() <= 0:
        bm.free()
        raise ValueError("Open or zero-volume part: " + name)
    bm.to_mesh(mesh)
    bm.free()
    for face in mesh.polygons:
        face.use_smooth = smooth
    mesh.update()
    return mesh


def install(ob, vertices, faces, mat, smooth=True):
    mesh = geometry(ob.name + " | V3", vertices, faces, smooth)
    mesh.materials.append(mat)
    previous = ob.data
    ob.data = mesh
    if previous and not previous.users:
        bpy.data.meshes.remove(previous)


def add_part(name, parent):
    ob = bpy.data.objects.new(PREFIX + name, bpy.data.meshes.new(PREFIX + name))
    parent.users_collection[0].objects.link(ob)
    ob.parent = parent
    return ob


def rounds(width, height, radius, cx=0, cy=0, divisions=8):
    ring = []
    for sx, sy, start in ((1, 1, 0), (-1, 1, .5*pi), (-1, -1, pi), (1, -1, 1.5*pi)):
        for k in range(divisions + 1):
            a = start + .5*pi*k/divisions
            ring.append((cx + sx*(width/2-radius) + radius*cos(a),
                         cy + sy*(height/2-radius) + radius*sin(a)))
    return ring


def loft(rings, closed=False):
    n = len(rings[0])
    vs = [point for ring in rings for point in ring]
    fs = []
    for i in range(len(rings) if closed else len(rings)-1):
        nxt = (i+1) % len(rings)
        for j in range(n):
            k = (j+1) % n
            fs.append((i*n+j, i*n+k, nxt*n+k, nxt*n+j))
    if not closed:
        fs += [tuple(range(n-1, -1, -1)), tuple(range(n*(len(rings)-1), n*len(rings)))]
    return vs, fs


def turned(profile, count=72):
    rings = [[(radius*cos(2*pi*k/count), radius*sin(2*pi*k/count), z)
              for k in range(count)] for radius, z in profile]
    return loft(rings)


def rounded_block(w, h, d, r, bevel=.3):
    rings = []
    for inset, z in ((bevel, -d/2), (0, -d/2+bevel), (0, d/2-bevel), (bevel, d/2)):
        rings.append([(x, y, z) for x, y in rounds(w-2*inset, h-2*inset, r-inset)])
    return loft(rings)


def cut(target, parent, shape, position=(0, 0, 0), rotation=(0, 0, 0)):
    data = geometry("Temporary clearance volume", *shape)
    cutter = bpy.data.objects.new("Temporary clearance volume", data)
    target.users_collection[0].objects.link(cutter)
    cutter.parent = parent
    cutter.location = tuple(x*MM for x in position)
    cutter.rotation_euler = rotation
    bpy.context.view_layer.update()
    modifier = target.modifiers.new("Reconstructed access opening", "BOOLEAN")
    modifier.operation, modifier.solver, modifier.object = "DIFFERENCE", "EXACT", cutter
    with bpy.context.temp_override(object=target, active_object=target):
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    bpy.data.meshes.remove(data)


def optical_normals(ob):
    """Keep broad cylindrical reflections smooth while holding cut and perimeter edges."""
    mesh = ob.data
    mesh.update()
    normals = [(0, 0, 0)]*len(mesh.loops)
    for face in mesh.polygons:
        centre = face.center
        radial = Vector((centre.x, centre.y, 0)).normalized()
        alignment = face.normal.dot(radial)
        for index in face.loop_indices:
            v = mesh.vertices[mesh.loops[index].vertex_index].co
            n = face.normal
            if abs(alignment) > .96:
                n = Vector((v.x, v.y, 0)).normalized()
                if alignment < 0:
                    n.negate()
            normals[index] = tuple(n)
        face.use_smooth = True
    mesh.normals_split_custom_set(normals)
    mesh.update()


def fit_fascia_interfaces():
    """Mating envelopes for the hardcoat, gasket, moulded reveal and lens cells."""
    def curved_ring(w,h,r,rho,center_z):
        xy=rounds(w,h,r,divisions=14)
        out=[]
        for i,(x,z) in enumerate(xy):
            nx,nz=xy[(i+1)%len(xy)]
            # Each long straight-looking edge in elevation follows the
            # cylindrical front wall in plan; the full-width chord cuts inward.
            segments=40 if i%15==14 else 1
            for j in range(segments):
                t=j/segments
                xx,zz=x+(nx-x)*t,z+(nz-z)*t
                out.append((xx,sqrt(rho*rho-xx*xx),center_z+zz))
        return out
    reveal=part("Sculpted optical window reveal")
    gasket=part("Optics black window gasket")
    surround=[(142.7,44.85,7.45,175.2,54.8),(142.8,45.0,7.5,175.46,54.8),
              (140.8,43.45,7.05,173.95,55.1),(131,38.4,6.25,169.2,55.75),
              (113,33.8,5.4,165.75,56.1),(111.3,33.35,5.25,165.45,56.1),
              (110.5,32.95,5.22,164.53,56.1),(110.5,32.95,5.22,162,56.1),
              (142.7,44.85,7.45,172.2,54.8)]
    seal=[(110.05,32.48,5.34,163.64,56.1),(110.05,32.48,5.34,165.35,56.1),
          (109.77,32.22,5.28,165.72,56.1),(108.49,31.43,5.09,165.82,56.1),
          (107.78,30.75,4.93,165.58,56.1),(107.78,30.75,4.93,163.67,56.1)]
    for ob,profile in ((reveal,surround),(gasket,seal)):
        install(ob,*loft([curved_ring(*row) for row in profile],closed=True),ob.data.materials[0])
    for sg in (-1,1):
        part("Barrel chamfer "+str(sg)).location.z=.00081
    for xx in (-6.4,6.1):
        well=part("Projector lens well "+str(xx))
        # The mounting flange seats behind the saddle, with the narrow stem
        # passing into the moulded aperture and carrying the coated window.
        sections=[(9.54,8.44,1.68,-5.21),(9.63,8.53,1.71,-5.12),
                  (9.63,8.53,1.71,-4.84),(8.63,7.53,1.43,-4.8),
                  (8.63,7.53,1.43,.15),(8.35,7.25,1.3,.30)]
        rings=[[(x,y,z) for x,y in rounds(w,h,r)] for w,h,r,z in sections]
        install(well,*loft(rings),well.data.materials[0])
    return [reveal,gasket]


def optics():
    obs = []
    opt = part("FrontOptics")
    outer = part("Optical hardcoat window")
    cavity = part("Recessed dark optical cavity")
    mask = material("Polished obsidian sensor fascia", (.0055, .0067, .0087), .105, coat=.4)
    ring = material("Sensor ring dark nickel", (.17, .183, .19), .25, .75)
    shroud = material("Sensor projector moulding", (.012, .014, .017), .18, .06, coat=.32)
    lens = material("Fisheye front dielectric", (.026, .059, .066), .088, transmission=.60, coat=.12)
    # A near-normal ray passes through the coated front element to the physically
    # separate black pupil. Reflections grow towards the edge of the convex glass.
    lens.diffuse_color = (.026, .059, .066, .15)
    nt = lens.node_tree
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    clear.inputs[0].default_value = (.98, .997, 1, 1)
    reflection = nt.nodes.new("ShaderNodeBsdfGlossy")
    reflection.inputs["Color"].default_value = (.69,.92,.89,1)
    reflection.inputs["Roughness"].default_value = .065
    fresnel = nt.nodes.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = 1.43
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fresnel.outputs[0], mix.inputs[0])
    nt.links.new(clear.outputs[0], mix.inputs[1])
    nt.links.new(reflection.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes.get("Material Output").inputs["Surface"])
    dark = material("Behind-lens aperture", (.0013, .0017, .0021), .35)
    stop_shader = dark.node_tree.nodes.get("Principled BSDF")
    stop_shader.inputs["Specular IOR Level"].default_value = .09
    stop_shader.inputs["IOR"].default_value = 1.22
    optic_ring = material("Deep optical cell", (.010, .019, .021), .27, .26)
    ar_ring = material("Optical cell edge coating", (.018, .048, .049), .20, .41)
    def annular(profile, n=80):
        return loft([[(r*cos(2*pi*k/n),r*sin(2*pi*k/n),z) for k in range(n)]
                     for r,z in profile],closed=True)
    port = material("Projector coated glass", (.015, .024, .028), .085, .19, coat=.5)
    outer.data.materials[0] = mask
    for sg in (-1, 1):
        frame = part("Calibrated camera axis " + str(sg))
        a = atan2(frame.location.x, frame.location.y)
        frame.location.x = .16535*sin(a)
        frame.location.y = .16535*cos(a)
        hole = turned([(8.22,-3), (8.22,3)])
        cut(outer, frame, hole)
        housing = part("Fisheye recess " + str(sg))
        housing.location.z = 0
        install(housing,*annular([(7.81,-2.2),(8.11,-1.9),(8.11,.28),(8.42,.36),
                                  (8.42,.55),(8.27,.67),(7.69,.67),(7.69,-.27),
                                  (5.64,-.45),(5.64,-2.2)]),shroud)
        retaining = part("Lens retaining threads " + str(sg))
        retaining.data.materials[0] = shroud
        chamfer = part("Barrel chamfer " + str(sg))
        chamfer.data.materials[0] = ring
        glass = part("Fisheye coated glass " + str(sg))
        install(glass, *turned([(4.9,-.16),(5.43,-.05),(5.47,.10),(4.88,.31),
                                (4.05,.53),(3,.72),(1.8,.84),(.38,.91)], 80), lens)
        iris = part("Iris " + str(sg))
        iris.location.z = -.00077
        install(iris,*turned([(2.66,-.19),(2.74,-.09),(2.74,.05),(2.63,.09)]),dark)
        rear = add_part("Optical diaphragm seat " + str(sg), frame)
        profile = [(5.11,-1.05),(5.43,-.88),(5.42,.03),(5.23,.26),
                   (4.85,.27),(4.66,.16),(4.47,.10),(4.27,.125),
                   (4.12,.12),(3.87,-.06),(3.56,-.19),(3.35,-.23),
                   (3.19,-.28),(2.77,-.46),(2.77,-1.05)]
        install(rear, *annular(profile),optic_ring)
        rear.data.materials.append(ar_ring)
        for poly in rear.data.polygons:
            if poly.index//80 in (3,6,7,11):
                poly.material_index=1
        obs.extend((housing,retaining,chamfer,glass,iris,rear))
    frame = part("Projector optical bed")
    frame.location = (0,.1655,.0556)
    saddle = part("Centre lidar saddle")
    install(saddle, *rounded_block(35, 20.1, 5.8, 3.0, .8), shroud)
    # An open hole in the glossy front skin lets the stepped moulding project out.
    cut(outer, frame, rounded_block(35.7,20.8,9,3.3,.25))
    for xx in (-6.4,6.1):
        well = part("Projector lens well " + str(xx))
        window = part("Projector glass " + str(xx))
        # Photo shows dark smaller optical ports beneath the shroud's brow.
        x = xx*1.60
        cut(saddle, frame, rounded_block(8.9, 7.8, 9, 1.45, .2), (x,3.8,0))
        well.location = (x*MM, .0038, .00185)
        window.location = (x*MM, .0038, .00237)
        install(well, *rounded_block(9.8, 8.7, .60, 1.7, .18), shroud)
        install(window, *rounded_block(7.65, 6.55, .36, 1.18, .12), port)
        obs += [well,window]
    for face in saddle.data.polygons:
        if abs(face.normal.z)>.985:
            face.use_smooth=False
    optical_normals(outer)
    optical_normals(cavity)
    return [outer,cavity,saddle,*obs]


def roller_sleeve(direction):
    # A single moulded star section, with continuously joined roots. Angular positions
    # and handedness follow the isolated replacement pair, not blue marketing overlays.
    sections = [(-41, .0),(-40.5,.22),(-38.4,.72),(-35.6,1)]
    sections += [(x,1) for x in range(-34, 35, 2)]
    sections += [(35.6,1),(38.4,.72),(40.5,.22),(41,.0)]
    # Ten fins have a leaning crest and a fuller injection-moulded root transition.
    profile = [(.00,9.9),(.15,9.93),(.28,10.24),(.37,11.0),(.45,13.9),
               (.50,16.65),(.52,16.9),(.54,16.88),(.55,16.65),(.50,13.6),
               (.49,11.3),(.57,10.17),(.73,9.93),(.88,9.9)]
    count = 10
    rings=[]
    for x, fullness in sections:
        phase = direction * (x/82) * 1.20
        ring=[]
        for j in range(count):
            for i,(angle, r) in enumerate(profile):
                # Fade the leaning crest into an ordered annular termination.
                position = fullness*angle+(1-fullness)*i/len(profile)
                a = 2*pi*(j+position)/count + phase
                radius = 9.83 + (r-9.83)*(.22+.78*fullness)
                ring.append((x,radius*cos(a),radius*sin(a)))
        rings.append(ring)
    # The sleeve seats onto the shaft. Duplicate angular folds at the outer fins
    # are deliberately absent on the round inner bore.
    n=len(rings[0])
    for section in range(13):
        x = 41-82*section/12
        rings.append([(x,8.0*cos(2*pi*i/n+direction*x/82*1.20),
                       8.0*sin(2*pi*i/n+direction*x/82*1.20)) for i in range(n)])
    return loft(rings,closed=True)

def ferrule_fit(ferrule, sg, xx, mat):
    at_root = sg*xx>0
    if at_root:
        profile=[(9.1,-1.15),(13.6,-.90),(14.3,-.53),
                 (14.3,.53),(13.6,.90),(9.1,1.15)]
    else:
        profile=[(8.39,-.58),(9.35,-.34),(9.35,.34),(8.39,.58)]
    # Recess the shaft ends inside an annular insert. The inner ring may rotate
    # without occupying the shaft material or the tapering sleeve ends.
    profile.extend([(8.04,profile[-1][1]),(8.04,profile[0][1])])
    rings=[[(r*cos(2*pi*j/72),r*sin(2*pi*j/72),z) for j in range(72)] for r,z in profile]
    ferrule.location.x=(.04245 if at_root else .04173)*sg*(1 if at_root else -1)
    install(ferrule,*loft(rings,closed=True),mat)

def fit_roller_supports():
    # A spring retainer and sleeve occupy the existing counterbore in the
    # stationary side latch. The stepped shaft actually reaches that bearing.
    for sg in (-1,1):
        yoke=part("Stationary roller end-yoke "+str(sg))
        bearing=part("Stationary roller bearing "+str(sg))
        core=part("Main roller core "+str(sg))
        rings=[]
        for j in range(77):
            a=-pi*.31+j/76*pi*1.62
            rings.append([(x,r*cos(a),r*sin(a)) for x,r in
                          ((-.8,4.88),(-.8,5.83),(-.65,6.11),(.65,6.11),(.8,5.83),(.8,4.88))])
        install(yoke,*loft(rings),yoke.data.materials[0])
        yoke.location=(sg*.08872,.039,.018)
        yoke["function"]="Split stationary bearing retaining clip in side-latch counterbore"
        section=[(2.61,-1.10),(4.43,-1.10),(4.79,-.85),(4.79,.85),(4.43,1.10),(2.61,1.10)]
        rings=[[(r*cos(2*pi*j/72),r*sin(2*pi*j/72),z) for j in range(72)] for r,z in section]
        install(bearing,*loft(rings,closed=True),bearing.data.materials[0])
        bearing.location=(sg*.08857,.039,.018)
        profile=[(7.55,-41.55),(7.89,-41.3),(7.89,41.3),(7.55,41.55),
                 (2.48,41.57),(2.48,45.48),(2.20,45.62)]
        install(core,*turned([(r,sg*z) for r,z in profile]),core.data.materials[0])
    # This inherited fastener was inside the rotor envelope at its former row.
    screw=part("Underside screw (78, 22)")
    screw.location.y=.0149


def rollers():
    orange=material("Orange soft rubber brush",(.82,.157,.019),.47)
    grey=material("Mineral soft rubber brush",(.36,.38,.39),.49)
    tip=material("Brush end grey insert",(.31,.32,.33),.48)
    felt=material("Brush root felt wiper",(.75,.75,.72),.85)
    support=material("Black brush carriage",(.019,.021,.024),.46)
    bottom=part("Undercarriage")
    obs=[]
    for sg,mat in ((-1,grey),(1,orange)):
        sleeve = part("Helical sweeper fins "+str(sg))
        core = part("Main roller core "+str(sg))
        install(sleeve,*roller_sleeve(sg),mat)
        install(core,*turned([(7.55,-41.55),(7.89,-41.3),(7.89,41.3),(7.55,41.55)]),support)
        for xx in (-42.5,42.5):
            ferrule=part("Brush ferrule "+str((xx,sg)))
            ferrule_fit(ferrule,sg,xx,felt if sg*xx>0 else tip)
            obs.append(ferrule)
        # Fixed outer shaft support lives outside the vanes. The wiper turns with
        # the roller, the stationary, open retainer embraces its bearing.
        foot = add_part("Stationary roller end-yoke "+str(sg),bottom)
        # U-section in the YZ plane, with the open fork facing the floor.
        cross=[(-19,-5),(-16.5,-5),(-16.5,12),(-13.6,15),(13.6,15),
               (16.5,12),(16.5,-5),(19,-5),(19,13.5),(15,18),(-15,18),(-19,13.5)]
        install(foot,*loft([[(x,y,z) for y,z in cross] for x in (-2,2)]),support,False)
        foot.location=(sg*.0867,.039,.018)
        bearing=add_part("Stationary roller bearing "+str(sg),bottom)
        install(bearing,*turned([(5.5,-.95),(6.1,-.58),(6.1,.58),(5.5,.95)]),support)
        bearing.rotation_euler.y=pi/2
        bearing.location=(sg*.08873,.039,.018)
        obs.extend((sleeve,core,foot,bearing))
    return obs


def apply():
    """Install the visible revision once. Preserve all existing controls and their paths."""
    root=bpy.data.objects["RobotRoot"]
    revision = "P2-V3.4"
    if root.get("surface_revision")==revision:
        return sorted(ob.name for ob in bpy.context.scene.objects if ob!=root and ob.get("surface_revision")==revision)
    old=root.get("surface_revision")
    if old in ("P2-V3.1","P2-V3.2","P2-V3.3"):
        result=[ob for ob in bpy.context.scene.objects if ob!=root and ob.get("surface_revision")==old]
        for sg in (-1,1):
            sleeve=part("Helical sweeper fins "+str(sg))
            install(sleeve,*roller_sleeve(sg),sleeve.data.materials[0])
            for xx in (-42.5,42.5):
                ferrule=part("Brush ferrule "+str((xx,sg)))
                ferrule_fit(ferrule,sg,xx,ferrule.data.materials[0])
    else:
        result=optics()+rollers()
    result+=fit_fascia_interfaces()
    fit_roller_supports()
    for ob in result:
        ob["surface_revision"]=revision
    root["surface_revision"]=revision
    bpy.context.view_layer.update()
    return sorted(ob.name for ob in result)
