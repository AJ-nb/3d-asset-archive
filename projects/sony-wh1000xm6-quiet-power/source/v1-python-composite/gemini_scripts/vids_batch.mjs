// project root = the folder that holds 03_关键帧 and 04_视频素材 (run from 06_合成工程/gemini_scripts)
const ROOT = (process.env.XM6_ROOT || "../..") + "/";
const { newChat, waitDone, countResponses } = await import("./lib.mjs");
const fs = await import("node:fs/promises");
const KF = ROOT + "03_关键帧/";
const OUT = ROOT + "04_视频素材/";
const LOG = "./logs/vids_log.json";
const KEEP = "Keep everything in the image consistent with the first frame: same art style, same composition. Do not add any new text or letters.";
const NOP = "No people, no hands, no faces, no human silhouettes.";
const SND = "Audio: only diegetic sound effects, no music, no voices.";
const jobs = [
 ["V02_噪音之城", "K02_噪音之城", `Animate this exact comic-book image, 9:16 vertical. ${KEEP} The camera rushes forward and tilts upward between the skyscrapers in one continuous fast move. The giant onomatopoeia letters HONK!, BEEP!, BZZZT!, KRAKK! shake violently and pulse like living monsters, debris and glass shards burst from the buildings, electric sparks crackle around BZZZT!, impact stars flash. Comic halftone dots and ink lines stay crisp. ${NOP} ${SND}`],
 ["V07_冲击波", "K07a_反相冲击波", `Animate this exact image, 9:16 vertical. ${KEEP} The glowing cyan-white circular shockwave rings expand outward from the floating headphones across the comic city. Every noise letter the wave touches shatters into thousands of tiny halftone dots and paper fragments that scatter and dissolve into the air. The headphones stay perfectly still and unchanged in the center. Slight camera pull-back. ${NOP} ${SND}`],
 ["V01_微距异常", "K01_微距异常", `Animate this exact macro image, 9:16 vertical. ${KEEP} Very slow macro camera slide along the matte earcup surface toward the microphone grille, shallow depth of field. The comic-book cracks on the right slowly spread further across the black plastic, glowing red-orange, with halftone dots creeping outward. The product shape does not change. ${NOP} ${SND}`],
 ["V08_振膜绽放", "K08_振膜绽放", `Animate this exact image, 9:16 vertical. ${KEEP} The carbon-fiber driver dome vibrates subtly and rhythmic concentric rings of vivid magenta, cyan and yellow halftone color pulse outward from it in time with a beat, the pop-art city behind brightens and pulses with color. Slow camera push-in. The earcup and cushion keep their exact shape. ${NOP} ${SND}`],
 ["V03_折叠展开", "K03a_折叠待命", `Animate this exact image, 9:16 vertical. Keep the Sony WH-1000XM6 headphones exactly as designed. The folded headphones unfold mechanically on the plinth: the earcups swing outward on their metal folding hinges and the headband rises into the open wearing shape, smooth precise mechanical motion, then they settle still. Camera holds steady with a slight push-in. No new parts, no morphing, no text. ${NOP} Audio: precise mechanical hinge clicks only, no music, no voices.`],
 ["V06_爆炸悬停", "K06a_爆炸分解", `Animate this exact exploded-view image, 9:16 vertical. ${KEEP} Time is frozen: every component stays at its position in the vertical stack and only rotates very slowly around the vertical axis, tiny dust particles float, light shafts shimmer, the camera slowly glides downward along the stack. Components must not merge, morph, move closer together or change shape. ${NOP} ${SND}`],
];
const task = await taskSpace(12);
const page = task.page("p1");
const p2 = task.page("p2");
const log = [];
for (const [name, kf, prompt] of jobs) {
  if (globalThis.__ONLY && !globalThis.__ONLY.includes(name)) continue;
  const e = { name, t: new Date().toISOString() };
  try {
    await newChat(page, "视频");
    try { await page.click("text=立即体验", { label: "dismiss video intro", timeout: 2500 }); } catch (x) {}
    await page.click('loc=css:button[aria-label^="宽高比"]', { label: "open video aspect menu" });
    await page.waitForTimeout(800);
    await page.click('loc=role:menuitemradio[name="纵向 (9:16)"]', { label: "choose portrait" });
    await page.waitForTimeout(800);
    await page.click('loc=css:button[aria-label="上传和工具"]', { label: "open tools menu" });
    await page.waitForTimeout(900);
    const chooserP = page.waitForFileChooser({ timeout: 15000 });
    await page.click('loc=role:menuitem[name*="上传文件"]', { label: "upload file" });
    const chooser = await chooserP;
    await chooser.setFiles(KF + kf + ".png");
    await page.waitForTimeout(7000);
    const prev = await countResponses(page);
    await page.click('loc=role:textbox[name="为 Gemini 输入提示"]', { label: "focus prompt box" });
    await page.keyboard.insertText(prompt);
    await page.waitForTimeout(800);
    await page.click('loc=css:button[aria-label="发送"]', { label: "send prompt" });
    const r = await waitDone(page, prev, { want: "video", timeout: 600000 });
    e.state = r.state; e.text = (r.text || "").slice(0, 300);
    if (r.vids?.length) {
      const src = r.vids[r.vids.length - 1].src;
      const dl = p2.waitForEvent("download", { timeout: 120000 });
      try { await p2.goto(src, { timeout: 30000 }); } catch (x) {}
      const d = await dl;
      await d.saveAs(OUT + name + ".mp4");
      e.saved = true;
    }
  } catch (x) { e.error = String(x).slice(0, 400); }
  e.usage = await page.evaluate(() => { const g = [...document.querySelectorAll("[aria-label]")].find((el) => /用量限额/.test(el.getAttribute("aria-label"))); return g ? g.innerText.replace(/\n/g, " ") : null; }).catch(() => null);
  log.push(e);
  await fs.writeFile(LOG, JSON.stringify(log, null, 1));
  console.log(JSON.stringify(e));
}
