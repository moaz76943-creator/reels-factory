import test from 'node:test';
import assert from 'node:assert/strict';
import {environmentMapOptions} from '../engine/environment_profile.mjs';
test('256 retained by default and for every release',()=>{
 assert.deepEqual(environmentMapOptions(),{size:256});
 assert.deepEqual(environmentMapOptions('release',true),{size:256});
 assert.deepEqual(environmentMapOptions('preview'),{size:256});
});
test('128 only for explicit validated preview',()=>{
 assert.deepEqual(environmentMapOptions('preview',true),{size:128});
 assert.throws(()=>environmentMapOptions('fast',true));
 assert.throws(()=>environmentMapOptions('preview','yes'));
});
