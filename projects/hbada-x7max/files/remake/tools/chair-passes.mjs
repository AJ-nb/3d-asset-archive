import {chromium} from 'playwright-core';
import {build} from 'esbuild';
import {writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
process.chdir(fileURLToPath(new URL('../',import.meta.url)));
const {outputFiles}=await build({entryPoints:['camera/scene.mjs'],bundle:true,write:false,minify:true,format:'iife'});
const browser=await chromium.launch({channel:'msedge',args:['--use-gl=angle','--use-angle=d3d11','--enable-webgl','--ignore-gpu-blocklist']});
try{
 const page=await browser.newPage();
 await page.setContent('<meta charset="utf-8"><canvas></canvas>');
 await page.evaluate(()=>window.X7_RENDER_PASSES=true);
 await page.addScriptTag({content:outputFiles[0].text});
 for(const [pass,file] of [['product','hero-chair-rgba.png'],['shadow','hero-floor-shadow.png']]){
  const base64=await page.evaluate(kind=>stageTake.pass(kind,2160,3840),pass);
  await writeFile(resolve('stills',file),Buffer.from(base64,'base64'));
  console.log(pass,file);
 }
}finally{await browser.close();}
