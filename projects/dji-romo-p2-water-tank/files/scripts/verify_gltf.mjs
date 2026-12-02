// node verify_gltf.mjs <model directory> <node_modules directory>
// Dependencies: three@0.180.0 and gltf-validator@2.0.0-dev.3.10.
import { readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

const [modelDir, modules] = process.argv.slice(2).map(p => path.resolve(p));
if (!modelDir || !modules) throw new Error("Supply the model and installed Node modules directories.");
const threeRoot = path.join(modules, "three");
const three = await import(pathToFileURL(path.join(threeRoot, "build/three.module.js")));
const { GLTFLoader } = await import(pathToFileURL(path.join(threeRoot, "examples/jsm/loaders/GLTFLoader.js")));
const validator = createRequire(import.meta.url)(path.join(modules, "gltf-validator"));
const fileName = "ROMO-P2-motion.glb";
const buffer = await readFile(path.join(modelDir, fileName));
const jsonPath = path.join(modelDir, "compatibility.json");
const report = JSON.parse(await readFile(jsonPath, "utf8"));
const asset = await new GLTFLoader().parseAsync(buffer.buffer.slice(buffer.byteOffset, buffer.byteOffset + buffer.byteLength), "");
const [clip] = asset.animations;
const mixer = new three.AnimationMixer(asset.scene);
const action = mixer.clipAction(clip);
action.setLoop(three.LoopOnce, 1);
action.clampWhenFinished = true;
action.play();
const v = new three.Vector3();
const q = new three.Quaternion();
const frames = {};
let maxMM = 0, maxDegrees = 0, extentErrorMM = 0;
const asThree = ([x, y, z]) => new three.Vector3(x, z, -y);
const node = name => {
    const item = asset.scene.getObjectByName(name);
    if (!item) throw new Error("Missing node " + name);
    return item;
};
for (const [frame, expected] of Object.entries(report.round_trip.sampled_frames)) {
    mixer.setTime((Number(frame) - 1) / report.portable_animation.authored_sample_rate_fps);
    asset.scene.updateMatrixWorld(true);
    const mop = node("RF_Mop_R").getWorldPosition(v).clone();
    const tank = node("ST_TankClean_Lift").getWorldPosition(v).clone();
    const wash = node("ST_WashTray_Remove").getWorldPosition(v).clone();
    const coverQ = node("ST_FrontServiceCover").getWorldQuaternion(q);
    const coverAngle = 2 * Math.atan2(coverQ.x, coverQ.w) * 180 / Math.PI;
    const errorMM = 1000 * Math.max(mop.distanceTo(asThree(expected.world_mop_R_m)), tank.distanceTo(asThree(expected.world_clean_tank_m)),
        wash.distanceTo(asThree(expected.world_wash_tray_m)));
    const handleAngles = Object.fromEntries(["Clean","Dirty"].map(name => {
        const handle = node("ST_Tank" + name + "_Handle").getWorldQuaternion(q);
        return [name, 2 * Math.atan2(handle.x,handle.w) * 180 / Math.PI];
    }));
    const errorDeg = Math.max(Math.abs(coverAngle - expected.world_front_cover_rotation_degrees[0]),
        ...Object.entries(handleAngles).map(([name,angle]) => Math.abs(angle-expected.world_handles_x_degrees[name])));
    frames[frame] = {
        mop_R_world_xyz_m: mop.toArray(), clean_tank_world_xyz_m: tank.toArray(),
        front_cover_angle_degrees: coverAngle, handle_angles_degrees:handleAngles, wash_tray_world_xyz_m:wash.toArray(),
        position_error_mm: errorMM, angle_error_degrees: errorDeg
    };
    maxMM = Math.max(maxMM, errorMM);
    maxDegrees = Math.max(maxDegrees, errorDeg);
    if (Number(frame) === 1) {
        for (const [name, bounds] of Object.entries(report.neutral_bounds_source)) {
            const size = new three.Box3().setFromObject(node(name), true).getSize(v).multiplyScalar(1000);
            const [x, y, z] = bounds.size_mm;
            extentErrorMM = Math.max(extentErrorMM, ...[size.x - x, size.y - z, size.z - y].map(Math.abs));
        }
    }
}
let primitives = 0;
asset.scene.traverse(obj => { if (obj.isMesh) primitives++; });
const validation = await validator.validateBytes(new Uint8Array(buffer), {maxIssues: 10000, uri: fileName});
const messageCounts = {};
for (const issue of validation.issues.messages)
    messageCounts[issue.code] = (messageCounts[issue.code] || 0) + 1;
const unusedUVs = validation.issues.messages.filter(issue =>
    issue.code === "UNUSED_OBJECT" && issue.pointer?.endsWith("/attributes/TEXCOORD_0")).length;
const enginePass = asset.animations.length === 1 && Math.abs(clip.duration - 5) < 0.0001 &&
    maxMM < 0.08 && maxDegrees < 0.08 && extentErrorMM < 0.08;
report.engine_check = "Parsed and sampled independently with the three.js GLTFLoader and AnimationMixer in Node.js, in addition to the Blender round-trip. This tests transforms and animation, with no GPU render. Unity and Unreal were not run.";
report.three_runtime = {
    pass: enginePass, revision: three.REVISION, mesh_primitives: primitives, animation_tracks: clip.tracks.length,
    clip_duration_s: clip.duration, maximum_reference_point_error_mm: maxMM, maximum_angle_error_degrees: maxDegrees,
    maximum_neutral_extent_error_mm: extentErrorMM, axis: "+X robot right, -Z forward, +Y up", sampled_frames: frames
};
report.khronos_validator = {
    version: validation.validatorVersion, errors: validation.issues.numErrors, warnings: validation.issues.numWarnings,
    infos: validation.issues.numInfos, hints: validation.issues.numHints, truncated: validation.issues.truncated,
    message_counts: messageCounts, UV_sets_preserved_without_textures: unusedUVs,
    examples: validation.issues.messages.filter(x => x.severity < 2).slice(0, 10)
};
report.pass = report.pass && enginePass && validation.issues.numErrors === 0;
await writeFile(jsonPath, JSON.stringify(report, null, 2) + "\n");
console.log(JSON.stringify({pass: report.pass, enginePass, maxMM, maxDegrees, extentErrorMM, ...report.khronos_validator}));
if (!report.pass) process.exitCode = 1;
