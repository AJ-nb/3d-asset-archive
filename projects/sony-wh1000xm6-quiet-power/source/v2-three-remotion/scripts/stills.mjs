// Bundle once, render several stills. Usage: node scripts/stills.mjs 0,120,600 [outdir]
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import path from "node:path";
const frames = (process.argv[2] || "0").split(",").map(Number);
const outdir = process.argv[3] || "out/stills";
const t0 = Date.now();
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts"), publicDir: path.resolve("public") });
const chromiumOptions = { gl: "angle" };
const composition = await selectComposition({ serveUrl, id: "Film", chromiumOptions });
console.log("bundled in", (Date.now() - t0) / 1000, "s");
for (const f of frames) {
  const t = Date.now();
  await renderStill({ serveUrl, composition, frame: f, output: path.resolve(outdir, `f${String(f).padStart(4, "0")}.png`), chromiumOptions, onBrowserLog: (l) => { if (l.type === "error" || /GL|ANGLE|NVIDIA/.test(l.text)) console.log("[browser]", l.text.slice(0, 300)); } });
  console.log("frame", f, (Date.now() - t) / 1000, "s");
}
