"""Construct the Chinese ROMO P2 removable-water-tank station in metres.

The separate, rigid assembly controls take Blender-standard metre/radian values.
Dimensions of the outer envelope are specified by DJI. All interior layouts,
surface finishes, internal thicknesses and reconstructed travel are visual estimates.
"""
import bpy
import math
from mathutils import Vector


def st_build_station():
    if bpy.data.objects.get('StationRoot'):
        raise RuntimeError('StationRoot already exists in this scene.')
    st_collection = bpy.data.collections.new('ST | CRB2P water-tank station')
    bpy.context.scene.collection.children.link(st_collection)
    st_positions = {}

    def link(obj, xyz, parent):
        st_collection.objects.link(obj)
        obj.parent = parent
        origin = st_positions.get(parent, Vector((0, 0, 0)))
        obj.location = (Vector(xyz) - origin) * .001
        st_positions[obj] = Vector(xyz)
        return obj

    def ctrl(name, xyz=(0, 0, 0), parent=None):
        obj = link(bpy.data.objects.new(name, None), xyz, parent)
        obj.empty_display_type = 'PLAIN_AXES'
        obj.empty_display_size = .022
        return obj

    root = ctrl('StationRoot')
    root['product'] = 'DJI ROMO P2 / CRB2P / removable water tanks'
    root['manufacturer_envelope_mm'] = [425.0, 453.0, 440.0]
    root['robot_docked_origin_m'] = [0.0, .026, .012]
    root['front_direction'] = '+Y; floor at Z=0'
    root['reference'] = 'DJI ROMO P2 China water tank; user manual pp.8-9,32; P2 press pack 3531544,3531474'
    structure = ctrl('ST_Chassis', parent=root)
    mechanics = ctrl('ST_UpperPlant', parent=root)
    docking = ctrl('ST_DockingBay', parent=root)
    optics = ctrl('ST_CrownGlazing', parent=root)
    back = ctrl('ST_RearServices', parent=root)
    front = ctrl('ST_FrontServiceCover', (0,146,300), root)
    front['motion'] = 'Reconstructed top hinge. Positive local X swings lower edge outward.'

    def mat(name, rgb, roughness=.34, metal=0, clear=0, alpha=1, emission=0):
        material = bpy.data.materials.new('ST | '+name)
        material.use_nodes = True
        material.diffuse_color = (*rgb, alpha)
        bs = material.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value = (*rgb,1)
        bs.inputs['Roughness'].default_value = roughness
        bs.inputs['Metallic'].default_value = metal
        bs.inputs['IOR'].default_value = 1.48
        if clear:
            bs.inputs['Transmission Weight'].default_value = .8+.18*clear
            bs.inputs['Coat Weight'].default_value = .55
            bs.inputs['Coat Roughness'].default_value = .075
        if alpha < 1:
            # Transparent surface mix keeps the mechanism readable in both render engines.
            nt=material.node_tree
            trans=nt.nodes.new('ShaderNodeBsdfTransparent')
            mix=nt.nodes.new('ShaderNodeMixShader')
            fres=nt.nodes.new('ShaderNodeFresnel'); fres.inputs['IOR'].default_value=1.46
            fac=nt.nodes.new('ShaderNodeMath'); fac.operation='MULTIPLY_ADD'
            fac.inputs[1].default_value=(1-alpha)*.74; fac.inputs[2].default_value=alpha
            nt.links.new(fres.outputs[0],fac.inputs[0]); nt.links.new(fac.outputs[0],mix.inputs[0])
            nt.links.new(trans.outputs[0],mix.inputs[1]); nt.links.new(bs.outputs[0],mix.inputs[2])
            nt.links.new(mix.outputs[0],nt.nodes.get('Material Output').inputs['Surface'])
            if hasattr(material,'surface_render_method'):
                material.surface_render_method='DITHERED'
        if emission:
            bs.inputs['Emission Color'].default_value = (*rgb,1)
            bs.inputs['Emission Strength'].default_value = emission
        return material

    white=mat('warm white moulded housing',(.81,.84,.855),.30)
    satin=mat('cloud grey structural polymer',(.57,.61,.625),.36)
    pearl=mat('porcelain satin trim',(.9,.915,.93),.255)
    bone=mat('service compartment ivory',(.80,.815,.79),.43)
    gray=mat('vent silver polymer',(.42,.46,.485),.365)
    dark=mat('deep graphite gasket',(.028,.036,.042),.48)
    slot=mat('vent and port shadow',(.012,.018,.021),.61)
    steel=mat('brushed nickel',(.53,.57,.58),.265,.8)
    bright=mat('stainless contacts',(.78,.80,.815),.21,.88)
    clear=mat('polished optical cover',(.84,.93,.98),.085,.03,.40,.135)
    edge=mat('moulded glass edge',(.50,.64,.72),.14,.14,.32,.62)
    tank=mat('clear tank walls',(.72,.84,.89),.16,.015,.3,.13)
    smoke=mat('smoke crown and tank rims',(.42,.51,.56),.17,.12,.31,.33)
    water=mat('clean tank fluid',(.66,.82,.86),.10,.02,.50,.14)
    light=mat('status white diffuser',(.86,.96,1.0),.19,.0,0,1,.45)
    print_grey=mat('product silk screen',(.17,.19,.21),.39)
    marking=mat('cartridge orange key',(.86,.36,.16),.39)
    bag=mat('fine ivory nonwoven dust bag',(.79,.80,.775),.78)
    nt=bag.node_tree
    tex=nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=245
    bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=.18
    bump.inputs['Distance'].default_value=.00032
    nt.links.new(tex.outputs['Fac'],bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'],nt.nodes.get('Principled BSDF').inputs['Normal'])

    def mesh(name, verts, faces, material, parent, origin=(0,0,0), smooth=False, bevel=0):
        o=Vector(origin)
        me=bpy.data.meshes.new('ST '+name)
        used={i for face in faces for i in face}
        if len(used)!=len(verts):
            indices=sorted(used)
            remap={old:new for new,old in enumerate(indices)}
            verts=[verts[i] for i in indices]
            faces=[tuple(remap[i] for i in face) for face in faces]
        me.from_pydata([tuple((Vector(p)-o)*.001) for p in verts],[],faces)
        me.update()
        ob=link(bpy.data.objects.new('ST_'+name,me),origin,parent)
        me.materials.append(material)
        if smooth:
            for p in me.polygons: p.use_smooth=True
        if bevel:
            bm=ob.modifiers.new('Tooling fillet','BEVEL'); bm.width=bevel*.001; bm.segments=3
            bm.harden_normals=True
            nm=ob.modifiers.new('Area-weighted highlights','WEIGHTED_NORMAL'); nm.keep_sharp=True
        return ob

    def shell(name, verts, faces, material, parent, thickness=1.1):
        ob=mesh(name,verts,faces,material,parent,smooth=True)
        mod=ob.modifiers.new('Mould wall','SOLIDIFY'); mod.thickness=thickness*.001; mod.offset=-1
        return ob

    def box(name, xyz, size, material, parent, radius=2):
        x,y,z=xyz; dx,dy,dz=(v/2 for v in size)
        vs=[(x+a*dx,y+b*dy,z+c*dz) for c in (-1,1) for b in (-1,1) for a in (-1,1)]
        fs=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]
        return mesh(name,vs,fs,material,parent,xyz,bevel=min(radius,.46*min(size)))

    def path(name, points, radius, material, parent, cyclic=False):
        cu=bpy.data.curves.new('ST '+name,'CURVE'); cu.dimensions='3D'
        cu.resolution_u=2; cu.bevel_depth=radius*.001; cu.bevel_resolution=2
        spl=cu.splines.new('POLY'); spl.points.add(len(points)-1)
        for p,co in zip(spl.points,points): p.co=(*[v*.001 for v in co],1)
        spl.use_cyclic_u=cyclic; cu.materials.append(material)
        return link(bpy.data.objects.new('ST_'+name,cu),(0,0,0),parent)

    def paths(name, lines, radius, material, parent):
        cu=bpy.data.curves.new('ST '+name,'CURVE'); cu.dimensions='3D'; cu.resolution_u=1
        cu.bevel_depth=radius*.001; cu.bevel_resolution=1
        for line in lines:
            spl=cu.splines.new('POLY'); spl.points.add(len(line)-1)
            for p,co in zip(spl.points,line): p.co=(*[v*.001 for v in co],1)
        cu.materials.append(material)
        return link(bpy.data.objects.new('ST_'+name,cu),(0,0,0),parent)

    def rect(cx,cy,width,height,rad,n=10):
        w=width/2; h=height/2; r=min(rad,w-.01,h-.01)
        pts=[]
        for x,y,a in ((w-r,h-r,0),(-w+r,h-r,90),(-w+r,-h+r,180),(w-r,-h+r,270)):
            for j in range(n+1):
                t=math.radians(a+j*90/n)
                pts.append((cx+x+r*math.cos(t),cy+y+r*math.sin(t)))
        return pts

    def loft(name,rings,material,parent,closed=True,smooth=True,bevel=0):
        n=len(rings[0]); vs=[p for ring in rings for p in ring]; fs=[]
        for j in range(len(rings)-1):
            for i in range(n):
                a=j*n+i; b=j*n+(i+1)%n
                fs.append((a,b,b+n,a+n))
        if closed:
            fs.extend([tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))])
        ob=mesh(name,vs,fs,material,parent,smooth=smooth,bevel=bevel)
        if closed and smooth:
            ob.data.polygons[-1].use_smooth=False; ob.data.polygons[-2].use_smooth=False
        return ob

    def plate(name,xyz,size,rad,material,parent,bevel=.6):
        x,y,z=xyz; w,d,h=size
        return loft(name,[[(a,b,k) for a,b in rect(x,y,w,d,rad)] for k in (z-h/2,z+h/2)],
                    material,parent,bevel=bevel)

    def disk(name,center,radius,depth,axis,material,parent,segments=48):
        x,y,z=center
        if axis=='Y':
            rings=[[(x+radius*math.cos(a),y+d,z-radius*math.sin(a)) for a in (2*math.pi*j/segments for j in range(segments))] for d in (-depth/2,depth/2)]
        elif axis=='Z':
            rings=[[(x+radius*math.cos(a),y+radius*math.sin(a),z+d) for a in (2*math.pi*j/segments for j in range(segments))] for d in (-depth/2,depth/2)]
        else:
            rings=[[(x+d,y+radius*math.cos(a),z+radius*math.sin(a)) for a in (2*math.pi*j/segments for j in range(segments))] for d in (-depth/2,depth/2)]
        return loft(name,rings,material,parent,bevel=min(.38,depth*.12))

    def lettering(name,body,xyz,size,material,parent,angle=0):
        cu=bpy.data.curves.new('ST '+name,'FONT'); cu.body=body; cu.size=size*.001
        cu.align_x='CENTER'; cu.align_y='CENTER'; cu.space_character=1.06
        cu.materials.append(material)
        obj=link(bpy.data.objects.new('ST_'+name,cu),xyz,parent)
        obj.rotation_euler=(math.radians(90+angle),0,math.pi)
        return obj

    def interp(value,points):
        if value<=points[0][0]: return points[0][1]
        for (a,b),(c,d) in zip(points,points[1:]):
            if value<=c: return b+(d-b)*(value-a)/(c-a)
        return points[-1][1]

    # Plinth and its tapered entry ramp have independent ground and wheel-contact surfaces.
    outline=rect(0,0,425,453,69,18)
    def ramp_z(y):
        return interp(y,[(-226.5,8),(-151,10),(-70,11),(157,11.7),(202,6),(226.5,2)])
    loft('Plinth • recessed foot', [[(x*.977,y*.979,k) for x,y in outline] for k in (0,3.1)],dark,structure)
    loft('Plinth • lower boundary', [[(x*.996,y*.998,1.7) for x,y in outline],[(x,y,3.05) for x,y in outline]],satin,structure)
    # Use longitudinal strips so that the crowned landing and its approach render as true surfaces.
    ys=[-226.5,-224,-220,-212,-201,-188,-174,-158,-145,-139,-110,-60,-10,8,45,100,140,157,175,190,202,211,218,223,226.5]
    def base_half(y):
        r=69; straight=226.5-r
        return 212.5 if abs(y)<=straight else 212.5-r+math.sqrt(max(0,r*r-(abs(y)-straight)**2))
    vs=[]; fs=[]; nx=6
    for y in ys:
        hw=base_half(y)
        # Dividing the landing at X=±151 and Y=-139/+8 makes a true wash-tray opening.
        inset=min(hw-1,151)
        for x in [-hw,-(hw+inset)/2,-inset,0,inset,(hw+inset)/2,hw]:
            vs.append((x,y,ramp_z(y)))
    for i in range(len(ys)-1):
        for j in range(nx):
            if -139<=ys[i]<8 and j in (2,3): continue
            a=i*(nx+1)+j; fs.append((a,a+1,a+nx+2,a+nx+1))
    shell('Plinth • wheel ramp',vs,fs,pearl,structure,1.4)
    rails=[]
    for s in (-1,1):
        for y in range(55,215,5):
            hw=base_half(y)
            rails.append([(s*x,y,ramp_z(y)+.18) for x in (109,min(hw-15,158))])
    paths('Wheel-track traction flutes',rails,.48,satin,docking)

    # Front glazing rises from each side cheek into a low, wide arch over the robot.
    # Its top, shoulder and vent field remain independently visible beneath the optical cover.
    width_profile=[(9,207),(42,210),(120,211.4),(205,210),(285,204),(340,198),(378,189),(402,179),(416,165),(427,147),(435,123),(439,93),(440,58)]
    front_profile=[(9,169),(75,171),(140,166),(175,163),(240,154),(293,143),(330,132),(365,115),(392,96),(411,75),(425,54),(434,30),(440,-6)]
    back_profile=[(9,-201),(38,-222),(80,-225),(200,-226),(320,-222),(382,-215),(411,-205),(428,-192),(440,-169)]
    def hw(z): return interp(z,width_profile)
    def fy(x,z):
        return interp(z,front_profile)-19*(min(abs(x)/max(hw(z),1),1)**4)
    def ceiling(x):
        t=abs(x)/212
        return interp(t,[(0,153),(.3,152),(.55,149),(.70,143),(.79,134),(.86,120),(.91,97),(.95,65),(.98,28),(1,10)])
    def crown(x):
        ax=abs(x)
        return interp(ax,[(w,z) for z,w in reversed(width_profile[3:])]) if ax<210 else 175
    def front_patch(name,xs,lower,upper,steps,parent):
        vs=[];fs=[]
        for x in xs:
            bottom=lower(x); top=upper(x)
            for j in range(steps+1):
                z=bottom+(top-bottom)*j/steps
                vs.append((x,fy(x,z),z))
        for i in range(len(xs)-1):
            for j in range(steps):
                a=i*(steps+1)+j; fs.append((a,a+1,a+steps+2,a+steps+1))
        return shell(name,vs,fs,clear,parent,1.3)
    def xs(a,b,steps): return [a+(b-a)*i/steps for i in range(steps+1)]
    # A single outer face with a true service hatch aperture, rather than glazing over the motion.
    x0=153
    front_patch('Optical veil lower bridge',xs(-x0,x0,36),ceiling,lambda x:170,4,optics)
    front_patch('Optical veil raised crown',xs(-x0,x0,42),lambda x:303,crown,24,optics)
    for s in (-1,1):
        front_patch('Optical veil cheek '+str(s),xs(s*153,s*209.9,17) if s>0 else xs(-209.9,-153,17),ceiling,crown,21,optics)
    edgepts=[(x,fy(x,ceiling(x))+.45,ceiling(x)) for x in xs(-209.9,209.9,100)]
    path('Arched open mouth • polished edge',edgepts,1.4,edge,optics)
    levels=[9,18,38,65,95,125,153,183,210,252,285,315,340,362,378,391,402,411,416,422,427,431,435]
    # Clear side and rear sweep. Upper rear intentionally remains open for lift-out water tanks.
    rear_rings=[]
    for z in levels:
        half=hw(z); rear=interp(z,back_profile); near=fy(half,z); r=min(44,half*.24)
        ring=[(half,near,z),(half,(near+rear+r)/2,z),(half,rear+r,z)]
        for k in range(1,13):
            a=-math.pi*k/24
            ring.append((half-r+r*math.cos(a),rear+r+r*math.sin(a),z))
        ring += [(0,rear,z),(-half+r,rear,z)]
        for k in range(1,13):
            a=-math.pi/2-math.pi*k/24
            ring.append((-half+r+r*math.cos(a),rear+r+r*math.sin(a),z))
        ring += [(-half,(near+rear+r)/2,z),(-half,near,z)]
        rear_rings.append(ring)
    n=len(rear_rings[0]); fs=[]
    for k in range(len(levels)-1):
        for j in range(n-1):
            # The rear service bulkhead is exposed through the central opening.
            if j in (14,15) and 65<=levels[k]<252: continue
            a=k*n+j; fs.append((a,a+n,a+n+1,a+1))
    shell('Wraparound smoke-clear side and rear walls',[p for ring in rear_rings for p in ring],fs,tank,optics,1.5)
    for sign in (-1,1):
        path('Mould bead side '+str(sign),[(sign*hw(z),fy(sign*hw(z),z),z) for z in levels],.8,edge,optics)
        for i,z in enumerate((50,99,151,209,270,326,374)):
            half=hw(z); y1=fy(half,z)-9; y0=interp(z,back_profile)+22
            path('Side-wall mould rib '+str(sign)+' '+str(i),[(sign*(half-4),y0,z),(sign*(half-3),y1,z)],1.0,tank,optics)
    # Inner rear casing, load-bearing side stiles and low roof leave the working passage free.
    for s in (-1,1):
        box('Bay jamb '+str(s),(s*196,2,75),(13,302,128),white,structure,5)
        box('Side structural spar '+str(s),(s*180.2,-54,207.3),(10,264,160),satin,structure,4)
        box('Tank shelf channel '+str(s),(s*170,-116,327),(12,163,174),satin,structure,5)
    box('Rear plant enclosure',(0,-190,159),(372,61,269),white,structure,13)
    box('Dock ceiling liner',(0,-7,146),(373,270,12),satin,structure,5)
    plate('Detergent cabinet lower saddle',(0,70,165),(329,127,14),15,white,structure,1.7)
    box('Pump mounting spine',(0,-22,279),(332,33,220),satin,mechanics,10)

    # Front consumption compartment: two distinct cartridge silhouettes and sewn textile dust bag.
    box('Consumable bay back',(0,33,233),(299,23,125),bone,structure,6)
    for s in (-1,1):
        box('Service jamb '+str(s),(s*150,89,233),(9,112,139),white,structure,3)
    for name,cx,w in [('Detergent',112,51),('Disinfectant',66,33)]:
        bottle=ctrl('ST_'+name+'_Cartridge',(cx,100,174),root)
        shape=[(173,.83),(176,.94),(180,1),(258,1),(269,.94),(273,.79),(280,.69)]
        rr=[[(x,y,z) for x,y in rect(cx,97,w*f,76*f,min(6,w*f/4))] for z,f in shape]
        loft(name+' blow moulded bottle',rr,white,bottle)
        plate(name+' neck',(cx,89,282),(w*.62,39,6),4,satin,bottle)
        disk(name+' refill cap',(cx,91,288),min(11,w*.3),6,'Z',pearl,bottle)
        for k in range(4):
            # Front-cartridge diagonal moulded grips run from lower left to upper right.
            a=cx-w*.34; z=187+k*12; b=cx+w*.34
            path(name+' diagonal grip '+str(k),[(a,135.3,z+15),(b,135.3,z)],1.4,satin,bottle)
        box(name+' key',(cx+6,133.0,265),(6,1.8,2.8),marking,bottle,.5)
        lettering(name+' silkscreen',name.upper(),(cx,135.9,258),2.45,print_grey,bottle)
    bagroot=ctrl('ST_DustBag_Remove',(-57,91,179),root)
    bagrings=[]
    for zi,w,d in [(173,155,60),(180,166,66),(195,170,70),(221,168,71),(251,169,72),(273,166,65),(280,160,55)]:
        ring=[]
        for x,y in rect(-44,97,w,d,9,16):
            if y>112: y+=1.6*math.sin((x+31)*.22)*(.3+.7*math.sin(math.pi*(zi-170)/115))
            ring.append((x,y,zi))
        bagrings.append(ring)
    loft('Pleated porous dust bag body',bagrings,bag,bagroot)
    for off in (-2.0,2.0):
        path('Dust bag welded centre seam '+str(off),[(-50+off,134.6,176),(-49+off,134.9,225),(-50+off,132.7,272)],.65,bone,bagroot)
    box('Dust bag slide rail',(-44,92,280),(163,59,4),white,bagroot,1.6)
    # Upper round blower in the viewer's left and the sculpted white motor shroud at right.
    disk('Blower outer volute',(85,49,353),45.5,82,'Y',white,mechanics,80)
    disk('Blower front flange',(85,91,353),47,4,'Y',satin,mechanics,80)
    disk('Blower rounded cover',(85,94,353),43.5,5,'Y',pearl,mechanics,80)
    for j in range(3):
        t=2*math.pi*(j+.12)/3
        disk('Volute fastener '+str(j),(85+44*math.cos(t),96.5,353+44*math.sin(t)),1.35,1.1,'Y',steel,mechanics,16)
    box('Blower grille backing',(85,99,340),(42,4,48),slot,mechanics,7)
    # True open perforations, each square-cell perimeter joins the next in the grille plane.
    def perforated(name,cx,y,cz,cols,rows,pitch,r,material,parent,mask=None):
        verts=[]; faces=[]
        for j in range(rows):
            for i in range(cols):
                a=(i-(cols-1)/2)*pitch; b=(j-(rows-1)/2)*pitch
                if mask and not mask(a,b): continue
                start=len(verts)
                for k in range(12):
                    angle=k*math.pi/6
                    co=math.cos(angle); si=math.sin(angle)
                    outer=pitch/(2*max(abs(co),abs(si)))
                    verts += [(cx+a+co*outer,y,cz+b+si*outer),(cx+a+r*co,y,cz+b+r*si)]
                for k in range(12):
                    n=(k+1)%12; faces.append((start+2*k,start+2*k+1,start+2*n+1,start+2*n))
        # Adjacent cells share the straight boundary where the punched sheet continues.
        unique=[]; lookup={}; remap=[]
        for co in verts:
            key=tuple(round(v,6) for v in co)
            if key not in lookup:
                lookup[key]=len(unique); unique.append(co)
            remap.append(lookup[key])
        return mesh(name,unique,[tuple(remap[i] for i in face) for face in faces],material,parent)
    perforated('Volute perforated grille',85,101.15,340,17,21,2.36,.80,white,mechanics,lambda x,z: (x/21)**2+(z/31)**2<1.13)
    # Stepped front profile of the taller second white upper assembly.
    housing=[]
    for z,w,d,r,cx,cy in [(302,137,76,13,-62,55),(308,153,87,17,-59,53),(329,157,94,17,-57,52),(364,158,95,18,-56,48),(376,153,89,17,-55,44),(382,140,81,17,-55,37),(385,115,76,14,-61,30),(405,108,63,13,-63,21),(411,95,55,12,-65,19)]:
        housing.append([(x,y,z) for x,y in rect(cx,cy,w,d,r)])
    loft('Stepped compressor cowl',housing,white,mechanics)
    lettering('Raised ROMO wordmark','ROMO',(-62,66.7,396),15,print_grey,mechanics,19)
    disk('Pump right port',(-144,43,332),15.0,18,'X',satin,mechanics)
    box('Cowl vent rounded face',(-58,100,324),(90,10,40),satin,mechanics,5)
    box('Cowl vent dark socket',(-58,105.1,324),(79,1.4,31),gray,mechanics,.65)
    slots=[]
    for j in range(-6,9):
        k=j*7; a=max(-36,k-10); b=min(36,k+10)
        if b>a: slots.append([(-58+a,106.2,324+a-k),(-58+b,106.2,324+b-k)])
    paths('Diagonal motor grille vanes',slots,1.82,white,mechanics)
    for x in (-125,12):
        for z in (317,369):
            disk('Cowl fastener '+str(x)+' '+str(z),(x,80,z),2.2,1.6,'Y',steel,mechanics,16)
    for x in (-164,157):
        box('Pump lower mount '+str(x),(x,46,246),(26,89,44),white,mechanics,6)
        box('Pump socket '+str(x),(x,90,245),(18,4,25),satin,mechanics,1.6)
    for s in (-1,1):
        for i in range(3):
            plate('Plant mounting lug '+str(s)+' '+str(i),(s*(146+i*5),-3,347-i*28),(19,36+i*22,7),2.3,white,mechanics)

    # Detachable clear service panel with two glazing beads, gasket, hinges and a centre thumb-tab.
    def door_y(z): return interp(z,front_profile)+5.5
    def door_ring(w,h,r,delta,parent=front):
        return [(x,door_y(z)+delta,z) for x,z in rect(0,236.5,w,h,r,14)]
    dr=door_ring(303,129,16,0)
    ob=mesh('Service lens',dr,[tuple(range(len(dr)))],clear,front)
    m=ob.modifiers.new('Lens wall','SOLIDIFY'); m.thickness=.0018
    for title,w,h,r,depth,rad,material in [
            ('Service outer polished lip',309,135,17,1.2,2.35,edge),
            ('Service moulded bead',301,126,14,3.5,1.45,clear),
            ('Service window gasket',291,116,12,-1.3,1.55,satin),
            ('Service inner refracting edge',285,111,11,0,.80,edge)]:
        path(title,door_ring(w,h,r,depth),rad,material,front,True)
    for x in (-91,91):
        disk('Service hinge barrel '+str(x),(x,146,300),4.1,24,'X',edge,front)
        box('Service hinge seat '+str(x),(x,144,298),(27,9,5),steel,structure,1)
    box('Clear access lower latch',(0,169,163),(83,12,9),edge,front,3)
    box('Release actuator graphite inlay',(0,175,163.6),(58,2.8,7),gray,front,1.3)
    # Twin rear tank assemblies. Their rear corner radius and sloping outer crown are intrinsic to each lid.
    def tank_roof(x,y):
        return crown(x)-1.75-3.1*((y+113)/105)**2
    for name,side,level in [('Dirty',1,288),('Clean',-1,332)]:
        cx=side*84.5
        tr=ctrl('ST_Tank'+name+'_Lift',(cx,-112,245),root)
        tr['motion']='Translate local +Z to remove; fitted photographic approximation.'
        lid=ctrl('ST_Tank'+name+'_Lid',(cx,-24,433),tr)
        lid['motion']='Negative local X raises the rear portion; open after the tank is lifted out.'
        handle=ctrl('ST_Tank'+name+'_Handle',(cx,-104,431),lid)
        handle['motion']='Lift-out folding bail; positive local X angle.'
        latch=ctrl('ST_Tank'+name+'_Latch',(cx,-193,427),lid)
        rr=[]
        for z,w,d in [(192,129,129),(201,142,145),(232,148,150),(315,154,156),(401,160,164),(425,160,166)]:
            rr.append([(x,y,min(z,tank_roof(x,y)-8)) for x,y in rect(cx,-113,w,d,16)])
        ob=loft(name+' tank clear shell',rr,tank,tr,False)
        m=ob.modifiers.new('Reservoir wall','SOLIDIFY'); m.thickness=.0016
        plate(name+' tank welded floor',(cx,-113,193),(130,130,3),14,tank,tr)
        rim=[(x,y,tank_roof(x,y)-9) for x,y in rect(cx,-110,164,177,17)]
        path(name+' tank rim',rim,1.6,edge,tr,True)
        # Inner water is a separate visual volume; the level is a staging choice.
        if name=='Clean':
            water_r=[[(x,y,z) for x,y in rect(cx,-113,w,d,14)] for z,w,d in [(198,126,123),(level,151,150)]]
            loft(name+' tank water level',water_r,water,tr)
            path('Clean pickup tube',[(cx-33,-83,414),(cx-34,-81,372),(cx-31,-78,300),(cx-24,-69,219)],3.5,edge,tr)
            disk('Clean foot valve',(cx-24,-69,216),7,6,'Z',satin,tr)
        else:
            disk('Waste float boss',(cx-38,-72,383),13,49,'Z',pearl,tr)
            disk('Waste float collar',(cx-38,-72,403),16,6,'Z',gray,tr)
            plate('Dirty tank filter cage',(cx+20,-96,207),(47,43,27),4,satin,tr,.9)
        toppts=rect(cx,-112,165,187,22,16)
        path(name+' lid perimeter gasket',[(x,y,tank_roof(x,y)-2.1) for x,y in toppts],.98,gray,lid,True)
        vv=[];ff=[]; ux=22
        for j in range(33):
            dy=-93.5+187*j/32
            width=82.5 if abs(dy)<=71.5 else 60.5+math.sqrt(max(0,22**2-(abs(dy)-71.5)**2))
            for k in range(ux+1):
                x=cx+width*(2*k/ux-1); y=-112+dy
                vv.append((x,y,tank_roof(x,y)))
        for j in range(32):
            for k in range(ux):
                a=j*(ux+1)+k;ff.append((a,a+1,a+ux+2,a+ux+1))
        shell(name+' smoked top lid',vv,ff,smoke,lid,1.5)
        path(name+' crown polished perimeter',[(x,y,tank_roof(x,y)+.25) for x,y in toppts],.70,edge,lid,True)
        # Fold-flat handle common cross bar and two swept side arms. A low profile matches the top photograph.
        hp=[(cx-45,-104),(cx-45,-134),(cx-42,-146),(cx-35,-151),(cx+35,-151),(cx+42,-146),(cx+45,-134),(cx+45,-104)]
        path(name+' carry handle',[(x,y,tank_roof(x,y)+.05) for x,y in hp],1.5,smoke,handle)
        for s in (-1,1):
            disk(name+' handle pin '+str(s),(cx+s*45,-104,tank_roof(cx+s*45,-104)-.5),2.2,5,'X',gray,handle)
            hinge_x=cx+s*50
            disk(name+' lid hinge '+str(s),(hinge_x,-26,tank_roof(hinge_x,-26)-2.4),3.3,19,'X',edge,lid)
        plate(name+' rear latch',(cx,-190,tank_roof(cx,-190)+.05),(29,8,1.3),3,pearl,latch,.4)
        for y in (-181,-54):
            for s in (-1,1):
                path(name+' tank support flute '+str(y)+' '+str(s),[(cx+s*67,y,210),(cx+s*74,y,311),(cx+s*77,y,414)],.65,edge,tr)

    # Status button is set close to the highest edge of the forward optical hood.
    plate('Start key bezel',(0,-2,438.1),(19,9,2.0),3,satin,optics,.6)
    plate('White status light',(0,-2,439.45),(12,3.2,1.1),1.5,light,optics,.2)
    # Coupling plate aligns to the robot's tail. Contacts project forward into the recess.
    box('Rear coupling panel',(0,-159,66),(340,13,96),white,docking,6)
    box('Dust transfer seal',(0,-153.6,61),(64,8,48),dark,docking,3.8)
    box('Dust transfer flap',(0,-150.1,61),(50,1.4,37),satin,docking,.65)
    for s in (-1,1):
        socket=box('Contact socket '+str(s),(s*65,-150.7,60),(34,22,24),gray,docking,4)
        socket.rotation_euler.z=s*.36
        pad=box('Contact polymer boss '+str(s),(s*62,-141.1,60),(26,3.5,15),dark,docking,1.6)
        pad.rotation_euler.z=s*.36
        forename='Spring contact '+str(s)
        electrode=box(forename,(s*61,-138.50,60),(10.5,1.8,6.5),bright,docking,.55)
        electrode.rotation_euler.z=s*.36
        disk('Alignment spigot '+str(s),(s*49,-149.5,57),3.4,10,'Y',satin,docking)
    disk('Onboard water supply port',(-47,-150,46),5,6,'Y',dark,docking)
    disk('Water port central valve',(-47,-146.7,46),2.4,1,'Y',steel,docking)
    box('Waste valve shutter',(0,-151,32),(42,6,12),satin,docking,1.8)
    # DJI's forward wash-deck view shows a common shallow moulding: raised wipe sectors,
    # branched gutters, four banks of conical scrub nubs and one rear-facing collector.
    wash=ctrl('ST_WashTray_Remove',(0,-63,9),docking)
    box('Wash tray recessed collector',(0,-65.5,3.6),(303,148,2.3),satin,wash,.8)
    def segment_distance(x,y,a,b,c,d):
        dx=c-a;dy=d-b;u=max(0,min(1,((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy)))
        return math.hypot(x-a-u*dx,y-b-u*dy)
    def deck_height(x,y):
        ax=abs(x)
        central=segment_distance(ax,y,0,-123,0,-3)
        diagonal=segment_distance(ax,y,13,-113,113,0)
        curve=abs(math.hypot(ax-77,(y+66)*.97)-61.5)
        if ax<37 or y>0: curve+=16
        gap=min(central/7,diagonal/6.2,curve/5.3)
        u=max(0,min(1,(gap-.30)/1.05));u=u*u*(3-2*u)
        return 5.3+u*(3.65+.5*(y+135)/140)
    vs=[];fs=[];nx=96;ny=52
    for j in range(ny+1):
        y=-139.2+147.6*j/ny
        dy=abs(y+65.4); half=151.8 if dy<=53.8 else 131.8+math.sqrt(max(0,20**2-(dy-53.8)**2))
        for i in range(nx+1):
            x=half*(2*i/nx-1);vs.append((x,y,deck_height(x,y)))
    for j in range(ny):
        for i in range(nx):
            a=j*(nx+1)+i;fs.append((a,a+1,a+nx+2,a+nx+1))
    shell('Scalloped twin wash plate with branched gutters',vs,fs,white,wash,1.25)
    box('Waste suction manifold',(0,-128.5,15.4),(54,12,23.6),satin,wash,3.2)
    disk('Waste suction • 16 mm opening',(0,-122.0,20),8,1.3,'Y',slot,wash)
    path('Waste suction polished rim',[(8.05*math.cos(k*math.pi/24),-121.2,20+8.05*math.sin(k*math.pi/24)) for k in range(48)],.12,gray,wash,True)
    for s in (-1,1):
        cx=s*79; cy=-64
        verts=[];faces=[]
        for bank in ('outer','inner'):
            for k in range(3):
                for j in range(5+k):
                    if bank=='outer': x=s*(84+j*3.6+k*1.9); y=-61-k*5.3+j*1.45
                    else: x=s*(15+j*3.6+k*.7); y=-20-k*3.8+j*.56
                    z=deck_height(x,y)-.1; start=len(verts); seg=8
                    for r,h in ((1.30,0),(1.02,.62),(.54,1.12)):
                        for k2 in range(seg):
                            t=k2*2*math.pi/seg;verts.append((x+r*math.cos(t),y+r*math.sin(t),z+h))
                    verts.append((x,y,z+1.30))
                    for k2 in range(seg):
                        q=(k2+1)%seg
                        faces.extend([(start+k2,start+q,start+seg+q,start+seg+k2),(start+seg+k2,start+seg+q,start+2*seg+q,start+2*seg+k2),(start+2*seg+k2,start+2*seg+q,start+3*seg)])
        mesh('Dual banks of tapered wash nubs '+str(s),verts,faces,pearl,wash,smooth=True)
        for q in (12,23):
            disk('Collector fittings '+str(s)+' '+str(q),(s*q,-122.2,22),2.6,1.9,'Y',gray,wash,24)
        path('Low channel separator '+str(s),[(s*43,-119,9.7),(s*73,-125,10.2),(s*103,-124,10.1),(s*123,-121,9.0)],.95,satin,wash)
        for q in (-1,1):
            x=cx+q*49; y=cy-37
            box('Jet housing '+str(s)+' '+str(q),(x,y,10),(12,9,4),white,wash,1.3)
            disk('Jet nozzle '+str(s)+' '+str(q),(x,y,11.6),1.7,1.0,'Z',dark,wash)

    # Rear access recess and the separate circular/rectangular fan vents match manual p.8 layout.
    box('Rear white service bulkhead',(0,-210,168),(337,19,250),white,back,8)
    box('Rear lifting recess surround',(0,-220,231),(83,3,20),satin,back,1.45)
    box('Rear lifting recess',(0,-222,232),(73,2,13),dark,back,.85)
    box('IEC bay surround',(-85,-220.2,125),(99,4.0,107),satin,back,1.8)
    box('IEC pocket',(-85,-222.3,112),(85,2.5,43),dark,back,1.2)
    box('IEC port inset',(-108,-223.8,111),(26,2.1,19),slot,back,.9)
    for s in (-1,1):
        box('IEC inlet pin '+str(s),(-108+s*5.3,-225.0,112),(2.0,1.9,5.2),steel,back,.55)
    for x,z in [(-120,158),(-48,158),(140,162),(-146,162)]:
        disk('Rear bulkhead screw '+str(x),(x,-221,z),1.8,1,'Y',gray,back,16)
    disk('Drying fan intake',(13,-221,107),23,2.8,'Y',dark,back,64)
    perforated('Circular rear intake grille',13,-222.58,107,14,14,3.3,1.17,satin,back,lambda x,z:x*x+z*z<22.8**2)
    box('Dust fan exhaust shadow',(101,-220.3,110),(91,2.0,63),dark,back,.85)
    perforated('Rectangular rear exhaust grille',101,-221.54,110,21,14,4.25,1.38,satin,back)
    return root


st_station_root = st_build_station()
