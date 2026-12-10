// Offline Ammo.js bake: noise letters rain into the studio (act 1), the floor gives way and
// everything falls into the comic city, toppling block buildings (act 3).
// Output: public/phys/bake.bin (Float32 x,y,z,qx,qy,qz,qw per body per frame) + bake.json meta/events.
import fs from "node:fs";
import * as THREE from "three";
import { FontLoader } from "three/examples/jsm/loaders/FontLoader.js";
import { TextGeometry } from "three/examples/jsm/geometries/TextGeometry.js";
import { NOISE_WORDS, buildWordGeometry, cityLayout, floorTiles, CITY_Y } from "../src/shared/words.js";
import { CUE } from "../src/shared/timeline.js";

const AmmoLib = (await import("ammojs3/dist/ammo.js")).default;
const Ammo = await AmmoLib();

const G = 40, V0 = 10, F0 = -60, FEND = CUE.floorBreak + 300, AWAKEN = CUE.wipeStart + 36;
const fonts = {
  latin: new FontLoader().parse(JSON.parse(fs.readFileSync("public/fonts/latin.json", "utf8"))),
  cjk: new FontLoader().parse(JSON.parse(fs.readFileSync("public/fonts/cjk.json", "utf8"))),
};

const PROXY = { y: 1.45, hx: 1.15, hy: 0.85, hz: 0.65 };
function run(adj) {
const cfg = new Ammo.btDefaultCollisionConfiguration();
const world = new Ammo.btDiscreteDynamicsWorld(new Ammo.btCollisionDispatcher(cfg), new Ammo.btDbvtBroadphase(), new Ammo.btSequentialImpulseConstraintSolver(), cfg);
world.setGravity(new Ammo.btVector3(0, -G, 0));
const V = (x, y, z) => new Ammo.btVector3(x, y, z);
const tmpT = new Ammo.btTransform();

function makeBody(shape, mass, pos, quat, opt = {}) {
  const tr = new Ammo.btTransform(); tr.setIdentity();
  tr.setOrigin(V(pos.x, pos.y, pos.z));
  tr.setRotation(new Ammo.btQuaternion(quat.x, quat.y, quat.z, quat.w));
  const inertia = V(0, 0, 0); if (mass > 0) shape.calculateLocalInertia(mass, inertia);
  const info = new Ammo.btRigidBodyConstructionInfo(mass, new Ammo.btDefaultMotionState(tr), shape, inertia);
  const b = new Ammo.btRigidBody(info);
  b.setFriction(opt.friction ?? 0.7); b.setRestitution(opt.restitution ?? 0.25);
  b.setDamping(opt.lin ?? 0.02, opt.ang ?? 0.08);
  return b;
}
const box = (w, h, d) => new Ammo.btBoxShape(V(w / 2, h / 2, d / 2));

// ---- static set: headphone proxy (hovers, never moves) and city ground
world.addRigidBody(makeBody(box(PROXY.hx * 2, PROXY.hy * 2, PROXY.hz * 2), 0, { x: 0, y: PROXY.y, z: 0 }, { x: 0, y: 0, z: 0, w: 1 }));
world.addRigidBody(makeBody(box(200, 2, 200), 0, { x: 0, y: CITY_Y - 1, z: 0 }, { x: 0, y: 0, z: 0, w: 1 }, { friction: 0.9 }));

// invisible studio walls just outside the floor so no word slides off before the floor break
const walls = [];
for (const [x, z, w, d] of [[6.1, 0, 0.4, 12.6], [-6.1, 0, 0.4, 12.6], [0, 6.1, 12.6, 0.4], [0, -6.1, 12.6, 0.4]]) {
  const wb = makeBody(box(w, 4, d), 0, { x, y: 2, z }, { x: 0, y: 0, z: 0, w: 1 }, { restitution: 0.2 });
  world.addRigidBody(wb); walls.push(wb);
}
// ---- bodies we record
const bodies = []; // {kind, ref, body|null, rest:{p,q}}
const ident = { x: 0, y: 0, z: 0, w: 1 };

// floor tiles: static until their break frame, then swapped for dynamic copies
const tiles = floorTiles();
for (const t of tiles) {
  const p = { x: t.x, y: -t.h / 2, z: t.z };
  const s = makeBody(box(t.w, t.h, t.d), 0, p, ident, { friction: 0.8 });
  world.addRigidBody(s);
  const dist = Math.hypot(t.x, t.z);
  bodies.push({ kind: "tile", ref: t, body: null, staticBody: s, rest: { p, q: ident }, breakAt: CUE.floorBreak + Math.round(dist * 3.5) });
}
// pedestal
{
  const p = { x: 0, y: 0.3, z: 0 };
  const s = makeBody(new Ammo.btCylinderShape(V(1.0, 0.3, 1.0)), 0, p, ident);
  world.addRigidBody(s);
  bodies.push({ kind: "pedestal", ref: {}, body: null, staticBody: s, rest: { p, q: ident }, breakAt: CUE.floorBreak + 2 });
}
// letters
const fallFrames = (h) => Math.round(((-V0 + Math.sqrt(V0 * V0 + 2 * G * h)) / G) * 60);
NOISE_WORDS.forEach((w, i) => {
  const g = buildWordGeometry(THREE, TextGeometry, fonts, w);
  const pos = g.attributes.position.array;
  const pts = new Map();
  for (let k = 0; k < pos.length; k += 3) pts.set(`${pos[k].toFixed(2)},${pos[k + 1].toFixed(2)},${pos[k + 2].toFixed(2)}`, [pos[k], pos[k + 1], pos[k + 2]]);
  const arr = [...pts.values()];
  const stride = Math.max(1, Math.floor(arr.length / 350));
  const hull = new Ammo.btConvexHullShape();
  for (let k = 0; k < arr.length; k += stride) hull.addPoint(V(arr[k][0], arr[k][1], arr[k][2]), false);
  hull.recalcLocalAabb(); hull.setMargin(0.02);
  // face-up with a small tilt so the word reads from a high camera
  const e = new THREE.Euler(-Math.PI / 2 + w.spin[0] * 0.35, w.spin[1] * 0.6, w.spin[2] * 0.35);
  const q = new THREE.Quaternion().setFromEuler(e);
  const bb = g.boundingBox; const thick = (bb.max.z - bb.min.z) / 2;
  const drop = w.land - fallFrames(w.h - thick) + (adj[i] || 0);
  if (w.upright) {
    // choreographed slam: falls upright, stands like a sign (static) until the floor breaks
    const qu = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, w.rotY ?? 0, 0));
    const restY = (bb.max.y - bb.min.y) / 2;
    bodies.push({ kind: "letter", ref: i, body: null, hull, rest: { p: { x: w.x, y: restY, z: w.z }, q: qu }, dropAt: w.land - 20, mass: 30 * w.size, upright: { land: w.land, from: w.h, restY } });
    return;
  }
  const p = { x: w.x, y: w.h, z: w.z };
  bodies.push({ kind: "letter", ref: i, body: null, hull, rest: { p, q }, dropAt: drop, mass: 30 * w.size });
});
// city blocks: dynamic, asleep until something hits them
const city = cityLayout();
for (const bl of city.blocks) {
  const p = { x: bl.x, y: bl.y, z: bl.z };
  const b = makeBody(box(bl.w, bl.h, bl.d), bl.w * bl.h * bl.d * 0.25, p, ident, { friction: 0.85, restitution: 0.05, lin: 0.05, ang: 0.15 });
  b.setActivationState(2); // ISLAND_SLEEPING
  world.addRigidBody(b);
  bodies.push({ kind: "block", ref: bl, body: b, rest: { p, q: ident } });
}

// ---- simulate
const NF = FEND + 1, NB = bodies.length;
const data = new Float32Array(NF * NB * 7);
const events = [];
const prevVy = new Float32Array(NB);
const hit = new Int32Array(NB).fill(-999);
let rng = 99; const rnd = () => ((rng = (rng * 16807) % 2147483647) / 2147483647);

for (let f = F0; f <= FEND; f++) {
  if (f === CUE.floorBreak) for (const wb of walls) world.removeRigidBody(wb);
  for (const b of bodies) {
    if (b.upright && f === b.upright.land) {
      b.staticBody = makeBody(b.hull, 0, b.rest.p, b.rest.q, { restitution: 0.3, friction: 0.85 });
      world.addRigidBody(b.staticBody);
      events.push({ f, kind: "letter", i: b.ref, v: 30, y: +b.rest.p.y.toFixed(1), city: false });
    }
    if (b.upright && f === AWAKEN) {
      world.removeRigidBody(b.staticBody);
      b.body = makeBody(b.hull, b.mass, b.rest.p, b.rest.q, { restitution: 0.3, friction: 0.85, ang: 0.15 });
      world.addRigidBody(b.body);
    }
    if (b.kind === "letter" && f === AWAKEN && b.body) {
      // the product wakes up: a ring of force shoves nearby noise words away from it
      const p = b.body.getWorldTransform().getOrigin(); const r = Math.hypot(p.x(), p.z()) + 0.001;
      if (r < 4.6) {
        b.body.activate(); const k = (4.6 - r) / 4.6;
        b.body.setLinearVelocity(V((p.x() / r) * (5 + 6 * k), 4 + 4 * k, (p.z() / r) * (5 + 6 * k)));
        b.body.setAngularVelocity(V((rnd() - 0.5) * 5, (rnd() - 0.5) * 3, (rnd() - 0.5) * 5));
      }
    }
    if (b.kind === "letter" && !b.upright && f === b.dropAt) {
      b.body = makeBody(b.hull, b.mass, b.rest.p, b.rest.q, { restitution: 0.3, friction: 0.85, ang: 0.15 });
      b.body.setLinearVelocity(V(0, -V0, 0));
      const s = NOISE_WORDS[b.ref].spin; b.body.setAngularVelocity(V(s[0] * 0.6, s[1] * 0.6, s[2] * 0.6));
      world.addRigidBody(b.body);
    }
    if ((b.kind === "tile" || b.kind === "pedestal") && f === b.breakAt) {
      world.removeRigidBody(b.staticBody);
      const shape = b.kind === "tile" ? box(b.ref.w, b.ref.h, b.ref.d) : new Ammo.btCylinderShape(V(1.0, 0.3, 1.0));
      b.body = makeBody(shape, b.kind === "tile" ? 6 : 12, b.rest.p, b.rest.q, { restitution: 0.15, ang: 0.05 });
      const r = Math.hypot(b.rest.p.x, b.rest.p.z) + 0.001;
      b.body.setLinearVelocity(V((b.rest.p.x / r) * 2.5 * rnd(), 3 + 3 * rnd(), (b.rest.p.z / r) * 2.5 * rnd()));
      b.body.setAngularVelocity(V((rnd() - 0.5) * 3, (rnd() - 0.5) * 2, (rnd() - 0.5) * 3));
      world.addRigidBody(b.body);
    }
    if (b.kind === "letter" && f === CUE.floorBreak + 4 && b.body) {
      // the floor bursts: letters pop up and outwards before falling into the city
      const p = b.body.getWorldTransform().getOrigin(); const r = Math.hypot(p.x(), p.z()) + 0.001;
      b.body.activate();
      b.body.setLinearVelocity(V((p.x() / r) * (1.6 + 1.6 * rnd()), 8 + 3 * rnd(), (p.z() / r) * (1.6 + 1.6 * rnd())));
      b.body.setAngularVelocity(V((rnd() - 0.5) * 4, (rnd() - 0.5) * 3, (rnd() - 0.5) * 4));
    }
  }
  world.stepSimulation(1 / 60, 8, 1 / 240);
  if (f < 0) continue;
  for (let i = 0; i < NB; i++) {
    const b = bodies[i]; const o = (f * NB + i) * 7;
    if (b.body) {
      b.body.getMotionState().getWorldTransform(tmpT);
      const p = tmpT.getOrigin(), q = tmpT.getRotation();
      data[o] = p.x(); data[o + 1] = p.y(); data[o + 2] = p.z();
      data[o + 3] = q.x(); data[o + 4] = q.y(); data[o + 5] = q.z(); data[o + 6] = q.w();
      const vy = b.body.getLinearVelocity().y();
      if (b.kind !== "block" && prevVy[i] < -4 && vy - prevVy[i] > 4 && f - hit[i] > 6) {
        events.push({ f, kind: b.kind, i: b.kind === "letter" ? b.ref : i, v: +(-prevVy[i]).toFixed(1), y: +p.y().toFixed(1), city: p.y() < CITY_Y + 25 });
        hit[i] = f;
      }
      prevVy[i] = vy;
    } else if (b.upright && f < b.upright.land) {
      const s = Math.min(1, Math.max(0, (f - b.dropAt) / (b.upright.land - b.dropAt)));
      const { p, q } = b.rest; const y = b.upright.from - (b.upright.from - b.upright.restY) * s * s;
      data[o] = p.x; data[o + 1] = y; data[o + 2] = p.z; data[o + 3] = q.x; data[o + 4] = q.y; data[o + 5] = q.z; data[o + 6] = q.w;
    } else {
      const { p, q } = b.rest;
      data[o] = p.x; data[o + 1] = p.y; data[o + 2] = p.z; data[o + 3] = q.x; data[o + 4] = q.y; data[o + 5] = q.z; data[o + 6] = q.w;
    }
  }
}

  return { bodies, data, events, NB, city };
}

let adj = {}, R, best = null, bestW = 1e9;
for (let it = 0; it < 4; it++) {
  R = run(adj);
  let worst = 0;
  NOISE_WORDS.forEach((w, i) => {
    const e = R.events.find((e) => e.kind === "letter" && e.i === i);
    const err = e ? w.land - e.f : 0; if (err) console.log("  ", w.text, "err", err, "drop", R.bodies.find(b=>b.kind==="letter"&&b.ref===i).dropAt); adj[i] = (adj[i] || 0) + err; worst = Math.max(worst, Math.abs(err));
  });
  console.log("iteration", it, "worst landing error", worst);
  if (worst < bestW) { bestW = worst; best = R; }
  if (worst === 0) break;
}
const { bodies, data, events, NB, city } = best; const NF = FEND + 1;
// how many blocks actually moved (sanity)
let moved = 0;
bodies.forEach((b, i) => {
  if (b.kind !== "block") return;
  const o = (FEND * NB + i) * 7;
  if (Math.hypot(data[o] - b.rest.p.x, data[o + 1] - b.rest.p.y, data[o + 2] - b.rest.p.z) > 0.3) moved++;
});
fs.mkdirSync("public/phys", { recursive: true });
fs.writeFileSync("public/phys/bake.bin", Buffer.from(data.buffer));
const meta = {
  frames: NF, bodies: bodies.map((b) => ({ kind: b.kind, ref: b.kind === "letter" ? b.ref : b.kind === "tile" ? [b.ref.i, b.ref.j] : b.kind === "block" ? city.blocks.indexOf(b.ref) : 0, drop: b.dropAt ?? null, brk: b.breakAt ?? null })),
  events, proxy: PROXY,
};
fs.writeFileSync("public/phys/bake.json", JSON.stringify(meta));
console.log("bodies", NB, "blocks", city.blocks.length, "moved", moved, "events", events.length);
console.log(events.filter((e) => e.kind === "letter").map((e) => `${e.f}:${NOISE_WORDS[e.i].text}${e.city ? "@city" : ""}(${e.v})`).join(" "));
