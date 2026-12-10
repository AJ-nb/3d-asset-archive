// Extract only the glyphs the film uses into three.js typeface JSON (public/fonts).
// Same maths as three's TTFLoader, but filtered so the browser does not parse a 16 MB CJK font.
import fs from "node:fs";
import opentype from "opentype.js";
import { NOISE_WORDS, TITLE_TEXT } from "../src/shared/words.js";

// Font files are not committed (Impact is a Microsoft system font; Noto Sans SC Bold is free from Google Fonts).
// Point these at the installed copies if they live elsewhere.
const IMPACT = process.env.IMPACT_TTF || "C:/Windows/Fonts/impact.ttf";
const NOTO_SC = process.env.NOTO_SC_BOLD || "C:/Windows/Fonts/Noto Sans SC Bold (TrueType).otf";
const EXTRA_LATIN = "QN30123456789X×!SONYWHM-";
const EXTRA_CJK = "静是超能力!×";
const jobs = [
  { name: "latin", file: IMPACT, reversed: false, chars: EXTRA_LATIN + NOISE_WORDS.filter((w) => w.font === "latin").map((w) => w.text).join("") },
  { name: "cjk", file: NOTO_SC, reversed: true, chars: EXTRA_CJK + TITLE_TEXT.join("") + NOISE_WORDS.filter((w) => w.font === "cjk").map((w) => w.text).join("") },
];

function reverseCommands(commands) {
  const paths = []; let path;
  for (const c of commands) {
    if (c.type.toLowerCase() === "m") { path = [c]; paths.push(path); }
    else if (c.type.toLowerCase() !== "z") path.push(c);
  }
  const out = [];
  for (const p of paths) {
    out.push({ type: "m", x: p[p.length - 1].x, y: p[p.length - 1].y });
    for (let i = p.length - 1; i > 0; i--) {
      const c = p[i]; const r = { type: c.type };
      if (c.x2 !== undefined) { r.x1 = c.x2; r.y1 = c.y2; r.x2 = c.x1; r.y2 = c.y1; }
      else if (c.x1 !== undefined) { r.x1 = c.x1; r.y1 = c.y1; }
      r.x = p[i - 1].x; r.y = p[i - 1].y; out.push(r);
    }
  }
  return out;
}

fs.mkdirSync("public/fonts", { recursive: true });
// the DOM overlay uses the same two fonts in the browser
fs.copyFileSync(IMPACT, "public/fonts/impact.ttf");
fs.copyFileSync(NOTO_SC, "public/fonts/NotoSansSC-Bold.otf");
for (const job of jobs) {
  const buf = fs.readFileSync(job.file);
  const font = opentype.parse(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));
  const scale = 100000 / ((font.unitsPerEm || 2048) * 72);
  const R = Math.round;
  const glyphs = {};
  for (const ch of new Set([...job.chars])) {
    const g = font.charToGlyph(ch);
    if (!g || g.index === 0) { console.warn("missing glyph", job.name, ch); continue; }
    const cmds = job.reversed ? reverseCommands(g.path.commands) : g.path.commands;
    let o = "";
    for (const c of cmds) {
      const t = c.type.toLowerCase() === "c" ? "b" : c.type.toLowerCase();
      o += t + " ";
      if (c.x !== undefined) o += R(c.x * scale) + " " + R(c.y * scale) + " ";
      if (c.x1 !== undefined) o += R(c.x1 * scale) + " " + R(c.y1 * scale) + " ";
      if (c.x2 !== undefined) o += R(c.x2 * scale) + " " + R(c.y2 * scale) + " ";
    }
    const bb = g.getBoundingBox();
    glyphs[ch] = { ha: R(g.advanceWidth * scale), x_min: R(bb.x1 * scale), x_max: R(bb.x2 * scale), o };
  }
  const json = {
    glyphs, familyName: job.name, ascender: R(font.ascender * scale), descender: R(font.descender * scale),
    underlinePosition: font.tables.post.underlinePosition, underlineThickness: font.tables.post.underlineThickness,
    boundingBox: { xMin: font.tables.head.xMin, xMax: font.tables.head.xMax, yMin: font.tables.head.yMin, yMax: font.tables.head.yMax },
    resolution: 1000,
  };
  fs.writeFileSync(`public/fonts/${job.name}.json`, JSON.stringify(json));
  console.log(job.name, Object.keys(glyphs).join(""));
}
