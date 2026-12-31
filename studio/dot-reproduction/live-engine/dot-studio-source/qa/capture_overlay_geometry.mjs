/** Capture actual DOM rectangles from a trusted, reviewed offline director HTML.
 * Do not use as an installer or to run untrusted source. No network fetches.
 * Run through the existing pinned renderer runtime and explicitly pass the
 * verified local Playwright module. No source or dependency fallback.
 */
import fs from 'node:fs';
import { pathToFileURL } from 'node:url';
import crypto from 'node:crypto';
import path from 'node:path';
const [source,framesText,playwrightModule,out] = process.argv.slice(2);
const frames=Number(framesText);
if(!source||!out||!playwrightModule||!Number.isInteger(frames)||frames<1||frames>1200||!process.env.GIVEMOTION_CHROME)
  throw Error('Usage: pinned run.sh node qa/capture_overlay_geometry.mjs trusted-source.html frames verified-playwright-index.mjs output.ndjson');
const browserPath=process.env.GIVEMOTION_CHROME;
const local=path.resolve(source);
const hash=crypto.createHash('sha256').update(fs.readFileSync(local)).digest('hex');
const {chromium}=await import(pathToFileURL(path.resolve(playwrightModule)).href);
let browser;
try{
  browser=await chromium.launch({executablePath:browserPath,headless:true,chromiumSandbox:true,args:['--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--disable-gpu']});
  const page=await browser.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1,serviceWorkers:'block'});
  await page.route('**/*',route=>{const u=new URL(route.request().url());return ['file:','data:','blob:'].includes(u.protocol) ?route.continue():route.abort('blockedbyclient')});
  await page.addInitScript(()=>{window.__dotWaits=[];window.gm={wait:p=>window.__dotWaits.push(Promise.resolve(p)),onFrame:fn=>window.__dotFrame=fn}});
  await page.goto(pathToFileURL(local).href,{waitUntil:'load',timeout:30000});
  await page.evaluate(async()=>{await Promise.all(window.__dotWaits);if(typeof window.__dotFrame!=='function')throw Error('Missing own director callback');await document.fonts.ready});
  const rows=await page.evaluate(frames=>{
    const data=[],nodes=[...document.querySelectorAll('[id]')];
    if(nodes.length>120)throw Error('Director too complex for bounded geometry audit');
    for(let frame=0;frame<frames;frame++){
      const t=frame/30;window.__dotFrame(t);const layers={};
      for(const n of nodes){const r=n.getBoundingClientRect(),s=getComputedStyle(n);layers[n.id]={rect:{x:r.x,y:r.y,w:r.width,h:r.height},display:s.display,visibility:s.visibility,text:n.childElementCount===0?n.textContent:null}}
      data.push({frame,time_s:Number(t.toFixed(6)),actual_dom_layers:layers});
    }return data;
  },frames);
  fs.writeFileSync(out,rows.map(r=>JSON.stringify(r)).join('\n')+'\n');
  console.log(JSON.stringify({source_sha256:hash,frames:rows.length,viewport:'1080x1920',browser:browser.version(),scope:'independent actual DOM geometry; final pixel audit still required'}));
}finally{if(browser)await browser.close()}
