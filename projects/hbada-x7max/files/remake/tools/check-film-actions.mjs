import {chromium} from 'playwright-core';
import {build} from 'esbuild';
import {writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
process.chdir(fileURLToPath(new URL('../',import.meta.url)));
const {outputFiles}=await build({entryPoints:['camera/scene.mjs'],bundle:true,write:false,minify:true,format:'iife'});
const browser=await chromium.launch({channel:'msedge'});
const records={description:'Digital film rig, measured on the neutral and animated Three.js scene; units mm and degrees.'};
try{
 const page=await browser.newPage();await page.setContent('<meta charset="utf-8"><canvas></canvas>');
 await page.evaluate(()=>window.X7_VERIFY_MOTION=true);await page.addScriptTag({content:outputFiles[0].text});
 for(const fmt of ['wide','tall']){
  const rec=await page.evaluate(fmt=>{
   const wide=fmt==='wide',w=wide?1920:1080,h=wide?1080:1920,n=wide?576:288,slStart=wide?248:184,flipEnd=wide?339:231;
   let maxReach=0,maxFold=0,premature=0,contact=0,worstKey=0,keyFrames=0,gripFrames=0,maxStep=0,prev=0;
   for(let f=0;f<n;f++){
    const frame=stageTake.frame(f,fmt,w,h,false),a=stageTake.mechanism();
    if(frame.shot==='key'){worstKey=Math.max(worstKey,a.keyCenter);keyFrames++;}
    if(f>=slStart&&f<=flipEnd){contact=Math.max(contact,a.footContact);gripFrames++;}
    if(Math.abs(a.fold)>.01&&a.slide<138.999)premature++;
    maxReach=Math.max(maxReach,a.slide);maxFold=Math.max(maxFold,Math.abs(a.fold));maxStep=Math.max(maxStep,Math.abs(a.fold-prev));prev=a.fold;
   }
   return {checkedFrames:n,keyHoldFrames:keyFrames,maxTipToModeledKeyCenterMm:worstKey,continuousFootContactFrames:gripFrames,maxTipToShellVertexMm:contact,railTravelMm:maxReach,rotationDegrees:maxFold,maxFoldChangeDegreesPerFrame:maxStep,prematureFoldFrames:premature};
  },fmt);
  if(rec.keyHoldFrames!==72||rec.maxTipToModeledKeyCenterMm>1||rec.maxTipToShellVertexMm>.001||Math.abs(rec.railTravelMm-139)>.01||Math.abs(rec.rotationDegrees-145)>.01||rec.prematureFoldFrames)throw Error(JSON.stringify(rec));
  records[fmt]=rec;
 }
 await writeFile('evidence/film-action-check.json',JSON.stringify(records,null,2));console.log(JSON.stringify(records));
}finally{await browser.close();}
