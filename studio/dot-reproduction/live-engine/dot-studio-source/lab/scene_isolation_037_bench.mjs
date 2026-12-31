import {openComposition} from '../tools/givemotion/package/src/render.js';
import {readFileSync,writeFileSync} from 'node:fs';
const mod=readFileSync(new URL('../engine/scene_isolation.mjs',import.meta.url),'utf8').replace('export class','class');
const result={};
for(const ver of [3,4]){
 const ctx=await openComposition('unit-price-director-037-v'+ver+'.html',{width:1080,height:1920,fps:30,scale:1,capture:'beginframe',timeoutMs:30000});
 try {
  await ctx.page.install('isolation',mod);
  const rows=[];
  for(const [a,b,selector] of [[6.1,7.4,'#countTitle'],[16.8,20.4,'#calcDisplay'],[18.9,21.8,'#callout']]){
   await ctx.page.seek(a);await ctx.page.seek(b);
   const before=await ctx.page.evaluate(`(()=>{let e=document.querySelector('${selector}');return {childVisibility:getComputedStyle(e).visibility,rects:e.getClientRects().length,parentDisplay:getComputedStyle(e.closest('.scene')).display,text:e.textContent}})()`);
   const after=await ctx.page.evaluate(`(()=>{let e=document.querySelector('${selector}');let scenes=[...document.querySelectorAll('.scene')],active=scenes.find(s=>getComputedStyle(s).visibility==='visible');let gate=new SceneIsolation(scenes);gate.select(active);return {rects:e.getClientRects().length,parentDisplay:getComputedStyle(e.closest('.scene')).display}})()`);
   rows.push({from:a,to:b,selector,before,after});
   // Restore computed display of the original version; next seek resets source's own visibility.
   await ctx.page.evaluate(`(()=>{let scenes=[...document.querySelectorAll('.scene')];if(${ver}===3) scenes.forEach(s=>s.style.display='');})()`);
  }
  result['v'+ver]=rows;
 }finally{await ctx.page.close();await ctx.server.close()}
}
writeFileSync(process.argv[2],JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result))
