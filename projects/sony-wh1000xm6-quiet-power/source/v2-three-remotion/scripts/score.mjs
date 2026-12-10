// Writes the SuperCollider event list for the original score (audio/events.scd).
// Original composition at 128 BPM in C# minor. Shape follows the film's energy parabola:
// sparse build (bars 0-8) -> dense chorus peak (8-16) -> true silence -> post-chorus resolve (16-24).
// The noise villains (叭 嗡 BZZZ HONK ...) are instruments; their hits come from the physics bake.
import fs from "node:fs";
import { CUE, BEAT, BAR, TOTAL, FPS } from "../src/shared/timeline.js";
import { NOISE_WORDS } from "../src/shared/words.js";

const out = process.argv[2] || "audio/events.scd";
const bake = JSON.parse(fs.readFileSync("public/phys/bake.json", "utf8"));
const ev = [];
const sec = (f) => f / FPS;
const midi = (m) => 440 * Math.pow(2, (m - 69) / 12);
let MUSIC = false; // events added while MUSIC is true are music (dropped from the SFX-only stem)
const add = (f, name, args = {}) => { if (f < 0 || f > TOTAL + 120) return; ev.push([sec(f), name, args, MUSIC]); };
const music = (fn) => (...a) => { MUSIC = true; try { return fn(...a); } finally { MUSIC = false; } };
const bar = (n) => n * BAR, beat = (n) => n * BEAT, step = (n) => n * (BEAT / 4);
let s = 7; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);

// ---- harmony: C#m - A - E - B
const ROOT = [37, 33, 40, 35];
const PAD = [[61, 64, 68], [57, 61, 64], [56, 59, 64], [54, 59, 63]];
const chord = (b) => ((b % 4) + 4) % 4;

// ---- hook (original): two one-bar motifs in 16th steps [step, midi, len]
const M1 = [[0, 68, 2], [2, 68, 1], [3, 71, 1], [4, 68, 2], [6, 64, 2], [8, 66, 1], [9, 66, 1], [10, 64, 2], [12, 61, 3], [15, 64, 1]];
const M2 = [[0, 68, 2], [2, 71, 2], [4, 73, 2], [6, 71, 1], [7, 68, 1], [8, 66, 2], [10, 68, 2], [12, 64, 4]];
const VOWELS = [0, 3, 2, 4, 1, 0, 2, 3];
let vi = 0;
const hookBar = music(function (b, amp, opts = {}) {
  const m = b % 2 === 0 ? M1 : M2; const f0 = bar(b);
  for (const [st, n, len] of m) {
    const f = f0 + step(st); if (opts.until && f >= opts.until) continue;
    if (opts.vox !== false) add(f, "vox", { freq: midi(n + (opts.oct || 0)), amp, dur: sec(step(len)) * 0.85, vowel: VOWELS[vi++ % VOWELS.length], pan: (rnd() - 0.5) * 0.3, glide: st % 4 === 0 ? -0.06 : 0 });
    if (opts.bell) add(f, "bell", { freq: midi(n + 12), amp: opts.bell, dec: 0.9, pan: 0.2 });
  }
  // the villains answer the hook
  if (opts.villains !== false) {
    if (m === M2) { add(f0 + step(13), "horn", { freq: 392, amp: 0.22, dur: 0.07, pan: -0.4 }); add(f0 + step(14), "horn", { freq: 494, amp: 0.22, dur: 0.07, pan: 0.4 }); add(f0 + step(15), "beep", { amp: 0.16, freq: 1975, dur: 0.06 }); }
    else { add(f0 + step(14), "buzz", { amp: 0.18, freq: 110, dur: 0.1, pan: 0.3 }); add(f0 + step(15), "sizzle", { amp: 0.16, dur: 0.08, pan: -0.3 }); }
  }
});
const drums = music(function (b, o) {
  const f0 = bar(b);
  for (let k = 0; k < 4; k++) {
    if (o.kick === "four" || (o.kick === "half" && (k === 0 || k === 2)) || (o.kick === "one" && k === 0)) add(f0 + beat(k), "kick", { amp: o.kAmp ?? 0.85 });
    if (o.clap && (k === 1 || k === 3)) add(f0 + beat(k), "clap", { amp: o.clap, pan: 0.05 });
    if (o.open) add(f0 + beat(k + 0.5), "hat", { amp: o.open, dec: 0.18, pan: 0.2 });
  }
  if (o.hat) { const n = o.hat16 ? 16 : 8; for (let k = 0; k < n; k++) add(f0 + (k * BAR) / n, "hat", { amp: o.hat * (k % 2 ? 0.6 : 1), dec: 0.04, pan: -0.2 }); }
});
const bassBar = music(function (b, o) {
  const f0 = bar(b); const r = ROOT[chord(b)];
  const n = o.div || 8;
  for (let k = 0; k < n; k++) {
    if (o.skipDown && k === 0) continue;
    const note = r + (o.octJump && k % 4 === 3 ? 12 : 0);
    add(f0 + (k * BAR) / n, "bass", { freq: midi(note), amp: o.amp ?? 0.45, dur: sec(BAR / n) * 0.8, wob: o.wob ?? 0, rate: o.rate ?? 4.27, cut: o.cut ?? 700 });
  }
});
const padBar = music((b, amp, len = 1) => { PAD[chord(b)].forEach((n) => add(bar(b), "pad", { freq: midi(n - 12), amp, dur: sec(BAR * len), cut: 1600 })); });

// ---------------- build: bars 0-8
for (let b = 0; b < 8; b++) {
  padBar(b, b < 4 ? 0.05 : 0.07);
  drums(b, { kick: b < 2 ? null : b < 5 ? "half" : "four", kAmp: 0.3 + b * 0.075, clap: b >= 6 ? 0.32 : 0, hat: b < 2 ? 0.05 : 0.04 + b * 0.008, hat16: b >= 6 });
  if (b >= 2) bassBar(b, { div: b < 4 ? 1 : b < 6 ? 4 : 8, amp: 0.12 + b * 0.045, cut: 300 + b * 140 });
  if (b >= 6) hookBar(b, 0.13, { villains: b === 7 });
}
// the noise words land on the beat and each one has its own voice
const VOICE = { "叭!!": ["horn", { freq: 392, dur: 0.3 }], "嗡": ["buzz", { freq: 98, dur: 0.45 }], "BZZZ": ["buzz", { freq: 131, dur: 0.3 }], "HONK": ["horn", { freq: 330, dur: 0.25 }],
  "轰": ["boom", { dec: 0.9 }], "KLANG": ["clang", { base: 523 }], "滋滋": ["sizzle", { dur: 0.35 }], "嘀!": ["beep", { freq: 1975, dur: 0.09 }], "WHRR": ["whirr", { dur: 0.4 }],
  "咚": ["boom", { dec: 0.45 }], "BEEP": ["beep", { freq: 2349, dur: 0.12 }], "隆隆": ["boom", { dec: 1.2 }] };
for (const e of bake.events) {
  if (e.kind !== "letter") continue;
  const w = NOISE_WORDS[e.i].text; const [name, a] = VOICE[w];
  if (!e.city && e.f < CUE.floorBreak) {
    if (e.v > 15) { add(e.f, name, { ...a, amp: name === "boom" ? 0.55 : 0.32, pan: Math.max(-0.7, Math.min(0.7, (NOISE_WORDS[e.i].x || 0) / 4)) }); add(e.f, "kick", { amp: 0.45, dec: 0.25 }); }
    else add(e.f, "click", { amp: 0.15, base: 900 });
  }
}
// the awakening: wipe from the mic, then the fold mechanism
add(CUE.wipeStart, "whoosh", { amp: 0.3, dur: sec(CUE.wipeEnd - CUE.wipeStart), f0: 300, f1: 6000 });
add(CUE.wipeStart + 36, "boom", { amp: 0.45, dec: 0.6 });
CUE.unfold.forEach((f, k) => { add(f, "click", { amp: 0.55, base: 1800 + k * 260 }); if (k === 4) { add(f, "clang", { amp: 0.35, base: 659 }); add(f, "clap", { amp: 0.4 }); } });
add(bar(7), "riser", { amp: 0.3, dur: sec(BAR), f0: 250, f1: 8000 });
for (let k = 0; k < 12; k++) add(bar(7) + beat(2) + (k * beat(2)) / 12, "snare", { amp: 0.12 + k * 0.025, dec: 0.08 });

// ---------------- peak: bars 8-16
for (let b = 8; b < 16; b++) {
  const inTunnel = bar(b) >= CUE.tunnelIn - 10 && bar(b) < CUE.tunnelOut;
  const lastBar = b === 15;
  padBar(b, 0.06);
  drums(b, { kick: lastBar ? null : "four", kAmp: 0.92, clap: lastBar ? 0 : 0.45, open: lastBar ? 0 : 0.17, hat: 0.09, hat16: true });
  if (!lastBar) bassBar(b, { div: 16, amp: 0.5, wob: inTunnel ? 0.3 : 1, rate: b >= 10 && b < 14 ? 8.53 : 4.27, cut: 750, octJump: true });
  if (!inTunnel && !lastBar) hookBar(b, 0.3);
  MUSIC = true;
  if (inTunnel) for (let k = 0; k < 16; k++) { const n = PAD[chord(b)][k % 3] + (k % 6 < 3 ? 12 : 24); add(bar(b) + step(k), "pluck", { freq: midi(n), amp: 0.13, pan: k % 2 ? 0.4 : -0.4, cut: 2500 + k * 120 }); }
  MUSIC = false;
}
add(CUE.floorBreak, "impact", { amp: 0.9, dec: 1.8 });
add(CUE.floorBreak, "snare", { amp: 0.5, dec: 0.9, tone: 140 });
// city impacts from the bake (strongest few, so the mix stays readable)
bake.events.filter((e) => e.kind === "letter" && e.city && e.f >= CUE.floorBreak && e.v > 40).sort((a, b) => a.f - b.f).slice(0, 7)
  .forEach((e, k) => add(e.f, k === 0 ? "impact" : "boom", k === 0 ? { amp: 0.85, dec: 1.4 } : { amp: 0.4, dec: 0.6, pan: (rnd() - 0.5) * 1.2 }));
for (let k = 0; k < 12; k++) add(CUE.micPing + k * 3, "ping", { freq: midi([73, 76, 78, 80, 83, 85][k % 6] + (k >= 6 ? 12 : 0)), amp: 0.14, pan: (k % 2 ? 1 : -1) * 0.6 });
for (let i = 0; i < NOISE_WORDS.length; i++) add(CUE.lockStart + i * 6, "beep", { freq: 1200 + i * 90, amp: 0.13, dur: 0.05, pan: (i % 2 ? 1 : -1) * 0.5 });
add(CUE.dive - 46, "whoosh", { amp: 0.4, dur: sec(46), f0: 300, f1: 7000 });
add(CUE.tunnelIn, "impact", { amp: 0.55, dec: 0.9 });
for (let k = 0; k < 7; k++) add(CUE.qnCount[0] + (k * (CUE.qnCount[1] - CUE.qnCount[0])) / 6, "beep", { freq: midi(73 + [0, 3, 5, 7, 10, 12, 15][k]), amp: 0.18, dur: 0.07 });
add(CUE.align, "cancel", { amp: 0.35, dur: 0.8 });
add(CUE.align, "clang", { amp: 0.3, base: 784 });
add(CUE.tunnelOut - 4, "impact", { amp: 0.7, dec: 1.2 });
for (let k = 0; k < 7; k++) add(CUE.explode + 8 + (6 - k) * 5, "clang", { amp: 0.16, base: 400 + k * 90, pan: (k % 2 ? 1 : -1) * 0.5 });
for (let k = 0; k < 7; k++) add(CUE.labels[0] + 2 + k * 9, "bell", { freq: midi(80 + [0, 3, 5, 7, 10, 12, 15][k]), amp: 0.08, dec: 0.5 });
CUE.locks.forEach((f, k) => { add(f, "click", { amp: 0.45, base: 1500 + k * 180 }); add(f, "snare", { amp: 0.18 + k * 0.03, dec: 0.1 }); });
add(CUE.finalLock, "impact", { amp: 0.8, dec: 1.0 });
add(CUE.finalLock, "clang", { amp: 0.4, base: 523 });
add(CUE.finalLock + 10, "riser", { amp: 0.18, dur: sec(CUE.silence[0] - CUE.finalLock - 10), f0: 2000, f1: 9000 });

// ---------------- resolve: bars 16-24
add(CUE.drop, "impact", { amp: 0.95, dec: 2.2 });
add(CUE.drop, "cancel", { amp: 0.45, dur: 1.0 });
for (let b = 16; b < 24; b++) {
  const out = b >= 20;
  padBar(b, out ? 0.1 : 0.07, b === 23 ? 2 : 1);
  if (b < 20) { drums(b, { kick: "four", kAmp: 0.78, clap: 0.35, hat: 0.07 }); bassBar(b, { div: 8, amp: 0.4, wob: 0, cut: 900 }); hookBar(b, 0.24, { bell: 0.06, villains: false }); }
  else if (b < 23) { drums(b, { kick: b < 22 ? "one" : null, kAmp: 0.6, hat: 0.04 }); bassBar(b, { div: 1, amp: 0.3, cut: 500 }); hookBar(b, 0.0, { vox: false, bell: 0.13, villains: false }); }
}
add(CUE.rewind[0], "tape", { amp: 0.3, dur: 1.4 });
add(CUE.rewind[0] + 100, "tape", { amp: 0.22, dur: 1.2 });
add(CUE.rewind[0], "riser", { amp: 0.15, dur: sec(CUE.rewind[1] - CUE.rewind[0]), f0: 6000, f1: 200 });
for (let k = 0; k < 6; k++) add(CUE.pageForm[0] + k * 7, "whoosh", { amp: 0.14, dur: 0.35, f0: 600, f1: 3000, pan: (k % 2 ? 1 : -1) * 0.5 });
CUE.title.forEach((f, k) => { add(f, "boom", { amp: 0.42, dec: 0.35 }); add(f, "click", { amp: 0.25, base: 1200 + k * 150 }); });
[0, 7, 14].forEach((d, k) => add(CUE.specs + d, "ping", { freq: midi(85 + k * 4), amp: 0.12 }));
PAD[0].forEach((n) => add(CUE.brand, "bell", { freq: midi(n + 12), amp: 0.1, dec: 2.0 }));
add(CUE.endHit, "impact", { amp: 0.7, dec: 2.5 });
[61, 64, 68, 73].forEach((n) => add(CUE.endHit, "bell", { freq: midi(n + 12), amp: 0.11, dec: 3.0 }));

MUSIC = false;
const sfxOnly = process.argv[3] === "sfx";
if (sfxOnly) for (let i = ev.length - 1; i >= 0; i--) if (ev[i][3]) ev.splice(i, 1);
ev.sort((a, b) => a[0] - b[0]);
const fmt = (a) => "[" + Object.entries(a).map(([k, v]) => `\\${k}, ${typeof v === "number" ? v.toFixed(4) : v}`).join(", ") + "]";
const lines = ev.map(([t, n, a]) => `  [${t.toFixed(4)}, \\${n}, ${fmt(a)}]`);
const silence = `~gate = [[${sec(CUE.silence[0]).toFixed(4)}, 0.0], [${sec(CUE.silence[1]).toFixed(4)}, 1.0]];`;
fs.writeFileSync(out, `~ev = [\n${lines.join(",\n")}\n];\n~dur = ${(sec(TOTAL) + 0.2).toFixed(3)};\n${silence}\n`);
console.log("events", ev.length, "->", out);
