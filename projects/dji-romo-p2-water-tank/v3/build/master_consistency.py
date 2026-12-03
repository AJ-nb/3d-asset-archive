"""Inspect the product definitions inside each distributed Blender project."""
import hashlib
import json
from pathlib import Path

import bpy
import numpy as np


ROOT = Path(__file__).resolve().parents[1]


def digest(value):
    return hashlib.sha256(value).hexdigest()


def stable(value):
    if isinstance(value, (bool, int, str)) or value is None:
        return value
    if isinstance(value, float):
        return round(value, 8)
    if getattr(value, "name", None) is not None:
        return value.name
    try:
        return [stable(v) for v in value]
    except TypeError:
        return str(type(value).__name__)


def json_hash(value):
    return digest(json.dumps(value, sort_keys=True, ensure_ascii=False).encode())


def array_hash(items, key, stride, dtype):
    values = np.empty(len(items) * stride, dtype=dtype)
    items.foreach_get(key, values)
    return digest(values.tobytes())


def colour_tree(mat):
    nt = mat.node_tree
    if not nt:
        return stable(mat.diffuse_color)
    nodes = []
    for n in sorted(nt.nodes, key=lambda n: n.name):
        inputs = [(s.identifier, stable(s.default_value)) for s in n.inputs
                  if hasattr(s, 'default_value')]
        flags = {k: stable(getattr(n, k)) for k in
                 ('operation', 'blend_type', 'noise_dimensions', 'distribution', 'attribute_name')
                 if hasattr(n, k)}
        if hasattr(n, 'color_ramp'):
            flags['colour_ramp'] = [(e.position, stable(e.color)) for e in n.color_ramp.elements]
        nodes.append((n.name, n.bl_idname, inputs, flags))
    wires = sorted((l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier)
                   for l in nt.links)
    return (nodes, wires)


def geometry(obj):
    data = obj.data
    if obj.type == 'MESH':
        return [array_hash(data.vertices, 'co', 3, np.float32),
                array_hash(data.loops, 'vertex_index', 1, np.int32),
                array_hash(data.polygons, 'loop_total', 1, np.int32),
                array_hash(data.polygons, 'material_index', 1, np.int32)]
    if obj.type == 'FONT':
        return [data.body, data.font.name, data.size, data.align_x, data.align_y, data.extrude, data.bevel_depth]
    splines=[]
    for curve in data.splines:
        pts = [(stable(p.co), p.radius, p.tilt) for p in curve.points]
        bez = [(stable(p.co), stable(p.handle_left), stable(p.handle_right), p.radius)
               for p in curve.bezier_points]
        splines.append((curve.type, curve.use_cyclic_u, pts, bez))
    return [data.dimensions, data.resolution_u, data.bevel_resolution, data.bevel_depth, splines]


def snapshot():
    roots = [o for o in bpy.context.scene.objects if o.get('assembly_role') in ('robot','station')]
    objects = {}
    mats = {}
    for root in roots:
        for obj in root.children_recursive:
            if obj.type not in ('MESH','CURVE','FONT','SURFACE'):
                continue
            slots = [s.material.name if s.material else None for s in obj.material_slots]
            for name in slots:
                if name and name not in mats:
                    mats[name] = json_hash(colour_tree(bpy.data.materials[name]))
            mods = [(m.type, m.name,{k:stable(getattr(m,k)) for k in
                     ('width','segments','merge_threshold','angle_limit','target')
                     if hasattr(m,k)}) for m in obj.modifiers]
            objects[obj.name] = json_hash([obj.type,obj.parent.name,geometry(obj),slots,mods])
    return objects, mats


def missing_media():
    missing = []
    for group in (bpy.data.images,bpy.data.sounds,bpy.data.fonts,bpy.data.libraries):
        for item in group:
            raw = getattr(item,'filepath','')
            if not raw or raw=='<builtin>' or getattr(item, 'packed_file', None):
                continue
            if not Path(bpy.path.abspath(raw)).exists():
                missing.append((item.name,raw))
    return missing


def main():
    master = ROOT/'model/ROMO-P2-V3.blend'
    paths = [master] + sorted(p for group in ('model','film') for p in (ROOT/group).glob('*.blend') if p!=master)
    assert len(paths)==7, paths
    first = None
    results = {}
    for path in paths:
        bpy.ops.wm.open_mainfile(filepath=str(path))
        current = snapshot()
        if first is None:
            first=current
        differences = []
        for ref,got in zip(first,current):
            differences.extend(k for k in sorted(set(ref)|set(got)) if ref.get(k)!=got.get(k))
        external = missing_media()
        results[path.relative_to(ROOT).as_posix()] = dict(sha256=digest(path.read_bytes()), product_surfaces=len(current[0]),
            product_materials=len(current[1]), product_hash=json_hash(current), differences=differences, missing_external_assets=external)
    good = all(not (r['differences'] or r['missing_external_assets']) for r in results.values())
    report={'pass':good,'method':'Compare editable local mesh positions, polygon layout, material assignments and shader inputs/links, curves, text, part parents and selected modifier parameters. Scene cameras, stage, object poses and control rigs differ by design. Independent motion tests cover evaluated transforms.',
            'blender':bpy.app.version_string,'scenes':results}
    (ROOT/'qa/model-provenance.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
    if not good:raise ValueError(results)
    print('Verified',len(results),'source scenes.')


if __name__=='__main__':
    main()
