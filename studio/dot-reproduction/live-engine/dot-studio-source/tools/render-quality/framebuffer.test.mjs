import {test} from 'node:test';
import assert from 'node:assert/strict';
import {configureFramebuffer} from './framebuffer.mjs';
test('half-resolution audition does not render 1080p framebuffer',()=>{
 const calls=[],r={setPixelRatio:v=>calls.push(v),setSize:(...v)=>calls.push(v)};
 assert.equal(configureFramebuffer(r,1080,1920,.5),.5);
 assert.deepEqual(calls,[.5,[1080,1920,false]]);
});
test('master stays native even on dense displays',()=>{
 const r={setPixelRatio:v=>assert.equal(v,1),setSize:()=>{}};
 assert.equal(configureFramebuffer(r,1080,1920,2),1);
});
