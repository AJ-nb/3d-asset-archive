// Procedural Sony WH-1000XM6 (black). Units: 1 ~ 9 cm.
// Hierarchy follows the real mechanism so folding and the exploded view stay physically honest:
// root > band + side[L/R] > slider(ext) > hinge > fold(rot z) > yoke > swivel(rot y) > cup > parts
// Cup local frame: face in XY, +z = outward (shell side), -z = ear side (cushion).
// Parts in real order from the ear outward: cushion, baffle, driver, frame, pcb, battery, shell.
import * as THREE from "three";
import { comicMat, Tex } from "./materials";

const AX = 0.36, AY = 0.46, SE = 2.4; // cup oval half extents, superellipse exponent

function oval(theta: number, ax = AX, ay = AY, n = SE) {
  const c = Math.cos(theta), s = Math.sin(theta);
  return new THREE.Vector2(ax * Math.sign(c) * Math.pow(Math.abs(c), 2 / n), ay * Math.sign(s) * Math.pow(Math.abs(s), 2 / n));
}
function ovalShape(ax: number, ay: number, seg = 96) {
  const sh = new THREE.Shape();
  for (let i = 0; i <= seg; i++) { const p = oval((i / seg) * Math.PI * 2, ax, ay); i ? sh.lineTo(p.x, p.y) : sh.moveTo(p.x, p.y); }
  return sh;
}
function circlePath(r: number, cx = 0, cy = 0, seg = 48) {
  const p = new THREE.Path();
  for (let i = 0; i <= seg; i++) { const a = -(i / seg) * Math.PI * 2; i ? p.lineTo(cx + r * Math.cos(a), cy + r * Math.sin(a)) : p.moveTo(cx + r * Math.cos(a), cy + r * Math.sin(a)); }
  return p;
}

// Surface of revolution over the oval: profile = [scale s, z] pairs from rim to centre.
function ovalLathe(profile: [number, number][], seg = 96) {
  const pos: number[] = [], idx: number[] = [];
  const R = profile.length;
  for (let r = 0; r < R; r++) for (let i = 0; i <= seg; i++) {
    const p = oval((i / seg) * Math.PI * 2);
    pos.push(p.x * profile[r][0], p.y * profile[r][0], profile[r][1]);
  }
  for (let r = 0; r < R - 1; r++) for (let i = 0; i < seg; i++) {
    const a = r * (seg + 1) + i, b = a + 1, c = a + seg + 1, d = c + 1;
    idx.push(a, c, b, b, c, d);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
  return g;
}

// Closed ring swept around the oval (cushion). Profile is a rounded rectangle in (radial, z).
function ovalRing(scale: number, rw: number, rd: number, zc: number, seg = 128, pseg = 28) {
  const pos: number[] = [], idx: number[] = [];
  const pts: THREE.Vector2[] = [];
  for (let i = 0; i < seg; i++) pts.push(oval((i / seg) * Math.PI * 2, AX * scale, AY * scale));
  for (let i = 0; i < seg; i++) {
    const p = pts[i], prev = pts[(i - 1 + seg) % seg], next = pts[(i + 1) % seg];
    const t = next.clone().sub(prev).normalize(); const n = new THREE.Vector2(t.y, -t.x);
    for (let j = 0; j < pseg; j++) {
      const b = (j / pseg) * Math.PI * 2; const cb = Math.cos(b), sb = Math.sin(b);
      const e = 2 / 2.8; // pillowy superellipse profile
      const r = rw * Math.sign(cb) * Math.pow(Math.abs(cb), e), z = zc + rd * Math.sign(sb) * Math.pow(Math.abs(sb), e);
      pos.push(p.x + n.x * r, p.y + n.y * r, z);
    }
  }
  for (let i = 0; i < seg; i++) for (let j = 0; j < pseg; j++) {
    const a = i * pseg + j, b = i * pseg + ((j + 1) % pseg), c = ((i + 1) % seg) * pseg + j, d = ((i + 1) % seg) * pseg + ((j + 1) % pseg);
    idx.push(a, b, c, b, d, c);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
  return g;
}

// Sweep a rounded-rect section along the headband arch (XY plane).
function bandSweep(offsetIn: number, w0: number, w1: number, th: number, seg = 120, pseg = 24) {
  const TM = 1.35, ENDX = 0.8, ENDY = 0.62, TOPY = 1.45;
  const P = (t: number) => new THREE.Vector2(ENDX * Math.sin(t) / Math.sin(TM), ENDY + (TOPY - ENDY) * (Math.cos(t) - Math.cos(TM)) / (1 - Math.cos(TM)));
  const pos: number[] = [], idx: number[] = [];
  for (let i = 0; i <= seg; i++) {
    const t = -TM + (i / seg) * 2 * TM;
    const p = P(t), q = P(t + 0.001), tg = q.clone().sub(p).normalize();
    const nIn = new THREE.Vector2(tg.y, -tg.x); // points toward arch centre
    if (nIn.y > 0) nIn.multiplyScalar(-1);
    const nn = nIn.clone().multiplyScalar(-1); // outward
    const u = Math.abs(t) / TM; const w = THREE.MathUtils.lerp(w0, w1, u * u);
    const c = p.clone().add(nIn.clone().multiplyScalar(offsetIn));
    for (let j = 0; j < pseg; j++) {
      const b = (j / pseg) * Math.PI * 2; const cb = Math.cos(b), sb = Math.sin(b);
      const e = 2 / 5; // squarish
      const a = (th / 2) * Math.sign(cb) * Math.pow(Math.abs(cb), e), z = (w / 2) * Math.sign(sb) * Math.pow(Math.abs(sb), e);
      pos.push(c.x + nn.x * a, c.y + nn.y * a, z);
    }
  }
  for (let i = 0; i < seg; i++) for (let j = 0; j < pseg; j++) {
    const a = i * pseg + j, b = i * pseg + ((j + 1) % pseg), c = (i + 1) * pseg + j, d = (i + 1) * pseg + ((j + 1) % pseg);
    idx.push(a, c, b, b, c, d);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
  return g;
}

function roundedBox(w: number, h: number, d: number, r: number) {
  const s = new THREE.Shape(); const x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r); s.lineTo(x + w, y + h - r);
  s.quadraticCurveTo(x + w, y + h, x + w - r, y + h); s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
  const g = new THREE.ExtrudeGeometry(s, { depth: d, bevelEnabled: true, bevelThickness: Math.min(r, d * 0.3), bevelSize: Math.min(r, d * 0.3) * 0.8, bevelSegments: 3, curveSegments: 6 });
  g.translate(0, 0, -d / 2); g.computeVertexNormals();
  return g;
}

export const PART_NAMES = ["cushion", "baffle", "driver", "frame", "pcb", "battery", "shell"] as const;
export const PART_LABEL: Record<string, [string, string]> = {
  cushion: ["耳垫", "包裹式贴合"],
  baffle: ["前腔板", "声学开孔"],
  driver: ["30mm 驱动单元", "碳纤维复合振膜"],
  frame: ["驱动中框", "可单独更换"],
  pcb: ["主板", "QN3 降噪处理器"],
  battery: ["电池", "降噪开启 30 小时"],
  shell: ["外壳", "4 颗前馈麦克风"],
};
export const EXPLODE_OFF = [0, 0.4, 0.8, 1.2, 1.6, 2.0, 2.45];

export interface Side {
  side: THREE.Group; slider: THREE.Group; fold: THREE.Group; swivel: THREE.Group; cup: THREE.Group;
  parts: THREE.Group[]; mics: THREE.Mesh[]; micMat: THREE.MeshBasicMaterial; sign: number;
}

export class XM6 {
  root = new THREE.Group();
  body = new THREE.Group(); // everything; root carries the global pose
  band = new THREE.Group();
  sides: Side[] = [];
  mats: Record<string, THREE.MeshStandardMaterial> = {};

  constructor() {
    const M = this.mats;
    M.plastic = comicMat({ color: "#121316", roughness: 0.46, tex: Tex.Speckle, texScale: 2.0, bump: 0.001, comic: "#161b28", shade: "#3d8bff", dark: true, envMapIntensity: 1.1 });
    M.leather = comicMat({ color: "#0f1012", roughness: 0.42, tex: Tex.Leather, texScale: 1.0, bump: 0.0008, comic: "#141826", shade: "#5a6cff", dark: true });
    M.metal = comicMat({ color: "#55585f", roughness: 0.28, metalness: 1.0, tex: Tex.Brushed, texScale: 1.0, bump: 0.0003, comic: "#2a3142", shade: "#7fd8ff", dark: true });
    M.darkMetal = comicMat({ color: "#2a2c31", roughness: 0.32, metalness: 1.0, tex: Tex.Brushed, texScale: 1.0, bump: 0.0003, comic: "#1c2232", shade: "#7fd8ff", dark: true });
    M.carbon = comicMat({ color: "#30323a", roughness: 0.28, metalness: 0.2, tex: Tex.Carbon, texScale: 1.0, bump: 0.002, comic: "#3a4150", shade: "#ffd21f" });
    M.rubber = comicMat({ color: "#101012", roughness: 0.8, comic: "#161b28", shade: "#3d8bff", dark: true });
    M.baffle = comicMat({ color: "#26272c", roughness: 0.7, tex: Tex.Grille, texScale: 1.0, bump: 0.002, comic: "#1c2232", shade: "#7fd8ff", dark: true, side: THREE.DoubleSide });
    M.frame = comicMat({ color: "#202126", roughness: 0.55, tex: Tex.Speckle, texScale: 3.0, bump: 0.001, comic: "#1c2232", shade: "#3d8bff", dark: true });
    M.pcb = comicMat({ color: "#0d3a2b", roughness: 0.42, tex: Tex.PCB, texScale: 1.0, bump: 0.0015, comic: "#13a06a", shade: "#0b5b3d" });
    M.chip = comicMat({ color: "#0c0c0e", roughness: 0.3, metalness: 0.3, comic: "#141826", shade: "#ffd21f", dark: true });
    M.battery = comicMat({ color: "#9aa0a8", roughness: 0.35, metalness: 0.7, tex: Tex.Wrap, texScale: 1.0, bump: 0.001, comic: "#c9d2e0", shade: "#19c3ff" });
    M.shell = comicMat({ color: "#121316", roughness: 0.44, tex: Tex.Speckle, texScale: 2.2, bump: 0.001, comic: "#161b28", shade: "#3d8bff", dark: true, side: THREE.DoubleSide, envMapIntensity: 1.1 });
    M.grille = comicMat({ color: "#08080a", roughness: 0.9, tex: Tex.Grille, texScale: 1.6, bump: 0.002, comic: "#0b0b14", shade: "#0b0b14" });
    M.copper = comicMat({ color: "#b87333", roughness: 0.35, metalness: 1.0, comic: "#ff9a3c", shade: "#ff3b2f" });

    // headband: soft-touch outer + padded underside
    const outer = new THREE.Mesh(bandSweep(0, 0.3, 0.24, 0.085), M.plastic);
    const pad = new THREE.Mesh(bandSweep(0.065, 0.22, 0.18, 0.05), M.leather);
    this.band.add(outer, pad);
    for (const sx of [-1, 1]) {
      const cap = new THREE.Mesh(roundedBox(0.1, 0.13, 0.21, 0.035), M.plastic);
      cap.position.set(sx * 0.8, 0.6, 0); this.band.add(cap);
    }
    this.body.add(this.band);

    for (const sign of [-1, 1]) this.sides.push(this.buildSide(sign));
    this.root.add(this.body);
    this.root.traverse((o) => { if ((o as THREE.Mesh).isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  }

  buildSide(sign: number): Side {
    const M = this.mats;
    const side = new THREE.Group(); side.position.set(sign * 0.8, 0.6, 0);
    const slider = new THREE.Group(); side.add(slider);
    const bar = new THREE.Mesh(roundedBox(0.15, 0.42, 0.05, 0.02), M.metal); bar.position.y = -0.17; bar.rotation.y = Math.PI / 2;
    slider.add(bar);
    const hinge = new THREE.Group(); hinge.position.y = -0.36; slider.add(hinge);
    const pin = new THREE.Mesh(new THREE.CylinderGeometry(0.048, 0.048, 0.17, 32), M.darkMetal); pin.rotation.x = Math.PI / 2; hinge.add(pin);
    const fold = new THREE.Group(); hinge.add(fold);
    const yoke = new THREE.Mesh(roundedBox(0.075, 0.15, 0.13, 0.03), M.plastic); yoke.position.y = -0.08; fold.add(yoke);
    const swivel = new THREE.Group(); swivel.position.y = -0.16; fold.add(swivel);
    const cupBase = new THREE.Group(); cupBase.rotation.y = sign * Math.PI / 2; swivel.add(cupBase);
    const cup = new THREE.Group(); cup.position.y = -AY; cupBase.add(cup);

    const parts: THREE.Group[] = [];
    const mk = () => { const g = new THREE.Group(); cup.add(g); parts.push(g); return g; };
    // cushion
    const pc = mk(); pc.add(new THREE.Mesh(ovalRing(0.78, 0.085, 0.1, -0.1), M.leather));
    // baffle (perforated acoustic plate)
    const pb = mk(); { const g = new THREE.ExtrudeGeometry(ovalShape(0.255, 0.33), { depth: 0.012, bevelEnabled: false, curveSegments: 48 }); g.translate(0, 0, -0.035); pb.add(new THREE.Mesh(g, M.baffle)); }
    // driver: carbon dome facing the ear, rubber surround, metal basket, magnet
    const pd = mk(); {
      const dg = new THREE.SphereGeometry(0.2, 48, 16, 0, Math.PI * 2, 0, 0.62); dg.translate(0, -0.2 * Math.cos(0.62), 0);
      const dome = new THREE.Mesh(dg, M.carbon); dome.rotation.x = -Math.PI / 2; pd.add(dome); // rim at z=0, apex toward the ear
      const sur = new THREE.Mesh(new THREE.TorusGeometry(0.135, 0.018, 12, 64), M.rubber); sur.position.z = -0.005; pd.add(sur);
      const basket = new THREE.Mesh(new THREE.CylinderGeometry(0.158, 0.15, 0.04, 64, 1, true), M.darkMetal); basket.rotation.x = Math.PI / 2; basket.position.z = 0.015; pd.add(basket);
      const mag = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.085, 0.045, 48), M.metal); mag.rotation.x = Math.PI / 2; mag.position.z = 0.045; pd.add(mag);
    }
    // driver frame (mid plate) with the driver opening and screw bosses
    const pf = mk(); {
      const s = ovalShape(0.335, 0.435); s.holes.push(circlePath(0.162));
      const g = new THREE.ExtrudeGeometry(s, { depth: 0.022, bevelEnabled: false, curveSegments: 48 }); g.translate(0, 0, 0.004);
      pf.add(new THREE.Mesh(g, M.frame));
      for (const [x, y] of [[0.22, 0.3], [-0.22, 0.3], [0.22, -0.3], [-0.22, -0.3]]) {
        const b = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.05, 16), M.darkMetal); b.rotation.x = Math.PI / 2; b.position.set(x, y, 0.03); pf.add(b);
      }
    }
    // main board with the processor
    const pp = mk(); {
      const board = new THREE.Mesh(roundedBox(0.42, 0.3, 0.012, 0.02), M.pcb); board.position.z = 0.072; pp.add(board);
      const chip = new THREE.Mesh(roundedBox(0.085, 0.085, 0.016, 0.006), M.chip); chip.position.set(0.04, 0.02, 0.087); pp.add(chip);
      for (let i = 0; i < 7; i++) {
        const c = new THREE.Mesh(new THREE.BoxGeometry(0.025 + (i % 3) * 0.012, 0.016, 0.012), i % 2 ? M.copper : M.chip);
        c.position.set(-0.15 + (i % 4) * 0.05, -0.1 + Math.floor(i / 4) * 0.2, 0.084); pp.add(c);
      }
    }
    // battery (screw-fixed in the XM6)
    const pt = mk(); { const b = new THREE.Mesh(roundedBox(0.32, 0.22, 0.045, 0.02), M.battery); b.position.z = 0.125; pt.add(b); }
    // outer shell with feed-forward mic grilles
    const ps = mk(); {
      const prof: [number, number][] = [[1, 0], [1, 0.06]];
      for (let i = 1; i <= 8; i++) { const a = (i / 8) * Math.PI / 2; prof.push([0.82 + 0.18 * Math.cos(a), 0.06 + 0.11 * Math.sin(a)]); }
      for (let i = 1; i <= 8; i++) { const s = 0.82 * (1 - i / 8); prof.push([Math.max(s, 0.001), 0.17 + 0.025 * (1 - (s / 0.82) ** 2)]); }
      ps.add(new THREE.Mesh(ovalLathe(prof), M.shell));
    }
    // 6 mic markers per side: 4 feed-forward on the shell shoulder, 2 feedback by the driver
    const micMat = new THREE.MeshBasicMaterial({ color: "#7ff3ff", transparent: true, opacity: 0, toneMapped: false, depthWrite: false });
    const mics: THREE.Mesh[] = [];
    for (const th of [0.7, 2.44, 3.84, 5.58]) {
      const p = oval(th); const slot = new THREE.Mesh(new THREE.CapsuleGeometry(0.012, 0.05, 4, 8), M.grille);
      slot.position.set(p.x * 0.93, p.y * 0.93, 0.125); slot.rotation.z = th + Math.PI / 2; slot.lookAt(slot.position.clone().add(new THREE.Vector3(p.x, p.y, 1.2)));
      ps.add(slot);
      const glow = new THREE.Mesh(new THREE.CircleGeometry(0.05, 24), micMat); glow.position.set(p.x * 0.93, p.y * 0.93, 0.14);
      glow.lookAt(glow.position.clone().add(new THREE.Vector3(p.x * 0.6, p.y * 0.6, 1))); ps.add(glow); mics.push(glow);
    }
    for (const a of [Math.PI * 0.25, Math.PI * 1.25]) {
      const glow = new THREE.Mesh(new THREE.CircleGeometry(0.03, 16), micMat); glow.position.set(Math.cos(a) * 0.19, Math.sin(a) * 0.19, -0.03);
      glow.rotation.y = Math.PI; pd.add(glow); mics.push(glow);
    }
    return { side, slider, fold, swivel, cup, parts, mics, micMat, sign };
  }

  // fold: 0 open, 1 folded. swivel: 0 facing each other, 1 flat. ext: slider extension.
  setPose(o: { fold?: number; swivel?: [number, number]; ext?: number }) {
    this.sides.forEach((s, i) => {
      if (o.fold !== undefined) s.fold.rotation.z = -s.sign * THREE.MathUtils.degToRad(35) * o.fold;
      if (o.swivel) s.swivel.rotation.y = -s.sign * (Math.PI / 2) * o.swivel[i];
      if (o.ext !== undefined) s.slider.position.y = -o.ext;
    });
  }

  // cupOff: cup moves off its yoke along its axis. parts: per-part offset multipliers 0..1 of EXPLODE_OFF.
  setExplode(cupOff: number, parts: number[], spin: number[] = []) {
    for (const s of this.sides) {
      s.cup.position.z = cupOff * 0.4;
      s.parts.forEach((p, k) => { p.position.z = EXPLODE_OFF[k] * (parts[k] ?? 0); p.rotation.z = (spin[k] ?? 0) * s.sign; });
    }
  }

  micGlow(v: number) { for (const s of this.sides) s.micMat.opacity = v; }

  attach() { this.sides.forEach((s) => this.body.add(s.side)); }
}

export function buildXM6() { const x = new XM6(); x.attach(); return x; }
