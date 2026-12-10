// project root = the folder that holds 03_关键帧 and 04_视频素材 (run from 06_合成工程/gemini_scripts)
const ROOT = (process.env.XM6_ROOT || "../..") + "/";
const { waitDone, countResponses } = await import("./lib.mjs");
const fs = await import("node:fs/promises");
const task = await taskSpace(12);
const page = task.page("p1");
try { await page.goto("https://gemini.google.com/app/cf0790e3274b00d9", { timeout: 90000 }); } catch (e) {}
await page.waitForSelector('loc=role:textbox[name="为 Gemini 输入提示"]', { timeout: 60000 });
await page.waitForTimeout(4000);
await page.keyboard.press("Escape");
const hasImg = await page.evaluate(() => !!document.querySelector('button[aria-label="取消选择“图片”"]'));
if (!hasImg) {
  await page.click('loc=css:button[aria-label="上传和工具"]', { label: "open tools menu" });
  await page.waitForTimeout(1500);
  await page.click('loc=role:menuitemcheckbox[name*="制作图片"]', { label: "enable image" });
  await page.waitForTimeout(1200);
}
await page.click('loc=css:button[aria-label="上传和工具"]', { label: "open tools menu" });
await page.waitForTimeout(1200);
const chooserP = page.waitForFileChooser({ timeout: 15000 });
await page.click('loc=role:menuitem[name*="上传文件"]', { label: "upload file" });
const chooser = await chooserP;
await chooser.setFiles(ROOT + "03_关键帧/K06a_爆炸分解.png");
await page.waitForTimeout(7000);
const prev = await countResponses(page);
await page.click('loc=role:textbox[name="为 Gemini 输入提示"]', { label: "focus prompt box" });
await page.keyboard.insertText(`Edit the uploaded image (9:16). Remove ALL eight floating headphone components and the thin vertical blueprint axis line, leaving only the empty background: the dark mechanical megastructure with concentric brushed-titanium rings, bolts, brackets, light shafts and faint blueprint lines, exactly as it is now, same framing, same camera, same lighting and colors. Where the parts were, continue the rings and the dark empty centre naturally. Nothing floating in the middle, no new objects, no text.`);
await page.waitForTimeout(600);
await page.click('loc=css:button[aria-label="发送"]', { label: "send prompt" });
const r = await waitDone(page, prev, { want: "image", timeout: 420000 });
console.log(r.state, (r.text || "").slice(0, 200), JSON.stringify(r.imgs));
await page.waitForTimeout(3000);
const b64 = await page.evaluate(async () => {
  const rs = [...document.querySelectorAll("model-response")]; const r = rs[rs.length - 1];
  const img = [...r.querySelectorAll("img")].filter((i) => i.naturalWidth > 200).pop();
  if (!img) return null;
  const c = document.createElement("canvas"); c.width = img.naturalWidth; c.height = img.naturalHeight;
  c.getContext("2d").drawImage(img, 0, 0);
  const blob = await new Promise((res) => c.toBlob(res, "image/png"));
  const buf = new Uint8Array(await blob.arrayBuffer());
  let s = ""; const CH = 0x8000; for (let i = 0; i < buf.length; i += CH) s += String.fromCharCode.apply(null, buf.subarray(i, i + CH));
  return btoa(s);
});
if (b64) { await fs.writeFile(ROOT + "03_关键帧/K06c_空背景.png", Buffer.from(b64, "base64")); console.log("saved"); }
const usage = await page.evaluate(() => { const g = [...document.querySelectorAll("[aria-label]")].find((el) => /用量限额/.test(el.getAttribute("aria-label"))); return g ? g.innerText.replace(/\n/g, " ") : null; });
console.log(usage);
