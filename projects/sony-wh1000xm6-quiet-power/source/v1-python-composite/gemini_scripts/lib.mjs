// Helpers for driving Gemini web app through ego-browser.
export async function newChat(page, mode /* "图片" | "视频" | null */) {
  try { await page.goto("https://gemini.google.com/app", { timeout: 90000 }); } catch (e) { /* committed but slow */ }
  await page.waitForSelector('loc=role:textbox[name="为 Gemini 输入提示"]', { timeout: 60000 });
  await page.waitForTimeout(3000);
  await page.keyboard.press("Escape");
  if (mode) {
    const name = mode === "图片" ? "制作图片" : mode === "视频" ? "制作视频" : mode;
    for (let attempt = 0; attempt < 3; attempt++) {
      await page.click('loc=css:button[aria-label="上传和工具"]', { label: "open tools menu" });
      await page.waitForTimeout(1500 + attempt * 1500);
      const has = await page.evaluate((name) => [...document.querySelectorAll('[role=menuitemcheckbox]')].some((m) => (m.innerText || "").includes(name)), name);
      if (has) {
        await page.click(`loc=role:menuitemcheckbox[name*="${name}"]`, { label: `enable ${mode}` });
        await page.waitForTimeout(1200);
        return;
      }
      await page.keyboard.press("Escape");
      await page.waitForTimeout(2000);
    }
    throw new Error("tool not in menu: " + name);
  }
}

export async function countResponses(page) {
  return page.evaluate(() => document.querySelectorAll("model-response").length);
}

export async function send(page, text) {
  await page.click('loc=role:textbox[name="为 Gemini 输入提示"]', { label: "focus prompt box" });
  await page.keyboard.insertText(text);
  await page.waitForTimeout(600);
  await page.keyboard.press("Enter");
}

// Wait until the newest model-response is finished (no stop button / spinner) and return its info.
export async function waitDone(page, prevCount, { timeout = 360000, want = "image" } = {}) {
  const t0 = Date.now();
  let last = null;
  while (Date.now() - t0 < timeout) {
    await page.waitForTimeout(4000);
    last = await page.evaluate((prev) => {
      const rs = [...document.querySelectorAll("model-response")];
      if (rs.length <= prev) return { state: "waiting", n: rs.length };
      const r = rs[rs.length - 1];
      const imgs = [...r.querySelectorAll("img")]
        .filter((i) => i.naturalWidth > 200)
        .map((i) => ({ src: i.src, w: i.naturalWidth, h: i.naturalHeight }));
      const vids = [...r.querySelectorAll("video")].map((v) => ({ src: v.currentSrc || v.src, poster: v.poster }));
      const busy = !!document.querySelector('button[aria-label*="停止"], [aria-label*="Stop response"]');
      const text = r.innerText.slice(0, 1500);
      return { state: busy ? "busy" : "idle", n: rs.length, imgs, vids, text };
    }, prevCount);
    if (last.state === "idle" && ((want === "image" && last.imgs.length) || (want === "video" && last.vids.length) || want === "any")) return last;
    if (last.state === "idle" && Date.now() - t0 > 60000 && last.text && !/正在|生成中|Generating|Creating/.test(last.text)) {
      // finished without the media we wanted
      if (want !== "any") return { ...last, state: "no-media" };
    }
  }
  return { ...(last || {}), state: "timeout" };
}

// Download the full-size media of the newest response via its download button.
export async function downloadLatest(page, savePath, kind = "image") {
  const coords = await page.evaluate((kind) => {
    const rs = [...document.querySelectorAll("model-response")];
    const r = rs[rs.length - 1];
    const el = kind === "image" ? [...r.querySelectorAll("img")].filter((i) => i.naturalWidth > 200).pop() : r.querySelector("video");
    el.scrollIntoView({ block: "center" });
    const b = el.getBoundingClientRect();
    return { x: b.x + b.width / 2, y: b.y + b.height / 2 };
  }, kind);
  await page.mouse.move(coords.x, coords.y, { label: "hover generated media" });
  await page.waitForTimeout(1200);
  const btnSel = await page.evaluate(() => {
    document.querySelectorAll("[data-ego-dl]").forEach((e) => e.removeAttribute("data-ego-dl"));
    const rs = [...document.querySelectorAll("model-response")];
    const r = rs[rs.length - 1];
    const b = [...r.querySelectorAll("button")].find((x) => /下载|Download/.test(x.getAttribute("aria-label") || x.innerText || ""));
    if (!b) return null;
    b.setAttribute("data-ego-dl", "1");
    return true;
  });
  if (!btnSel) throw new Error("download button not found");
  const dl = page.waitForEvent("download", { timeout: 120000 });
  await page.click('css=[data-ego-dl="1"]', { label: "download full size" });
  const d = await dl;
  await d.saveAs(savePath);
  return { suggested: d.suggestedFilename(), savePath };
}
