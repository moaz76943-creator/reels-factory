import {test} from 'node:test';
import assert from 'node:assert/strict';
import {placeOverlayStack,inspectOverlayStack} from '../engine/overlay_stack.mjs';
function fixture({scale=1,titleHeight=155,tagTop=235,tagHeight=70,text='A TAG'}={}) {
  const parent={clientWidth:1080,getBoundingClientRect:()=>({top:0,left:0,right:1080*scale,width:1080*scale})};
  const title={parentElement:parent,clientWidth:960,scrollWidth:960,getBoundingClientRect:()=>({bottom:(77+titleHeight)*scale,height:titleHeight*scale})};
  const tag={parentElement:parent,style:{top:tagTop+'px'},textContent:text,clientWidth:900,scrollWidth:900,
    getBoundingClientRect(){const top=parseFloat(this.style.top);return {top:top*scale,bottom:(top+tagHeight)*scale,left:90*scale,right:990*scale}}};
  return {title,tag};
}
test('fixed title tag rejected and dynamic placement gives 18px',()=>{
 const {title,tag}=fixture({titleHeight:180});
 assert.equal(inspectOverlayStack(title,tag).pass,false);
 assert.equal(placeOverlayStack(title,tag).pass,true);
 assert.equal(tag.style.top,'275px');
});
test('scaled parent still uses native design units',()=>{
 const {title,tag}=fixture({scale:.5,titleHeight:180});
 assert.equal(placeOverlayStack(title,tag).gap_px,18);
});
test('cannot hide vertical overflow by repositioning',()=>{
 const {title,tag}=fixture({titleHeight:340,tagHeight:90});
 assert.deepEqual(placeOverlayStack(title,tag).reasons,['tag_vertical_safe_area']);
});
test('empty tag does not create an artificial missing gap',()=>{
 const {title,tag}=fixture({text:'',titleHeight:180});
 assert.equal(inspectOverlayStack(title,tag).pass,true);
});
