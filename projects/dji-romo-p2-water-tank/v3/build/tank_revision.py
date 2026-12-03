"""Reconstruct the removable tank mouth and its mating lid, in dock-space mm.

The opened-tank drawing in DJI ROMO P2/A2 User Manual v1.0, p.9, shows a
near-planar mouth below the arched lid. The product images establish the visible
crown; wall sections, the seal and the hidden collar are visual estimates.
"""
from math import atan2, cos, hypot, pi, radians, sin

import bpy
from mathutils import Vector
from mathutils.geometry import convex_hull_2d

from surface_revision import geometry, install, loft

SECTIONS = 224
MOUTH_Z = 364.0
HINGE_Y, HINGE_Z = 211.0, 360.0
OPEN_ANGLE = 85


def rounded_outline(width, depth, radius):
    """Sample the polar outline of a centered rounded rectangle."""
    ring = []
    for i in range(SECTIONS):
        angle = 2*pi*i/SECTIONS
        ca, sa = cos(angle), sin(angle)
        lo, hi = 0.0, hypot(width, depth)
        for _ in range(24):
            h = (lo+hi)/2
            dx = abs(h*ca) - width/2 + radius
            dy = abs(h*sa) - depth/2 + radius
            distance = hypot(max(dx, 0), max(dy, 0)) + min(max(dx, dy), 0) - radius
            if distance > 0:
                hi = h
            else:
                lo = h
        ring.append((lo*ca, lo*sa))
    return ring


def tank_ring(side, inset, z, level):
    cx, cy, w, d, r = level
    return [(side*(cx+x), cy+y, z) for x,y in
            rounded_outline(w-2*inset, d-2*inset, r-inset)]


MOUTH = (82.5, 124, 146, 158, 18)


def lid_interface(lid, side, inset):
    """Measure the physical under-face of the evaluated, solidified lid."""
    ev = lid.evaluated_get(bpy.context.evaluated_depsgraph_get())
    w, d = 166.7-2*inset, 189.9-2*inset
    roof = []
    for px, py in rounded_outline(w, d, 13-inset):
        u = .461+px/190
        v = .50+py/203
        x = side*(.8+u*(193-14*v-15*v**5-.8))
        y = 18+v*(205-16*u**6)
        hit, p, _, _ = ev.ray_cast((x/1000, y/1000, .270), (0, 0, 1))
        if not hit:
            raise ValueError(f"No cap above {lid.name} at {x:.2f}, {y:.2f}")
        roof.append((x, y, p.z*1000))
    return roof


def cap_ring(mouth, roof, fraction, offset=0.0):
    return [(a+(x-a)*fraction, b+(y-b)*fraction,
             c+(z-c)*fraction+offset) for (a,b,c),(x,y,z) in zip(mouth, roof)]

def ease_outer_return(lid, side, label):
    """Finish the seam between the removable crown and stationary flanks."""
    if lid.get("tank_crown_seam_v3"):
        return
    rim = bpy.data.objects["D2."+label+" moulded lid edge"]
    points = [v.co for v in lid.data.vertices]
    points += [p.co for p in rim.data.splines[0].points]
    # Along this small portion of the cap its slope is about 3.8:1. Move
    # up/in along that panel rather than lowering the whole stationary shell.
    for p in points:
        x,y = abs(p.x)*1000,p.y*1000
        v = max(0,min(1,(y-18)/189))
        for _ in range(3):
            u = (x-.8)/(193-14*v-15*v**5-.8)
            v = max(0,min(1,(y-18)/(205-16*u**6)))
        f = max(0,min(1,(u-.90)/.10))**2
        p.x -= side*.00125*f
        p.z += .00465*f
    lid.data.update()
    # Top of the internal upright ends below the curved withdrawal edge.
    post = bpy.data.objects["D2.inner column "+str(side)]
    for vert in post.data.vertices:
        if vert.co.z > 0:
            vert.co.z = min(vert.co.z, .142)
    post.data.update()
    lid["tank_crown_seam_v3"] = True
    bpy.context.view_layer.update()


def roof_allowance(roof):
    """Millimetric bond line plus local relief at the tight rear compound bend."""
    def clamp(x): return max(0,min(1,x))
    return [(x,y,z-.18-.76*clamp((y-177)/13)*clamp((abs(x)-132)/12)) for x,y,z in roof]


def revise_object(ob, rings, mat, closed):
    ob.modifiers.clear()
    install(ob, *loft(rings, closed=closed), mat)


def object_at(label, new, old):
    prefix = "D2."+label+" "
    ob = bpy.data.objects.get(prefix+new)
    if ob is None:
        ob = bpy.data.objects[prefix+old]
        ob.name = prefix+new
    return ob


def lug_shape(side, offsets, fixed):
    """Three-dimensional closed knuckles with continuous cast-in attachment webs."""
    anchors=((-7,-9.4),(-2.9,-9.4),(-2.9,-6.4),(-7,-6.4)) if fixed else (
        (-7.4,4.6),(-2.1,4.6),(-2.1,8.7),(-7.4,8.7))
    anchors=[(y+207.2-HINGE_Y,z+365.9-HINGE_Z) for y,z in anchors]
    steps=64
    dirs=[(cos(2*pi*j/steps),sin(2*pi*j/steps)) for j in range(steps)]
    cloud=[Vector((2.64*y,2.64*z)) for y,z in dirs]+[Vector(p) for p in anchors]
    outline=[cloud[i] for i in convex_hull_2d(cloud)]
    outline.sort(key=lambda p:atan2(p.y,p.x))
    def outer(p):
        y,z=p
        for a,b in zip(outline,outline[1:]+outline[:1]):
            dy,dz=b.x-a.x,b.y-a.y
            denominator=y*dz-z*dy
            if abs(denominator)<1e-8: continue
            r=(a.x*dz-a.y*dy)/denominator
            u=(a.x*z-a.y*y)/denominator
            if r>0 and -.0001<=u<=1.0001:return r
        raise ValueError("Missing knuckle edge")
    radii=[outer(p) for p in dirs]
    verts,faces=[],[]
    for xcenter,width in offsets:
        rings=[]
        for x,use_bore in ((-width*.5,False),(width*.5,False),(width*.5,True),(-width*.5,True)):
            rings.append([(side*(82.5+xcenter+x),HINGE_Y+y*(1.52 if use_bore else r),
                           HINGE_Z+z*(1.52 if use_bore else r)) for (y,z),r in zip(dirs,radii)])
        vs,fs=loft(rings,closed=True)
        start=len(verts);verts+=vs
        faces.extend([tuple(start+i for i in f) for f in fs])
    return verts,faces


def cast_knuckles(target,shape):
    tool_data=geometry("Tank hinge casting tool",*shape)
    tool=bpy.data.objects.new(tool_data.name,tool_data)
    target.users_collection[0].objects.link(tool)
    tool.parent=target.parent
    tool.matrix_basis=target.matrix_basis.copy()
    bpy.context.view_layer.update()
    mod=target.modifiers.new("Integral hinge webs","BOOLEAN")
    mod.operation,mod.solver,mod.object="UNION","EXACT",tool
    with bpy.context.temp_override(object=target,active_object=target):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool,do_unlink=True)
    bpy.data.meshes.remove(tool_data)
    if len(target.data.materials)>1:
        for p in target.data.polygons:p.material_index=0
        while len(target.data.materials)>1:target.data.materials.pop(index=len(target.data.materials)-1)


def hinge_tank(label,side,body,collar,lid,seal):
    lift=body.parent
    cast_knuckles(body,lug_shape(side,[(-13,10.8),(13,10.8)],True))
    cast_knuckles(collar,lug_shape(side,[(-22.2,6.1),(0,13.3),(22.2,6.1)],False))
    pin_name="D2."+label+" tank hinge pin"
    pin=bpy.data.objects.new(pin_name,bpy.data.meshes.new(pin_name))
    body.users_collection[0].objects.link(pin)
    pin.parent=lift
    pin.matrix_basis=body.matrix_basis.copy()
    profile=[(1.72,-26.6),(1.93,-26.44),(1.93,-25.63),(1.39,-25.53),
             (1.39,25.53),(1.93,25.63),(1.93,26.44),(1.72,26.6)]
    rings=[[(side*(82.5+x),HINGE_Y+r*cos(2*pi*j/64),HINGE_Z+r*sin(2*pi*j/64))
            for j in range(64)] for r,x in profile]
    metal=bpy.data.materials.get("D2 | hinge pin brushed nickel") or bpy.data.materials.new("D2 | hinge pin brushed nickel")
    metal.use_nodes=True
    bs=metal.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(.32,.34,.35,1)
    bs.inputs["Roughness"].default_value=.30
    bs.inputs["Metallic"].default_value=.84
    install(pin,*loft(rings),metal)
    hinge=bpy.data.objects.new("Dock_"+label+"_tank_lid_hinge",None)
    body.users_collection[0].objects.link(hinge)
    hinge.parent=lift
    hinge.location=Vector((side*.0825,HINGE_Y*.001,HINGE_Z*.001))+body.location
    hinge.empty_display_type='ARROWS'
    hinge.empty_display_size=.018
    hinge.lock_location=(True,True,True)
    hinge.lock_rotation=(False,True,True)
    hinge.lock_scale=(True,True,True)
    lim=hinge.constraints.new("LIMIT_ROTATION")
    lim.name="Demonstrated service travel"
    lim.owner_space='LOCAL'
    lim.use_limit_x=lim.use_limit_y=lim.use_limit_z=True
    lim.min_x,lim.max_x=-radians(OPEN_ANGLE),0
    hinge["operation"]="Extract the closed tank before hinging its lid upward about local X."
    hinge["reference"]="Opened water tanks, DJI ROMO P2/A2 User Manual v1.0 p.9. Pin and demonstrated travel estimated."
    bpy.context.view_layer.update()
    group=[lid,collar,seal]+[bpy.data.objects["D2."+label+" "+part] for part in
                           ("moulded lid edge","inset release outline","latch thumb rib 0","latch thumb rib 1","latch thumb rib 2")]
    for child in group:
        world=child.matrix_world.copy()
        child.parent=hinge
        child.matrix_parent_inverse.identity()
        child.matrix_world=world
    bpy.context.view_layer.update()


def apply():
    if bpy.data.objects.get("Dock_clean_tank_lid_hinge"):
        return
    for side, label in ((-1,"waste"), (1,"clean")):
        body = bpy.data.objects["D2."+label+" reservoir body"]
        lid = bpy.data.objects["D2."+label+" shaped smoked tank lid"]
        ease_outer_return(lid,side,label)
        collar = object_at(label, "upper lid collar", "lid side moulding")
        seal = object_at(label, "compressed tank lid seal", "rear moulding")
        plastic = body.data.materials[0]
        rubber = bpy.data.materials["D2 | gasket warm grey"]
        levels = [
            (211.0, (84,132,141,127,16)),
            (211.9, (84,132,143,129,17)),
            (216.5, (84,131.5,145,132,17)),
            (227.0, (83.5,130.5,146,136,17)),
            (343.0, (82.5,125,144.8,155,17.5)),
            (MOUTH_Z-3.3, (82.5,124,145.3,157.3,17.7)),
            (MOUTH_Z-1.5, MOUTH),
            (MOUTH_Z, MOUTH),
        ]
        # The top return, inner sidewall and second floor make a genuinely
        # hollow, editable vessel. Rounded turns avoid double surfaces at bottom.
        rings = [tank_ring(side, 0, z, level) for z,level in levels]
        rings += [tank_ring(side, 2.6, MOUTH_Z, MOUTH)]
        rings += [tank_ring(side, 2.0, z, level)
                  for z,level in reversed(levels[2:-1])]
        rings += [tank_ring(side, 2.5, 213.2, levels[0][1])]
        revise_object(body, rings, plastic, False)

        # The bezel wraps around all four sides, including the sloping
        # outboard edge. A horizontal lower lip mates to the reservoir mouth.
        outside = tank_ring(side, -.35, MOUTH_Z+.78, MOUTH)
        inside = tank_ring(side, 2.5, MOUTH_Z+.78, MOUTH)
        outer_roof = roof_allowance(lid_interface(lid, side, 0))
        inner_roof = roof_allowance(lid_interface(lid, side, 1.85))
        def knee(mouth, roof):
            return [(x,y,max(z,MOUTH_Z+6)) for x,y,z in cap_ring(mouth,roof,.13)]
        rings = [outside, knee(outside,outer_roof),
                 cap_ring(outside, outer_roof, .97),
                 outer_roof, inner_roof,
                 cap_ring(inside, inner_roof, .97),
                 knee(inside,inner_roof), inside]
        revise_object(collar, rings, plastic, True)

        gasket = [(0.16,.04),(.14,.19),(.14,.59),(.23,.74),
                  (2.24,.74),(2.34,.56),(2.34,.18),(2.24,.04)]
        rings = [tank_ring(side, inset, MOUTH_Z+rise, MOUTH) for inset,rise in gasket]
        revise_object(seal, rings, rubber, True)
        for obj in (body, collar, seal):
            obj["reference"] = "DJI ROMO P2/A2 User Manual v1.0 p.9, water tank version"
            obj["section_basis"] = "Estimated wall geometry of a closed, removable presentation assembly"
        if not body.parent == collar.parent == seal.parent == lid.parent:
            raise ValueError("Broken removable assembly: " + label)
        hinge_tank(label,side,body,collar,lid,seal)
    bpy.context.view_layer.update()
