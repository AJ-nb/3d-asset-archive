// Noise villains: 3D onomatopoeia letters. Shared by the browser and the physics bake
// so collision hulls match the rendered meshes exactly.
// font: "latin" (Impact) or "cjk" (Noto Sans SC Bold). color: comic print colours.
export const NOISE_WORDS = [
  { text: "叭!!", font: "cjk", size: 0.8, color: "#ff3b2f", land: 28, x: 0.95, z: 2.25, h: 9, spin: [0.3, 0.2, 1.1], upright: true, rotY: -0.25 },
  { text: "嗡", font: "cjk", size: 1.1, color: "#ffd21f", land: 112, x: -1.92, z: 0.16, h: 11, spin: [0.9, -0.4, 0.2] },
  { text: "BZZZ", font: "latin", size: 0.85, color: "#19c3ff", land: 169, x: -1.28, z: -1.84, h: 11, spin: [-0.5, 0.8, 0.4] },
  { text: "HONK", font: "latin", size: 0.85, color: "#ff8a00", land: 225, x: 1.52, z: -1.68, h: 11, spin: [0.4, -0.6, -0.7] },
  { text: "轰", font: "cjk", size: 1.3, color: "#ff2d6f", land: 253, x: 0.16, z: 2.32, h: 12, spin: [1.2, 0.1, -0.3] },
  { text: "KLANG", font: "latin", size: 0.7, color: "#b6ff1f", land: 281, x: -3.0, z: 2.6, h: 11, spin: [0.2, 1.0, 0.5] },
  { text: "滋滋", font: "cjk", size: 0.9, color: "#9b5cff", land: 309, x: 2.56, z: 1.92, h: 11, spin: [-0.8, 0.3, 0.9] },
  { text: "嘀!", font: "cjk", size: 0.95, color: "#00e0a0", land: 337, x: -0.48, z: -2.72, h: 12, spin: [0.6, 0.6, -0.6] },
  { text: "WHRR", font: "latin", size: 0.75, color: "#ffd21f", land: 366, x: 2.88, z: -0.48, h: 12, spin: [-0.3, -0.9, 0.2] },
  { text: "咚", font: "cjk", size: 1.05, color: "#19c3ff", land: 380, x: -2.96, z: -0.80, h: 12, spin: [0.7, -0.2, 0.8] },
  { text: "BEEP", font: "latin", size: 0.7, color: "#ff3b2f", land: 394, x: 0.96, z: -2.88, h: 12, spin: [0.1, 0.7, -0.9] },
  { text: "隆隆", font: "cjk", size: 0.9, color: "#ff8a00", land: 408, x: 0.80, z: 3.04, h: 12, spin: [-0.6, 0.4, 0.3] },
];

export const LETTER_DEPTH = 0.42;
export const TITLE_TEXT = ["静", "是", "超", "能", "力"];

// Build a centred, bevelled TextGeometry. THREE, TextGeometry and the fonts are passed in
// so the same function works in Node (bake) and in the browser.
export function buildWordGeometry(THREE, TextGeometry, fonts, w, opts = {}) {
  const font = fonts[w.font];
  const g = new TextGeometry(w.text, {
    font,
    size: w.size,
    depth: opts.depth ?? LETTER_DEPTH * w.size,
    curveSegments: opts.curveSegments ?? 6,
    bevelEnabled: true,
    bevelThickness: 0.06 * w.size,
    bevelSize: 0.045 * w.size,
    bevelSegments: opts.bevelSegments ?? 3,
  });
  g.computeBoundingBox();
  const c = new THREE.Vector3();
  g.boundingBox.getCenter(c);
  g.translate(-c.x, -c.y, -c.z);
  g.computeBoundingBox();
  g.computeVertexNormals();
  return g;
}

// City layout (deterministic). Blocks are separate rigid bodies so meteors can topple them.
export const CITY_Y = -60;
export function cityLayout() {
  let s = 1234567;
  const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const blocks = [];
  const buildings = [];
  const pal = ["#f4e9d0", "#ffd21f", "#19c3ff", "#ff5a4a", "#e8e2d4", "#8fd6ff", "#ffb36b"];
  for (let gx = -5; gx <= 5; gx++) {
    for (let gz = -5; gz <= 5; gz++) {
      if (Math.max(Math.abs(gx), Math.abs(gz)) <= 1) continue; // plaza under the headphone
      const r = Math.hypot(gx, gz);
      if (r > 5.6) continue;
      if (rnd() < 0.18) continue;
      const w = 2.4 + rnd() * 1.4, d = 2.4 + rnd() * 1.4;
      const floors = Math.max(2, Math.round((7 - r * 0.6) * (0.55 + rnd() * 0.8)));
      const fh = 1.6;
      const x = gx * 5.2 + (rnd() - 0.5) * 0.8, z = gz * 5.2 + (rnd() - 0.5) * 0.8;
      const color = pal[Math.floor(rnd() * pal.length)];
      const bi = buildings.length;
      buildings.push({ x, z, w, d, floors, color });
      for (let k = 0; k < floors; k++) {
        blocks.push({ b: bi, x, y: CITY_Y + fh * (k + 0.5), z, w: w * (k === floors - 1 ? 0.92 : 1), h: fh, d: d * (k === floors - 1 ? 0.92 : 1), color, k });
      }
    }
  }
  return { blocks, buildings };
}

// Studio floor tiles (comic panels) that fall away at the floor break.
export function floorTiles() {
  const tiles = [];
  const n = 6, size = 1.9, gap = 0.07;
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    tiles.push({ i, j, x: (i - (n - 1) / 2) * size, z: (j - (n - 1) / 2) * size, w: size - gap, h: 0.22, d: size - gap });
  }
  return tiles;
}
