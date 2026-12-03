// Run with ego-browser nodejs -e "await import('file:///.../proof/browser/open.mjs')"
import {mkdir,writeFile} from 'node:fs/promises';
const task = await taskSpace("The Last Fold local playback acceptance");
const page = (await task.pages())[0];
await page.cdp("Emulation.setDeviceMetricsOverride",{width:1440,height:900,deviceScaleFactor:1,mobile:false});
await page.goto(new URL("../../review/index.html",import.meta.url).href);
const info = {spaceId:task.spaceId, page:page.label, engine:await page.evaluate(()=>navigator.userAgent)};
const work=new URL("../../work/",import.meta.url);
await mkdir(work,{recursive:true});
await writeFile(new URL("local-browser-session.json",work),JSON.stringify(info,null,2));
console.log(info);
console.log(await page.snapshot());
