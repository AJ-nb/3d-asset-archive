"""Compare the saved pose revision to the previous three native files. Run inside Blender."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def frame_signature(scene, objects):
    graph = bpy.context.evaluated_depsgraph_get()
    evaluated = [obj.evaluated_get(graph) for obj in objects]
    signature = hashlib.sha256()
    signature.update(np.asarray([obj.matrix_world for obj in evaluated], dtype='<f4').tobytes())
    signature.update(bytes(obj.hide_render for obj in evaluated))
    signature.update(scene.camera.name.encode())
    for obj in evaluated:
        if obj.type == 'LIGHT':
            signature.update(np.asarray([obj.data.energy, *obj.data.color], dtype='<f4').tobytes())
        elif obj.type == 'CAMERA':
            cam = obj.data
            signature.update(np.asarray([cam.lens, cam.ortho_scale, cam.shift_x, cam.shift_y,
                                         cam.dof.focus_distance, cam.dof.aperture_fstop], dtype='<f4').tobytes())
    return signature.digest()


def take(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    objects = sorted(scene.objects, key=lambda ob: ob.name)
    result = {}
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        result[frame] = frame_signature(scene, objects)
    return [o.name for o in objects], result


def runs(frames):
    result = []
    for frame in frames:
        if result and result[-1][-1] == frame - 1:
            result[-1][1] = frame
        else:
            result.append([frame, frame])
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument('previous', type=Path, help='Directory containing old .blend files by basename')
    p.add_argument('--output', type=Path, default=ROOT / 'qa/docking-revision-frames.json')
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    report = {'method': 'For every integer frame compare the world matrices of every evaluated scene object, render visibility, active camera, camera optical values and light colour/power. Product geometry and surface definitions are independently compared in model-provenance.json.', 'scenes': {}}
    for rel in ['model/ROMO-P2-V3.blend', 'film/ROMO-P2-V3-wide.blend', 'film/ROMO-P2-V3-vertical.blend']:
        path = ROOT / rel
        prior = args.previous / path.name
        before_names, before = take(prior)
        after_names, after = take(path)
        assert before_names == after_names and list(before) == list(after)
        changed = [f for f in before if before[f] != after[f]]
        report['scenes'][rel] = {
            'before_sha256': hashlib.sha256(prior.read_bytes()).hexdigest(),
            'after_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'scene_objects': len(after_names), 'tested_frames': len(after),
            'changed_frame_ranges': runs(changed), 'unchanged_frames': len(after) - len(changed)
        }
        print(rel, runs(changed), flush=True)
    args.output.write_text(json.dumps(report, indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
