// Single source of truth for timing. Used by the Three.js world, the DOM overlay,
// the physics bake and the SuperCollider score.
// 60 fps, 128 BPM (same tempo as the music bed the edit is cut for) -> 28.125 frames per beat.
// Shape: 24 bars = pre-chorus build (bars 0-8) -> chorus peak (8-16) -> post-chorus resolve (16-24).
export const FPS = 60;
export const BPM = 128;
export const BEAT = (60 / BPM) * FPS; // 28.125
export const BAR = BEAT * 4; // 112.5
export const TOTAL = 2700;
export const b = (beats) => Math.round(beats * BEAT); // beat index -> frame

export const ACT = {
  build: [0, 900],
  peak: [900, 1800],
  resolve: [1800, 2700],
};

export const CUE = {
  wipeStart: 450, wipeEnd: 520, // bar 4: the product wakes up, real -> comic
  unfold: [b(21.33), b(23.33), b(25.33), b(27.33), b(30)], // hinge, swivel L, swivel R, slider, hero lock
  floorBreak: 900, // bar 8: chorus starts, the floor gives way
  micPing: b(40), // bar 10
  lockStart: b(41.6),
  dive: 1283,
  tunnelIn: 1290,
  qnCount: [1340, 1400],
  align: 1400,
  tunnelOut: 1462,
  explode: 1468, // bar 13
  explodeEnd: 1530,
  labels: [1530, 1598],
  locks: [0, 1, 2, 3, 4, 5, 6, 7].map((k) => Math.round(1600 + k * (BEAT / 2))), // 8 parts, eighth notes
  finalLock: 1712,
  silence: [1756, 1800],
  drop: 1800, // bar 16: anti-phase shockwave
  rewind: [1830, 2030],
  pageForm: [2060, 2160],
  title: [b(78), b(79), b(80), b(81), b(82)],
  specs: b(84),
  brand: b(86),
  endHit: b(92),
};

// Energy curve of the whole film (0..1): a parabola that peaks in the chorus.
export function energy(f) {
  const x = (f - 1350) / 1350;
  return Math.max(0, 1 - x * x);
}

// Map from the first (144 BPM, 2500 frame) layout to this one. Camera keys and a few
// effect windows were authored in that layout; anchors pin each story beat onto the new grid.
const ANCHORS = [
  [0, 0], [25, 28], [300, 450], [372, 520], [400, 600], [450, 656], [475, 712], [500, 769], [550, 844],
  [600, 900], [718, 1018], [760, 1125], [800, 1170], [900, 1237], [948, 1278], [960, 1290], [1040, 1340],
  [1100, 1400], [1190, 1462], [1200, 1468], [1300, 1530], [1450, 1600], [1575, 1712], [1625, 1756],
  [1700, 1800], [1720, 1830], [1880, 2030], [1890, 2060], [1990, 2160], [2000, 2180], [2100, 2306],
  [2150, 2362], [2200, 2419], [2400, 2588], [2500, 2700],
];
export function O(old) {
  if (old <= ANCHORS[0][0]) return old;
  for (let i = 0; i < ANCHORS.length - 1; i++) {
    const [a0, b0] = ANCHORS[i], [a1, b1] = ANCHORS[i + 1];
    if (old <= a1) return b0 + ((old - a0) / (a1 - a0)) * (b1 - b0);
  }
  const [a, bb] = ANCHORS[ANCHORS.length - 1];
  return bb + (old - a);
}

export const PHYS_END = CUE.floorBreak + 300; // physics is baked up to this frame

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const ramp = (f, a, b) => clamp((f - a) / (b - a));
export const smooth = (t) => t * t * (3 - 2 * t);
export const easeOutBack = (t, s = 1.7) => 1 + (s + 1) * Math.pow(t - 1, 3) + s * Math.pow(t - 1, 2);
export const easeInOutCubic = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
export const easeOutCubic = (t) => 1 - Math.pow(1 - t, 3);
export const easeInCubic = (t) => t * t * t;
