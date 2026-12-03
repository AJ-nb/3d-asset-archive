"""Verify that a source checksum repair preserved the complete service motion."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sample(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    objects = sorted(scene.objects, key=lambda item: item.name)
    rig = bpy.data.objects["Dock_Service_Rig"]
    bones = sorted(rig.pose.bones, key=lambda bone: bone.name)
    poses = []
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        transforms = [obj.evaluated_get(graph).matrix_world for obj in objects]
        evaluated_rig = rig.evaluated_get(graph)
        transforms.extend(evaluated_rig.pose.bones[bone.name].matrix for bone in bones)
        poses.append(np.asarray(transforms, dtype="<f4"))
    return ([obj.name for obj in objects], [b.name for b in bones], np.stack(poses))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("previous", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    master = ROOT / "model/ROMO-P2-V3.blend"
    current = ROOT / "model/ROMO-P2-V3-Service.blend"
    old = sample(args.previous)
    new = sample(current)
    assert old[:2] == new[:2] and old[2].shape == new[2].shape
    identical = np.array_equal(old[2], new[2])
    metadata = {}
    for path in [*sorted((ROOT / "model").glob("*.blend")), *sorted((ROOT / "film").glob("*.blend"))]:
        bpy.ops.wm.open_mainfile(filepath=str(path))
        scene = bpy.context.scene
        metadata[path.relative_to(ROOT).as_posix()] = {
            k: scene[k] for k in scene.keys() if "sha" in k.lower() and isinstance(scene[k], str)}
    hashes = [m["master_sha256"] for m in metadata.values() if "master_sha256" in m]
    expected = sha(master)
    valid = bool(hashes) and all(v == expected for v in hashes)
    from importlib.util import module_from_spec, spec_from_file_location
    spec = spec_from_file_location("pose_change_check", ROOT / "build/pose_change_check.py")
    check = module_from_spec(spec)
    spec.loader.exec_module(check)
    inspection = ROOT / "model/ROMO-P2-V3-Inspection.blend"
    previous_inspection = args.previous.parent / inspection.name
    previous_names, previous_frames = check.take(previous_inspection)
    current_names, current_frames = check.take(inspection)
    inspection_ok = previous_names == current_names and previous_frames == current_frames
    payload = {"method":"At each integer service frame compare the evaluated world transforms of every object and the armature-space transforms of every pose bone. Read the saved scene-level source checksum attributes of all six native files.",
               "previous_native_sha256":sha(args.previous), "native_sha256":sha(current),
               "master_sha256":expected,"objects":len(new[0]),"bones":new[1],"frames":len(new[2]),
               "frames_with_changed_matrices":int(np.any(old[2] != new[2], axis=(1, 2, 3)).sum()),
               "max_matrix_absolute_difference":float(np.abs(old[2] - new[2]).max()),
               "source_metadata":metadata,
               "inspection_scene":{"previous_sha256":sha(previous_inspection),"current_sha256":sha(inspection),
                   "scene_objects":len(current_names),"frames":len(current_frames),
                   "unchanged_render_visibility_transforms_camera_and_lighting":inspection_ok},
               "pass":bool(identical and valid and inspection_ok)}
    (ROOT / "qa/service-revision.json").write_text(json.dumps(payload, indent=2), encoding="utf8")
    if not payload["pass"]:
        raise ValueError("Service revision changed motion or references a different master")


if __name__ == "__main__":
    main()
