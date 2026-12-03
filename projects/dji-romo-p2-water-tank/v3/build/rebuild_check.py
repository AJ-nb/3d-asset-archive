"""Rebuild from public sources in a new directory and compare with the master.

blender -b --factory-startup -t 3 --python-exit-code 8 -P build/rebuild_check.py
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "build"))
import master_consistency as master
import pose_change_check as pose

INPUTS = [
    "studio.py", "robot.py", "dock.py", "mesh_revision.py", "surface_revision.py",
    "rig_revision.py", "tank_revision.py", "upper_castings.py", "docking_motion.py",
    "docking-trajectory.json",
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluated_surface(obj, deps):
    ev = obj.evaluated_get(deps)
    mesh = ev.to_mesh()
    try:
        # Preserve polygon winding, material indices and smoothing. Sort loops
        # by geometric corners so index changes alone do not cause a mismatch.
        co = np.empty((len(mesh.vertices), 3), dtype=np.float32)
        mesh.vertices.foreach_get("co", co.ravel())
        keys = []
        for face in mesh.polygons:
            corners = tuple(tuple(float(a) for a in co[v]) for v in face.vertices)
            smallest = min(range(len(corners)), key=corners.__getitem__)
            keys.append((face.material_index, face.use_smooth, corners[smallest:] + corners[:smallest]))
        keys.sort()
        fp = hashlib.sha256()
        import struct
        for index, smooth, corners in keys:
            fp.update(struct.pack("<i?i", index, smooth, len(corners)))
            fp.update(np.asarray(corners, dtype="<f4").tobytes())
        mesh.calc_loop_triangles()
        triangles = []
        for tri in mesh.loop_triangles:
            corners = tuple(tuple(float(a) for a in co[v]) for v in tri.vertices)
            smallest = min(range(3), key=corners.__getitem__)
            triangles.append((tri.material_index, corners[smallest:]+corners[:smallest]))
        slots = [s.material.name if s.material else None for s in ev.material_slots]
        return {"oriented_polygons_and_face_materials":fp.hexdigest(),
                "oriented_triangles_and_face_materials":master.json_hash(sorted(triangles)),
                "uv_layers":[layer.name for layer in mesh.uv_layers],"has_custom_normals":mesh.has_custom_normals,
                "vertex_coordinates":master.array_hash(mesh.vertices,"co",3,np.float32),
                "polygon_sizes":master.array_hash(mesh.polygons,"loop_total",1,np.int32),
                "material_slots":slots,"object_modifiers":[m.type for m in obj.modifiers]}
    finally:
        ev.to_mesh_clear()


def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    scene.frame_set(1)
    parts, materials = master.snapshot()
    roots = [obj for obj in scene.objects if obj.get("assembly_role") in ("robot", "station")]
    products = sorted([obj for r in roots for obj in [r, *r.children_recursive]], key=lambda obj: obj.name)
    names = [obj.name for obj in sorted(scene.objects, key=lambda obj: obj.name)]
    parents = {obj.name: (obj.type, obj.parent.name if obj.parent else None) for obj in products}
    poses = []
    signatures = {}
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        dep = bpy.context.evaluated_depsgraph_get()
        poses.append(np.asarray([o.evaluated_get(dep).matrix_world for o in products], dtype="<f4"))
        signatures[frame] = pose.frame_signature(scene, [scene.objects[name] for name in names]).hex()
    scene.frame_set(4)
    r, d = bpy.data.objects["RobotRoot"], bpy.data.objects["Dock_Root"]
    values = {"robot_origin_m":list(r.matrix_world.translation),"wheel_roll_rad":r["drive"], "mop_lift_m":r["mop_lift"],
              "robot_pitch_rad":r.rotation_euler.x,"station_parked_origin_m":list(d["robot_docked_origin_m"])}
    metadata = {"units":scene.unit_settings.system, "unit_scale":scene.unit_settings.scale_length,
                "timeline_markers":[[m.frame,m.name,m.camera.name] for m in scene.timeline_markers]}
    return (parts, materials, parents, np.stack(poses), signatures, values, names, metadata, master.missing_media())


def differences(a, b):
    return [k for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]


def surface_fingerprints(path, names):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    bpy.context.scene.frame_set(1)
    deps = bpy.context.evaluated_depsgraph_get()
    return {name: evaluated_surface(bpy.data.objects[name], deps) for name in names}


def compare(folder, initial_directory):
    official = ROOT / "model/ROMO-P2-V3.blend"
    rebuilt = folder / "model/ROMO-P2-V3.blend"
    if rebuilt == official:
        raise ValueError("Use an independent reconstructed model")
    reference, candidate = load(official), load(rebuilt)
    parts = differences(reference[0], candidate[0])
    mats = differences(reference[1], candidate[1])
    hierarchy = differences(reference[2], candidate[2])
    names_agree = reference[6] == candidate[6]
    assert names_agree and not hierarchy
    changed = [f for f in reference[4] if reference[4][f] != candidate[4][f]]
    delta = np.abs(reference[3] - candidate[3])
    same_matrix = (delta.max(axis=(1,2,3)) == 0)
    source_mesh = surface_fingerprints(official,parts) if parts else {}
    new_mesh = surface_fingerprints(rebuilt,parts) if parts else {}
    canonical = {k:differences(source_mesh[k],new_mesh[k]) for k in parts if source_mesh[k] != new_mesh[k]}
    inputs = {"build/"+n:sha(folder/"build"/n) for n in INPUTS}
    report = {
        "blender":bpy.app.version_string, "factory_startup":True,
        "build_command":"blender -b --factory-startup -t 3 --python-exit-code 8 -P build/studio.py -- build",
        "initial_directory":initial_directory,
        "build_sources_sha256":inputs, "inputs_match_current_public_source":all(sha(ROOT/n)==v for n,v in inputs.items()),
        "published_master_sha256":sha(official),"independent_blend_sha256":sha(rebuilt),
        "product_surfaces":len(reference[0]),"product_materials":len(reference[1]),
        "production_product_fingerprint":master.json_hash(reference[:2]),
        "rebuilt_product_fingerprint":master.json_hash(candidate[:2]),
        "raw_surface_definition_differences":parts,"material_definition_differences":mats,
        "geometry_comparison_for_raw_index_mismatches":"Exact local coordinates, directed polygon loops normalized for start corner, tessellated directed triangles, smoothing, face materials, slots, modifier types and UV/custom normal presence.",
        "evaluated_geometry_or_shading_differences":canonical,
        "surface_evidence_published":source_mesh,"surface_evidence_rebuilt":new_mesh,
        "all_product_nodes_and_parents":len(reference[2]),"different_parents_or_object_types":hierarchy,
        "all_scene_objects":len(reference[6]),"whole_scene_object_names_match":names_agree,
        "source_timeline_and_units_match":reference[7]==candidate[7],"frames_tested":len(reference[4]),
        "max_abs_product_transform_matrix_difference":float(delta.max()),
        "frames_with_any_product_matrix_change":[int(i)+1 for i in np.flatnonzero(~same_matrix)],
        "frames_with_changed_matrices_visibility_or_camera_or_lights":changed,
        "parked_frame_4":{"published":reference[5],"rebuilt":candidate[5],"identical":reference[5]==candidate[5]},
        "missing_external_dependencies":candidate[8],
    }
    report["pass"] = all((not canonical, not mats, not hierarchy, not changed, same_matrix.all(), names_agree,
                          report["parked_frame_4"]["identical"], report["source_timeline_and_units_match"],
                          report["inputs_match_current_public_source"], not candidate[8]))
    (ROOT / "qa/rebuild-check.json").write_text(json.dumps(report,indent=2,ensure_ascii=False), encoding="utf8")
    print("REBUILD", report["pass"], "geometry", parts, "materials", mats, "poses", changed, flush=True)
    if not report["pass"]:
        raise RuntimeError("Inspect qa/rebuild-check.json")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--compare-existing", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.compare_existing:
        compare(args.compare_existing.resolve(), "Previously created directory specified by the operator.")
        return
    # The only imported runtime dependencies are provided by Blender. No product
    # image, prior model, data cache, user startup project or shader library is copied.
    with tempfile.TemporaryDirectory(prefix="romo-v3-clean-build-") as destination:
        folder = Path(destination)
        assert not any(folder.iterdir())
        (folder / "build").mkdir()
        for name in INPUTS:
            shutil.copyfile(ROOT / "build" / name, folder / "build" / name)
        command = [bpy.app.binary_path, "-b", "--factory-startup", "-t", "3", "--python-exit-code", "8",
                   "-P", "build/studio.py", "--", "build"]
        env = {k:v for k,v in os.environ.items() if not k.startswith(("PYTHON","BLENDER_"))}
        subprocess.run(command, cwd=folder, env=env, check=True)
        compare(folder, "New, initially empty temporary directory populated with just the ten public source inputs below. No previous scene, geometry cache or reference image was copied.")
        # Release the saved file handle before Windows attempts temporary cleanup.
        bpy.ops.wm.read_factory_settings(use_empty=True)


if __name__ == "__main__":
    main()
