import {MeshoptEncoder,MeshoptDecoder} from 'meshoptimizer';
import {readFileSync,writeFileSync} from 'node:fs';
import {performance} from 'node:perf_hooks';
import {gzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
const input=process.argv[2],output=process.argv[3];
if(!input||!output)throw Error('usage: node compress-geometry.mjs source.geo.json output.meshopt.json');
const raw=readFileSync(input),doc=JSON.parse(raw);
const attributes={},metrics=[];
await Promise.all([MeshoptEncoder.ready,MeshoptDecoder.ready]);
const started=performance.now();
for(const [name,spec] of Object.entries(doc.data.attributes)){
 if(spec.type!=='Float32Array')throw Error('unsupported attr '+spec.type);
 const a=new Float32Array(spec.array),bytes=new Uint8Array(a.buffer),size=spec.itemSize*4,count=a.length/spec.itemSize;
 const encoded=MeshoptEncoder.encodeVertexBuffer(bytes,count,size);
 const decoded=new Uint8Array(bytes.length);MeshoptDecoder.decodeVertexBuffer(decoded,count,size,encoded);
 if(!Buffer.from(bytes).equals(Buffer.from(decoded)))throw Error('attribute bit mismatch '+name);
 attributes[name]={itemSize:spec.itemSize,count,size,normalized:!!spec.normalized,data:Buffer.from(encoded).toString('base64')};
 metrics.push({name,raw_bytes:bytes.length,encoded_bytes:encoded.length,exact:true});
}
const ix=Uint32Array.from(doc.data.index.array),ib=new Uint8Array(ix.buffer),enc=MeshoptEncoder.encodeIndexSequence(ib,ix.length,4),dec=new Uint8Array(ib.length);
MeshoptDecoder.decodeIndexSequence(dec,ix.length,4,enc);
if(!Buffer.from(ib).equals(Buffer.from(dec)))throw Error('index mismatch');
metrics.push({name:'index',raw_bytes:ib.length,encoded_bytes:enc.length,exact:true});
const compressed=Buffer.from(JSON.stringify({version:1,attributes,index:{count:ix.length,data:Buffer.from(enc).toString('base64')},groups:doc.data.groups??[]}));
writeFileSync(output,compressed);
const report={source_bytes:raw.length,packed_bytes:compressed.length,source_gzip_bytes:gzipSync(raw).length,packed_gzip_bytes:gzipSync(compressed).length,geometry_vertices:attributes.position.count,matched_attribute_count:metrics.length,metrics,encode_decode_ms:performance.now()-started,source_sha256:createHash('sha256').update(raw).digest('hex'),packed_sha256:createHash('sha256').update(compressed).digest('hex'),scope:'exact Float32 and index bytes; no renderer speed measured yet'};
console.log(JSON.stringify(report,null,2));
