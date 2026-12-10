// DOM layer over the WebGL canvas: comic captions, stamps, lock-on reticles, exploded-view
// labels with leader lines, the QN3 counter and the end card. All motion comes from one
// Anime.js timeline that is seeked to the current frame, so every frame is reproducible.
import React from "react";
import { createTimeline, engine } from "animejs";
import { CUE, O } from "./shared/timeline.js";
import { NOISE_WORDS } from "./shared/words.js";
import { PART_LABEL, PART_NAMES } from "./three/xm6";
import type { World } from "./three/world";
import { HandLayer, RoughCaption } from "./HandLayer";

engine.useDefaultMainLoop = false;
const MS = 1000 / 60;
const FONT = "'NotoBold', sans-serif";
const IMPACT = "'ImpactX', 'NotoBold', sans-serif";

type El = { o: number; s: number; y: number; r: number };
const el = (): El => ({ o: 0, s: 0.6, y: 0, r: 0 });

const CAPTIONS: { a: number; b: number; lines: string[]; y: number; rot: number; color?: string }[] = [
  { a: 60, b: 420, lines: ["世界太吵了"], y: 1470, rot: -3 },
  { a: 590, b: 890, lines: ["折叠转轴", "咔一声展开"], y: 1430, rot: 2 },
  { a: 1130, b: 1240, lines: ["12 颗麦克风", "锁定每一个噪音"], y: 300, rot: -2 },
  { a: 1318, b: 1458, lines: ["QN3 处理器", "算力约前代 7 倍"], y: 1460, rot: 2, color: "#7ff3ff" },
  { a: 1532, b: 1626, lines: ["每一层", "都在工作"], y: 1520, rot: -2 },
  { a: 1880, b: 2034, lines: ["然后", "世界安静了"], y: 1450, rot: 0, color: "#ffffff" },
];
const STAMPS: { f: number; text: string; x: number; y: number; rot: number; color: string; size: number }[] = [
  { f: 28, text: "叭!!", x: 760, y: 980, rot: 10, color: "#ff3b2f", size: 120 },
  { f: CUE.unfold[0], text: "咔!", x: 820, y: 760, rot: 12, color: "#ffd21f", size: 120 },
  { f: CUE.unfold[1], text: "咔!", x: 170, y: 900, rot: -10, color: "#19c3ff", size: 110 },
  { f: CUE.unfold[2], text: "咔!", x: 860, y: 1000, rot: 8, color: "#ff8ad8", size: 110 },
  { f: CUE.unfold[3], text: "嚓!", x: 200, y: 640, rot: -8, color: "#b6ff1f", size: 110 },
  { f: CUE.unfold[4], text: "KA-CHUNK!", x: 540, y: 520, rot: -6, color: "#ffd21f", size: 120 },
  { f: CUE.floorBreak, text: "KRAK!", x: 540, y: 420, rot: 5, color: "#ff3b2f", size: 150 },
  { f: 1018, text: "BOOOM!", x: 560, y: 700, rot: -7, color: "#ffd21f", size: 170 },
  { f: CUE.finalLock, text: "CLICK!", x: 540, y: 520, rot: 4, color: "#7ff3ff", size: 140 },
];

// one shared timeline
const caps = CAPTIONS.map(el), stamps = STAMPS.map(el), locks = NOISE_WORDS.map(el), labels = PART_NAMES.map(el);
const counter = { v: 1, o: 0, s: 0.5 }, shh = el(), brand = el(), specs = el(), title2 = el();
const tl = createTimeline({ autoplay: false });
const pop = (o: El, a: number, b: number, extra: any = {}) => {
  tl.add(o, { o: [0, 1], s: [0.4, 1], r: [-8, 0], duration: 12 * MS, ease: "outBack(2.2)", ...extra }, a * MS);
  tl.add(o, { o: [1, 0], s: [1, 1.15], duration: 8 * MS, ease: "inQuad" }, (b - 8) * MS);
};
CAPTIONS.forEach((c, i) => pop(caps[i], c.a, c.b));
STAMPS.forEach((s, i) => { tl.add(stamps[i], { o: [0, 1], s: [2.4, 1], duration: 7 * MS, ease: "outExpo" }, s.f * MS); tl.add(stamps[i], { o: [1, 0], s: [1, 1.2], y: [0, -40], duration: 16 * MS, ease: "inQuad" }, (s.f + 22) * MS); });
NOISE_WORDS.forEach((_, i) => { const a = CUE.lockStart + i * 6; tl.add(locks[i], { o: [0, 1], s: [2.2, 1], r: [45, 0], duration: 9 * MS, ease: "outBack(1.8)" }, a * MS); tl.add(locks[i], { o: [1, 0], duration: 10 * MS }, (CUE.dive - 40) * MS); });
PART_NAMES.forEach((_, k) => pop(labels[k], CUE.labels[0] + 2 + k * 9, CUE.labels[1] + k));
tl.add(counter, { o: [0, 1], s: [0.5, 1], duration: 10 * MS, ease: "outBack(2)" }, (CUE.qnCount[0] - 8) * MS);
tl.add(counter, { v: [1, 7], duration: (CUE.qnCount[1] - CUE.qnCount[0]) * MS, ease: "inOutQuad" }, CUE.qnCount[0] * MS);
tl.add(counter, { s: [1, 1.35, 1], duration: 14 * MS, ease: "outQuad" }, CUE.qnCount[1] * MS);
tl.add(counter, { o: [1, 0], duration: 8 * MS }, (CUE.tunnelOut - 14) * MS);
pop(shh, CUE.silence[0] + 6, CUE.silence[1] + 2);
tl.add(specs, { o: [0, 1], y: [80, 0], duration: 16 * MS, ease: "outCubic" }, CUE.specs * MS);
tl.add(brand, { o: [0, 1], y: [60, 0], duration: 16 * MS, ease: "outCubic" }, CUE.brand * MS);
tl.add(title2, { o: [0, 1], s: [0.8, 1], duration: 14 * MS, ease: "outBack(1.6)" }, (CUE.title[4] + 20) * MS);

const box = (bg: string, rot: number): React.CSSProperties => ({
  background: bg, border: "7px solid #0b0b14", boxShadow: "10px 10px 0 #0b0b14", padding: "14px 30px", transform: `rotate(${rot}deg)`,
  fontFamily: FONT, color: "#0b0b14", fontSize: 66, lineHeight: 1.18, letterSpacing: 2, textAlign: "center", display: "inline-block",
});
const outlineText = (color: string, size: number, stroke = 10): React.CSSProperties => ({
  fontFamily: IMPACT, fontSize: size, color, WebkitTextStroke: `${stroke}px #0b0b14`, paintOrder: "stroke fill", letterSpacing: 2,
  textShadow: "8px 8px 0 #0b0b14", whiteSpace: "nowrap",
});

export const Overlay: React.FC<{ frame: number; world: World | null }> = ({ frame, world }) => {
  const f = frame >= CUE.silence[0] && frame < CUE.silence[1] ? frame : frame;
  tl.seek(f * MS);
  const items: React.ReactNode[] = [];
  CAPTIONS.forEach((c, i) => {
    const e = caps[i]; if (e.o <= 0.01) return;
    items.push(<div key={"c" + i} style={{ position: "absolute", left: 0, right: 0, top: c.y, textAlign: "center", opacity: e.o, transform: `scale(${e.s}) rotate(${e.r}deg)` }}>
      <RoughCaption lines={c.lines} bg={c.color ?? "#ffd21f"} rot={c.rot} frame={frame} seed={i + 1} /></div>);
  });
  STAMPS.forEach((s, i) => {
    const e = stamps[i]; if (e.o <= 0.01) return;
    items.push(<div key={"s" + i} style={{ position: "absolute", left: s.x, top: s.y + e.y, transform: `translate(-50%,-50%) rotate(${s.rot}deg) scale(${e.s})`, opacity: e.o, ...outlineText(s.color, s.size) }}>{s.text}</div>);
  });
  if (world && frame >= CUE.lockStart && frame < CUE.dive - 28) {
    NOISE_WORDS.forEach((w: any, i: number) => {
      const e = locks[i]; if (e.o <= 0.01) return; const p = world.letterScreen(i); if (!p.vis) return;
      const S = 120 * e.s;
      items.push(<div key={"l" + i} style={{ position: "absolute", left: p.x - S / 2, top: p.y - S / 2, width: S, height: S, opacity: e.o, transform: `rotate(${e.r}deg)` }}>
        {[0, 1, 2, 3].map((k) => <div key={k} style={{ position: "absolute", width: 34, height: 34, borderColor: "#7ff3ff", borderStyle: "solid", borderWidth: 0, ...(k === 0 ? { left: 0, top: 0, borderLeftWidth: 7, borderTopWidth: 7 } : k === 1 ? { right: 0, top: 0, borderRightWidth: 7, borderTopWidth: 7 } : k === 2 ? { left: 0, bottom: 0, borderLeftWidth: 7, borderBottomWidth: 7 } : { right: 0, bottom: 0, borderRightWidth: 7, borderBottomWidth: 7 }) }} />)}
        <div style={{ position: "absolute", left: S + 6, top: -10, fontFamily: FONT, fontSize: 30, color: "#0b0b14", background: "#7ff3ff", padding: "2px 10px", border: "4px solid #0b0b14", whiteSpace: "nowrap" }}>锁定 {w.text}</div>
      </div>);
    });
    const n = NOISE_WORDS.filter((_: any, i: number) => locks[i].o > 0.5).length;
    items.push(<div key="lc" style={{ position: "absolute", right: 60, top: 520, ...outlineText("#7ff3ff", 64, 8) }}>{`TARGET ${String(n).padStart(2, "0")}/12`}</div>);
  }
  if (world && frame >= CUE.labels[0] && frame < CUE.labels[1] + 10) {
    PART_NAMES.forEach((name, k) => {
      const e = labels[k]; if (e.o <= 0.01) return; const p = world.partScreen(k, 1); if (!p.vis) return;
      const left = k % 2 === 0; const lx = left ? 70 : 1080 - 70 - 380; const ly = 360 + k * 128;
      const ax = left ? lx + 380 : lx; const ay = ly + 45;
      items.push(<svg key={"ln" + k} width={1080} height={1920} style={{ position: "absolute", left: 0, top: 0, opacity: e.o }}>
        <line x1={ax} y1={ay} x2={p.x} y2={p.y} stroke="#0b0b14" strokeWidth={9} /><line x1={ax} y1={ay} x2={p.x} y2={p.y} stroke="#7ff3ff" strokeWidth={4} />
        <circle cx={p.x} cy={p.y} r={11} fill="#7ff3ff" stroke="#0b0b14" strokeWidth={5} /></svg>);
      const [t1, t2] = PART_LABEL[name];
      items.push(<div key={"lb" + k} style={{ position: "absolute", left: lx, top: ly, width: 380, opacity: e.o, transform: `scale(${e.s})`, transformOrigin: left ? "right center" : "left center" }}>
        <div style={{ background: "#fff6e0", border: "6px solid #0b0b14", boxShadow: "7px 7px 0 #0b0b14", padding: "8px 16px", fontFamily: FONT, color: "#0b0b14" }}>
          <div style={{ fontSize: 40 }}>{t1}</div><div style={{ fontSize: 28, color: "#1d4bd6" }}>{t2}</div></div></div>);
    });
  }
  if (counter.o > 0.01) {
    items.push(<div key="cnt" style={{ position: "absolute", left: 0, right: 0, top: 640, textAlign: "center", opacity: counter.o, transform: `scale(${counter.s})` }}>
      <span style={outlineText("#ffd21f", 260, 14)}>{`×${Math.round(counter.v)}`}</span></div>);
  }
  if (shh.o > 0.01) items.push(<div key="shh" style={{ position: "absolute", left: 0, right: 0, top: 1380, textAlign: "center", opacity: shh.o, transform: `scale(${shh.s})` }}><RoughCaption lines={["嘘"]} bg="#fff6e0" rot={-2} frame={frame} seed={9} /></div>);
  if (specs.o > 0.01) {
    items.push(<div key="sp" style={{ position: "absolute", left: 60, right: 60, top: 1548 + specs.y, opacity: specs.o, display: "flex", gap: 18, justifyContent: "center" }}>
      {[["30h", "降噪开启续航"], ["3min", "充电约听 3 小时"], ["254g", "约"]].map(([a, b], i) => (
        <div key={i} style={{ background: "#fff6e0", border: "6px solid #0b0b14", boxShadow: "7px 7px 0 #0b0b14", padding: "8px 18px", textAlign: "center", minWidth: 250 }}>
          <div style={{ ...outlineText(i === 1 ? "#19c3ff" : "#ff3b2f", 62, 6), textShadow: "none" }}>{a}</div>
          <div style={{ fontFamily: FONT, fontSize: 28, color: "#0b0b14" }}>{b}</div></div>))}
    </div>);
  }
  if (brand.o > 0.01) {
    items.push(<div key="br" style={{ position: "absolute", left: 0, right: 0, top: 1735 + brand.y, textAlign: "center", opacity: brand.o }}>
      <span style={{ fontFamily: IMPACT, fontSize: 70, color: "#0b0b14", letterSpacing: 10, background: "#fff6e0", padding: "4px 26px", border: "6px solid #0b0b14" }}>SONY WH-1000XM6</span></div>);
  }
  if (title2.o > 0.01) {
    items.push(<div key="t2" style={{ position: "absolute", left: 0, right: 0, top: 1462, textAlign: "center", opacity: title2.o, transform: `scale(${title2.s})` }}>
      <span style={{ fontFamily: FONT, fontSize: 40, color: "#0b0b14", background: "#ffd21f", padding: "6px 22px", border: "5px solid #0b0b14" }}>降噪 让世界只剩音乐</span></div>);
  }
  // compliance line, always on
  items.push(<div key="disc" style={{ position: "absolute", left: 0, right: 0, bottom: 34, textAlign: "center", fontFamily: FONT, fontSize: 26, color: frame >= CUE.pageForm[0] ? "#0b0b14" : "#ffffff", opacity: 0.85, textShadow: frame >= CUE.pageForm[0] ? "none" : "0 0 6px #000" }}>非官方概念广告 · 画面为艺术化演绎</div>);
  return <><HandLayer frame={frame} world={world} scripted={STAMPS.map((s) => s.f)} />{items}</>;
};
