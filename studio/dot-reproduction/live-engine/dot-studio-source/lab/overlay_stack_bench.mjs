// Geometry regression using the same pinned browser and the real reel composition.
import {openComposition} from '../tools/givemotion/package/src/render.js';
import {readFileSync,writeFileSync} from 'node:fs';
import {performance} from 'node:perf_hooks';
const source=readFileSync(new URL('../engine/overlay_stack.mjs',import.meta.url),'utf8').replaceAll('export function','function');
const cuts=JSON.parse(readFileSync(process.argv[2],'utf8'));
const times=cuts.slice(0,-1).map((c,i)=>(c+cuts[i+1])/2);
const results={};
for(const version of [4,5]){
 const start=performance.now();
 const ctx=await openComposition(`furniture-director-036-v${version}.html`,{width:1080,height:1920,fps:30,scale:1,capture:'beginframe',timeoutMs:30000});
 try {
  await ctx.page.install('overlayStack',source);
  const rows=[];
  for(const t of times){
   await ctx.page.seek(t);
   const r=await ctx.page.evaluate(`(()=>{const a=document.querySelector('#title'),b=document.querySelector('#tag');const before=inspectOverlayStack(a,b); const after=placeOverlayStack(a,b);return {title:a.textContent,tag:b.textContent,before,after};})()`);
   // Reset the inline placement after probing so other frames retain the original implementation.
   await ctx.page.evaluate("(()=>{const tag=document.querySelector('#tag');tag.removeAttribute('style');})()");
   rows.push({time:t,...r});
  }
  results[`v${version}`]={time_s:(performance.now()-start)/1000,rows};
 }finally{await ctx.page.close();await ctx.server.close()}
}
writeFileSync(process.argv[3],JSON.stringify(results,null,2)+'\n');
for(const [v,r] of Object.entries(results)){
 console.log(v,r.rows.length,'original fails',r.rows.filter(x=>!x.before.pass).map(x=>[x.title,x.before.gap_px,x.before.reasons]),'shared fails',r.rows.filter(x=>!x.after.pass).map(x=>[x.title,x.after.gap_px,x.after.reasons]),r.time_s);
}
