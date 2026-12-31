import {test} from 'node:test';
import assert from 'node:assert/strict';
import {PhotoVisibility} from '../engine/photo_visibility.mjs';
function fixture() {
  const image={complete:true,naturalWidth:941,naturalHeight:1672,decode:async()=>{}};
  const element={style:{},querySelector:()=>image},canvas={style:{}};
  const stage=new PhotoVisibility(canvas,{photo:{element,opaqueRGB:true}});
  return {stage,image,element,canvas};
}
test('opaque decoded photo skips hidden 3D then reset restores it',async()=>{
  const {stage,canvas,element}=fixture();
  await stage.preload();stage.reset();let calls=0;
  assert.equal(stage.draw3D(()=>++calls),true);
  stage.select('photo');assert.equal(canvas.style.visibility,'hidden');
  assert.equal(element.style.visibility,'visible');assert.equal(element.style.display,'');
  assert.equal(stage.draw3D(()=>++calls),false);assert.equal(calls,1);
  stage.reset();assert.equal(canvas.style.visibility,'visible');
  assert.equal(element.style.visibility,'hidden');assert.equal(element.style.display,'none');assert.equal(stage.draw3D(()=>++calls),true);
  assert.equal(calls,2);
});
test('missing or fractional photo cannot suppress 3D',()=>{
  const {stage,image,element,canvas}=fixture();
  stage.reset();image.complete=false;
  assert.throws(()=>stage.select('photo'),/decoded/);assert.equal(canvas.style.visibility,'visible');
  image.complete=true;element.style.opacity='.5';
  assert.throws(()=>stage.select('photo'),/opacity/);assert.equal(canvas.style.visibility,'visible');
});

test('reset removes paint subtree even when child overrides visibility',()=>{
 const {stage,element}=fixture();element.style.display='grid';const fresh=new PhotoVisibility({style:{}},{photo:{element,opaqueRGB:true}});
 fresh.select('photo');assert.equal(element.style.display,'grid');fresh.reset();assert.equal(element.style.display,'none');fresh.select('photo');assert.equal(element.style.display,'grid');
});
