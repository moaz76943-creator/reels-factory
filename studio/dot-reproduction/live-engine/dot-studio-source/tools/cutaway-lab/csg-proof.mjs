import {BoxGeometry, MeshStandardMaterial} from 'three';
import {Brush, Evaluator, SUBTRACTION, computeMeshVolume} from 'three-bvh-csg';
import {performance} from 'node:perf_hooks';
import {createHash} from 'node:crypto';
import {writeFileSync} from 'node:fs';
const a=new Brush(new BoxGeometry(2,2,2),new MeshStandardMaterial());
const b=new Brush(new BoxGeometry(1,1,3),new MeshStandardMaterial());
a.updateMatrixWorld(true);b.updateMatrixWorld(true);
const ev=new Evaluator();
const run=()=>ev.evaluate(a,b,SUBTRACTION);
const start=performance.now();const result=run();const first=performance.now()-start;
const volume=computeMeshVolume(result);
if(Math.abs(volume-6)>1e-5)throw Error('Incorrect opening volume '+volume);
const samples=[];
for(let i=0;i<15;i++){const t=performance.now();const r=run();samples.push(performance.now()-t);if(Math.abs(computeMeshVolume(r)-6)>1e-5)throw Error('Nondeterministic volume');r.geometry.dispose()}
const hash=createHash('sha256').update(Buffer.from(result.geometry.attributes.position.array.buffer)).digest('hex');
const indexCount=result.geometry.index?.count??result.geometry.attributes.position.count;
const receipt={status:'LAB_GEOMETRY_PROOF',inputs:'2³ cuboid minus through-hole 1×1×3 cuboid',expected_volume:6,actual_volume:volume,first_ms:first,median_ms:samples.sort((x,y)=>x-y)[7],triangle_count:indexCount/3,geometry_sha256:hash,iterations:16,scope:'Boolean geometry only; no full reel speed or visual quality guarantee'};
console.log(JSON.stringify(receipt,null,2));writeFileSync('csg-proof.json',JSON.stringify(receipt,null,2)+'\n');
