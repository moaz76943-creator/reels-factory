import {test} from 'node:test';
import assert from 'node:assert/strict';
import {SceneIsolation} from '../engine/scene_isolation.mjs';
const scene=(display='')=>({style:{display,visibility:'visible'},children:[{style:{visibility:'visible'}}]});
test('all unselected scenes remove their layout tree even with visible descendants',()=>{
 const a=scene(),b=scene('grid');const c=new SceneIsolation([a,b]);c.select(a);
 assert.equal(a.style.display,'block');assert.equal(b.style.display,'none');assert.equal(b.children[0].style.visibility,'visible');
 c.select(b);assert.equal(a.style.display,'none');assert.equal(b.style.display,'grid');
});
test('reset hides every scene and unknown selection fails closed',()=>{
 const a=scene(),c=new SceneIsolation([a]);c.select(a);c.reset();assert.equal(a.style.display,'none');assert.throws(()=>c.select(scene()),/unknown/);
});
test('reject empty or aliased scene list',()=>{
 assert.throws(()=>new SceneIsolation([]));const a=scene();assert.throws(()=>new SceneIsolation([a,a]));
});
