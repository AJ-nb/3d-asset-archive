import {build} from 'esbuild';
import {readFile,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
const from=path=>fileURLToPath(new URL(path,import.meta.url));
const compiled=await build({entryPoints:[from('./story.mjs')],bundle:true,write:false,minify:true,format:'iife',target:'es2022',charset:'utf8',legalComments:'inline'});
const template=await readFile(from('./shell.html'),'utf8');
await writeFile(from('../X7-Night-Shift.html'),template.replace('</style>',(await readFile(from('./transmissions.css'),'utf8'))+'</style>').replace('/*__BUNDLE__*/',()=>compiled.outputFiles[0].text.replace(/<\/script/gi,'<\\/script')));
