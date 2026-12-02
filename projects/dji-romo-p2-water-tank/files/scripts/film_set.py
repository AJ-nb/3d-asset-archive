"""Editable, metre-scale residential locations for the ROMO P2 film.

Call add_film_set() after creating the scene. The return value contains the stage
collections, fixed origin empties, the wash light and the recommended AgX settings.
The function leaves the delivery engine, camera, product and exposure to the caller.
"""


def add_film_set():
    from math import pi, radians
    import bpy
    from mathutils import Vector

    scene = bpy.context.scene
    name = 'Film set | Mineral residence'
    if bpy.data.collections.get(name):
        raise ValueError('The mineral residence film set already exists in this file.')
    master = bpy.data.collections.new(name)
    scene.collection.children.link(master)

    def stage(code, title, x):
        coll = bpy.data.collections.new(f'{code} | {title}')
        master.children.link(coll)
        origin = bpy.data.objects.new(f'Set {code} | Floor origin', None)
        coll.objects.link(origin)
        origin.location = (x, 0, 0)
        origin.empty_display_type = 'PLAIN_AXES'
        origin.empty_display_size = .11
        return coll, origin

    A = stage('A', 'Gallery and docking niche', 0)
    B = stage('B', 'Floating cabinet gallery', 3)
    C = stage('C', 'Reading room threshold', 6)

    def surface(title, tone, rough, variation=.08, grain=1, grain_z=1, bump=.0, metallic=0, coat=0):
        m = bpy.data.materials.new('Residence | ' + title)
        m.diffuse_color = (*tone, 1)
        m.use_nodes = True
        nt = m.node_tree
        bs = nt.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value = (*tone, 1)
        bs.inputs['Roughness'].default_value = rough
        bs.inputs['Metallic'].default_value = metallic
        bs.inputs['Coat Weight'].default_value = coat
        bs.inputs['Coat Roughness'].default_value = .24
        if not variation:
            return m
        source = nt.nodes.new('ShaderNodeNewGeometry')
        mapping = nt.nodes.new('ShaderNodeVectorMath')
        mapping.operation = 'MULTIPLY'
        mapping.inputs[1].default_value = (grain, 1, grain_z)
        nt.links.new(source.outputs['Position'], mapping.inputs[0])
        large = nt.nodes.new('ShaderNodeTexNoise')
        large.label = 'Natural variation, measured in metres'
        large.inputs['Scale'].default_value = 4.6
        large.inputs['Detail'].default_value = 3.1
        large.inputs['Roughness'].default_value = .57
        nt.links.new(mapping.outputs[0], large.inputs['Vector'])
        colors = nt.nodes.new('ShaderNodeValToRGB')
        colors.color_ramp.elements[0].position = .23
        colors.color_ramp.elements[0].color = (*(v*(1-variation) for v in tone), 1)
        colors.color_ramp.elements[1].position = .78
        colors.color_ramp.elements[1].color = (*(v*(1+variation) for v in tone), 1)
        nt.links.new(large.outputs['Fac'], colors.inputs[0])
        nt.links.new(colors.outputs[0], bs.inputs['Base Color'])
        if bump:
            fine = nt.nodes.new('ShaderNodeTexNoise')
            fine.inputs['Scale'].default_value = 590
            fine.inputs['Detail'].default_value = 2
            nt.links.new(mapping.outputs[0], fine.inputs['Vector'])
            micro = nt.nodes.new('ShaderNodeBump')
            micro.inputs['Strength'].default_value = .17
            micro.inputs['Distance'].default_value = bump
            nt.links.new(fine.outputs['Fac'], micro.inputs['Height'])
            nt.links.new(micro.outputs[0], bs.inputs['Normal'])
        return m

    pearl = surface('Honed shell limestone', (.275,.251,.209), .35, .105, 1.1, 1.3, .00024, coat=.1)
    gray = surface('Sealed warm-gray kitchen stone', (.244,.231,.205), .265, .092, 1.13, 1.8, .00017, coat=.18)
    sand = surface('Cut warm sandstone', (.21,.164,.117), .48, .14, 1.5, 5.5, .00042)
    teal = surface('Blue-green mineral plaster', (.032,.063,.064), .73, .16, 1.8, .8, .00044)
    deep = surface('Recessed petrol plaster', (.023,.046,.048), .75, .08, 1.2, .7, .00025)
    oak = surface('Smoked satin oak', (.126,.079,.046), .43, .26, 3.5, 17, .00020, coat=.10)
    timber = surface('Pale-oak cabinet grain', (.232,.178,.118), .42, .15, 7, 20, .00016, coat=.10)
    bronze = surface('Blackened bronze', (.052,.048,.038), .34, 0, metallic=.68)
    gold = surface('Brushed antique brass', (.172,.112,.05), .39, 0, metallic=.65)
    ash = surface('Shadow reveal', (.017,.021,.020), .55, 0)
    line = surface('Indirect cove diffuser', (.49,.341,.166), .45, 0)
    principled = line.node_tree.nodes.get('Principled BSDF')
    principled.inputs['Emission Color'].default_value = (1,.65,.29,1)
    principled.inputs['Emission Strength'].default_value = .44

    def obj(host, title, data, xyz=(0,0,0)):
        coll, origin = host
        o = bpy.data.objects.new(f'{origin.name[4]} | {title}', data)
        coll.objects.link(o)
        o.parent = origin
        o.location = xyz
        return o

    def box(host, title, xyz, size, mat, bevel=0):
        x,y,z = (s*.5 for s in size)
        verts = [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
        faces = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        mesh = bpy.data.meshes.new(title)
        mesh.from_pydata(verts, [], faces)
        mesh.materials.append(mat)
        o = obj(host, title, mesh, xyz)
        if bevel:
            b = o.modifiers.new('Eased solid edge', 'BEVEL')
            b.width = min(bevel, min(size)*.48)
            b.segments = 3
            o.modifiers.new('Face weighted normals', 'WEIGHTED_NORMAL')
        return o

    def area(host, title, xyz, target, watts, sides, color, spread=155):
        l = bpy.data.lights.new(f'{host[1].name[4]} | {title}', 'AREA')
        l.shape = 'RECTANGLE'
        l.size, l.size_y = sides
        l.energy = watts
        l.spread = radians(spread)
        l.color = color
        o = obj(host, title, l, xyz)
        o.rotation_euler = (Vector(target)-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
        return o

    def common_floor(host, mat):
        # The top, including beneath the robot and tea marks, is exactly z=0.
        return box(host,'Continuous honed stone floor',(0,.14,-.026),(2.999,5.9,.052),mat)

    common_floor(A, pearl)
    common_floor(B, gray)
    common_floor(C, pearl)

    # A full-height segmented back wall has a physical, thinner inset plane;
    # both its returns and a concealed warm wash remain editable in close-ups.
    box(A,'Main blue-green plaster wall',(-.554,-.977,1.46),(1.892,.115,2.92),teal,.004)
    box(A,'Tall niche rear plane',(.514,-1.111,1.46),(.264,.082,2.92),deep,.002)
    box(A,'Niche left return',(.397,-.992,1.46),(.016,.151,2.92),sand,.002)
    box(A,'Niche right return',(.642,-.992,1.46),(.022,.151,2.92),oak,.002)
    box(A,'Concealed linear cove diffuser',(.628,-1.053,1.35),(.003,.016,2.62),line,.001)
    box(A,'Sandstone wall beyond recess',(1.077,-.973,1.46),(.851,.112,2.92),sand,.004)
    box(A,'Lower recessed stone plinth',(-.724,-.897,.027),(1.55,.061,.054),deep,.003)
    box(A,'Stepped ledge behind product',(-1.04,-.772,.067),(.91,.185,.134),sand,.005)
    box(A,'Ledge second stone course',(-1.083,-.818,.166),(.826,.12,.065),sand,.004)
    box(A,'Smoked oak window jamb',(1.236,-.713,.83),(.028,.279,1.66),oak,.003)
    for i, y in enumerate((-.81,-.652,-.495)):
        box(A,f'Window frame upright {i+1}',(1.21,y,.73),(.031,.027,1.46),bronze,.002)
    box(A,'Window frame transom',(1.21,-.651,.62),(.031,.359,.031),bronze,.002)
    area(A,'Daylight through the tall window',(.99,-.39,.80),(.25,-.98,.24),17,(.15,.42),(1,.73,.46),86)
    area(A,'Amber niche bounce',(.622,-.998,.71),(.433,-1.059,.63),.85,(.04,1.19),(1,.67,.36),110)
    area(A,'Cool wall falloff',(-.65,-.33,.59),(-.36,-.91,.34),5.1,(.34,.46),(.53,.79,.83),110)
    area(A,'Broad daylight key',(.59,.33,.89),(0,.07,.13),22,(.52,.66),(1,.885,.73),145)
    area(A,'Cool vertical edge',(-.54,-.31,.55),(0,-.03,.18),15,(.14,.61),(.66,.84,1),130)
    area(A,'Glass roof contour',(.26,-.48,.69),(0,-.03,.26),8.5,(.11,.54),(.82,.94,1),130)
    area(A,'Forward pearl bounce',(-.35,.86,.34),(0,.04,.115),6.0,(.43,.46),(.90,.96,1),145)
    area(A,'Front sensor glint',(.17,.62,.195),(0,.22,.07),1.3,(.26,.047),(1,.89,.75),130)
    wash = area(A,'Timed wash-deck grazing light',(.139,.126,.079),(-.043,-.104,.016),0,(.080,.021),(.73,.92,1),96)
    for frame,value in ((330,0),(331,.59),(360,.59),(361,0)):
        wash.data.energy = value
        wash.data.keyframe_insert(data_path='energy',frame=frame)
    for layer in wash.data.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = 'CONSTANT'

    # B: the cabinet lip starts at x=.245; the 185–235 mm tea strip is exposed.
    # The bottom has a 153 mm shadow gap, including under the eased face edge.
    box(B,'Cabinet warm shadow backing',(.664,.12,.464),(.820,2.50,.620),oak,.004)
    for i,y in enumerate((-.797,-.183,.431,1.045)):
        box(B,f'Floating pale oak door {i+1}',(.256,y,.464),(.022,.611,.610),timber,.0027)
    box(B,'Recessed bronze toe rail',(.391,.12,.134),(.042,2.43,.026),bronze,.003)
    box(B,'Dark kick recess set back from working edge',(.723,.12,.065),(.54,2.42,.130),ash,.003)
    box(B,'Honed backsplash and wall',(1.258,.10,1.27),(.13,2.76,2.54),teal,.002)
    box(B,'Cabinet sandstone top',(.667,.12,.790),(.823,2.50,.035),sand,.004)
    box(B,'Architectural far wall',(0,-1.99,1.4),(3.00,.12,2.8),teal,.004)
    area(B,'Soft daylight left',(-.43,.24,.81),(.105,.06,.03),19,(.55,.8),(1,.885,.74),145)
    area(B,'Wet floor edge ribbon',(.45,-.57,.255),(.14,.08,.009),4.4,(.065,.47),(.74,.89,1),128)
    area(B,'Cabinet grain rake',(-.18,-.83,.47),(.25,-.19,.31),4.2,(.34,.30),(1,.74,.48),110)
    area(B,'Front window fill',(-.25,.96,.28),(0,.06,.09),4.9,(.45,.30),(.83,.94,1),143)

    # C: furniture stands entirely outside the central +/- 0.48 metre lane.
    box(C,'Reading room plaster wall',(0,-1.54,1.36),(3,.12,2.72),teal,.004)
    box(C,'Oak wall return',(.879,-1.46,1.36),(.85,.061,2.72),oak,.004)
    box(C,'Shadow line below the wall',(-.5,-1.465,.032),(1.97,.033,.064),deep,.003)
    box(C,'Travertine shelf top',(.870,-.75,.464),(.57,.54,.045),sand,.013)
    box(C,'Offset warm oak table blade',(.665,-.757,.226),(.095,.455,.452),oak,.012)
    box(C,'Dark bronze table blade',(.986,-.735,.226),(.031,.435,.452),bronze,.005)
    box(C,'Brass joint under stone',(.865,-.75,.437),(.43,.42,.009),gold,.003)
    box(C,'Deep window jamb outside travel lane',(-1.15,-1.39,1.1),(.052,.135,2.2),sand,.004)
    area(C,'Daylight key',( .47,.35,.75),(0,.04,.085),19,(.48,.67),(1,.87,.72),144)
    area(C,'Twin optics pearl strip',(-.31,.76,.26),(0,.1,.068),3.2,(.39,.072),(.76,.91,1),138)
    area(C,'Floor grazing rim',(-.52,-.37,.46),(0,.08,.055),9.7,(.13,.53),(.70,.86,1),135)
    area(C,'Reading room window spill',(.83,-.47,.71),(.37,-1.43,.36),8.2,(.30,.61),(1,.74,.48),100)

    world = bpy.data.worlds.new('Residence | Overcast ambient fill')
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (.65,.74,.78,1)
    bg.inputs['Strength'].default_value = .145
    scene.world = world
    # The caller's frame can be a subframe (e.g. during shutter sampling).
    scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
    return {'master':master,'A':A[0],'B':B[0],'C':C[0],
            'roots':(A[1],B[1],C[1]),'wash_light':wash,'world':world,
            'view_transform':'AgX','look':'AgX - Medium High Contrast','exposure':-.48}
