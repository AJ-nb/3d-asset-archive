// Style-clash schedule: which looks share the frame, and how the frame is cut between them.
// Styles: 0 comic, 1 pencil sketch, 2 children's crayon, 3 pop A, 4 glitch, 5 neon cyan, 6 8-bit pixel,
// 7 ASCII terminal, 8 pop B, 9 neon magenta, 10 pop C.
// Modes: 0 single, 1 lens (circle round the product), 2 split, 3 strips, 4 shatter (voronoi), 5 panels, 6 bands.
// The number of styles on screen follows the energy parabola: one in the build, many at the peak, two at the end.
import { CUE, BEAT } from "../shared/timeline.js";

export const S = { comic: 0, sketch: 1, crayon: 2, popA: 3, glitch: 4, neon: 5, pixel: 6, ascii: 7, popB: 8, neonM: 9, popC: 10 };
export interface StyleState { mode: number; sty: number[]; lens: [number, number, number]; ang: number; cells: number; seed: number; stripW: number; scroll: number; seam: number; glitch: number; panels: number[][]; }

const h = (n: number) => { const x = Math.sin(n * 91.7 + 17.3) * 43758.5453; return x - Math.floor(x); };
function shuffled(pool: number[], seed: number, n = 8) {
  const a = pool.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(h(seed * 13 + i) * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
  const out: number[] = []; for (let i = 0; i < n; i++) out.push(a[i % a.length]); return out;
}

export function styleSchedule(f: number, ctx: { lens: [number, number]; panels: number[][]; impacts: number[] }): StyleState {
  const st: StyleState = { mode: 0, sty: [0, 0, 0, 0, 0, 0, 0, 0], lens: [ctx.lens[0], ctx.lens[1], 420], ang: 0, cells: 1, seed: 0, stripW: 220, scroll: 0, seam: 1, glitch: 0, panels: ctx.panels };
  const beat = Math.floor(f / BEAT), half = Math.floor(f / (BEAT / 2));
  // every noise hit glitches the picture for a few frames (noise = broken image)
  for (const i of ctx.impacts) if (f >= i && f < i + 9) st.glitch = Math.max(st.glitch, 0.55 * Math.exp(-(f - i) / 3));

  if (f < CUE.wipeEnd + 40) return st; // real CG, then the comic wipe
  if (f < CUE.floorBreak) {
    // build: the product stays comic inside a lens, the world outside changes style bar by bar, then beat by beat
    st.mode = 1; st.lens[2] = 440 + 30 * Math.sin(f * 0.05);
    const bar = Math.floor(f / (BEAT * 4));
    const outside = bar <= 5 ? S.popA : bar === 6 ? S.crayon : [S.sketch, S.pixel, S.neon, S.popB][beat % 4];
    st.sty = [S.comic, outside, 0, 0, 0, 0, 0, 0];
    return st;
  }
  if (f < 1018) { // falling: tilted strips scrolling, five looks at once
    st.mode = 3; st.ang = 0.35; st.cells = 5; st.stripW = 230; st.scroll = (f - CUE.floorBreak) * 7;
    st.sty = shuffled([S.comic, S.glitch, S.neon, S.crayon, S.popB], beat); return st;
  }
  if (f < CUE.micPing && ctx.panels.length > 1) { // comic panels, a different medium in each
    st.mode = 5; st.sty = shuffled([S.comic, S.crayon, S.popA, S.pixel, S.sketch, S.neonM], beat); st.seam = 0; return st;
  }
  if (f < CUE.micPing + 45) { st.sty[0] = S.neon; return st; } // radar sweep reads best as electronics
  if (f < CUE.dive) { // lock-ons: shattered screen
    st.mode = 4; st.cells = 6; st.seed = beat; st.sty = [S.neon, S.glitch, S.comic, S.ascii, S.pixel, S.popA, S.comic, S.neonM]; return st;
  }
  if (f < CUE.tunnelIn) { st.sty[0] = S.glitch; return st; } // the dive tears the signal
  if (f < CUE.tunnelOut) { // data tunnel: horizontal bands of electronic looks
    st.mode = 6; st.cells = 4; st.stripW = 150; st.scroll = (f - CUE.tunnelIn) * 5; st.seed = half;
    st.sty = [S.comic, S.ascii, S.neon, S.pixel, S.comic, S.ascii, S.neon, S.pixel]; return st;
  }
  if (f < CUE.labels[0]) {
    if (ctx.panels.length > 1) { st.mode = 5; st.sty = [S.comic, S.sketch, S.popB, S.comic, 0, 0, 0, 0]; st.seam = 0; return st; }
    st.sty[0] = S.comic; return st;
  }
  if (f < CUE.labels[1] + 2) { // labels stay readable: comic in the middle, blueprint-like pencil around
    st.mode = 1; st.lens = [540, 760, 560]; st.sty = [S.comic, S.sketch, 0, 0, 0, 0, 0, 0]; return st;
  }
  if (f < CUE.finalLock) { // the very top of the parabola: shatter into up to ten looks, reshuffled every half beat
    st.mode = 4; st.cells = 10; st.seed = half + 100;
    st.sty = shuffled([S.comic, S.sketch, S.crayon, S.popA, S.glitch, S.neon, S.pixel, S.ascii, S.popB, S.neonM, S.popC], half); return st;
  }
  if (f < CUE.finalLock + 10) { st.sty[0] = S.glitch; return st; }
  if (f < CUE.drop) return st; // silence: one printed frame
  if (f < CUE.drop + 12) { st.sty[0] = S.neonM; return st; }
  if (f < CUE.rewind[0]) { st.mode = 2; st.ang = 0.9; st.lens = [540, 960, 0]; st.sty = [S.comic, S.crayon, 0, 0, 0, 0, 0, 0]; return st; }
  if (f < CUE.rewind[1]) { // rewind: two looks in wide strips sliding backwards
    st.mode = 3; st.ang = -0.5; st.cells = 2; st.stripW = 360; st.scroll = -(f - CUE.rewind[0]) * 6; st.sty = [S.comic, S.sketch, S.comic, S.sketch, 0, 0, 0, 0]; return st;
  }
  // finale: hero stays comic, the page around it goes pop; one last flash of every look on the end hit
  if (f >= CUE.endHit && f < CUE.endHit + 14) { st.mode = 3; st.ang = 0; st.cells = 8; st.stripW = 135; st.sty = [S.comic, S.crayon, S.popA, S.glitch, S.neon, S.pixel, S.ascii, S.sketch]; return st; }
  st.mode = 1; st.lens[2] = f < CUE.pageForm[1] ? 300 + (f - CUE.rewind[1]) * 1.3 : 470;
  st.sty = [S.comic, f < CUE.pageForm[1] ? S.popB : S.popA, 0, 0, 0, 0, 0, 0];
  return st;
}
