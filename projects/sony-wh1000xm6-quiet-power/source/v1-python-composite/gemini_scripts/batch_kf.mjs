// project root = the folder that holds 03_关键帧 and 04_视频素材 (run from 06_合成工程/gemini_scripts)
const ROOT = (process.env.XM6_ROOT || "../..") + "/";
const { waitDone, countResponses } = await import("./lib.mjs");
const fs = await import("node:fs/promises");
const OUT = ROOT + "03_关键帧/";
const LOG = "./logs/batch_kf_log.json";
const ONLY = (globalThis.__ONLY || null);

const LOCK = "PRODUCT LOCK: the exact same real Sony WH-1000XM6 headphones in Black as in the first image of this conversation (same earcup shape, headband, slider with the SONY logo, folding hinge, microphone openings). Keep it photorealistic. Do not invent buttons, lights or parts.";
const NOP = "No people, no hands, no faces, no human silhouettes, no reflections of people.";
const COMIC = "American superhero comic-book print language: bold black ink outlines, Ben-Day halftone dots, CMYK misregistration, hand-drawn crosshatching, flat cel shadows, extreme perspective, graphic speed lines, cream paper texture.";

const shots = [
 ["K01_微距异常", `9:16 vertical. Extreme macro photograph of the outer earcup surface of the Sony WH-1000XM6 (Black): soft-touch matte black plastic with very fine micro-texture, a small microphone opening with a fine mesh in sharp focus, very shallow depth of field, one raking cyan light from the left, deep shadows. Something is wrong: from the right edge of the frame the real surface is being invaded by a comic-book print world — Ben-Day halftone dots, black ink crosshatching and a jagged red-and-yellow comic panel crack spread across the matte plastic like an infection, with slight CMYK misregistration on the invading graphics only. Keep the top 20% dark and empty. No text. ${NOP}`],
 ["K02_噪音之城", `9:16 vertical. A night metropolis built as a 3D American superhero comic world, extreme low-angle worm's-eye view looking up between towering skyscrapers that converge to a vanishing point. Giant three-dimensional comic onomatopoeia letters are the villains, crashing through the city like monsters: "HONK!", "BEEP!", "BZZZT!", "KRAKK!" in thick red, yellow and cyan block letters with heavy black ink outlines and halftone shading, smashing windows and bending traffic lights; jagged sound-wave scribbles and impact stars fill the sky. ${COMIC} Chaotic, loud, dramatic. No vehicles with drivers. No other text besides those four onomatopoeia words. ${NOP}`],
 ["K03a_折叠待命", `9:16 vertical. ${LOCK} The headphones are in their real folded storage state (earcups swiveled flat and folded inward toward the headband on the real folding hinges), resting on a dark brushed-titanium plinth inside a futuristic photoreal tech chamber: graphite wall panels, thin cyan light lines, volumetric haze. Close 3/4 view focused on the brushed-metal folding hinge, crisp macro detail, cinematic rim light. A few comic halftone dots drift in the haze. Keep the top 20% empty. No text except the real SONY logo on the product. ${NOP}`],
 ["K03b_展开战斗形态", `9:16 vertical. ${LOCK} Exactly the same chamber, plinth and camera angle as the previous image, but now the headphones are fully unfolded into wearing shape, earcups facing outward, standing proud on the plinth like a hero. A strong white rim-light flare glints on the metal hinge. Behind the product a radial comic speed-line burst in red and yellow ink with Ben-Day dots breaks through the graphite wall. Keep the top 20% empty. No text except the real SONY logo. ${NOP}`],
 ["K04_十二麦克风扫描", `9:16 vertical. ${LOCK} The unfolded headphones float high above the comic-book night city with giant noise letters, seen from slightly below at a dramatic 3/4 angle; the product is photoreal, the city is in comic print style. From the small microphone openings on both earcups, concentric radar-like detection rings in thin cyan ink lines and halftone gradients spread outward over the city, and each giant noise letter ("HONK!", "BEEP!", "BZZZT!") below is caught inside sharp cyan comic targeting brackets. ${COMIC} No other text. ${NOP}`],
 ["K05a_芯片微距", `9:16 vertical. Ultra-macro photoreal view inside an over-ear headphone earcup: a compact dark circuit board with a small square processor chip in the center (no readable markings), fine gold traces, tiny surface-mount components, thin flex cables, cool cyan rim light, extreme shallow depth of field, tiny comic halftone dots floating in the air like dust. No text, no logos. ${NOP}`],
 ["K05b_数据维度", `9:16 vertical. An abstract data dimension: a deep navy void with a perspective wireframe grid floor, and two enormous waveform ribbons crossing the space — one jagged, aggressive red noise waveform and its exact mirror-inverted twin in calm cyan — rendered half as glowing 3D light and half as comic print (black ink outlines, Ben-Day dots, CMYK offset). Floating particles, scanlines, frozen time. Keep the top 25% emptier. No text. ${NOP}`],
 ["K06a_爆炸分解", `9:16 vertical technical hero image. An exploded view of ONE earcup of the same Sony WH-1000XM6 (Black), its real components separated along a single vertical axis, evenly spaced from top to bottom, all centered, nothing overlapping, clear empty gaps between parts: (1) the soft synthetic-leather ear cushion, (2) the inner baffle cover, (3) the 30mm driver unit with a woven carbon-fiber composite dome, (4) the driver mid-plate, (5) the main circuit board with its processor chip, (6) the slim rechargeable battery, (7) the outer matte black earcup shell with its microphone openings, (8) the brushed-metal folding hinge yoke. Camera slightly above at a 3/4 angle so round parts read as ellipses. Background: a vast dark mechanical megastructure of concentric brushed-titanium rings with volumetric light shafts, faint blueprint lines and comic halftone. Photoreal premium CGI; plausible real components only, no invented parts. No text, no labels. ${NOP}`],
 ["K06b_装配完成", `9:16 vertical. ${LOCK} Same megastructure background, lighting and camera height as the previous exploded-view image, but now the complete headphones are fully assembled and unfolded, centered, hero scale, a burst of white light and a thin ring of comic speed lines radiating from the earcup as if everything has just locked into place. No text except the real SONY logo. ${NOP}`],
 ["K07a_反相冲击波", `9:16 vertical. The comic-book city at night. High in the sky the same Sony WH-1000XM6 headphones (photoreal) float at the center, and a perfectly circular clean shockwave of calm cyan-white light expands from them across the city. Every giant noise letter ("HONK!", "BEEP!", "BZZZT!", "KRAKK!") touched by the wave is shattering into thousands of halftone dots and paper fragments, dissolving into the air; where the wave has passed, the city's ink lines become clean and perfectly registered and the colors calm into deep blue. ${COMIC} Epic and cinematic. ${NOP}`],
 ["K07b_世界安静", `9:16 vertical. The same comic city after all the noise is gone: perfectly still and silent, clean crisp ink lines with perfect color registration, deep blue night palette with soft halftone gradients, a few last halftone dots drifting down like snow, calm moonlight, empty sky. Serene and minimal with lots of negative space in the top half. No noise letters, no text. ${NOP}`],
 ["K08_振膜绽放", `9:16 vertical. ${LOCK} Extreme close-up looking into one earcup through the ear-cushion opening: the 30mm driver with its woven carbon-fiber composite dome, photoreal. From the dome, joyful concentric rings of vivid color (magenta, cyan, yellow) radiate outward as comic halftone waves and ink splashes, turning the background into a vivid, clean pop-art cityscape. Energetic, colorful, musical. No music notes, no text. ${NOP}`],
];

async function setAspect(page) {
  const ok = await page.evaluate(() => {
    document.querySelectorAll("[data-ego-ar]").forEach((e) => e.removeAttribute("data-ego-ar"));
    const b = [...document.querySelectorAll("button")].find((x) => /aspect_ratio/.test(x.innerText || ""));
    if (!b) return false;
    b.setAttribute("data-ego-ar", "1");
    return (b.innerText || "").trim();
  });
  if (!ok) return "no-ar-button";
  if (/9:16/.test(ok)) return "already";
  await page.click('css=[data-ego-ar="1"]', { label: "open aspect ratio" });
  await page.waitForTimeout(900);
  await page.click('loc=role:menuitemradio[name="9:16"]', { label: "choose 9:16" });
  await page.waitForTimeout(700);
  return "set";
}

async function saveLatest(page, path) {
  const b64 = await page.evaluate(async () => {
    const rs = [...document.querySelectorAll("model-response")]; const r = rs[rs.length - 1];
    const img = [...r.querySelectorAll("img")].filter((i) => i.naturalWidth > 200).pop();
    const c = document.createElement("canvas"); c.width = img.naturalWidth; c.height = img.naturalHeight;
    c.getContext("2d").drawImage(img, 0, 0);
    const blob = await new Promise((res) => c.toBlob(res, "image/png"));
    const buf = new Uint8Array(await blob.arrayBuffer());
    let s = ""; const CH = 0x8000; for (let i = 0; i < buf.length; i += CH) s += String.fromCharCode.apply(null, buf.subarray(i, i + CH));
    return btoa(s);
  });
  await fs.writeFile(path, Buffer.from(b64, "base64"));
}

const task = await taskSpace(12);
const page = task.page("p1");
const log = [];
for (const [name, prompt] of shots) {
  if (ONLY && !ONLY.includes(name)) continue;
  const entry = { name, t: new Date().toISOString() };
  try {
    entry.ar = await setAspect(page);
    const prev = await countResponses(page);
    await page.click('loc=role:textbox[name="为 Gemini 输入提示"]', { label: "focus prompt box" });
    await page.keyboard.insertText(prompt);
    await page.waitForTimeout(500);
    await page.click('loc=css:button[aria-label="发送"]', { label: "send prompt" });
    const r = await waitDone(page, prev, { want: "image", timeout: 420000 });
    entry.state = r.state; entry.text = (r.text || "").slice(0, 300); entry.imgs = (r.imgs || []).map((i) => [i.w, i.h]);
    if (r.imgs?.length) { await saveLatest(page, OUT + name + ".png"); entry.saved = true; }
  } catch (e) { entry.error = String(e).slice(0, 400); }
  log.push(entry);
  await fs.writeFile(LOG, JSON.stringify(log, null, 1));
  console.log(JSON.stringify(entry));
}
const usage = await page.evaluate(() => { const g = [...document.querySelectorAll("[aria-label]")].find((e) => /用量限额/.test(e.getAttribute("aria-label"))); return g ? g.innerText : null; });
console.log("USAGE", usage);
