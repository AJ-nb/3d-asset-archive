import {chromium} from 'playwright-core';
import {pathToFileURL,fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import {writeFile} from 'node:fs/promises';
process.chdir(fileURLToPath(new URL('../',import.meta.url)));
const browser=await chromium.launch({channel:'msedge',headless:true,args:['--autoplay-policy=no-user-gesture-required']});
const records=[];
try{for(const [name,width,height] of [['desktop',1440,900],['mobile',390,844]]){
 const p=await browser.newPage({viewport:{width,height},deviceScaleFactor:1});const errors=[];
 p.on('pageerror',e=>errors.push(e.message));await p.goto(pathToFileURL(resolve('index.html')).href);
 const state=()=>p.evaluate(()=>{const v=document.querySelector('video');return {src:v.currentSrc.split('/').pop(),time:v.currentTime,length:v.duration,w:v.videoWidth,h:v.videoHeight,started:!v.paused,error:v.error?.message||null};});
 await p.waitForFunction(()=>document.querySelector('video').readyState>=2);const initial=await state();
 await p.screenshot({path:'evidence/cinema-'+name+'.jpg',quality:84,fullPage:true});
 const expected=name==='desktop'?'wide':'tall';if(initial.src!==expected+'.mp4')throw Error('default ratio');
 const cues=p.locator('.chapters button');await cues.nth(2).click();await p.waitForFunction(()=>!document.querySelector('video').paused);const jump=await state();
 if(Math.abs(jump.time-(initial.length===24?6:5))>1.0)throw Error('chapter seek');
 await p.locator('#edition').selectOption('-clean');await p.waitForFunction(()=>document.querySelector('video').currentTime>3);const clean=await state();
 if(!clean.src.endsWith('-clean.mp4')||Math.abs(clean.time-jump.time)>1.5)throw Error('edit switch position');
 await p.locator('#format').selectOption(expected==='wide'?'tall':'wide');await p.waitForFunction(()=>document.querySelector('video').readyState>=2);
 const other=await state();if(other.length===initial.length)throw Error('alternate ratio');
 const exit=await p.evaluate(()=>({overflow:document.documentElement.scrollWidth>innerWidth,fallback:getComputedStyle(document.querySelector('#error')).display,download:document.querySelector('#download').href.split('/').pop()}));
 if(exit.overflow||exit.fallback!=='none'||errors.length)throw Error(JSON.stringify({exit,errors}));
 records.push({name,initial,jump,clean,other,exit,errors});await p.close();
}await writeFile('evidence/cinema-check.json',JSON.stringify(records,null,2));console.log(JSON.stringify(records));}finally{await browser.close();}
