// Hand-drawn layer: rough.js doodles that "boil" every 3 frames, beat-placed on an orbit around
// the frame (chaotic but ordered), stamps whose density follows the energy parabola, comic panel
// gutters, and annotations pinned to the product. Noise doodles before the drop, music after it.
import React from "react";
import rough from "roughjs";
import { CUE, BEAT, energy, clamp } from "./shared/timeline.js";
import type { World } from "./three/world";

const gen = rough.generator();
const INK = "#0b0b14";
const PAL = ["#ffd21f", "#19c3ff", "#ff3b2f", "#ff8ad8", "#b6ff1f", "#fff6e0"];
const FONT = "'NotoBold', sans-serif";
const IMPACT = "'ImpactX', 'NotoBold', sans-serif";
const h1 = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

type D = ReturnType<typeof gen.rectangle>;
const P: React.FC<{ d: D; k: string }> = ({ d, k }) => (
  <>{gen.toPaths(d).map((p, i) => <path key={k + i} d={p.d} stroke={p.stroke} strokeWidth={p.strokeWidth} fill={p.fill ?? "none"} strokeLinecap="round" strokeLinejoin="round" />)}</>
);

function doodle(kind: string, x: number, y: number, s: number, fill: string, seed: number): D[] {
  const o = { seed, roughness: 2.2, bowing: 1.6, stroke: INK, strokeWidth: 5, fill, fillStyle: "hachure" as const, hachureGap: 9, fillWeight: 3.5 };
  const line = { seed, roughness: 2.0, stroke: INK, strokeWidth: 6 };
  if (kind === "burst") {
    const pts: [number, number][] = []; for (let i = 0; i < 18; i++) { const r = i % 2 ? s * 0.45 : s; const a = (i / 18) * Math.PI * 2; pts.push([x + Math.cos(a) * r, y + Math.sin(a) * r]); }
    return [gen.polygon(pts, { ...o, fillStyle: "solid" })];
  }
  if (kind === "zigzag") {
    const pts: [number, number][] = [[x - s * 0.2, y - s], [x + s * 0.3, y - s * 0.2], [x - s * 0.1, y - s * 0.1], [x + s * 0.35, y + s]];
    return [gen.linearPath(pts, { ...line, stroke: fill, strokeWidth: 13 }), gen.linearPath(pts, line)];
  }
  if (kind === "spiral") {
    const pts: [number, number][] = []; for (let i = 0; i < 40; i++) { const a = i * 0.45, r = (s * i) / 40; pts.push([x + Math.cos(a) * r, y + Math.sin(a) * r]); }
    return [gen.curve(pts, line)];
  }
  if (kind === "waves") {
    return [0, 1, 2].map((k) => { const pts: [number, number][] = []; for (let i = 0; i <= 12; i++) pts.push([x - s + (i / 12) * 2 * s, y + (k - 1) * s * 0.4 + Math.sin(i * 1.4) * s * 0.12]); return gen.curve(pts, { ...line, strokeWidth: 5 }); });
  }
  if (kind === "bang") {
    return [gen.line(x - s * 0.2, y - s, x - s * 0.12, y + s * 0.4, { ...line, strokeWidth: 12 }), gen.circle(x - s * 0.1, y + s * 0.75, s * 0.25, { ...o, fillStyle: "solid", fill: INK }),
      gen.line(x + s * 0.3, y - s, x + s * 0.28, y + s * 0.4, { ...line, strokeWidth: 12 }), gen.circle(x + s * 0.28, y + s * 0.75, s * 0.25, { ...o, fillStyle: "solid", fill: INK })];
  }
  if (kind === "scribble") return [gen.ellipse(x, y, s * 1.6, s * 1.1, { ...o, roughness: 3.2, fill: undefined })];
  if (kind === "note") {
    return [gen.ellipse(x, y + s * 0.6, s * 0.7, s * 0.5, { ...o, fillStyle: "solid", fill }), gen.line(x + s * 0.32, y + s * 0.55, x + s * 0.32, y - s * 0.7, line),
      gen.curve([[x + s * 0.32, y - s * 0.7], [x + s * 0.7, y - s * 0.4], [x + s * 0.6, y - s * 0.05]], line)];
  }
  if (kind === "star") {
    const pts: [number, number][] = []; for (let i = 0; i < 10; i++) { const r = i % 2 ? s * 0.42 : s; const a = -Math.PI / 2 + (i / 10) * Math.PI * 2; pts.push([x + Math.cos(a) * r, y + Math.sin(a) * r]); }
    return [gen.polygon(pts, { ...o, fillStyle: "solid" })];
  }
  // sparkle
  return [gen.line(x - s, y, x + s, y, line), gen.line(x, y - s, x, y + s, line), gen.line(x - s * 0.5, y - s * 0.5, x + s * 0.5, y + s * 0.5, { ...line, strokeWidth: 3 })];
}

const NOISE_KINDS = ["burst", "zigzag", "spiral", "waves", "bang", "scribble"];
const MUSIC_KINDS = ["note", "star", "sparkle", "note"];
const STAMP_WORDS = ["BAM!", "POW!", "ZAP!", "嗡!", "叭!", "轰!", "WHAM!", "滋!", "哐!", "KRAK!", "BZZT!", "咚!"];

export const RoughCaption: React.FC<{ lines: string[]; bg: string; rot: number; frame: number; seed: number }> = ({ lines, bg, rot, frame, seed }) => {
  const boil = Math.floor(frame / 3);
  const maxC = Math.max(...lines.map((l) => [...l].length));
  const W = maxC * 68 + 80, Hh = lines.length * 82 + 40;
  const s = seed * 31 + (boil % 6);
  return (
    <div style={{ position: "relative", display: "inline-block", width: W, height: Hh, transform: `rotate(${rot}deg)` }}>
      <svg width={W + 30} height={Hh + 30} style={{ position: "absolute", left: -6, top: -6, overflow: "visible" }}>
        <P k="sh" d={gen.rectangle(18, 18, W - 6, Hh - 6, { seed: s + 1, roughness: 1.6, fill: INK, fillStyle: "solid", stroke: INK, strokeWidth: 4 })} />
        <P k="bx" d={gen.rectangle(6, 6, W - 6, Hh - 6, { seed: s, roughness: 1.8, bowing: 2, fill: bg, fillStyle: "solid", stroke: INK, strokeWidth: 7 })} />
      </svg>
      <div style={{ position: "absolute", left: 0, top: 20, width: W, textAlign: "center", fontFamily: FONT, fontSize: 64, color: INK, lineHeight: "82px" }}>
        {lines.map((l, li) => (
          <div key={li}>{[...l].map((ch, ci) => {
            const j = h1(seed * 100 + li * 20 + ci + boil * 0.37);
            return <span key={ci} style={{ display: "inline-block", transform: `translateY(${(j - 0.5) * 7}px) rotate(${(h1(j * 91 + ci) - 0.5) * 9}deg)` }}>{ch === " " ? " " : ch}</span>;
          })}</div>
        ))}
      </div>
    </div>
  );
};

export const HandLayer: React.FC<{ frame: number; world: World | null; scripted: number[] }> = ({ frame, world, scripted }) => {
  const f = frame;
  const boil = Math.floor(f / 3);
  const silent = f >= CUE.silence[0] && f < CUE.silence[1];
  const out: React.ReactNode[] = [];
  const svg: React.ReactNode[] = [];

  // --- orbit doodles, spawned on beats
  if (!silent && f >= 60) {
    const nb = Math.floor(f / BEAT);
    for (const n of [nb - 1, nb]) {
      const born = n * BEAT; const age = f - born; if (age < 0 || age > BEAT * 1.3) continue;
      const music = born >= CUE.drop;
      const E = music ? 0 : energy(born);
      const K = music ? (born > CUE.pageForm[1] ? 2 : 3) : Math.round(1 + 6 * E * E + (E > 0.85 ? 3 : 0));
      for (let k = 0; k < K; k++) {
        const a = (k / K) * Math.PI * 2 + n * 0.9 + h1(n * 7 + k) * 0.5;
        const rx = 430 + h1(n + k * 3) * 60, ry = 820 + h1(n * 3 + k) * 60;
        const x = 540 + Math.cos(a) * rx, y = 930 + Math.sin(a) * ry;
        if (x < 30 || x > 1050 || y < 60 || y > 1840) continue;
        const kinds = music ? MUSIC_KINDS : NOISE_KINDS;
        const kind = kinds[Math.floor(h1(n * 13 + k) * kinds.length)];
        const pop = clamp(age / 5); const fade = 1 - clamp((age - BEAT * 1.3 + 7) / 7);
        const sc = (music ? 40 : 46 + 40 * E) * (0.7 + 0.3 * pop) * (pop < 1 ? 1.15 : 1);
        const fill = PAL[Math.floor(h1(n * 5 + k * 11) * PAL.length)];
        const g = `translate(${x} ${y}) rotate(${(h1(n + k) - 0.5) * 50}) scale(${pop}) translate(${-x} ${-y})`;
        svg.push(<g key={`d${n}_${k}`} transform={g} opacity={fade}>{doodle(kind, x, y, sc, fill, 1000 + n * 17 + k * 3 + (boil % 5)).map((d, i) => <P key={i} k={`d${n}${k}${i}`} d={d} />)}</g>);
      }
    }
  }

  // --- energy-driven stamps on beats (skipping beats that already have a scripted stamp)
  if (!silent) {
    const nb = Math.floor(f / BEAT);
    for (const n of [nb - 1, nb]) {
      const born = Math.round(n * BEAT); if (born < 225 || born >= CUE.finalLock) continue;
      if (scripted.some((s) => Math.abs(s - born) < 16)) continue;
      // keep counters, lock-ons and part labels readable
      if ((born >= CUE.lockStart - 10 && born < CUE.dive) || (born >= CUE.qnCount[0] - 20 && born < CUE.tunnelOut) || (born >= CUE.labels[0] - 10 && born < CUE.labels[1] + 8)) continue;
      const E = energy(born); if (h1(n * 3.7) > E ** 1.6 * 0.95) continue;
      const age = f - born; if (age < 0 || age > 20) continue;
      const left = n % 2 === 0; const x = left ? 150 + h1(n) * 120 : 930 - h1(n) * 120; const y = 260 + ((n * 37) % 9) * 160;
      const word = STAMP_WORDS[Math.floor(h1(n * 1.3) * STAMP_WORDS.length)];
      const s = clamp(age / 5); const o = 1 - clamp((age - 14) / 6);
      const color = PAL[n % 5];
      out.push(<div key={"st" + n} style={{ position: "absolute", left: x, top: y, transform: `translate(-50%,-50%) rotate(${(h1(n * 9) - 0.5) * 30}deg) scale(${2.2 - 1.2 * s})`, opacity: o, fontFamily: IMPACT, fontSize: 84 + 60 * E, color, WebkitTextStroke: `9px ${INK}`, paintOrder: "stroke fill", textShadow: `7px 7px 0 ${INK}`, whiteSpace: "nowrap" }}>{word}</div>);
    }
  }

  // --- comic panel gutters
  if (world && world.views.length > 1) {
    world.views.forEach((v, i) => svg.push(<P key={"pg" + i} k={"pg" + i} d={gen.rectangle(v.x + 4, v.y + 4, v.w - 8, v.h - 8, { seed: 50 + i + (boil % 4), roughness: 1.4, stroke: INK, strokeWidth: 12 })} />));
  }

  // --- annotations pinned to the product (keep the theme readable inside the chaos)
  if (world) {
    const note = (key: string, x: number, y: number, r: number, label: string, lx: number, ly: number, color: string) => {
      svg.push(<P key={key + "c"} k={key + "c"} d={gen.ellipse(x, y, r * 2.2, r * 1.8, { seed: 7 + (boil % 6), roughness: 2.6, stroke: color, strokeWidth: 8 })} />);
      svg.push(<P key={key + "a"} k={key + "a"} d={gen.curve([[lx, ly], [(lx + x) / 2 + 30, (ly + y) / 2 - 40], [x + (lx > x ? r : -r), y]], { seed: 9 + (boil % 6), roughness: 1.6, stroke: color, strokeWidth: 7 })} />);
      out.push(<div key={key + "t"} style={{ position: "absolute", left: lx, top: ly, transform: "translate(-50%,-50%) rotate(-6deg)", fontFamily: FONT, fontSize: 52, color, WebkitTextStroke: `8px ${INK}`, paintOrder: "stroke fill", whiteSpace: "nowrap" }}>{label}</div>);
    };
    const steps: [number, number, string][] = [[CUE.unfold[0], 1, "折!"], [CUE.unfold[1], 0, "转!"], [CUE.unfold[2], 1, "转!"], [CUE.unfold[3], 1, "伸!"]];
    steps.forEach(([at, side, label], k) => {
      if (f < at - 2 || f > at + 40) return; const p = world.hingeScreen(side); if (!p.vis) return;
      note("u" + k, p.x, p.y, 60, label, p.x + (side ? 170 : -170), p.y - 190, "#ffd21f");
    });
    if (f >= CUE.dive - 50 && f < CUE.tunnelIn - 4) {
      for (let k = 0; k < 4; k++) { const p = world.micScreen(1, k); if (p.vis) svg.push(<P key={"m" + k} k={"m" + k} d={gen.circle(p.x, p.y, 70, { seed: 20 + k + (boil % 5), roughness: 2.4, stroke: "#7ff3ff", strokeWidth: 8 })} />); }
      const p = world.micScreen(1, 0); if (p.vis) out.push(<div key="mt" style={{ position: "absolute", left: clamp(p.x, 200, 880), top: clamp(p.y - 220, 120, 1700), transform: "translate(-50%,-50%) rotate(-5deg)", fontFamily: FONT, fontSize: 60, color: "#7ff3ff", WebkitTextStroke: `9px ${INK}`, paintOrder: "stroke fill" }}>麦克风 ↓</div>);
    }
    if (f >= CUE.tunnelIn + 30 && f < CUE.tunnelOut - 10) {
      const a = world.tubeScreen(1), b = world.tubeScreen(-1);
      if (a.vis) note("tn", a.x, a.y, 40, "噪声", clamp(a.x + 220, 160, 920), clamp(a.y - 160, 140, 1700), "#ff3b2f");
      if (b.vis && f < CUE.align) note("ta", b.x, b.y, 40, "反相声波", clamp(b.x - 200, 160, 920), clamp(b.y + 170, 140, 1750), "#7ff3ff");
      if (f >= CUE.align) out.push(<div key="sum" style={{ position: "absolute", left: 540, top: 1180, transform: "translate(-50%,-50%) rotate(-3deg)", fontFamily: FONT, fontSize: 64, color: "#ffffff", WebkitTextStroke: `9px ${INK}`, paintOrder: "stroke fill" }}>相加 = 0</div>);
    }
  }

  return (
    <>
      <svg width={1080} height={1920} style={{ position: "absolute", left: 0, top: 0 }}>{svg}</svg>
      {out}
    </>
  );
};
