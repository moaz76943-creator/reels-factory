import test from 'node:test';
import assert from 'node:assert/strict';
import {arcLength,pleatAmplitude,panelMesh} from '../engine/curtain_pleats.mjs';
test('gather and closure preserve approximate horizontal fabric arc length',()=>{
 for(const w of [.35,.55,.90,1.2,1.6]){
  const a=pleatAmplitude(w,2.1,5,96);
  assert.ok(Math.abs(arcLength(w,a,5,96)-2.1)<1e-7);
 }
 assert.ok(pleatAmplitude(.35,2.1,5)>pleatAmplitude(1.6,2.1,5));
});
test('mesh endpoints and mirrored rail coordinates stay pinned',()=>{
 const a=panelMesh({width:1.2,height:2.4,clothLength:2.1,railX:0,railY:1.5,side:1});
 const b=panelMesh({width:1.2,height:2.4,clothLength:2.1,railX:0,railY:1.5,side:-1});
 assert.equal(a.positions.length,b.positions.length);
 for(let i=0;i<a.positions.length;i+=3){
  assert.ok(Math.abs(a.positions[i]+b.positions[i])<1e-6);
  assert.equal(a.positions[i+1],b.positions[i+1]);assert.equal(a.positions[i+2],b.positions[i+2]);
 }
 assert.ok(Math.abs(a.positions[1]-1.5)<1e-6);
 assert.ok(Math.abs(a.positions.at(-2)+.9)<1e-6);
 assert.throws(()=>pleatAmplitude(2.2,2.1,5));
});
