import {createServer} from 'node:http';
import {createReadStream} from 'node:fs';
import {access, readFile, writeFile, stat, mkdir, mkdtemp, rm} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {spawn} from 'node:child_process';
import os from 'node:os';
import path from 'node:path';
import {once} from 'node:events';

const rootArgument = process.argv.indexOf('--root');
const root = rootArgument<0 ? path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..') : path.resolve(process.argv[rootArgument+1]);
const previs = process.argv.includes('--previs');
const outputArgument = process.argv.indexOf('--output');
const out = outputArgument<0 ? path.join(root, 'qa', ...(previs ? ['previs-review'] : [])) : path.resolve(process.argv[outputArgument+1]);
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
const types = {'.html':'text/html; charset=utf-8','.jpg':'image/jpeg','.png':'image/png','.mp4':'video/mp4'};
const server = createServer(async (req,res) => {
  try {
    const uri = decodeURIComponent(new URL(req.url,'http://localhost').pathname).slice(1);
    const file = path.resolve(root,uri);
    if (!file.startsWith(root+path.sep)) throw Error('outside root');
    const info = await stat(file);
    if (!info.isFile()) throw Error('not file');
    const range = /^bytes=(\d+)-(\d*)$/.exec(req.headers.range || '');
    const start = range ? Number(range[1]) : 0;
    const end = range && range[2] ? Math.min(Number(range[2]),info.size-1) : info.size-1;
    if (start > end) { res.writeHead(416).end(); return; }
    const headers={'Content-Length':end-start+1,'Content-Type':types[path.extname(file)]||'application/octet-stream','Accept-Ranges':'bytes'};
    if (range) headers['Content-Range']='bytes '+start+'-'+end+'/'+info.size;
    res.writeHead(range?206:200,headers);
    if (req.method==='HEAD') res.end();
    else {const stream=createReadStream(file,{start,end}); res.on('close',()=>stream.destroy());stream.pipe(res);}
  } catch {res.writeHead(404).end();}
});
await mkdir(out,{recursive:true});
server.listen(0,'127.0.0.1');
await once(server,'listening');
const origin='http://127.0.0.1:'+server.address().port;
const profile=await mkdtemp(path.join(os.tmpdir(),'romo-web-review-'));
const candidates=[process.env.CHROME_PATH, path.join(process.env['ProgramFiles(x86)'] || '/nonexistent','Microsoft/Edge/Application/msedge.exe'),path.join(process.env['ProgramFiles'] || '/nonexistent','Google/Chrome/Application/chrome.exe'),'/usr/bin/chromium','/usr/bin/google-chrome','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].filter(Boolean);
let browser, ws, launch;
const report={state:previs?'static proof with proxy posters':'release presentation',browser:'',transport:'loopback HTTP with byte ranges',device_scope:'Desktop browser and emulated mobile viewport at DPR 1. Physical phone playback and browser-specific safe areas require device testing.',viewports:[]};
try {
  for (const exe of candidates){try {await access(exe);launch=exe;break;}catch{}}
  if (!launch) throw Error('Set CHROME_PATH to a Chromium browser executable.');
  browser=spawn(launch,['--headless=new','--remote-debugging-port=0','--remote-debugging-address=127.0.0.1','--user-data-dir='+profile,'--no-first-run','--disable-gpu','--disable-extensions','--autoplay-policy=no-user-gesture-required','about:blank'],{windowsHide:true,stdio:'ignore'});
  let target;
  for (let n=0;n<120 && !target;n++) {try {const port=(await readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split(/\s/)[0]; const tabs=await (await fetch('http://127.0.0.1:'+port+'/json/list')).json();target=tabs.find(t=>t.type==='page');}catch{} if(!target)await delay(100);}
  if(!target)throw Error('Could not reach headless browser');
  ws=new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
  const pending=new Map();let seq=0;
  ws.onmessage=e=>{const m=JSON.parse(e.data);if(!m.id || !pending.has(m.id))return;const item=pending.get(m.id);pending.delete(m.id);clearTimeout(item.timer);if(m.error)item.reject(Error(m.error.message));else item.resolve(m.result);};
  const cmd=(method,params={})=>new Promise((resolve,reject)=>{const id=++seq; const timer=setTimeout(()=>{pending.delete(id);reject(Error('timeout '+method));},35000);pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}));});
  const run=async(fn,...args)=>{const expression='('+fn.toString()+')('+args.map(arg=>JSON.stringify(arg)).join(',')+')';const ans=await cmd('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(ans.exceptionDetails)throw Error(ans.exceptionDetails.exception?.description || ans.exceptionDetails.text);return ans.result.value;};
  const snap=async(name)=>{const {data}=await cmd('Page.captureScreenshot',{format:'jpeg',quality:76,fromSurface:true});await writeFile(path.join(out,name),Buffer.from(data,'base64'));return name;};
  report.browser=(await cmd('Browser.getVersion')).product;
  await cmd('Page.enable');await cmd('Runtime.enable');
  for(const [label,width,height,mobile] of [['desktop',1440,900,false],['mobile',390,844,true]]){
    await cmd('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile});
    await cmd('Emulation.setTouchEmulationEnabled',{enabled:mobile});
    await cmd('Page.navigate',{url:origin+'/review/index.html?case='+label});
    let ready=false;
    for(let n=0;n<120 && !ready;n++){ready=await run(()=>document.readyState==='complete' && Boolean(document.querySelector('.hero')) && Array.from(document.querySelectorAll('main img')).every(i=>i.complete&&i.naturalWidth>0));if(!ready)await delay(100);}
    if(!ready)throw Error('Page or thumbnails not ready for '+label);
    const layout=await run(async()=>{
      const round=v=>Math.round(v*100)/100;
      const rect=e=>{const r=e.getBoundingClientRect();return {x:round(r.x+scrollX),y:round(r.y+scrollY),width:round(r.width),height:round(r.height)};};
      const w=document.documentElement.clientWidth;
      const overflowing=Array.from(document.querySelectorAll('main *,header *')).filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&(r.left<-.5||r.right>w+.5);}).map(e=>e.tagName+'.'+e.className);
      const photos=Array.from(document.querySelectorAll('main img')).map(i=>({file:i.getAttribute('src'),pixels:[i.naturalWidth,i.naturalHeight],box:rect(i)}));
      const videos=[];
      for(const v of document.querySelectorAll('video')){
        const p=new Image();p.src=v.poster;await p.decode();
        videos.push({file:v.getAttribute('src'),poster:v.getAttribute('poster'),poster_pixels:[p.naturalWidth,p.naturalHeight],box:rect(v),controls:v.controls,plays_inline:v.playsInline});
      }
      const assets=Array.from(new Set(Array.from(document.querySelectorAll('a[href]')).map(a=>a.getAttribute('href')).filter(s=>!s.startsWith('#')&&!s.endsWith('.mp4'))));const target_status={};
      for(const a of assets){target_status[a]=(await fetch(a,{method:'HEAD'})).status;}
      return {viewport:[innerWidth,innerHeight],document_width:document.documentElement.scrollWidth,viewport_content_width:w,overflowing,photos,videos,nonvideo_targets:target_status};
    });
    const sample={label, ...layout,zoom_views:[],screenshots:[]};
    report.viewports.push(sample);
    sample.screenshots.push(await snap('web-'+label+'-hero.jpg'));
    for(let i=0;i<7;i++){
      const zoom=await run(async i=>{const link=document.querySelectorAll('.gallery .figure-image')[i];link.click();const d=document.querySelector('dialog');const img=d.querySelector('img');await img.decode();const state={title:d.querySelector('strong').textContent,opened:d.open,source:img.getAttribute('src').split('/').pop(),pixels:[img.naturalWidth,img.naturalHeight],within_viewport:d.clientWidth<=document.documentElement.clientWidth && d.getBoundingClientRect().height<=innerHeight};d.querySelector('button').click();state.closed=!d.open;return state;},i);
      sample.zoom_views.push(zoom);
    }
    await run(mobile=>{(mobile?document.querySelector('.portrait-player'):document.querySelector('#films')).scrollIntoView({behavior:'instant',block:mobile?'center':'start'});},mobile);
    if(!previs){
      let loaded=false;for(let i=0;i<60&&!loaded;i++){loaded=await run(()=>Array.from(document.querySelectorAll('video')).every(v=>v.readyState>=3));if(!loaded)await delay(100);}
      if(!loaded)throw Error('Playback data unavailable for poster at '+label);
      await delay(900);
    }
    sample.screenshots.push(await snap('web-'+label+(mobile?'-portrait':'-films')+'.jpg'));
    if(!previs) sample.playback=await run(async()=>{
      const out=[];
      for(const v of document.querySelectorAll('video')){
        const test={file:v.getAttribute('src')};
        try{
          const until=(fn,ms=5500)=>new Promise((res,rej)=>{const start=performance.now();const id=setInterval(()=>{if(fn()){clearInterval(id);res();}else if(performance.now()-start>ms){clearInterval(id);rej(Error('video state timeout'));}},40);});
          v.muted=true;
          await Promise.race([v.play(),new Promise((_,rej)=>setTimeout(()=>rej(Error('play timeout')),6000))]);await until(()=>v.currentTime>.3);
          test.played_to=v.currentTime;v.pause();v.currentTime=6.75;await until(()=>Math.abs(v.currentTime-6.75)<.1&&!v.seeking&&v.readyState>=2);
          test.seek_to=v.currentTime;test.duration=v.duration;test.video_pixels=[v.videoWidth,v.videoHeight];test.ready_state=v.readyState;test.played_and_seeked=true;
        }catch(e){test.played_and_seeked=false;test.error=e.message;test.media_error=v.error?.message || null;}
        out.push(test);
      }return out;
    });
    sample.checks={no_overflow:layout.document_width===layout.viewport_content_width&&layout.overflowing.length===0,assets:layout.photos.length===8&&layout.photos.every(p=>p.pixels.every(v=>v>0))&&Object.values(layout.nonvideo_targets).every(n=>n===200),zoom:sample.zoom_views.every(z=>z.opened&&z.closed&&z.within_viewport&&z.pixels[0]>0),native_controls:layout.videos.every(v=>v.controls&&v.plays_inline),dedicated_posters:layout.videos[0].poster!==layout.videos[1].poster&&layout.videos.every(v=>Math.abs((v.poster_pixels[0]/v.poster_pixels[1])/(v.box.width/v.box.height)-1)<.005),media_layout:mobile?layout.videos[1].box.y>layout.videos[0].box.y+layout.videos[0].box.height:Math.abs(layout.videos[1].box.y-layout.videos[0].box.y)<4};
    if(!previs){
      sample.checks.playback=sample.playback.every((v,i)=>v.played_and_seeked&&Math.abs(v.duration-18)<.08&&v.video_pixels.join()===([[1920,1080],[1080,1920]][i]).join());
      sample.full_playback=await run(async mobile=>{
        const video=document.querySelectorAll('video')[mobile?1:0];
        video.scrollIntoView({block:'center',behavior:'instant'});
        video.muted=true;
        video.currentTime=0;
        let stalls=0;
        const onStall=()=>stalls++;
        video.addEventListener('stalled',onStall);
        const before=video.getVideoPlaybackQuality();
        const started=performance.now();
        const end=new Promise((resolve,reject)=>{
          const timer=setTimeout(()=>reject(Error('Continuous playback did not end')),28000);
          video.addEventListener('ended',()=>{clearTimeout(timer);resolve();},{once:true});
          video.addEventListener('error',()=>{clearTimeout(timer);reject(Error(video.error?.message||'Video playback error'));},{once:true});
        });
        await Promise.all([video.play(),end]);
        video.removeEventListener('stalled',onStall);
        const after=video.getVideoPlaybackQuality();
        return {file:video.getAttribute('src'),ended:video.ended,duration:video.duration,elapsed_seconds:(performance.now()-started)/1000,
          covered:Array.from({length:video.played.length},(_,i)=>[video.played.start(i),video.played.end(i)]),stalls,
          total_frames:after.totalVideoFrames-before.totalVideoFrames,dropped_frames:after.droppedVideoFrames-before.droppedVideoFrames};
      },mobile);
      const full=sample.full_playback;
      sample.checks.continuous_playback=full.ended&&full.covered.some(([start,end])=>start<.08&&end>=full.duration-.08);
    }
    await cmd('Page.navigate',{url:origin+'/review/shape-fit.html'});
    for(let n=0;n<50 && !await run(()=>Boolean(document.querySelector('#landmark option')));n++)await delay(100);
    sample.projection_views=await run(async()=>{
      const result=[];
      for(const tab of document.querySelectorAll('[data-view]')){
        tab.click();
        document.querySelector('input[value="points"]').click();
        const plate=document.querySelector('#plate'), select=document.querySelector('#landmark');
        await plate.decode();
        const positions=[];
        for(let i=0;i<select.options.length;i++){
          select.selectedIndex=i;select.dispatchEvent(new Event('change'));
          const circle=document.querySelector('#circle');
          positions.push([Number(circle.getAttribute('cx')),Number(circle.getAttribute('cy'))]);
        }
        const expected=tab.dataset.view==='robot-top'?10:12;
        const sourceOk=new URL(document.querySelector('#original').href).hostname==='se-cdn.djiits.com';
        const allPoints=positions.length===expected && new Set(positions.map(p=>p.join(','))).size===expected &&
          positions.every(p=>p[0]>0 && p[0]<plate.naturalWidth && p[1]>0 && p[1]<plate.naturalHeight);
        document.querySelector('input[value="mask"]').click();await plate.decode();
        const maskVisible=!document.querySelector('#mask-key').hidden &&
          getComputedStyle(document.querySelector('#marks')).display==='none' && plate.naturalWidth===768;
        const fits=document.documentElement.scrollWidth===document.documentElement.clientWidth;
        result.push({view:tab.dataset.view,positions:positions.length,allPoints,maskVisible,sourceOk,fits});
      }
      document.querySelector('[data-view="robot-top"]').click();
      document.querySelector('input[value="points"]').click();await document.querySelector('#plate').decode();
      return result;
    });
    sample.screenshots.push(await snap('web-'+label+'-shape-fit.jpg'));
    sample.checks.projection_review=sample.projection_views.length===2 &&
      sample.projection_views.every(v=>v.allPoints && v.maskVisible && v.sourceOk && v.fits);
    sample.passed=Object.values(sample.checks).every(Boolean);
  }
  report.status=report.viewports.every(v=>v.passed)?(previs?'STATIC_PASS':'PASS'):'FAIL';
  if(!previs && report.status==='PASS')report.media='Both edits decoded, played and sought at both viewport sizes. The landscape edit played from start to end on the desktop viewport and the portrait edit on the mobile viewport.';
  if(previs)report.media='Final video files excluded in this static test; poster pixels, aspect, controls, links and gallery use real browser layout.';
  await cmd('Browser.close').catch(()=>{});
} catch(e) {report.status='FAIL';report.error=e.message;}
finally{
  if(ws)ws.close();
  if(browser&&browser.exitCode===null){const ended=once(browser,'exit');browser.kill();await Promise.race([ended,delay(2200)]);}
  server.closeAllConnections();server.close();
  if(profile.startsWith(path.join(os.tmpdir(),'romo-web-review-')))await rm(profile,{recursive:true,force:true,maxRetries:3,retryDelay:150}).catch(()=>{});
}
await writeFile(path.join(out,'web-layout.json'),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({status:report.status,error:report.error,checks:report.viewports.map(v=>v.checks)}));
process.exit(report.status==='FAIL'?1:0);
