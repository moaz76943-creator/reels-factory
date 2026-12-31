import test from 'node:test';import assert from 'node:assert/strict';
import {configureResolution} from '../engine/render_resolution.mjs';
test('preview scale reduces drawing buffer without altering CSS size',()=>{
 const calls=[];const r={setPixelRatio:n=>calls.push(['ratio',n]),setSize:(...x)=>calls.push(['size',...x])};
 assert.deepEqual(configureResolution(r,1080,1920,.5),{ratio:.5,logical:[1080,1920],drawing:[540,960]});
 assert.deepEqual(calls,[['ratio',.5],['size',1080,1920,true]]);
});
test('full render stays 1080p and rejects invalid scale',()=>{
 const r={setPixelRatio(){},setSize(){}};
 assert.deepEqual(configureResolution(r,1080,1920,1).drawing,[1080,1920]);
 assert.equal(configureResolution(r,1080,1920,2).ratio,1);
 assert.throws(()=>configureResolution(r,1080,1920,0));
});
