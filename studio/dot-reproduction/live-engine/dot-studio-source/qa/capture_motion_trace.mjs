/** Read-only diagnostic for reviewed, local director sources.
 * Requires exact source SHA and pinned Playwright/Chromium. It records layout
 * hit stacks, not pixel visibility; the decoded-video gate remains mandatory.
 * No untrusted source, dependency installation, remote fetch, or publish.
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { pathToFileURL } from 'node:url';
import { gzipSync } from 'node:zlib';
const [source,expected,framesText,playwrightModule,wordsPath,out]=process.argv.slice(2);
const frames=Number(framesText);
if(!source||!/^[a-f0-9]{64}$/.test(expected||'')||!Number.isInteger(frames)||frames<1||frames>1200||!playwrightModule||!wordsPath||!out||!process.env.GIVEMOTION_CHROME) throw Error('Usage: pinned runtime node qa/capture_motion_trace.mjs source.html SHA256 frames playwright-index.mjs words.json|- trace.ndjson.gz');
const local=path.resolve(source),sha=crypto.createHash('sha256').update(fs.readFileSync(local)).digest('hex');
if(sha!==expected)throw Error('Source hash mismatch');
const input=wordsPath==='-'?[]:JSON.parse(fs.readFileSync(wordsPath,'utf8'));
const words=input.flatMap(s=>s.words??[]);
if(words.length>3000)throw Error('Unbounded word timings');
const {chromium}=await import(pathToFileURL(path.resolve(playwrightModule)).href);
const start=performance.now();let browser;
try{
 browser=await chromium.launch({executablePath:process.env.GIVEMOTION_CHROME,headless:true,chromiumSandbox:true,args:['--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--disable-gpu']});
 const page=await browser.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1,serviceWorkers:'block'});
 await page.route('**/*',route=>{const protocol=new URL(route.request().url()).protocol;return ['file:','data:','blob:'].includes(protocol)?route.continue():route.abort('blockedbyclient')});
 await page.addInitScript(()=>{window.__dotWaits=[];window.gm={wait:p=>window.__dotWaits.push(Promise.resolve(p)),onFrame:fn=>window.__dotFrame=fn}});
 await page.goto(pathToFileURL(local).href,{waitUntil:'load',timeout:30000});
 await page.evaluate(async()=>{await Promise.all(window.__dotWaits);if(typeof window.__dotFrame!=='function')throw Error('Missing callback');await document.fonts.ready});
 const rows=await page.evaluate(({frames,words})=>{
  const result=[],nodes=[...document.querySelectorAll('[id]')],points=[[270,720],[540,720],[810,720],[270,960],[540,960],[810,960],[270,1200],[540,1200],[810,1200]];
  if(nodes.length>120||new Set(nodes.map(n=>n.id)).size!==nodes.length)throw Error('Unbounded or ambiguous DOM ids');
  for(let frame=0;frame<frames;frame++){
   let t=frame/30;window.__dotFrame(t);const layers={};
   for(const n of nodes){
    const r=n.getBoundingClientRect(),s=getComputedStyle(n);
    layers[n.id]={style:n.style.cssText,rect:{x:r.x,y:r.y,w:r.width,h:r.height},text:n.childElementCount===0?n.textContent:null,display:s.display,visibility:s.visibility,computed:{transform:s.transform,transformOrigin:s.transformOrigin,opacity:s.opacity,zIndex:s.zIndex,clipPath:s.clipPath,filter:s.filter,mixBlendMode:s.mixBlendMode,pointerEvents:s.pointerEvents}};
   }
   const hits=points.map(([x,y])=>({x,y,ordered_ids:document.elementsFromPoint(x,y).filter(e=>e.id).map(e=>e.id)}));
   const word=words.find(w=>w.start<=t&&t<w.end);
   result.push({frame,time_s:Number(t.toFixed(6)),caption_word:word?.word?.trim()??null,actual_dom_layers:layers,layout_hit_stack:hits});
  }return result;
 },{frames,words});
 if(rows.length!==frames)throw Error('Frame count mismatch');
 const packed=gzipSync(rows.map(r=>JSON.stringify(r)).join('\n')+'\n',{level:6});
 fs.writeFileSync(out,packed,{flag:'wx'});
 console.log(JSON.stringify({source_sha256:sha,frames:rows.length,browser:browser.version(),viewport:'1080x1920',seconds:Number(((performance.now()-start)/1000).toFixed(3)),trace_sha256:crypto.createHash('sha256').update(packed).digest('hex'),scope:'actual callback computed styles and layout hit stacks, not pixel visibility or historical video identity'}));
}finally{if(browser)await browser.close()}
