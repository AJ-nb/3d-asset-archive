import {chromium} from 'playwright-core';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import {writeFile,mkdir} from 'node:fs/promises';
process.chdir(fileURLToPath(new URL('../',import.meta.url)));
await mkdir('evidence',{recursive:true});
const browser=await chromium.launch({headless:true,channel:'msedge',args:['--autoplay-policy=no-user-gesture-required']});
const tests=[];
const assert=(v,msg)=>{if(!v)throw Error(msg);};
try{
 for(const [name,size] of Object.entries({desktop:{width:1440,height:900},mobile:{width:390,height:844}})){
  const p=await browser.newPage({viewport:size,deviceScaleFactor:1,hasTouch:name==='mobile'});
  const errors=[];p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
  await p.goto(pathToFileURL(resolve('X7-Night-Shift.html')).href);await p.waitForFunction(()=>window.x7Status?.()?.geometry?.meshes>0);
  await p.waitForTimeout(450);await p.screenshot({path:'evidence/experience-'+name+'-intro.jpg',quality:86});
  await p.locator('#action').click();
  const get=()=>p.evaluate(()=>window.x7Status());
  await p.locator('#action').focus();await p.keyboard.down('Space');await p.waitForTimeout(450);await p.keyboard.up('Space');
  assert((await get()).scene===1&&(await get()).hold===0,'Early release not reset');
  await p.waitForTimeout(700);await p.screenshot({path:'evidence/experience-'+name+'-button.jpg',quality:86});
  const t=Date.now();await p.locator('#action').focus();await p.keyboard.down('Space');await p.waitForFunction(()=>window.x7Status().scene===2,null,{timeout:8000});await p.keyboard.up('Space');
  const elapsed=Date.now()-t;assert(elapsed>=2950,'short hold');
  const baseline=await get();const slider=()=>p.locator('#motion');
  await slider().press('End');await p.waitForFunction(()=>window.x7Status().scene===3);
  const slide0=await get();await slider().press('End');await p.waitForFunction(()=>window.x7Status().scene===4);await p.waitForTimeout(550);
  const slide1=await get();assert(Math.abs(slide1.geometry.foldAngle)<.001,'premature fold');
  const travel=Math.hypot(...slide1.geometry.rail.map((v,i)=>v-slide0.geometry.rail[i]));assert(Math.abs(travel-139)<.1,'rail length '+travel);
  await slider().press('End');await p.waitForFunction(()=>window.x7Status().scene===5);await p.waitForTimeout(400);
  const folded=await get();assert(Math.abs(folded.geometry.foldAngle*180/Math.PI+145)<.02,'bad fold');await p.locator('#action').click();await p.waitForTimeout(800);
  await p.screenshot({path:'evidence/experience-'+name+'-done.jpg',quality:86});
  await p.locator('#sound').click();assert((await p.locator('#sound').getAttribute('aria-pressed'))==='true','sound switch');
  const overlaps=await p.evaluate(()=>({horizontal:document.documentElement.scrollWidth>innerWidth,overlap:document.querySelector('.operations').getBoundingClientRect().bottom>document.querySelector('.bottom').getBoundingClientRect().top}));
  assert(!overlaps.horizontal&&!overlaps.overlap,'layout overflow');
  await p.locator('#action').click();await p.waitForTimeout(260);const reset=await get();assert(reset.scene===0&&reset.lumbar===0&&reset.foot===0&&Math.abs(reset.geometry.foldAngle)<.001,'did not reset');
  if(process.argv.includes('--film')){
   await p.locator('#watch').click();await p.waitForFunction(()=>document.querySelector('video').currentTime>0);
   assert(await p.locator('#format').inputValue()===(name==='mobile'?'tall':'wide'),'default aspect');
   await p.locator('#format').selectOption(name==='mobile'?'wide':'tall');await p.waitForFunction(()=>document.querySelector('video').currentTime>.1);
   await p.locator('#closeVideo').click();assert(!await p.locator('dialog').isVisible(),'dialog failed to close');
  }
  assert(!errors.length,errors.join('; '));tests.push({viewport:name,size,backend:'WebGL2',earlyRelease:'reset',completedHoldMs:elapsed,railTravel:travel,foldDegrees:folded.geometry.foldAngle*180/Math.PI,lumbarTranslation:Math.hypot(...slide0.geometry.lumbar.map((v,i)=>v-baseline.geometry.lumbar[i])),reset:true,overlaps,cinema:process.argv.includes('--film'),errors});
  await p.close();
 }
 await writeFile('evidence/interaction-check.json',JSON.stringify(tests,null,2));console.log(JSON.stringify(tests));
}finally{await browser.close();}
