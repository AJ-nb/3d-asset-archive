import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {build} from 'esbuild';
import {chromium} from 'playwright-core';
const camera=path.dirname(fileURLToPath(import.meta.url)),root=path.dirname(camera),out=process.env.X7_PLATES_DIR||path.join(root,'plates');
const mode=process.argv[2]||'proof', formats=process.argv.slice(3).length?process.argv.slice(3):['wide','tall'];
fs.mkdirSync(out,{recursive:true});
const bundle=process.env.X7_LOCKED_BUNDLE==='1'
 ? fs.readFileSync(path.join(camera,'locked-film.js'))
 : (await build({entryPoints:[path.join(camera,'scene.mjs')],bundle:true,minify:true,write:false,format:'iife'})).outputFiles[0].contents;
const html='<!doctype html><meta charset="utf-8"><style>*{margin:0}canvas{display:block}</style><canvas></canvas><script src="/scene.js"></script>';
let encoder=null;
const server=http.createServer(async(req,res)=>{
 try{if(req.method==='GET'){res.setHeader('Content-Type',req.url==='/scene.js'?'text/javascript':'text/html');res.end(req.url==='/scene.js'?bundle:html);return;}
  const data=[];for await(const chunk of req)data.push(chunk);const bytes=Buffer.concat(data);
  if(req.url==='/frame'){if(!encoder.stdin.write(bytes))await once(encoder.stdin,'drain');}
  else{const name=req.url.slice(1);if(!/^[\w-]+\.jpg$/.test(name))throw Error('Invalid file');fs.writeFileSync(path.join(out,name),bytes);}
  res.end('ok');
 }catch(e){res.statusCode=500;res.end(String(e));}
});server.listen(0,'127.0.0.1');await once(server,'listening');
const executablePath=process.env.X7_CHROMIUM||['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','C:/Program Files/Google/Chrome/Application/chrome.exe'].find(fs.existsSync);
const browser=await chromium.launch({executablePath,headless:true,args:['--use-gl=angle','--use-angle=d3d11','--enable-webgl','--ignore-gpu-blocklist','--force_high_performance_gpu','--enable-unsafe-swiftshader','--disable-background-timer-throttling']});
const sample={wide:[8,56,78,131,162,202,250,297,341,366,411,450,473,538],tall:[12,50,114,141,187,211,232,266]};
try{
 const page=await browser.newPage();page.on('pageerror',e=>console.error(e.message));
 page.on('console',m=>{if(m.type()==='error')console.error(m.text());});
 await page.goto('http://127.0.0.1:'+server.address().port);
 await page.waitForFunction(()=>window.stageTake,{timeout:90000});
 for(const fmt of formats){
  const wide=fmt==='wide',n=wide?576:288,w=wide?1920:1080,h=wide?1080:1920;
  const details=await page.evaluate(({fmt,n,w,h})=>({device:stageTake.device,coordinate_system:'normalized top-left; visible denotes center is in camera frustum; not an occlusion test',shots:stageTake.tracks[fmt],image:[w,h],frames:Array.from({length:n},(_,i)=>stageTake.frame(i,fmt,w,h,false))}),{fmt,n,w,h});
  fs.writeFileSync(path.join(out,'tracking-'+fmt+'.json'),JSON.stringify(details));console.log('tracking',fmt,details.device);
  if(fmt==='tall'){
   const bounds=await page.evaluate(()=>{const rows=[];for(let i=240;i<288;i++){stageTake.frame(i,'tall',1080,1920,false);rows.push({frame:i,...stageTake.chairBounds()});}return rows;});
   fs.writeFileSync(path.join(out,'tall-hero-frame-bounds.json'),JSON.stringify(bounds,null,2));
   const minima=Object.fromEntries(['left','top','right','bottom'].map(k=>[k,Math.min(...bounds.map(b=>b[k]))]));
   console.log('tall hero full-chair margins',minima);
   if(minima.left<.03||minima.right<.03||minima.bottom<.05)throw Error('Portrait hero framing not safely contained');
  }
  if(mode==='track')continue;
  const video=mode==='movie'||mode==='preview',preview=mode==='preview',skip=preview?4:1;
  let done,destination,temporary;
  if(video){
   destination=path.join(out,fmt+(preview?'-preview':'')+'.mp4');
   const target=destination.replace('.mp4','-encoding-'+process.pid+'.mp4');temporary=target;
   encoder=spawn('ffmpeg',['-hide_banner','-loglevel','error','-y','-f','image2pipe','-framerate',String(24/skip),'-vcodec','mjpeg','-i','pipe:0','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,sidedata=mode=delete:type=ICC_PROFILE,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709','-c:v','libx264','-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709','-crf',preview?'18':'15','-preset','veryfast','-r','24','-threads','7','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart','-t',String(n/24),target],{stdio:['pipe','ignore','inherit'],windowsHide:true});
   done=once(encoder,'close');
  }
  const chosen=process.env.X7_PROOF_FRAMES?.split(',').map(Number).filter(i=>Number.isInteger(i)&&i>=0&&i<n);
  const ids=video?Array.from({length:n/skip},(_,j)=>j*skip):chosen||sample[fmt];
  for(const i of ids){
   const full=mode==='movie'||mode==='stills',scale=full?1:.5;
   const name=video?'frame':fmt+'-'+String(i).padStart(3,'0')+(full?'-still':'')+'.jpg';
   await page.evaluate(async({i,fmt,w,h,name})=>{stageTake.frame(i,fmt,w,h,true);const im=await new Promise(resolve=>stageTake.canvas.toBlob(resolve,'image/jpeg',.975));const r=await fetch('/'+name,{method:'POST',body:im});if(!r.ok)throw Error(await r.text());},{i,fmt,w:Math.round(w*scale),h:Math.round(h*scale),name});
   if(video&&i%96===0)console.log(fmt,i+'/'+n);
  }
  if(video){encoder.stdin.end();const [ec]=await done;if(ec)throw Error('Encoder returned '+ec);
   fs.renameSync(temporary,destination);
   const sha=x=>createHash('sha256').update(x).digest('hex');
   fs.writeFileSync(path.join(out,fmt+'-capture-manifest.json'),JSON.stringify({plate:path.basename(destination),width:w,height:h,frames:n,rate:24,gpu:details.device,bundle_sha256:sha(bundle),video_sha256:sha(fs.readFileSync(destination)),complete:true},null,2));
   console.log('saved',fmt);encoder=null;}
 }
}finally{await browser.close();server.close();}

