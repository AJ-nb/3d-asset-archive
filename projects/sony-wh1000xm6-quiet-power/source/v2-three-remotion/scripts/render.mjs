// Render the full film (video only, 60 fps) with Remotion. Audio is muxed afterwards with FFmpeg.
// Usage: node scripts/render.mjs [out/video.mp4] [concurrency] [frameRange like 0-599]
import { bundle } from "@remotion/bundler";
import { renderMedia, selectComposition } from "@remotion/renderer";
import path from "node:path";
const out = process.argv[2] || "out/video.mp4";
const concurrency = Number(process.argv[3] || 4);
const range = process.argv[4] ? process.argv[4].split("-").map(Number) : null;
const t0 = Date.now();
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts"), publicDir: path.resolve("public") });
const chromiumOptions = { gl: "angle" };
const composition = await selectComposition({ serveUrl, id: "Film", chromiumOptions });
let last = 0;
await renderMedia({
  serveUrl, composition, codec: "h264", outputLocation: path.resolve(out), chromiumOptions, concurrency,
  crf: 14, pixelFormat: "yuv420p", x264Preset: "medium", muted: true, timeoutInMilliseconds: 180000,
  frameRange: range ? [range[0], range[1]] : null,
  onProgress: ({ renderedFrames, encodedFrames }) => {
    const now = Date.now(); if (now - last > 30000) { last = now; console.log(`rendered ${renderedFrames} encoded ${encodedFrames} t=${((now - t0) / 1000).toFixed(0)}s`); }
  },
  onBrowserLog: (l) => { if (l.type === "error") console.log("[browser]", l.text.slice(0, 200)); },
});
console.log("done", out, ((Date.now() - t0) / 1000).toFixed(0), "s");
