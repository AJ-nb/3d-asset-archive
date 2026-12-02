/* Exercise the actual packaged MP4s in Edge from a local file URL. */
const path = require('node:path');
const fs = require('node:fs');
const {createHash} = require('node:crypto');
const { chromium } = require('playwright');
const { pathToFileURL } = require('node:url');
const root = path.resolve(__dirname, '..');
const dest = path.join(root, 'review');
fs.mkdirSync(dest,{recursive:true});

async function snapshotVideo(page, expectedName, duration, size) {
  await page.waitForFunction(name => {const v=document.querySelector('video');return v.readyState>=2&&v.currentSrc.endsWith(name);},expectedName,{timeout:12000});
  const check=await page.evaluate(async ({expectedName,duration,size}) => {
    const v=document.querySelector('video');
    v.pause();v.currentTime=.7;await new Promise((ok,reject)=>{v.addEventListener('seeked',ok,{once:true});setTimeout(()=>reject(Error('seek timeout')),1800);});
    v.muted=true;await v.play();
    const start=v.currentTime;await new Promise(ok=>setTimeout(ok,330));
    const advanced=v.currentTime-start;v.pause();
    const c=document.createElement('canvas');c.width=48;c.height=27;const ctx=c.getContext('2d');ctx.drawImage(v,0,0,48,27);
    const pixels=ctx.getImageData(0,0,48,27).data;let luminance=0;
    for(let i=0;i<pixels.length;i+=4)luminance+=(pixels[i]+pixels[i+1]+pixels[i+2])/3;
    luminance/=pixels.length/4;
    v.currentTime=v.duration-.45;await v.play();await new Promise((ok,reject)=>{v.addEventListener('ended',ok,{once:true});setTimeout(()=>reject(Error('end timeout')),2400);});
    const result={file:expectedName,size:[v.videoWidth,v.videoHeight],seconds:v.duration,playbackAdvance:advanced,decodedFrameMeanRGB:Math.round(luminance*100)/100,ended:v.ended,mediaError:v.error?.message||null};
    if(v.videoWidth!==size[0]||v.videoHeight!==size[1]||Math.abs(v.duration-duration)>.06||advanced<.08||luminance<3||!v.ended||v.error)throw Error(JSON.stringify(result));
    return result;
  },{expectedName,duration,size});
  const movie=fs.readFileSync(path.join(root,'deliverables',expectedName));
  check.bytes=movie.length;check.sha256=createHash('sha256').update(movie).digest('hex');
  return check;
}

(async()=>{
  const b=await chromium.launch({channel:'msedge',headless:true,args:['--allow-file-access-from-files','--autoplay-policy=no-user-gesture-required']});
  const reports={};
  try {
    for(const [device,w,h] of [['desktop',1440,900],['mobile',390,844]]){
      const small=device==='mobile';
      const cx=await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:1,isMobile:small,hasTouch:small,locale:'zh-CN',reducedMotion:'reduce'});
      const page=await cx.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
      await page.goto(pathToFileURL(path.join(root,'index.html')).href,{waitUntil:'load'});
      const layout=await page.evaluate(async()=>{
        await document.fonts.ready;
        for(const image of document.images){image.loading='eager';await image.decode();}
        const rect=(s)=>{const r=document.querySelector(s).getBoundingClientRect();return [r.x,r.y,r.right,r.bottom];};
        return {viewport:[innerWidth,innerHeight],pageWidth:document.documentElement.scrollWidth,hero:rect('.hero'),headline:rect('h1'),playButton:rect('#play-intro'),currentPoster:document.querySelector('.hero img').currentSrc.split('/').pop(),links:[...document.querySelectorAll('a[href]')].map(e=>e.getAttribute('href')).filter(x=>!x.startsWith('#'))};
      });
      if(layout.pageWidth!==w||layout.playButton[2]>w||layout.hero[3]>h+40||layout.currentPoster.includes('portrait')!==small)throw Error('Layout '+JSON.stringify(layout));
      for(const file of layout.links){if(!fs.existsSync(path.resolve(root,file)))throw Error('Missing '+file);}
      await page.screenshot({path:path.join(dest,device+'-cover.png')});
      const defaultMode=small?'vertical':'wide';
      if(await page.locator('#screen').getAttribute('data-format')!==defaultMode)throw Error('Wrong default selection');
      await page.locator('#play-intro').click();
      await page.waitForFunction(()=>{const v=document.querySelector('video');return !v.paused&&v.currentTime>.1;});
      await page.evaluate(()=>{document.querySelector('video').pause();document.querySelector('#film').scrollIntoView({block:'start'});});
      const streams=[];
      for(const [kind,clean,fn,dur,size] of [['wide',false,'ROMO-P2-wide.mp4',18,[1920,1080]],['wide',true,'ROMO-P2-wide-clean.mp4',18,[1920,1080]],['vertical',false,'ROMO-P2-vertical.mp4',18,[1080,1920]],['vertical',true,'ROMO-P2-vertical-clean.mp4',18,[1080,1920]],['feature',false,'ROMO-P2-feature-6s.mp4',6,[1920,1080]]]){
        await page.locator(`[data-kind=${kind}]`).click();
        if(kind!=='feature'){await page.locator('#clean').setChecked(clean);}
        streams.push(await snapshotVideo(page,fn,dur,size));
        if((await page.locator('#save-movie').getAttribute('href'))!=='deliverables/'+fn)throw Error('Stale download target');
      }
      await page.locator(`[data-kind=${defaultMode}]`).click();
      await page.waitForFunction(()=>document.querySelector('video').readyState>=2);
      await page.evaluate(async()=>{const v=document.querySelector('video');v.currentTime=5.1;await new Promise(r=>v.addEventListener('seeked',r,{once:true}));await v.play();await new Promise(r=>setTimeout(r,520));v.pause();document.querySelector('#film').scrollIntoView({block:'start'});});
      await page.mouse.move(3,3);await page.waitForTimeout(650);
      await page.screenshot({path:path.join(dest,device+'-player.png')});
      if(errors.length)throw Error(errors.join('; '));
      reports[device]={...layout,streams,runtimeErrors:errors};
      await cx.close();
    }
    fs.writeFileSync(path.join(dest,'offline-playback.json'),JSON.stringify(reports,null,2)+'\n');
    console.log('All ten playback, seek, end and download selections passed.');
  }finally{await b.close();}
})().catch(e=>{console.error(e);process.exit(1);});
