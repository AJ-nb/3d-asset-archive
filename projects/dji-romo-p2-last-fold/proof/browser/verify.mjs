// Run after all six delivery encodes and both posters have finished writing.
import {readFile,writeFile,stat} from "node:fs/promises";
import {createReadStream} from "node:fs";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";

const base = new URL("./", import.meta.url);
const project = new URL("../../", base);
const pageUrl = new URL("review/index.html",project).href;
const session = JSON.parse(await readFile(new URL("work/local-browser-session.json",project),"utf8"));
const task = await taskSpace(session.spaceId);
const page = task.page(session.page);
const filename = (shape,edition) => edition === "short" ? `Edge-cleaning-15s-${shape}.mp4` : `The-Last-Fold-${shape}${edition === "clean" ? "-clean" : ""}.mp4`;
const report = {tested_utc:new Date().toISOString(),scope:"Local file URL; Chromium on Windows, mobile viewport and touch emulated. No physical device test.",user_agent:session.engine,tests:[]};
report.continuousMainPlayback=[];
report.reviewHtmlSha256=createHash("sha256").update(await readFile(new URL("review/index.html",project))).digest("hex");
const layouts = [{name:"desktop",width:1440,height:900,mobile:false,defaultShape:"wide"},{name:"mobile",width:390,height:844,mobile:true,defaultShape:"vertical"}];
const editions = ["main","clean","short"];
const shapes = ["wide","vertical"];
async function digest(name) {
  const hash=createHash("sha256");
  for await (const part of createReadStream(new URL("master/"+name,project))) hash.update(part);
  return hash.digest("hex");
}
report.testedMedia={};
for (const shape of shapes) {
  for (const name of [`poster-${shape}.jpg`, ...editions.map(edition=>filename(shape,edition))]) {
    assert((await stat(new URL("master/"+name,project))).size > 0,`Missing file ${name}`);
    report.testedMedia[name]=await digest(name);
  }
}
async function seek(seconds) {
  await page.evaluate(t=>document.querySelector("video").currentTime=t,seconds);
  await page.waitForFunction(t=>{
    const v=document.querySelector("video");
    return !v.seeking && v.readyState>=2 && Math.abs(v.currentTime-t)<.10;
  },seconds,{timeout:10000});
}
async function state() {
  return await page.evaluate(()=>{
    const v=document.querySelector("video");
    const fr=v.getVideoPlaybackQuality();
    const rect=el=>{
      const b=el.getBoundingClientRect();
      return [b.x,b.y,b.width,b.height].map(n=>Math.round(n));
    };
    const root=document.documentElement;
    window.scrollTo({left:100,top:window.scrollY,behavior:"instant"});
    const horizontalScroll=window.scrollX;
    window.scrollTo({left:0,top:window.scrollY,behavior:"instant"});
    return {
      source:v.currentSrc.split("/").pop(),posterFile:v.poster.split("/").pop(),downloadFile:document.querySelector("#save").href.split("/").pop(),
      dimensions:[v.videoWidth,v.videoHeight], duration:v.duration,currentTime:v.currentTime,
      controls:v.controls,inline:v.playsInline,muted:v.muted,paused:v.paused,ready:v.readyState,
      error:v.error?.message||null,decodedFrames:fr.totalVideoFrames,droppedFrames:fr.droppedVideoFrames,
      deviceScreen:[screen.width,screen.height],viewport:[innerWidth,innerHeight],
      clientWidth:root.clientWidth,scrollWidth:root.scrollWidth,maximumHorizontalScrollTest:horizontalScroll,
      screen:rect(document.querySelector(".screen")),playbackRect:rect(v),selectorArea:rect(document.querySelector(".controls")),
      downloadRect:rect(document.querySelector("#save")), scrollHeight:document.documentElement.scrollHeight
    };
  });
}
async function capture(name,device) {
  const image=await page.cdp("Page.captureScreenshot",{format:"png",captureBeyondViewport:false,clip:{x:0,y:0,width:device.width,height:device.height,scale:1}});
  await writeFile(new URL(name,base),Buffer.from(image.data,"base64"));
}
async function playToEnd(device,shape) {
  await seek(0);
  await page.evaluate(()=>{
    const video=document.querySelector("video");
    const start=performance.now();
    const result={samples:[],events:[],initialVisibility:document.visibilityState};
    let lastSecond=-1;
    let lastFrame=null;
    let frameId;
    const frame=(_,metadata)=>{
      lastFrame={presentedFrames:metadata.presentedFrames,mediaTime:metadata.mediaTime};
      frameId=video.requestVideoFrameCallback(frame);
    };
    if(video.requestVideoFrameCallback) frameId=video.requestVideoFrameCallback(frame);
    const sample=force=>{
      const second=Math.floor(video.currentTime);
      if(!force && second===lastSecond) return;
      lastSecond=second;
      const quality=video.getVideoPlaybackQuality();
      result.samples.push({time:video.currentTime,wall:(performance.now()-start)/1000,
        videoFrames:quality.totalVideoFrames,droppedFrames:quality.droppedVideoFrames,
        rate:video.playbackRate,visibility:document.visibilityState,...lastFrame});
    };
    const events=["playing","waiting","stalled","error","seeking","ratechange","ended"];
    const event=ev=>result.events.push({event:ev.type,time:video.currentTime,wall:(performance.now()-start)/1000});
    const progress=()=>sample(false);
    sample(true);
    for(const name of events) video.addEventListener(name,event);
    document.addEventListener("visibilitychange",event);
    video.addEventListener("timeupdate",progress);
    window.__filmEndProof=()=>{
      sample(true);
      if(frameId!=null) video.cancelVideoFrameCallback(frameId);
      for(const name of events) video.removeEventListener(name,event);
      document.removeEventListener("visibilitychange",event);
      video.removeEventListener("timeupdate",progress);
      const ranges=[];
      for(let i=0;i<video.played.length;i++) ranges.push([video.played.start(i),video.played.end(i)]);
      result.playedRanges=ranges;
      result.ended=video.ended;
      result.muted=video.muted;
      result.duration=video.duration;
      result.finalError=video.error?.message||null;
      const a=result.samples[0],b=result.samples.at(-1);
      result.framesDecoded=b.videoFrames-a.videoFrames;
      result.dropped=b.droppedFrames-a.droppedFrames;
      result.wallSeconds=b.wall-a.wall;
      return result;
    };
  });
  await page.hover("#player",{label:"显示原生播放控件"});
  await page.click('loc=role:button[name="播放"]',{label:"从头连续播放至片尾"});
  await page.waitForFunction(()=>{const v=document.querySelector("video");return v.ended||!!v.error;},undefined,{timeout:85000});
  const result=await page.evaluate(()=>window.__filmEndProof());
  result.device=device.name;
  result.shape=shape;
  assert(result.ended && !result.finalError,JSON.stringify({error:result.finalError,events:result.events,latest:result.samples.at(-1)}));
  assert.equal(result.muted,device.mobile);
  assert(result.events.some(e=>e.event==="ended"));
  assert(result.events.every(e=>!["seeking","ratechange","error","visibilitychange"].includes(e.event)));
  assert(result.samples.every(s=>s.visibility==="visible" && s.rate===1));
  assert(result.samples.length>=46);
  assert(result.playedRanges.some(([a,b])=>a<.05&&b>47.95));
  assert(result.framesDecoded>=1148 && result.samples.at(-1).time>=47.95);
  return result;
}
try {
  await page.cdp("Network.enable");
  await page.cdp("Network.setCacheDisabled",{cacheDisabled:true});
  for (const device of layouts) {
    await page.cdp("Emulation.setDeviceMetricsOverride",{width:device.width,height:device.height,mobile:device.mobile,deviceScaleFactor:1,screenWidth:device.width,screenHeight:device.height});
    await page.cdp("Emulation.setTouchEmulationEnabled",{enabled:device.mobile});
    await page.goto(pageUrl+"?review="+device.name);
    await page.waitForFunction(()=>document.querySelector("video").readyState>=1,undefined,{timeout:12000});
    if(device.mobile!==await page.evaluate(()=>document.querySelector("video").muted)) {
      await page.hover("#player",{label:"显示手机媒体控件"});
      const name=device.mobile?"静音":"取消静音";
      await page.click(`loc=role:button[name="${name}"]`,{label:"设置当前视口的声音状态"});
      await page.waitForFunction(mute=>document.querySelector("video").muted===mute,device.mobile,{timeout:3500});
    }
    const initial=await page.evaluate(()=>({shape:document.querySelector("#format").value,edition:document.querySelector("#edition").value}));
    assert.equal(initial.shape,device.defaultShape);
    assert.equal(initial.edition,"main");
    const routes=[device.defaultShape,...shapes.filter(s=>s!==device.defaultShape)];
    for (const shape of routes) {
      if ((await page.evaluate(()=>document.querySelector("#format").value))!==shape) await page.selectOption("#format",shape);
      for (const edition of editions) {
        if ((await page.evaluate(()=>document.querySelector("#edition").value))!==edition) await page.selectOption("#edition",edition);
        const expected=filename(shape,edition);
        await page.waitForFunction(name=>{
          const v=document.querySelector("video");
          return v.currentSrc.endsWith("/"+name)&&v.readyState>=2&&!v.seeking;
        },expected,{timeout:14000});
        const before=await state();
        assert.equal(before.source,expected);
        assert.equal(before.posterFile,`poster-${shape}.jpg`);
        assert.equal(before.downloadFile,expected);
        assert.equal(before.error,null);
        assert.deepEqual(before.deviceScreen,[device.width,device.height]);
        // Fractional Windows display scaling rounds each reported CSS size independently.
        assert(Math.abs(before.viewport[0]-device.width)<=1&&Math.abs(before.viewport[1]-device.height)<=1);
        assert.equal(before.scrollWidth,before.clientWidth);
        assert.equal(before.maximumHorizontalScrollTest,0);
        assert.deepEqual(before.dimensions,shape==="wide"?[1920,1080]:[1080,1920]);
        assert(Math.abs(before.duration-(edition==="short"?15:48))<.10);
        assert(before.controls && before.inline);
        assert.equal(before.muted,device.mobile);
        for (const bounds of [before.screen,before.playbackRect,before.selectorArea,before.downloadRect]) {
          assert(bounds[0]>=0&&bounds[0]+bounds[2]<=device.width+1);
        }
        // Dispatch a trusted press through the actual native video control.
        await page.hover("#player",{label:"显示原生播放控件"});
        await page.click('loc=role:button[name="播放"]',{label:"播放当前剪辑"});
        await page.waitForFunction(()=>{const v=document.querySelector("video");return !v.paused&&v.currentTime>=1.05;},undefined,{timeout:10000});
        await page.evaluate(()=>document.querySelector("video").pause());
        const played=await state();
        assert(played.currentTime>=1.05);
        assert(played.decodedFrames-before.decodedFrames>=6);
        const interaction=await page.evaluate(()=>navigator.userActivation.hasBeenActive);
        assert(interaction);
        const slider='loc=role:slider[name="视频时间进度条"]';
        await page.focus(slider);
        await page.press(slider,"ArrowRight");
        await page.waitForFunction(t=>document.querySelector("video").currentTime>t+.08,played.currentTime,{timeout:3500});
        const scrubTime=await page.evaluate(()=>document.querySelector("video").currentTime);
        const featureAt=edition==="short"?6.4:32.72;
        const packAt=edition==="short"?13.35:46.35;
        await seek(featureAt);
        const feature=await state();
        const nativeLayout=shape===device.defaultShape;
        if(nativeLayout && edition!=="short") {
          const suffix=edition==="main" ? "feature" : "clean-feature";
          await capture(device.name+"-"+suffix+".png",device);
        }
        await seek(packAt);
        const pack=await state();
        if(nativeLayout && edition!=="clean") await capture(device.name+"-"+edition+"-packshot.png",device);
        report.tests.push({device:device.name,format:shape,edition,defaultOnLoad:initial,initial:before,playedTo:played.currentTime,framesAdvanced:played.decodedFrames-before.decodedFrames,droppedFrames:played.droppedFrames-before.droppedFrames,nativeTimelineKeyTo:scrubTime,featureAt:feature.currentTime,packshotAt:pack.currentTime,userGesture:interaction});
        if(nativeLayout && edition==="main") {
          const continuous=await playToEnd(device,shape);
          report.continuousMainPlayback.push(continuous);
          console.log("Continuous",device.name,continuous.framesDecoded,continuous.dropped,continuous.wallSeconds);
        }
        await writeFile(new URL("playback-report.json",base),JSON.stringify(report,null,2));
        console.log(device.name,expected,played.currentTime,feature.currentTime,pack.currentTime);
      }
    }
  }
  for(const [name,sha256] of Object.entries(report.testedMedia)) assert.equal(await digest(name),sha256,`File changed during playback test: ${name}`);
  report.result="passed";
  report.viewports=layouts;
  const checks=report.tests;
  const desktop=checks.find(r=>r.device==="desktop").initial;
  const phone=checks.find(r=>r.device==="mobile").initial;
  const frames=checks.map(r=>r.framesAdvanced);
  const drops=checks.map(r=>r.droppedFrames);
  const playTimes=checks.map(r=>r.playedTo);
  const summary=[
    "# 网页播放器验收",
    "",
    `本机 Windows Chromium 于 ${report.tested_utc} 打开解压目录里的 \`review/index.html\`。桌面屏幕模拟为 1440 × 900，手机屏幕与触控模拟为 390 × 844；屏幕截图分别从这两个尺寸的浏览器视口直接捕获。此次测试使用同一个 Windows 浏览器内核，移动设备上的 iOS Safari 和 Android Chrome 尚未实机验收。`,
    "",
    `共完成 ${checks.length} 组播放。每种视口各验证横、竖构图中的中文字幕故事片、无字幕故事片和贴边清洁短片。两个故事片均为 48 秒，功能短片为 15 秒。桌面首次加载默认横版并保留音频，手机首次加载默认竖版，并点击原生静音按钮检查无声观看。`,
    "",
    "| 视口 | 系统报告的布局宽 × 高 | 网页内容宽 | 默认画幅与播放器宽 × 高 | 横向滚动实测 |",
    "| --- | --- | --- | --- | --- |",
    `| 桌面 | ${desktop.viewport.join(" × ")} | ${desktop.scrollWidth} | 横，${desktop.playbackRect.slice(2).join(" × ")} | 0 px |`,
    `| 手机模拟 | ${phone.viewport.join(" × ")} | ${phone.scrollWidth} | 竖，${phone.playbackRect.slice(2).join(" × ")} | 0 px |`,
    "",
    `Windows 显示缩放会令 Chromium 在报告 CSS 宽度时出现最多一个像素的取整差。验收分别检查了模拟屏幕尺寸、布局视口、文档可视宽和实际横向滚动位移。播放器、画幅与版本下拉框、下载入口均位于可视宽度内。`,
    "",
    `每一组均点击浏览器原生播放按钮，确认时间持续前进至 ${Math.min(...playTimes).toFixed(2)}–${Math.max(...playTimes).toFixed(2)} 秒，再使用原生进度条的向右键，并对播放器进行目标时间跳转。故事片均停在 32.72 秒的贴边擦拭和 46.35 秒的品牌落版；短片均停在 6.40 秒与 13.35 秒。每组播放期间解码帧计数增加 ${Math.min(...frames)}–${Math.max(...frames)}，该采样时段内单组掉帧计数增加 ${Math.min(...drops)}–${Math.max(...drops)}。下载链接的文件名随选择同步更新。`,
    "",
    "同一时间点的字幕与无字版可分别对比 desktop-feature.png / desktop-clean-feature.png，以及 mobile-feature.png / mobile-clean-feature.png。packshot 截图保存原生时间条与实际片尾画面。完整读数保存在 playback-report.json。",
    "",
    "横、竖有字主片在同一个前台浏览器中依次由片头按 1 倍速自然播放到 ended。报告记录了每个媒体秒的时间、可见性、解码与掉帧累计值，以及可用时的呈现帧编号。桌面保留声音，手机模拟静音。",
    "",
    "| 连续播放 | 从头到尾的播放范围 | 实际耗时 | 解码帧增量 | 掉帧增量 |",
    "| --- | --- | --- | --- | --- |",
    ...report.continuousMainPlayback.map(r=>`| ${r.device==="desktop"?"桌面横版":"手机模拟竖版"} | ${r.playedRanges.map(([a,b])=>a.toFixed(2)+"–"+b.toFixed(2)).join(", ")} s | ${r.wallSeconds.toFixed(2)} s | ${r.framesDecoded} | ${r.dropped} |`),
    "",
    "在已安装 Ego Lite 与 ego-browser CLI 的本机，将 open.mjs、verify.mjs、finish.mjs 依次传给 ego-browser nodejs 的模块导入入口可复查。页面需保持 review/index.html 和同级 master/ 目录结构，六个 MP4 和两张播放器封面均须完整落盘。",
    ""
  ].join("\n");
  await writeFile(new URL("README.md",base),summary);
} catch(error) {
  report.result="incomplete";
  report.error=String(error);
  console.error(await state());
  console.error(await page.snapshot());
  throw error;
} finally {
  await writeFile(new URL("playback-report.json",base),JSON.stringify(report,null,2));
}
