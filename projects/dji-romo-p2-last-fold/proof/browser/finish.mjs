import {readFile} from "node:fs/promises";
const session=JSON.parse(await readFile(new URL("../../work/local-browser-session.json",import.meta.url),"utf8"));
const task=await taskSpace(session.spaceId);
await task.finish({keep:[]});
