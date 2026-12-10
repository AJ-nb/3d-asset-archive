// The whole film as one deterministic Three.js world: update(frame) poses everything, render() draws.
import * as THREE from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { FontLoader, Font } from "three/examples/jsm/loaders/FontLoader.js";
import { TextGeometry } from "three/examples/jsm/geometries/TextGeometry.js";
import { Tween, Easing } from "@tweenjs/tween.js";
import { createTimeline, engine } from "animejs";
import { XM6, buildXM6 } from "./xm6";
import { comicMat, Tex, G, inkMat } from "./materials";
import { Post, LAYER_ALWAYS, LAYER_FX, View } from "./post";
import { styleSchedule } from "./styles";
import { CUE, O, PHYS_END, energy, ramp, clamp, lerp, smooth, easeOutBack, easeInOutCubic, easeOutCubic, easeInCubic } from "../shared/timeline.js";
import { NOISE_WORDS, buildWordGeometry, cityLayout, floorTiles, CITY_Y, TITLE_TEXT } from "../shared/words.js";

engine.useDefaultMainLoop = false;
const MS = 1000 / 60;
const H = new THREE.Vector3(0, 1.6, 0); // hover point of the headphone
const T0 = new THREE.Vector3(2000, 0, 0); // data tunnel origin
const PED_Y = 1.29; // root height when standing folded on the pedestal
// finale comic page behind the hero: [cx, cy, w, h] on the plane z = -2.4
const PAGE = [[0, 3.45, 3.0, 1.0], [-0.8, 2.3, 1.4, 1.15], [0.75, 2.3, 1.5, 1.15], [0, 1.0, 3.0, 1.3], [-0.55, -0.3, 1.9, 1.1], [1.0, -0.3, 1.0, 1.1]];

// Tween.js evaluated at an absolute frame (stateless, so frames can render in any order)
function tw(from: number, to: number, start: number, dur: number, f: number, ease: (k: number) => number = Easing.Quadratic.InOut) {
  const o = { v: from };
  new Tween(o).to({ v: to }, dur).easing(ease).start(start).update(f);
  return o.v;
}
const setLayer = (o: THREE.Object3D, l: number) => o.traverse((c) => c.layers.set(l));

// ---- camera keys: monotone cubic per component, keys with stop:true hold still
type Key = { f: number; p: number[]; t: number[]; fov?: number; roll?: number; stop?: boolean };
function sampleKeys(keys: Key[], f: number) {
  const n = keys.length;
  const vals = keys.map((k, i) => {
    let fov = k.fov, roll = k.roll;
    for (let j = i; fov === undefined && j >= 0; j--) fov = keys[j].fov;
    for (let j = i; roll === undefined && j >= 0; j--) roll = keys[j].roll;
    return [...k.p, ...k.t, fov ?? 40, roll ?? 0];
  });
  if (f <= keys[0].f) return vals[0];
  if (f >= keys[n - 1].f) return vals[n - 1];
  let i = 0; while (keys[i + 1].f <= f) i++;
  const out: number[] = [];
  const h = keys[i + 1].f - keys[i].f, s = (f - keys[i].f) / h;
  for (let c = 0; c < vals[0].length; c++) {
    const tan = (j: number) => {
      if (j <= 0 || j >= n - 1 || keys[j].stop) return 0;
      const h0 = keys[j].f - keys[j - 1].f, h1 = keys[j + 1].f - keys[j].f;
      const d0 = (vals[j][c] - vals[j - 1][c]) / h0, d1 = (vals[j + 1][c] - vals[j][c]) / h1;
      if (d0 * d1 <= 0) return 0;
      return (3 * (h0 + h1)) / ((2 * h1 + h0) / d0 + (h1 + 2 * h0) / d1);
    };
    const m0 = tan(i), m1 = tan(i + 1), p0 = vals[i][c], p1 = vals[i + 1][c];
    const s2 = s * s, s3 = s2 * s;
    out.push((2 * s3 - 3 * s2 + 1) * p0 + (s3 - 2 * s2 + s) * h * m0 + (-2 * s3 + 3 * s2) * p1 + (s3 - s2) * h * m1);
  }
  return out;
}

const BACKDROP_VS = `varying vec3 vDir; void main(){ vec4 wp = modelMatrix * vec4(position,1.0); vDir = normalize(wp.xyz - cameraPosition); gl_Position = projectionMatrix * viewMatrix * wp; }`;
const BACKDROP_FS = /* glsl */ `
varying vec3 vDir; uniform float uSky; uniform float uBurst; uniform float uPaper; uniform float uTime; uniform vec2 uRes; uniform float uBlue;
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
vec3 lin(vec3 c){ return pow(c, vec3(2.2)); }
void main(){
  vec3 d = normalize(vDir); float y = d.y;
  vec3 studio = mix(lin(vec3(0.03,0.032,0.045)), lin(vec3(0.09,0.095,0.13)), smoothstep(-0.2, 0.7, y));
  studio += lin(vec3(0.12,0.13,0.2)) * pow(max(0.0, 1.0 - abs(y - 0.1)*2.0), 3.0);
  vec2 fc = gl_FragCoord.xy; float ca = 0.7071; vec2 rp = vec2(ca*fc.x - ca*fc.y, ca*fc.x + ca*fc.y) / 14.0;
  float dd = length(fract(rp) - 0.5);
  float g = smoothstep(-0.1, 0.8, y);
  vec3 sky = mix(lin(vec3(1.0,0.93,0.78)), lin(vec3(0.33,0.76,1.0)), g);
  float dots = 1.0 - smoothstep(0.18 + 0.2*g, 0.26 + 0.2*g, dd);
  sky = mix(sky, lin(vec3(0.15,0.55,0.95)), dots * g * 0.6);
  sky = mix(sky, lin(vec3(1.0,0.86,0.6)), smoothstep(0.0, -0.3, y));
  // KV burst rays around the view centre
  vec2 sc = (fc / uRes - vec2(0.5, 0.58)) * vec2(uRes.x/uRes.y, 1.0);
  float ang = atan(sc.y, sc.x); float rays = step(0.5, fract(ang * 18.0 / 6.28318 + 0.02*sin(uTime*0.02)));
  vec3 burst = mix(lin(vec3(1.0,0.24,0.17)), lin(vec3(1.0,0.82,0.12)), rays);
  float bd = 1.0 - smoothstep(0.16, 0.26, dd + length(sc)*0.25);
  burst = mix(burst, lin(vec3(1.0,0.55,0.1)), bd*0.35*(1.0-rays));
  burst = mix(lin(vec3(1.0,0.97,0.88)), burst, smoothstep(0.05, 0.22, length(sc)));
  vec3 blue = mix(lin(vec3(0.02,0.05,0.13)), lin(vec3(0.05,0.12,0.28)), smoothstep(-0.6,0.6,y));
  vec3 c = mix(studio, sky, uSky); c = mix(c, burst, uBurst); c = mix(c, blue, uBlue); c = mix(c, lin(vec3(1.0,0.97,0.9)), uPaper);
  gl_FragColor = vec4(c, 1.0);
}`;

const PARTICLE_VS = /* glsl */ `
attribute float aStart; attribute vec3 aVel; attribute vec3 aCol; attribute float aSize; attribute float aLife;
uniform float uFrame; uniform float uScale; varying vec3 vCol; varying float vA;
void main(){
  float t = (uFrame - aStart) / 60.0;
  vCol = aCol; vA = 1.0;
  if (t < 0.0 || t > aLife) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 0.0; return; }
  vec3 p = position + aVel * t + vec3(0.0, -9.0, 0.0) * t * t * 0.5;
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  gl_Position = projectionMatrix * mv;
  float k = 1.0 - t / aLife;
  gl_PointSize = aSize * uScale / -mv.z * (0.35 + 0.65 * k);
  vA = k;
}`;
const PARTICLE_FS = /* glsl */ `
varying vec3 vCol; varying float vA;
void main(){ vec2 q = gl_PointCoord - 0.5; float d = length(q); if (d > 0.5) discard;
  vec3 c = mix(vCol, vec3(0.04,0.04,0.08), smoothstep(0.36, 0.42, d)); gl_FragColor = vec4(c, 1.0); }`;

const TUBE_VS = /* glsl */ `
uniform float uSign; uniform float uMode; uniform float uChipZ; uniform float uErr; varying float vRim; varying float vZ;
float wave(float z){ return 0.9*sin(z*0.85) + 0.45*sin(z*2.1 + 1.3) + 0.25*sin(z*4.7 + 0.4); }
void main(){
  vec3 p = position; float z = p.y; // cylinder along y, rotated later
  float err = mix(uErr, 0.0, smoothstep(uChipZ + 2.0, uChipZ - 2.0, -z));
  float a = wave(z); float b = -wave(z + err);
  float x = uMode < 0.5 ? a : (uMode < 1.5 ? b : (a + b));
  p.x += x; vZ = z;
  vec4 mv = modelViewMatrix * vec4(p, 1.0); gl_Position = projectionMatrix * mv;
  vec3 n = normalize(normalMatrix * normal); vRim = 1.0 - abs(dot(n, normalize(-mv.xyz)));
}`;
const TUBE_FS = /* glsl */ `
uniform vec3 uColor; varying float vRim; varying float vZ;
void main(){ vec3 c = mix(uColor * 1.6, vec3(0.03,0.03,0.07), smoothstep(0.55, 0.7, vRim)); gl_FragColor = vec4(c, 1.0); }`;

const WALL_FS = /* glsl */ `
varying vec2 vUv; uniform float uTime;
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
void main(){
  vec2 q = vec2(vUv.x * 48.0, vUv.y * 160.0);
  vec2 f = fract(q); vec2 c = floor(q);
  float grid = max(step(0.94, f.x), step(0.94, f.y));
  float bit = step(0.86, hash(c + floor(uTime * 0.2))) * step(0.2, f.x) * step(f.x, 0.8) * step(0.3, f.y) * step(f.y, 0.7);
  vec3 col = vec3(0.012, 0.03, 0.08) + vec3(0.02, 0.25, 0.5) * grid * 0.6 + vec3(0.1, 0.8, 1.0) * bit * 0.9;
  gl_FragColor = vec4(col, 1.0);
}`;

export interface Proj { x: number; y: number; vis: boolean; }

export class World {
  renderer: THREE.WebGLRenderer; scene = new THREE.Scene(); cam: THREE.PerspectiveCamera; post: Post;
  xm!: XM6; fonts!: Record<string, Font>;
  bake!: { data: Float32Array; meta: any; NB: number };
  letters: THREE.Mesh[] = []; twins: THREE.Mesh[] = []; letterIdx: number[] = [];
  tiles: { mesh: THREE.Mesh; bi: number; i: number }[] = []; pedestal!: THREE.Mesh; pedIdx = -1;
  blocks!: THREE.InstancedMesh; blockIdx: number[] = [];
  backdrop!: THREE.Mesh; bdU: any;
  key!: THREE.DirectionalLight; rim!: THREE.DirectionalLight; rim2!: THREE.DirectionalLight; hemi!: THREE.HemisphereLight;
  rings: { m: THREE.Mesh; spec: any }[] = [];
  particles!: THREE.Points; pU: any;
  tunnel = new THREE.Group(); tubes: THREE.ShaderMaterial[] = []; wallMat!: THREE.ShaderMaterial; tunnelEnd!: THREE.Mesh;
  chamber = new THREE.Group(); chamberSphere!: THREE.Mesh; chamberRings: THREE.Object3D[] = [];
  city = new THREE.Group(); studio = new THREE.Group();
  titles: THREE.Mesh[] = []; pageSlot: number[] = [];
  rain: { mesh: THREE.InstancedMesh; items: { s: number; x: number; z: number; y0: number; y1: number; dur: number; ax: THREE.Vector3; spin: number; sc: number }[] }[] = [];
  panelCams: THREE.PerspectiveCamera[] = [0, 1, 2, 3].map(() => new THREE.PerspectiveCamera(40, 1, 0.05, 1500));
  views: View[] = [];
  exOut: any = {}; exIn: any = {}; tlOut: any; tlIn: any;
  micWorld = new THREE.Vector3(); wipeCenter = new THREE.Vector3();
  keysA: Key[] = []; keysB: Key[] = []; keysC: Key[] = [];
  qHero = new THREE.Quaternion().setFromEuler(new THREE.Euler(0.05, -0.42, 0));
  qFold = new THREE.Quaternion().setFromEuler(new THREE.Euler(0.0, -0.55, 0));
  qEx = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, Math.PI / 2));
  frame = 0; ft = 0;

  constructor(public canvas: HTMLCanvasElement, public W = 1080, public Hh = 1920) {
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: "high-performance" });
    this.renderer.setSize(W, Hh, false); this.renderer.setPixelRatio(1);
    this.renderer.shadowMap.enabled = true; this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.NoToneMapping;
    this.cam = new THREE.PerspectiveCamera(40, W / Hh, 0.05, 1500);
    this.post = new Post(W, Hh);
    G.uRes.value.set(W, Hh);
  }

  async init(urls: { latin: string; cjk: string; bin: string; json: string }) {
    const [latin, cjk, bin, meta] = await Promise.all([
      fetch(urls.latin).then((r) => r.json()), fetch(urls.cjk).then((r) => r.json()),
      fetch(urls.bin).then((r) => r.arrayBuffer()), fetch(urls.json).then((r) => r.json()),
    ]);
    const fl = new FontLoader();
    this.fonts = { latin: fl.parse(latin), cjk: fl.parse(cjk) };
    this.bake = { data: new Float32Array(bin), meta, NB: meta.bodies.length };
    const pm = new THREE.PMREMGenerator(this.renderer);
    this.scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.environmentIntensity = 0.55;
    this.buildChoreo(); this.buildLights(); this.buildBackdrop(); this.buildStudio(); this.buildLetters(); this.buildCity();
    this.buildProduct(); this.buildTunnel(); this.buildChamber(); this.buildTitles(); this.buildFX(); this.buildRain(); this.buildCamera();
    this.scene.fog = new THREE.Fog(0xfff0d0, 60, 260);
  }

  // ------------------------------------------------------------------ build
  buildLights() {
    this.hemi = new THREE.HemisphereLight(0xdfe8ff, 0x1a1410, 0.5);
    this.key = new THREE.DirectionalLight(0xfff4e6, 3.2); this.key.castShadow = true;
    this.key.shadow.mapSize.set(2048, 2048); this.key.shadow.bias = -0.0004; this.key.shadow.normalBias = 0.02;
    this.rim = new THREE.DirectionalLight(0x5fc8ff, 2.4); this.rim2 = new THREE.DirectionalLight(0xff7a3c, 1.6);
    this.scene.add(this.hemi, this.key, this.key.target, this.rim, this.rim2);
  }
  buildBackdrop() {
    this.bdU = { uSky: { value: 0 }, uBurst: { value: 0 }, uPaper: { value: 0 }, uBlue: { value: 0 }, uTime: G.uTime, uRes: G.uRes };
    this.backdrop = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 24), new THREE.ShaderMaterial({ vertexShader: BACKDROP_VS, fragmentShader: BACKDROP_FS, uniforms: this.bdU, side: THREE.BackSide, depthWrite: false, fog: false }));
    this.backdrop.renderOrder = -10; this.backdrop.frustumCulled = false; setLayer(this.backdrop, LAYER_FX);
    this.scene.add(this.backdrop);
  }
  buildStudio() {
    const cols = ["#ffd21f", "#19c3ff", "#ff5a4a", "#fff3d6", "#ff8ad8", "#b6ff1f"];
    const mats = cols.map((c, i) => comicMat({ color: "#16171c", roughness: 0.22, metalness: 0.1, tex: Tex.Panel, comic: c, shade: i % 2 ? "#ff3b2f" : "#1d6bff", envMapIntensity: 1.2 }));
    const tl = floorTiles(); const geo = new THREE.BoxGeometry(1, 1, 1);
    this.bake.meta.bodies.forEach((b: any, bi: number) => {
      if (b.kind === "tile") {
        const t = tl.find((q) => q.i === b.ref[0] && q.j === b.ref[1])!;
        const m = new THREE.Mesh(geo, mats[(t.i * 7 + t.j * 3) % mats.length]); m.scale.set(t.w, t.h, t.d);
        m.castShadow = m.receiveShadow = true; this.studio.add(m); this.tiles.push({ mesh: m, bi, i: this.tiles.length });
        m.userData.d = Math.hypot(t.x, t.z);
      }
      if (b.kind === "pedestal") this.pedIdx = bi;
    });
    // the six floor panels nearest the centre become the comic page in the finale
    const order = this.tiles.map((t) => t.i).sort((a, b) => this.tiles[a].mesh.userData.d - this.tiles[b].mesh.userData.d || a - b);
    this.pageSlot = this.tiles.map(() => -1); order.slice(0, PAGE.length).forEach((ti, k) => (this.pageSlot[ti] = k));
    this.pedestal = new THREE.Mesh(new THREE.CylinderGeometry(1.0, 1.0, 0.6, 64), comicMat({ color: "#2a2c33", metalness: 0.85, roughness: 0.3, comic: "#ffd21f", shade: "#ff3b2f" }));
    this.pedestal.castShadow = this.pedestal.receiveShadow = true; this.studio.add(this.pedestal);
    this.scene.add(this.studio);
  }
  buildLetters() {
    this.bake.meta.bodies.forEach((b: any, bi: number) => { if (b.kind === "letter") this.letterIdx[b.ref] = bi; });
    NOISE_WORDS.forEach((w: any, i: number) => {
      const g = buildWordGeometry(THREE, TextGeometry, this.fonts, w, { curveSegments: 8, bevelSegments: 4 });
      const c = new THREE.Color(w.color); const shade = c.clone().offsetHSL(0.04, 0, -0.25);
      const m = new THREE.Mesh(g, comicMat({ color: w.color, roughness: 0.32, metalness: 0.05, always: true, comic: w.color, shade: "#" + shade.getHexString() }));
      m.castShadow = true; setLayer(m, LAYER_ALWAYS); this.letters.push(m); this.scene.add(m);
      // the anti-phase twin: mirrored, colour inverted
      const inv = new THREE.Color(1 - c.r, 1 - c.g, 1 - c.b);
      const t = new THREE.Mesh(g, comicMat({ color: inv, roughness: 0.3, always: true, comic: inv, shade: "#0b0b14", emissive: inv, emissiveIntensity: 0.4 }));
      t.scale.x = -1; t.visible = false; setLayer(t, LAYER_ALWAYS); this.twins.push(t); this.scene.add(t);
    });
  }
  buildCity() {
    const { blocks } = cityLayout();
    const mat = comicMat({ color: "#e9e1cf", roughness: 0.75, tex: Tex.Windows, always: true, comic: "#ffffff", shade: "#1d6bff" });
    this.blocks = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), mat, blocks.length);
    this.blocks.castShadow = this.blocks.receiveShadow = true;
    const idx: number[] = new Array(blocks.length);
    this.bake.meta.bodies.forEach((b: any, bi: number) => { if (b.kind === "block") idx[b.ref] = bi; });
    this.blockIdx = idx;
    blocks.forEach((bl: any, i: number) => this.blocks.setColorAt(i, new THREE.Color(bl.color)));
    this.blocks.userData.dims = blocks.map((b: any) => [b.w, b.h, b.d]);
    this.city.add(this.blocks);
    // far city ring (static)
    let s = 4242; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    const far = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), mat, 420); const M4 = new THREE.Matrix4();
    const pal = ["#f4e9d0", "#ffd21f", "#19c3ff", "#ff5a4a", "#e8e2d4", "#8fd6ff", "#ffb36b"];
    for (let i = 0; i < 420; i++) {
      const a = rnd() * Math.PI * 2, r = 34 + rnd() * 90; const h = 4 + rnd() * (r < 60 ? 22 : 34);
      const w = 3 + rnd() * 4, d = 3 + rnd() * 4;
      M4.compose(new THREE.Vector3(Math.cos(a) * r, CITY_Y + h / 2, Math.sin(a) * r), new THREE.Quaternion(), new THREE.Vector3(w, h, d));
      far.setMatrixAt(i, M4); far.setColorAt(i, new THREE.Color(pal[Math.floor(rnd() * pal.length)]));
    }
    far.receiveShadow = true; this.city.add(far);
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(600, 600), comicMat({ color: "#d8cfbd", roughness: 0.9, tex: Tex.Street, always: true, comic: "#e9dfc8", shade: "#ff9a3c" }));
    ground.rotation.x = -Math.PI / 2; ground.position.y = CITY_Y; ground.receiveShadow = true; this.city.add(ground);
    setLayer(this.city, LAYER_ALWAYS); this.scene.add(this.city);
  }
  buildProduct() {
    this.xm = buildXM6(); this.scene.add(this.xm.root);
    // wipe origin = right cup feed-forward mic in the folded pose
    this.applyProduct(CUE.wipeStart); this.xm.root.updateMatrixWorld(true);
    this.xm.sides[1].mics[0].getWorldPosition(this.wipeCenter);
    // mic used for the dive = same mic in the hero hover pose
    this.applyProduct(O(940)); this.xm.root.updateMatrixWorld(true);
    this.xm.sides[1].mics[0].getWorldPosition(this.micWorld);
  }
  buildTunnel() {
    const g = this.tunnel; g.position.copy(T0);
    const ringGeo = new THREE.TorusGeometry(3.6, 0.07, 8, 96);
    const ringMat = comicMat({ color: "#0b1c3a", roughness: 0.4, metalness: 0.6, always: true, comic: "#19c3ff", shade: "#0b0b14", emissive: "#0a3a66", emissiveIntensity: 0.8 });
    const rings = new THREE.InstancedMesh(ringGeo, ringMat, 70); const M4 = new THREE.Matrix4();
    for (let i = 0; i < 70; i++) { M4.makeTranslation(0, 0, 2 - i * 1.0); rings.setMatrixAt(i, M4); rings.setColorAt(i, new THREE.Color(i % 4 === 0 ? "#ffd21f" : "#ffffff")); }
    setLayer(rings, LAYER_ALWAYS); g.add(rings);
    this.wallMat = new THREE.ShaderMaterial({ vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`, fragmentShader: WALL_FS, uniforms: { uTime: G.uTime }, side: THREE.BackSide, fog: false });
    const wall = new THREE.Mesh(new THREE.CylinderGeometry(4.2, 4.2, 90, 64, 1, true), this.wallMat); wall.rotation.x = Math.PI / 2; wall.position.z = -40; setLayer(wall, LAYER_FX); g.add(wall);
    const mk = (mode: number, color: string, y: number) => {
      const m = new THREE.ShaderMaterial({ vertexShader: TUBE_VS, fragmentShader: TUBE_FS, uniforms: { uSign: { value: 1 }, uMode: { value: mode }, uChipZ: { value: 34 }, uErr: { value: 1.6 }, uColor: { value: new THREE.Color(color) } }, fog: false });
      const geo = new THREE.CylinderGeometry(0.1, 0.1, 90, 12, 900, true); geo.translate(0, -45 + 3, 0);
      const mesh = new THREE.Mesh(geo, m); mesh.rotation.x = Math.PI / 2; mesh.position.y = y; mesh.frustumCulled = false; setLayer(mesh, LAYER_FX); g.add(mesh); this.tubes.push(m);
    };
    mk(0, "#ff3b2f", 1.25); mk(1, "#19c3ff", -1.25); mk(2, "#ffffff", 0.0);
    // the QN3 processor the waves pass over
    const chip = new THREE.Group(); chip.position.set(0, -2.7, -34);
    const body = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.5, 3.2), comicMat({ color: "#111216", roughness: 0.3, metalness: 0.4, always: true, comic: "#1b2030", shade: "#ffd21f" }));
    chip.add(body);
    const pinMat = comicMat({ color: "#c9a24a", metalness: 1, roughness: 0.3, always: true, comic: "#ffd21f", shade: "#ff8a00" });
    for (let k = 0; k < 4; k++) for (let i = 0; i < 9; i++) {
      const pin = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.08, 0.5), pinMat); const a = (k * Math.PI) / 2; const o = -1.2 + i * 0.3;
      pin.position.set(Math.cos(a) * 1.8 - Math.sin(a) * o, -0.15, Math.sin(a) * 1.8 + Math.cos(a) * o); pin.rotation.y = -a + Math.PI / 2; chip.add(pin);
    }
    const tg = new TextGeometry("QN3", { font: this.fonts.latin, size: 0.9, depth: 0.12, curveSegments: 6, bevelEnabled: false });
    tg.computeBoundingBox(); const c = new THREE.Vector3(); tg.boundingBox!.getCenter(c); tg.translate(-c.x, -c.y, 0);
    const txt = new THREE.Mesh(tg, comicMat({ color: "#ffd21f", emissive: "#ffb000", emissiveIntensity: 1.2, always: true, comic: "#ffd21f", shade: "#ff3b2f" }));
    txt.rotation.x = -Math.PI / 2; txt.position.y = 0.26; chip.add(txt);
    setLayer(chip, LAYER_ALWAYS); g.add(chip);
    this.tunnelEnd = new THREE.Mesh(new THREE.CircleGeometry(3.7, 64), new THREE.MeshBasicMaterial({ color: new THREE.Color(3, 3.2, 3.6), toneMapped: false }));
    this.tunnelEnd.position.z = -62; setLayer(this.tunnelEnd, LAYER_FX); g.add(this.tunnelEnd);
    // data motes
    const n = 1400; const pos = new Float32Array(n * 3); let s = 77; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    for (let i = 0; i < n; i++) { const a = rnd() * 6.283, r = 1.2 + rnd() * 2.6; pos.set([Math.cos(a) * r, Math.sin(a) * r, 4 - rnd() * 70], i * 3); }
    const pg = new THREE.BufferGeometry(); pg.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    const pts = new THREE.Points(pg, new THREE.PointsMaterial({ color: "#7ff3ff", size: 0.06, toneMapped: false, fog: false }));
    setLayer(pts, LAYER_FX); g.add(pts);
    this.tunnel.visible = false; this.scene.add(this.tunnel);
  }
  buildChamber() {
    const g = this.chamber; g.position.copy(H);
    const sphMat = new THREE.ShaderMaterial({
      vertexShader: `varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
      fragmentShader: `varying vec3 vP; uniform float uOp;
        void main(){ vec3 n = normalize(vP); float lat = asin(n.y); float lon = atan(n.z, n.x);
          float gl = max(step(0.97, fract(lat * 12.0)), step(0.97, fract(lon * 12.0)));
          vec2 fc = gl_FragCoord.xy / 10.0; float dd = length(fract(fc) - 0.5); float dots = 1.0 - smoothstep(0.12, 0.2, dd);
          vec3 c = vec3(0.012, 0.03, 0.08) + vec3(0.05, 0.3, 0.6) * gl * 0.5 + vec3(0.02, 0.08, 0.16) * dots * (1.0 - abs(n.y));
          gl_FragColor = vec4(c, uOp); }`,
      uniforms: { uOp: { value: 0 } }, side: THREE.BackSide, transparent: true, depthWrite: false, fog: false,
    });
    this.chamberSphere = new THREE.Mesh(new THREE.SphereGeometry(17, 48, 24), sphMat); setLayer(this.chamberSphere, LAYER_FX); g.add(this.chamberSphere);
    const rmat = comicMat({ color: "#3a3f4a", metalness: 0.9, roughness: 0.3, tex: Tex.Brushed, always: true, comic: "#8a93a6", shade: "#19c3ff" });
    const bmat = comicMat({ color: "#2a2d35", metalness: 0.8, roughness: 0.4, always: true, comic: "#ffd21f", shade: "#ff3b2f" });
    [[3.4, 2.4], [4.3, 0.0], [3.4, -2.4]].forEach(([r, y], k) => {
      const ring = new THREE.Group(); ring.position.set(0, y, 0);
      const t = new THREE.Mesh(new THREE.TorusGeometry(r, 0.06, 10, 160), rmat); t.rotation.x = Math.PI / 2; ring.add(t);
      const t2 = new THREE.Mesh(new THREE.TorusGeometry(r + 0.35, 0.025, 8, 160), rmat); t2.rotation.x = Math.PI / 2; ring.add(t2);
      for (let i = 0; i < 16; i++) {
        const b = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.16, 0.5), bmat); const a = (i / 16) * Math.PI * 2;
        b.position.set(Math.cos(a) * (r + 0.18), 0, Math.sin(a) * (r + 0.18)); b.rotation.y = -a; ring.add(b);
      }
      ring.userData.k = k; g.add(ring); this.chamberRings.push(ring);
    });
    this.chamberRings.forEach((r) => setLayer(r, LAYER_ALWAYS));
    this.chamber.visible = false; this.scene.add(this.chamber);
  }
  buildTitles() {
    const mat = comicMat({ color: "#ffd21f", roughness: 0.3, always: true, comic: "#ffe14a", shade: "#ff3b2f" });
    const side = comicMat({ color: "#ff3b2f", roughness: 0.4, always: true, comic: "#ff3b2f", shade: "#8a0f2a" });
    TITLE_TEXT.forEach((ch: string, i: number) => {
      const g = new TextGeometry(ch, { font: this.fonts.cjk, size: 0.32, depth: 0.16, curveSegments: 8, bevelEnabled: true, bevelThickness: 0.03, bevelSize: 0.02, bevelSegments: 3 });
      g.computeBoundingBox(); const c = new THREE.Vector3(); g.boundingBox!.getCenter(c); g.translate(-c.x, -c.y, -c.z);
      const m = new THREE.Mesh(g, [mat, side]); m.castShadow = true; m.visible = false; setLayer(m, LAYER_ALWAYS);
      this.titles.push(m); this.scene.add(m);
    });
  }
  buildFX() {
    // ring pool: specs filled per frame
    const ringGeo = new THREE.RingGeometry(0.93, 1, 128); ringGeo.rotateX(-Math.PI / 2);
    for (let i = 0; i < 40; i++) { const m = new THREE.Mesh(ringGeo, inkMat("#7ff3ff", 1, true)); m.visible = false; m.frustumCulled = false; setLayer(m, LAYER_FX); this.scene.add(m); this.rings.push({ m, spec: null }); }
    // particles: impacts, bursts, lock sparks
    const P: number[] = [], V: number[] = [], S: number[] = [], C: number[] = [], Z: number[] = [], L: number[] = [];
    let s = 9; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    const add = (o: THREE.Vector3, start: number, n: number, col: THREE.Color, speed: number, size: number, life: number, up = 1) => {
      for (let i = 0; i < n; i++) {
        const a = rnd() * 6.283, e = rnd() * 1.2 * up, sp = speed * (0.4 + rnd() * 0.8);
        P.push(o.x, o.y, o.z); V.push(Math.cos(a) * Math.cos(e) * sp, Math.sin(e) * sp + speed * 0.3 * up, Math.sin(a) * Math.cos(e) * sp);
        S.push(start + rnd() * 2); const cc = rnd() < 0.25 ? new THREE.Color("#0b0b14") : col; C.push(cc.r, cc.g, cc.b); Z.push(size * (0.5 + rnd())); L.push(life * (0.6 + rnd() * 0.6));
      }
    };
    const pos = new THREE.Vector3(), q = new THREE.Quaternion();
    for (const e of this.bake.meta.events) {
      if (e.kind !== "letter") continue;
      this.bodyAt(this.letterIdx[e.i], e.f, pos, q);
      const col = new THREE.Color(NOISE_WORDS[e.i].color);
      add(pos.clone().setY(pos.y - 0.2), e.f, e.city ? 70 : Math.min(40, Math.round(e.v)), col, e.city ? 14 : 4 + e.v * 0.12, e.city ? 1.1 : 0.45, e.city ? 1.6 : 0.8);
    }
    // anti-phase bursts at the drop
    NOISE_WORDS.forEach((w: any, i: number) => {
      this.bodyAt(this.letterIdx[i], PHYS_END, pos, q); const bf = this.burstFrame(i);
      add(pos.clone(), bf, 110, new THREE.Color(w.color), 16, 1.3, 1.4);
      const c = new THREE.Color(w.color); add(pos.clone(), bf, 60, new THREE.Color(1 - c.r, 1 - c.g, 1 - c.b), 12, 1.0, 1.2);
    });
    // reassembly lock sparks (world positions computed from the posed model)
    CUE.locks.forEach((lf: number, k: number) => {
      this.applyProduct(lf); this.xm.root.updateMatrixWorld(true);
      for (const sd of this.xm.sides) {
        const obj = k < 7 ? sd.parts[k] : sd.cup; obj.getWorldPosition(pos);
        add(pos.clone(), lf, 26, new THREE.Color(k % 2 ? "#ffd21f" : "#7ff3ff"), 5, 0.35, 0.5, 0.4);
      }
    });
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); geo.setAttribute("aVel", new THREE.Float32BufferAttribute(V, 3));
    geo.setAttribute("aStart", new THREE.Float32BufferAttribute(S, 1)); geo.setAttribute("aCol", new THREE.Float32BufferAttribute(C, 3));
    geo.setAttribute("aSize", new THREE.Float32BufferAttribute(Z, 1)); geo.setAttribute("aLife", new THREE.Float32BufferAttribute(L, 1));
    this.pU = { uFrame: { value: 0 }, uScale: { value: 900 } };
    this.particles = new THREE.Points(geo, new THREE.ShaderMaterial({ vertexShader: PARTICLE_VS, fragmentShader: PARTICLE_FS, uniforms: this.pU, fog: false }));
    this.particles.frustumCulled = false; setLayer(this.particles, LAYER_FX); this.scene.add(this.particles);
  }
  buildRain() {
    // a meteor shower of small noise glyphs whose density follows the energy parabola
    const glyphs: [string, string, string][] = [["嗡", "cjk", "#ffd21f"], ["叭", "cjk", "#ff3b2f"], ["轰", "cjk", "#ff2d6f"], ["滋", "cjk", "#9b5cff"], ["咚", "cjk", "#19c3ff"], ["BZZ", "latin", "#19c3ff"], ["BEEP", "latin", "#ff8a00"], ["!", "latin", "#b6ff1f"]];
    let s = 2024; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    const M4 = new THREE.Matrix4();
    glyphs.forEach(([txt, font, col]) => {
      const g = new TextGeometry(txt, { font: this.fonts[font], size: 0.9, depth: 0.3, curveSegments: 3, bevelEnabled: true, bevelThickness: 0.04, bevelSize: 0.03, bevelSegments: 1 });
      g.computeBoundingBox(); const c = new THREE.Vector3(); g.boundingBox!.getCenter(c); g.translate(-c.x, -c.y, -c.z);
      const N = 26; const mesh = new THREE.InstancedMesh(g, comicMat({ color: col, roughness: 0.35, always: true, comic: col, shade: "#0b0b14" }), N);
      mesh.frustumCulled = false; setLayer(mesh, LAYER_ALWAYS); this.scene.add(mesh);
      const items = [];
      for (let i = 0; i < N; i++) {
        // sample start times with energy weighting (rejection sampling on the parabola)
        let st = 0; for (let k = 0; k < 40; k++) { st = 470 + rnd() * (CUE.dive - 470); if (rnd() < energy(st) ** 2) break; }
        const a = rnd() * Math.PI * 2; const city = st > CUE.floorBreak - 20;
        const r = city ? 5 + rnd() * 26 : 9 + rnd() * 22;
        items.push({ s: st, x: Math.cos(a) * r, z: Math.sin(a) * r, y0: city ? 4 + rnd() * 10 : 18 + rnd() * 10, y1: city ? CITY_Y + 0.4 : -12, dur: city ? 52 + rnd() * 20 : 40 + rnd() * 15, ax: new THREE.Vector3(rnd() - 0.5, rnd() - 0.5, rnd() - 0.5).normalize(), spin: 0.08 + rnd() * 0.15, sc: 0.6 + rnd() * 1.1 });
        M4.makeScale(0, 0, 0); mesh.setMatrixAt(i, M4);
      }
      this.rain.push({ mesh, items });
    });
  }
  updateRain(f: number) {
    const M4 = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), sv = new THREE.Vector3();
    for (const { mesh, items } of this.rain) {
      items.forEach((it, i) => {
        const t = (f - it.s) / it.dur;
        if (t < 0 || t > 1.15 || f >= CUE.tunnelIn) { M4.makeScale(0, 0, 0); mesh.setMatrixAt(i, M4); return; }
        const tt = Math.min(1, t); p.set(it.x, lerp(it.y0, it.y1, tt * tt), it.z);
        q.setFromAxisAngle(it.ax, (f - it.s) * it.spin);
        const sq = t > 1 ? Math.max(0, 1 - (t - 1) / 0.15) : 1; sv.set(it.sc, it.sc * (t > 1 ? 0.5 + 0.5 * sq : 1), it.sc).multiplyScalar(sq || 0.0001);
        M4.compose(p, q, sv); mesh.setMatrixAt(i, M4);
      });
      mesh.instanceMatrix.needsUpdate = true;
    }
  }
  // comic split-screen layouts at the peak; returns panel rects (px, top-left origin) with a camera role
  panelLayout(f: number): { x: number; y: number; w: number; h: number; role: string }[] {
    const W = this.W, Hh = this.Hh, g = 14;
    const full = [{ x: 0, y: 0, w: W, h: Hh, role: "main" }];
    const two = (r1: string, r2: string, split = 0.56) => [{ x: 0, y: 0, w: W, h: Math.round(Hh * split) - g / 2, role: r1 }, { x: 0, y: Math.round(Hh * split) + g / 2, w: W, h: Hh - Math.round(Hh * split) - g / 2, role: r2 }];
    const three = (r1: string, r2: string, r3: string) => [{ x: 0, y: 0, w: W, h: 1060, role: r1 }, { x: 0, y: 1060 + g, w: W / 2 - g / 2, h: Hh - 1060 - g, role: r2 }, { x: W / 2 + g / 2, y: 1060 + g, w: W / 2 - g / 2, h: Hh - 1060 - g, role: r3 }];
    const four = (r: string[]) => [{ x: 0, y: 0, w: W / 2 - g / 2, h: Hh / 2 - g / 2, role: r[0] }, { x: W / 2 + g / 2, y: 0, w: W / 2 - g / 2, h: Hh / 2 - g / 2, role: r[1] }, { x: 0, y: Hh / 2 + g / 2, w: W / 2 - g / 2, h: Hh / 2 - g / 2, role: r[2] }, { x: W / 2 + g / 2, y: Hh / 2 + g / 2, w: W / 2 - g / 2, h: Hh / 2 - g / 2, role: r[3] }];
    const side = (r1: string, r2: string, r3: string) => [{ x: 0, y: 0, w: 640, h: Hh, role: r1 }, { x: 640 + g, y: 0, w: W - 640 - g, h: Hh / 2 - g / 2, role: r2 }, { x: 640 + g, y: Hh / 2 + g / 2, w: W - 640 - g, h: Hh / 2 - g / 2, role: r3 }];
    const B = 28.125;
    if (f >= 1030 && f < 1030 + B) return two("main", "letter:4");
    if (f >= 1030 + B && f < 1030 + 2 * B) return three("main", "letter:1", "letter:7");
    if (f >= 1030 + 2 * B && f < 1125) return four(["main", "letter:0", "letter:9", "letter:3"]);
    if (f >= CUE.explode + 26 && f < CUE.labels[0]) return side("main", "part:2", "part:4");
    if (f >= CUE.locks[0] && f < CUE.finalLock) {
      const k = Math.floor((f - CUE.locks[0]) / B);
      if (k % 2 === 0) return two("main", "part:" + Math.min(6, 2 + k), 0.6);
    }
    return full;
  }
  setupPanelCam(cam: THREE.PerspectiveCamera, role: string, f: number) {
    const [kind, idx] = role.split(":"); const i = Number(idx);
    const p = new THREE.Vector3(), q = new THREE.Quaternion();
    if (kind === "letter") {
      this.bodyAt(this.letterIdx[i], Math.min(f, PHYS_END), p, q);
      const out = new THREE.Vector3(p.x, 0, p.z).normalize(); const a = (f - 1000) * 0.02 + i;
      cam.position.copy(p).addScaledVector(out, 3.2).add(new THREE.Vector3(Math.cos(a) * 1.5, 1.6, Math.sin(a) * 1.5));
      cam.fov = 50; cam.up.set(0, 1, 0); cam.lookAt(p);
    } else if (kind === "part") {
      this.xm.sides[1].parts[i].getWorldPosition(p); const a = (f - 1400) * 0.03 + i;
      cam.position.copy(p).add(new THREE.Vector3(Math.cos(a) * 2.0, 1.4, Math.sin(a) * 2.0 + 1.0));
      cam.fov = 42; cam.up.set(0, 1, 0); cam.lookAt(p);
    }
    cam.near = 0.05; cam.far = 1500;
  }
  partWorld(k: number, side = 1) { const p = new THREE.Vector3(); this.xm.sides[side].parts[k].getWorldPosition(p); return p; }
  hingeScreen(side: number) { const p = new THREE.Vector3(); this.xm.sides[side].fold.getWorldPosition(p); return this.project(p); }
  micScreen(side: number, k: number) { const p = new THREE.Vector3(); this.xm.sides[side].mics[k].getWorldPosition(p); return this.project(p); }
  tubeScreen(sign: number) { return this.project(new THREE.Vector3(T0.x + 0.4, T0.y + 1.25 * sign, this.cam.position.z - 9)); }
  buildChoreo() {
    // Anime.js timelines, seeked per frame. exOut fans parts out, exIn brings each back (product = out * (1 - in)).
    for (let k = 0; k < 7; k++) { this.exOut["p" + k] = 0; this.exOut["s" + k] = 0; this.exIn["p" + k] = 0; }
    this.exOut.cup = 0; this.exIn.cup = 0;
    this.tlOut = createTimeline({ autoplay: false });
    this.tlOut.add(this.exOut, { cup: [0, 1], duration: 22 * MS, ease: "outBack(1.6)" }, (CUE.explode - CUE.explode) * MS);
    for (let k = 0; k < 7; k++) {
      this.tlOut.add(this.exOut, { ["p" + k]: [0, 1], ["s" + k]: [0, (k % 2 ? 1 : -1) * 0.9], duration: 42 * MS, ease: "outBack(1.3)" }, (8 + (6 - k) * 5) * MS);
    }
    this.tlIn = createTimeline({ autoplay: false });
    CUE.locks.forEach((lf: number, k: number) => {
      const key = k < 7 ? "p" + k : "cup";
      this.tlIn.add(this.exIn, { [key]: [0, 1], duration: 11 * MS, ease: "inCubic" }, (lf - 11 - CUE.locks[0]) * MS);
    });
  }
  buildCamera() {
    const m = this.micWorld; const out = new THREE.Vector3(1, 0.25, 0.55).normalize();
    const near1 = m.clone().addScaledVector(out, 1.2), near2 = m.clone().addScaledVector(out, 0.16);
    const A = (f: number, p: number[], t: number[], fov?: number, roll?: number, stop?: boolean): Key => ({ f: O(f), p, t, fov, roll, stop });
    this.keysA = [
      A(0, [0.3, 3.1, 7.4], [0.25, 1.0, 0.7], 40), A(22, [0.35, 3.05, 7.1], [0.3, 0.95, 0.8]),
      A(70, [2.8, 3.3, 6.4], [0.3, 1.0, 0]), A(170, [-1.8, 6.4, 8.2], [0, 0.6, 0], 42), A(290, [0.4, 10.8, 6.8], [0, 0.2, 0.3], 44),
      A(330, [1.4, 7.0, 7.0], [0, 1.0, 0]), A(372, [3.2, 3.6, 6.0], [0, 1.35, 0], 38), A(430, [5.6, 2.4, 3.6], [0, 1.45, 0]), A(462, [0.6, 2.7, 7.4], [0, 1.5, 0]),
      A(495, [-4.4, 2.5, 5.0], [0, 1.55, 0]), A(545, [0.8, 2.0, 6.6], [0, 1.55, 0], 36), A(590, [0.5, 1.95, 6.0], [0, 1.6, 0], 36),
      A(640, [0.2, 9.5, 6.5], [0, -14, 0], 50), A(690, [7, -24, 22], [0, -45, 0], 48), A(728, [17, -49, 29], [0, -57, 0], 46),
      A(765, [13, -52, 25], [0, -42, 0], 54), A(805, [2, -24, 15], [0, -60, 0], 52), A(885, [-3, -26, 12], [0, -60, -1], 52),
      A(905, [-4, -30, 24], [0, -48, 0], 48), A(928, [4.5, -6, 13], [0, 0, 0], 44),
      A(946, near1.toArray(), m.toArray(), 40), A(959, near2.toArray(), m.toArray(), 38),
    ];
    const t = (x: number, y: number, z: number) => [T0.x + x, T0.y + y, T0.z + z];
    this.keysB = [
      { f: O(960), p: t(0, 0.4, 5), t: t(0, 0, -10), fov: 70, roll: 0 }, { f: O(1000), p: t(0, 0.3, -6), t: t(0, 0, -20), fov: 62 },
      { f: O(1060), p: t(0, 0.6, -24), t: t(0, -1.2, -36), fov: 55, roll: 0 }, { f: O(1080), p: t(0, 0.4, -31), t: t(0, -0.6, -44), roll: 0 },
      { f: O(1120), p: t(0, 0.2, -42), t: t(0, 0, -56), roll: Math.PI * 2 }, { f: O(1190), p: t(0, 0, -61.5), t: t(0, 0, -70), fov: 50, roll: Math.PI * 2 },
    ];
    const h = (x: number, y: number, z: number) => [H.x + x, H.y + y, H.z + z];
    this.keysC = [
      A(1190, h(0.6, 2.7, 2.7), h(0, 0.8, 0), 40), A(1262, h(0.8, 5.6, 8.6), h(0, 1.2, 0), 44), A(1300, h(3.0, 5.8, 7.4), h(0, 2.2, 0), 40),
      A(1450, h(2.4, 2.8, 8.6), h(0, 0.5, 0), 40), A(1505, h(0.5, 5.0, 13.8), h(0, 0, 0), 46), A(1575, h(0.3, 2.6, 7.4), h(0, 0.1, 0), 40),
      A(1625, h(0.4, 0.7, 7.6), h(0, 0.05, 0), 38, 0, true), A(1700, h(0.4, 0.7, 7.6), h(0, 0.05, 0), 38, 0, true),
      A(1740, [0, 15, 19], [0, -38, 0], 56), A(1792, [15, -40, 31], [0, -57, 0], 48), A(1832, [8, -50, 18], [0, -50, 0], 50),
      A(1882, [2, 0.8, 9], [0, 0.6, 0], 44), A(1905, [0.3, 1.9, 6.6], [0, 1.4, -0.5], 38),
      A(2000, [0.2, 1.65, 7.2], [0, 1.25, -0.6], 38), A(2150, [-0.25, 1.5, 7.7], [0, 1.1, -0.6], 38), A(2500, [0.05, 1.45, 8.1], [0, 1.1, -0.6], 38),
    ];
  }

  // ------------------------------------------------------------------ helpers
  bodyAt(bi: number, f: number, p: THREE.Vector3, q: THREE.Quaternion) {
    const fr = Math.max(0, Math.min(this.bake.meta.frames - 1, Math.round(f)));
    const o = (fr * this.bake.NB + bi) * 7; const d = this.bake.data;
    p.set(d[o], d[o + 1], d[o + 2]); q.set(d[o + 3], d[o + 4], d[o + 5], d[o + 6]);
  }
  burstFrame(i: number) {
    const p = new THREE.Vector3(), q = new THREE.Quaternion(); this.bodyAt(this.letterIdx[i], PHYS_END, p, q);
    return CUE.drop + 6 + Math.round(Math.hypot(p.x, p.z) / 1.6) + 8;
  }
  // bake frame for physics-driven objects: real time until 900, hold, rewind during act 6
  physFrame(f: number) {
    if (f <= PHYS_END) return f;
    if (f < CUE.rewind[0]) return PHYS_END;
    if (f < CUE.rewind[1]) { const s = ramp(f, CUE.rewind[0], CUE.rewind[1]); return PHYS_END - easeInOutCubic(s) * (PHYS_END - CUE.floorBreak); }
    return CUE.floorBreak;
  }

  applyProduct(f: number) {
    const xm = this.xm; const root = xm.root;
    // mechanism
    const fold = 1 - tw(0, 1, CUE.unfold[0], 24, f, Easing.Back.Out);
    const swL = 1 - tw(0, 1, CUE.unfold[1], 20, f, Easing.Back.Out), swR = 1 - tw(0, 1, CUE.unfold[2], 20, f, Easing.Back.Out);
    const ext = tw(0, 0.12, CUE.unfold[3], 18, f, Easing.Elastic.Out);
    xm.setPose({ fold, swivel: [swL, swR], ext });
    // position: on the pedestal, then hovering (artistic)
    const rise = tw(0, 1, CUE.unfold[0] - 10, 160, f, Easing.Cubic.InOut);
    root.position.set(0, lerp(PED_Y, H.y, rise), 0);
    if (f > O(560)) root.position.y += Math.sin((f - O(560)) * 0.035) * 0.04 * clamp((f - O(560)) / 40);
    // orientation
    const q = new THREE.Quaternion();
    const hero = tw(0, 1, CUE.unfold[4] - 6, 26, f, Easing.Back.Out);
    q.slerpQuaternions(this.qFold, this.qHero, clamp(hero, 0, 1.2));
    if (f >= CUE.tunnelOut && f < O(1640)) {
      const back = easeInOutCubic(ramp(f, CUE.finalLock + 6, CUE.silence[0] - 2));
      q.slerpQuaternions(this.qEx, this.qHero, back);
      root.position.x = -0.5 * (1 - back); // centre the exploded stack in the frame
    }
    if (f >= O(1640)) {
      // KV: slow turntable
      const yaw = -0.42 + Math.sin((f - O(1640)) * 0.004) * 0.18 + (f > O(1900) ? (f - O(1900)) * 0.0006 : 0);
      q.setFromEuler(new THREE.Euler(0.05, yaw, 0));
    }
    root.quaternion.copy(q);
    // exploded view
    let cup = 0; const parts: number[] = [], spin: number[] = [];
    if (f >= CUE.explode && f < CUE.finalLock + 30) {
      this.tlOut.seek((f - CUE.explode) * MS); this.tlIn.seek((f - CUE.locks[0]) * MS);
      const float = f > CUE.explodeEnd && f < CUE.locks[0] ? Math.sin((f - CUE.explodeEnd) * 0.05) * 0.04 : 0;
      cup = this.exOut.cup * (1 - (f >= CUE.locks[0] ? this.exIn.cup : 0));
      for (let k = 0; k < 7; k++) {
        const inn = f >= CUE.locks[0] ? this.exIn["p" + k] : 0;
        parts.push((this.exOut["p" + k] + float * (k + 1) * 0.3) * (1 - inn)); spin.push(this.exOut["s" + k] * (1 - inn));
      }
    }
    xm.setExplode(cup, parts, spin);
  }

  setRing(i: number, c: THREE.Vector3, r: number, op: number, color: string) {
    const R = this.rings[i]; R.m.visible = op > 0.001 && r > 0.001; R.m.position.copy(c); R.m.scale.setScalar(Math.max(r, 0.001));
    const m = R.m.material as THREE.MeshBasicMaterial; m.opacity = op; m.color.set(color);
  }

  // ------------------------------------------------------------------ per frame
  update(frame: number) {
    this.frame = frame;
    const f = frame >= CUE.silence[0] && frame < CUE.silence[1] ? CUE.silence[0] : frame; // the silence freezes time
    this.ft = f;
    G.uTime.value = f; this.pU.uFrame.value = f;
    const boil = Math.floor(frame / 3); // animate "on threes" like hand-drawn cels (keeps boiling in the freeze too)
    G.uBoilOff.value.set(((boil * 37) % 17) * 0.9, ((boil * 53) % 13) * 1.1); this.post.P.uBoil.value = boil % 64;
    this.post.P.uWobble.value = 1.6 + 4.5 * energy(f);

    // product
    this.applyProduct(f);
    const pingOn = f >= CUE.micPing - 10 && f < CUE.micPing + 70;
    this.xm.micGlow(pingOn ? 0.6 + 0.4 * Math.sin(f * 0.6) : f >= O(920) && f < O(960) ? 0.9 : 0);
    this.xm.root.visible = !(f >= CUE.tunnelIn && f < CUE.tunnelOut);

    // wipe real -> comic
    if (f < CUE.wipeStart) { G.uWipeRadius.value = -1; G.uComicAll.value = 0; }
    else if (f < CUE.wipeEnd) { G.uWipeRadius.value = easeInCubic(ramp(f, CUE.wipeStart, CUE.wipeEnd)) * 26 + 0.02; G.uComicAll.value = 0; }
    else { G.uWipeRadius.value = 999; G.uComicAll.value = 1; }
    G.uWipeCenter.value.copy(this.wipeCenter);
    G.uDesat.value = 0;

    // physics bodies
    const pf = this.physFrame(f); const p = new THREE.Vector3(), q = new THREE.Quaternion();
    this.letters.forEach((m, i) => {
      const bi = this.letterIdx[i]; const drop = this.bake.meta.bodies[bi].drop;
      const bf = this.burstFrame(i);
      m.visible = f >= drop - 2 && f < bf;
      this.bodyAt(bi, Math.min(f, PHYS_END), p, q); m.position.copy(p); m.quaternion.copy(q);
      // squash on landings
      let sq = 1;
      for (const e of this.bake.meta.events) if (e.kind === "letter" && e.i === i && f >= e.f && f < e.f + 10) sq = Math.min(sq, 1 - 0.28 * Math.sin(((f - e.f) / 10) * Math.PI) * Math.min(1, e.v / 30));
      m.scale.set(1 + (1 - sq) * 0.5, 1 + (1 - sq) * 0.5, sq);
      // twin flies in from the shockwave and slams into it
      const tw0 = bf - 10; const t = this.twins[i];
      t.visible = f >= tw0 && f < bf;
      if (t.visible) { const s = easeInCubic(ramp(f, tw0, bf)); const dir = new THREE.Vector3(p.x, 0, p.z).normalize(); t.position.copy(p).addScaledVector(dir, (1 - s) * 7).add(new THREE.Vector3(0, (1 - s) * 5, 0)); t.quaternion.copy(q); }
    });
    this.tiles.forEach((t) => {
      this.bodyAt(t.bi, pf, p, q); t.mesh.position.copy(p); t.mesh.quaternion.copy(q);
      // act 7: the floor panels become the comic page behind the hero
      if (f >= CUE.pageForm[0]) {
        const slot = this.pageSlot[t.i]; const used = slot >= 0;
        const st = CUE.pageForm[0] + (used ? slot * 7 : 4 + (t.i % 6) * 2);
        const s = clamp((f - st) / 34); const e = easeOutBack(s, 1.2);
        const P = used ? PAGE[slot] : null;
        const target = P ? new THREE.Vector3(P[0], P[1], -2.4) : new THREE.Vector3(p.x * 3, -26, p.z * 3);
        const tq = new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0));
        t.mesh.position.lerpVectors(p, target, used ? e : easeInCubic(s)); t.mesh.position.y += Math.sin(Math.min(1, s) * Math.PI) * 1.5;
        t.mesh.quaternion.slerpQuaternions(q, tq, clamp(e, 0, 1));
        const k = clamp(e, 0, 1.08);
        if (P) t.mesh.scale.set(lerp(1.83, P[2], k), 0.16, lerp(1.83, P[3], k)); else t.mesh.scale.setScalar(Math.max(0.001, 1 - s)).multiply(new THREE.Vector3(1.83, 0.22, 1.83));
      } else t.mesh.scale.set(1.83, 0.22, 1.83);
    });
    this.bodyAt(this.pedIdx, pf, p, q); this.pedestal.position.copy(p); this.pedestal.quaternion.copy(q);
    this.pedestal.scale.setScalar(f >= CUE.pageForm[0] ? 1 - easeInCubic(ramp(f, CUE.pageForm[0], CUE.pageForm[0] + 25)) + 0.0001 : 1);
    const M4 = new THREE.Matrix4(); const dims = this.blocks.userData.dims;
    for (let i = 0; i < this.blockIdx.length; i++) {
      this.bodyAt(this.blockIdx[i], pf, p, q); M4.compose(p, q, new THREE.Vector3(dims[i][0], dims[i][1], dims[i][2])); this.blocks.setMatrixAt(i, M4);
    }
    this.blocks.instanceMatrix.needsUpdate = true;
    this.city.visible = f >= O(560) && !(f >= CUE.tunnelIn && f < CUE.tunnelOut) && !(f >= CUE.explode + 12 && f < CUE.finalLock + 10);
    this.studio.visible = !(f >= CUE.tunnelIn && f < CUE.tunnelOut);

    // tunnel
    this.tunnel.visible = f >= CUE.tunnelIn && f < CUE.tunnelOut;
    this.tubes.forEach((m) => { m.uniforms.uErr.value = 1.7; });
    // chamber
    this.chamber.visible = f >= CUE.tunnelOut && f < CUE.silence[0];
    const chOp = ramp(f, CUE.tunnelOut, CUE.tunnelOut + 6) * (1 - ramp(f, CUE.finalLock + 8, CUE.silence[0] - 4));
    (this.chamberSphere.material as THREE.ShaderMaterial).uniforms.uOp.value = chOp;
    this.chamberRings.forEach((r) => {
      const k = r.userData.k; const open = easeOutBack(clamp((f - CUE.explode - k * 8) / 30), 1.4) * (1 - easeInCubic(ramp(f, CUE.finalLock + 4 + k * 3, CUE.silence[0] - 4)));
      r.scale.setScalar(Math.max(0.001, open)); r.rotation.y = (f - CUE.explode) * 0.012 * (k % 2 ? -1 : 1);
    });

    // titles
    this.titles.forEach((m, i) => {
      const st = CUE.title[i] - 14; m.visible = f >= st;
      const y = tw(3.2, 0, st, 14, f, Easing.Bounce.Out);
      m.position.set((i - 2) * 0.43, 0.3 + y, 1.3); m.rotation.set(-0.08, (i - 2) * -0.06, (1 - clamp((f - st) / 14)) * (i % 2 ? 0.4 : -0.4));
    });

    // rings: studio impacts, city impacts, radar, drop shockwaves, locks
    let ri = 0; const ev = this.bake.meta.events;
    for (const e of ev) {
      if (e.kind !== "letter" || ri >= 18) continue;
      const age = f - e.f; if (age < 0 || age > 24) continue;
      this.bodyAt(this.letterIdx[e.i], e.f, p, q);
      const s = easeOutCubic(age / 24); this.setRing(ri++, new THREE.Vector3(p.x, e.city ? CITY_Y + 0.15 : 0.02, p.z), (e.city ? 9 : 2.2) * s * Math.min(1.2, e.v / 30), (1 - s) * 0.9, e.city ? "#ffd21f" : "#ffffff");
    }
    for (let k = 0; k < 12; k++) {
      const st = CUE.micPing + k * 3; const s = ramp(f, st, st + 46);
      const c = new THREE.Vector3(0, lerp(H.y, CITY_Y + 2.5, easeOutCubic(s)), 0);
      this.setRing(ri++, c, lerp(0.8, 46, easeOutCubic(s)), s > 0 && s < 1 ? (1 - s) * 0.85 : 0, "#7ff3ff");
    }
    for (let k = 0; k < 4; k++) {
      const st = CUE.drop + k * 7; const s = ramp(f, st, st + 40);
      const c = new THREE.Vector3(0, lerp(H.y - 0.5, CITY_Y + 1, easeOutCubic(s)), 0);
      this.setRing(ri++, c, lerp(1, 70, easeOutCubic(s)), s > 0 && s < 1 ? (1 - s) : 0, k % 2 ? "#ffffff" : "#19c3ff");
    }
    { const s = ramp(f, CUE.finalLock, CUE.finalLock + 22); this.setRing(ri++, H.clone(), lerp(0.5, 9, easeOutCubic(s)), s > 0 && s < 1 ? 1 - s : 0, "#ffd21f"); }
    { const s = ramp(f, CUE.endHit, CUE.endHit + 30); this.setRing(ri++, new THREE.Vector3(0, 0.6, 0), lerp(0.5, 7, easeOutCubic(s)), s > 0 && s < 1 ? 1 - s : 0, "#ffffff"); }
    for (; ri < this.rings.length; ri++) this.rings[ri].m.visible = false;

    this.updateRain(f);
    this.updateLook(f, frame);
    this.updateCamera(f);
    // comic panels for the peak
    const lay = this.panelLayout(f);
    this.views = lay.map((r, k) => {
      if (r.role === "main") return { cam: this.cam, x: r.x, y: r.y, w: r.w, h: r.h };
      const c = this.panelCams[k]; this.setupPanelCam(c, r.role, f); return { cam: c, x: r.x, y: r.y, w: r.w, h: r.h };
    });
    // style clash: several media share the frame, cut along the schedule
    const lp = this.project(this.xm.root.position.clone().add(new THREE.Vector3(0, 0.15, 0)));
    const impacts = this.bake.meta.events.filter((e: any) => e.kind === "letter" && e.v > 15).map((e: any) => e.f);
    const ss = styleSchedule(f, { lens: [lp.x, lp.y], panels: this.views.length > 1 ? this.views.map((v) => [v.x, v.y, v.w, v.h]) : [], impacts });
    const P = this.post.P;
    P.uMode.value = ss.mode; P.uSty.value = ss.sty; P.uLens.value.set(ss.lens[0], ss.lens[1], ss.lens[2]); P.uAng.value = ss.ang;
    P.uCells.value = ss.cells; P.uSeed.value = ss.seed; P.uStripW.value = ss.stripW; P.uScroll.value = ss.scroll; P.uSeam.value = ss.seam; P.uGlitch.value = ss.glitch;
    P.uPanelN.value = ss.panels.length; ss.panels.forEach((r, i) => P.uPanels.value[i].set(r[0], r[1], r[2], r[3]));
  }

  updateLook(f: number, frame: number) {
    const P = this.post.P; const bd = this.bdU;
    // backdrop: studio -> comic sky -> (tunnel) -> blueprint -> sky -> KV burst
    bd.uSky.value = clamp(ramp(f, O(320), O(372))); bd.uBurst.value = ramp(f, CUE.pageForm[0], CUE.pageForm[0] + 70); bd.uBlue.value = 0;
    bd.uPaper.value = frame >= CUE.silence[0] && frame < CUE.silence[1] ? 1 : 0;
    // fog only matters for the city
    const fog = this.scene.fog as THREE.Fog; fog.near = 70; fog.far = 300; fog.color.set(f > CUE.rewind[1] ? "#ffd9a0" : "#fff0d0");
    // misregistration = noise level
    let mis = 0;
    if (f < CUE.drop) {
      mis = 0.5 + 7 * energy(f); // misregistration follows the energy parabola
      for (const e of this.bake.meta.events) if (e.kind === "letter" && f >= e.f && f < e.f + 20) mis += (e.city ? 5 : 7) * Math.exp(-(f - e.f) / 4) * Math.min(1, e.v / 30);
    }
    P.uMisreg.value = mis;
    // flashes
    const flash = (at: number, dur: number, amp: number) => (f >= at && f < at + dur ? amp * (1 - (f - at) / dur) : 0);
    let fl = flash(O(25), 8, 0.35) + flash(CUE.unfold[4], 10, 0.35) + flash(CUE.tunnelOut - 4, 14, 1) + flash(CUE.finalLock, 16, 0.85) + flash(CUE.drop, 24, 1) + flash(CUE.endHit, 18, 0.6) + flash(CUE.floorBreak, 6, 0.4);
    for (const lf of CUE.locks) fl += flash(lf, 5, 0.18);
    for (const tf of CUE.title) fl += flash(tf, 5, 0.12);
    P.uFlash.value = clamp(fl); P.uFlashColor.value.set(f >= CUE.drop && f < CUE.drop + 24 ? "#e9fbff" : "#ffffff");
    // speed lines
    const sp = (a: number, b: number, amp: number) => (f >= a && f < b ? amp * Math.sin(((f - a) / (b - a)) * Math.PI) : 0);
    P.uSpeed.value = sp(O(600), O(650), 0.7) + sp(O(680), O(730), 0.5) + sp(O(900), O(958), 0.8) + sp(O(960), O(1010), 0.9) + sp(O(1110), O(1188), 0.6) + sp(O(1700), O(1735), 0.9) + sp(O(1830), O(1885), 0.8);
    P.uSpeedC.value.set(0.5, 0.5);
    // iris: close on the mic, open in the tunnel
    if (f >= O(948) && f < CUE.tunnelIn) {
      const pr = this.project(this.micWorld); const s = ramp(f, O(948), CUE.tunnelIn - 1);
      P.uIris.value.set(pr.x / this.W, 1 - pr.y / this.Hh, lerp(0.7, 0.0, easeInCubic(s)), 1);
    } else if (f >= CUE.tunnelIn && f < CUE.tunnelIn + 15) P.uIris.value.set(0.5, 0.5, lerp(0, 1.1, easeOutCubic(ramp(f, CUE.tunnelIn, CUE.tunnelIn + 15))), 1);
    else P.uIris.value.w = 0;
    // silence: printed freeze frame
    const sil = frame >= CUE.silence[0] && frame < CUE.silence[1];
    P.uPrint.value = sil ? 1 : 0; P.uSat.value = sil ? 0 : 1; P.uDesat.value = 0;
    P.uGrain.value = 0.03; P.uTime.value = frame; P.uInkW.value = f >= O(600) && f < O(900) ? 1.3 : 1.7;
    P.uBloom.value = f >= CUE.tunnelIn && f < CUE.tunnelOut ? 1.0 : 0.55; P.uVignette.value = f < CUE.wipeStart ? 0.55 : 0.3;
    P.uExposure.value = f < CUE.wipeStart ? 1.05 : 1.0;
    // lights follow the action
    const inCity = (f >= O(640) && f < O(930)) || (f >= CUE.drop && f < CUE.rewind[1]);
    const tgt = inCity ? new THREE.Vector3(0, CITY_Y, 0) : H.clone().setY(1.0);
    this.key.target.position.copy(tgt); this.key.position.copy(tgt).add(new THREE.Vector3(18, 34, 22));
    const sc = this.key.shadow.camera; const ext = inCity ? 42 : 8; sc.left = -ext; sc.right = ext; sc.top = ext; sc.bottom = -ext; sc.near = 1; sc.far = 120; sc.updateProjectionMatrix();
    this.rim.position.copy(tgt).add(new THREE.Vector3(-10, 6, -12)); this.rim2.position.copy(tgt).add(new THREE.Vector3(12, 2, -10));
    this.key.intensity = f < CUE.wipeStart ? 3.4 : 2.8; this.hemi.intensity = f < O(340) ? 0.35 : 0.9;
    this.scene.environmentIntensity = f < O(340) ? 0.6 : 0.4;
  }

  updateCamera(f: number) {
    const keys = f < CUE.tunnelIn ? this.keysA : f < CUE.tunnelOut ? this.keysB : this.keysC;
    const v = sampleKeys(keys, f);
    const cam = this.cam; cam.position.set(v[0], v[1], v[2]);
    const tgt = new THREE.Vector3(v[3], v[4], v[5]);
    // impact shake
    let sh = 0;
    for (const e of this.bake.meta.events) if (e.kind === "letter" && f >= e.f && f < e.f + 14) sh += Math.min(1, e.v / 30) * Math.exp(-(f - e.f) / 3.5) * (e.city ? 0.6 : 1);
    sh += (f >= CUE.drop && f < CUE.drop + 30 ? Math.exp(-(f - CUE.drop) / 6) * 1.6 : 0) + (f >= CUE.finalLock && f < CUE.finalLock + 16 ? Math.exp(-(f - CUE.finalLock) / 4) : 0);
    sh += (f >= CUE.floorBreak && f < CUE.floorBreak + 30 ? Math.exp(-(f - CUE.floorBreak) / 8) * 1.2 : 0);
    const dist = cam.position.distanceTo(tgt);
    sh += energy(f) ** 3 * 0.35 * (Math.floor(f / 7) % 2 ? 1 : 0.4); // constant rumble at the peak
    tgt.add(new THREE.Vector3(Math.sin(f * 2.1), Math.sin(f * 2.7 + 1), Math.sin(f * 1.7 + 2)).multiplyScalar(sh * 0.012 * dist));
    cam.up.set(Math.sin(v[7]), Math.cos(v[7]), 0);
    cam.lookAt(tgt); cam.fov = v[6]; cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
    this.backdrop.position.copy(cam.position);
    this.pU.uScale.value = this.Hh / (2 * Math.tan(THREE.MathUtils.degToRad(cam.fov) / 2)) * 0.06;
  }

  project(v: THREE.Vector3): Proj {
    const p = v.clone().project(this.cam);
    return { x: (p.x * 0.5 + 0.5) * this.W, y: (1 - (p.y * 0.5 + 0.5)) * this.Hh, vis: p.z < 1 && p.z > -1 };
  }
  letterScreen(i: number) { const p = new THREE.Vector3(), q = new THREE.Quaternion(); this.bodyAt(this.letterIdx[i], Math.min(this.ft, PHYS_END), p, q); return this.project(p); }
  partScreen(k: number, side = 1) { const p = new THREE.Vector3(); this.xm.sides[side].parts[k].getWorldPosition(p); return this.project(p); }

  render() {
    this.scene.updateMatrixWorld(true);
    const mainAspect = this.cam.aspect;
    this.post.render(this.renderer, this.scene, this.views, (v) => { v.cam.aspect = v.w / v.h; v.cam.updateProjectionMatrix(); v.cam.updateMatrixWorld(true); this.backdrop.position.copy(v.cam.position); });
    this.cam.aspect = mainAspect; this.cam.updateProjectionMatrix(); this.backdrop.position.copy(this.cam.position);
  }
}
