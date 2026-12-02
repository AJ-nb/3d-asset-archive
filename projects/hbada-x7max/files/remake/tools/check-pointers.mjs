import {chromium} from 'playwright-core';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
process.chdir(fileURLToPath(new URL('../',import.meta.url)));
const browser=await chromium.launch({headless:true,channel:'msedge'});
const tests=[];
try{
 for(const touch of [false,true]){
  const page=await browser.newPage({viewport:touch?{width:390,height:844}:{width:1360,height:840},hasTouch:touch,deviceScaleFactor:1});
  await page.goto(pathToFileURL(resolve('X7-Night-Shift.html')).href);await page.waitForFunction(()=>window.x7Status?.().geometry?.meshes>0);
  await page.waitForTimeout(1200);await page.screenshot({path:'evidence/experience-'+(touch?'mobile':'desktop')+'-opening.jpg',quality:86});
  await page.locator('#action').click();const session=await page.context().newCDPSession(page);
  async function coord(){await page.waitForTimeout(750);return page.evaluate(()=>{
   const el=document.querySelector('#tag'),b=el.getBoundingClientRect(),x=b.x+20,y=b.y+22,target=document.elementFromPoint(x,y);
   if(!el.contains(target))throw Error('Pointer target occluded: '+target?.className+' / '+x+','+y+' / '+el.style.pointerEvents);
   return {x,y};
  });}
  async function dispatch(x,y,kind){
   if(touch){await session.send('Input.dispatchTouchEvent',{type:({down:'touchStart',up:'touchEnd',move:'touchMove'})[kind],touchPoints:kind==='up'?[]:[{x,y,id:1,radiusX:3,radiusY:3,force:.8}]});}
   else{if(kind==='down'){await page.mouse.move(x,y);await page.mouse.down();}else if(kind==='move')await page.mouse.move(x,y);else await page.mouse.up();}
  }
  let pt=await coord();await dispatch(pt.x,pt.y,'down');await page.waitForTimeout(350);await dispatch(pt.x,pt.y,'up');if(!await page.evaluate(()=>window.x7Status().scene===1&&window.x7Status().hold===0))throw Error('early pointer release');
  pt=await coord();await dispatch(pt.x,pt.y,'down');await page.waitForFunction(()=>window.x7Status().scene===2,null,{timeout:6500});await dispatch(pt.x,pt.y,'up');
  const records=[];
  for(let scene=2;scene<=4;scene++){
   pt=await coord();
   const len=touch?94:168;
   const dx=scene===2?len:scene===3?-len:0,dy=scene===4?-len:0;
   await dispatch(pt.x,pt.y,'down');
   for(let k=1;k<=10;k++){await dispatch(pt.x+dx*k/10,pt.y+dy*k/10,'move');}
   await dispatch(pt.x+dx,pt.y+dy,'up');
   await page.waitForFunction(n=>window.x7Status().scene===n,scene+1,{timeout:4500});records.push({scene,start:pt,gesture:[dx,dy]});
  }
  await page.locator('#action').click();if(!await page.evaluate(()=>window.x7Status().scene===6))throw Error('delivery');
  tests.push({input:touch?'CDP touch events':'mouse pointer events',actualMeshHotspots:records,hold:3,result:'delivered'});
  await page.close();
 }
 await writeFile('evidence/pointer-check.json',JSON.stringify(tests,null,2));console.log(JSON.stringify(tests));
}finally{await browser.close();}
