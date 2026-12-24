import test from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {checkImageMetadata,checkCandidateMetadata,metadataBudget} from "./fixtures/local-auth-image-metadata.mjs";
const types={index:"application/vnd.oci.image.index.v1+json",manifest:"application/vnd.oci.image.manifest.v1+json",config:"application/vnd.oci.image.config.v1+json",layer:"application/vnd.oci.image.layer.v1.tar+gzip"};
const digest=x=>"sha256:"+createHash("sha256").update(x).digest("hex");
function doc(value,type){const bytes=Buffer.from(JSON.stringify(value));return {bytes,descriptor:{mediaType:type,digest:digest(bytes),size:bytes.length}};}
function fixture({os="linux",arch="amd64",layer={},duplicated=false,direct=false,diffCount=1,descriptorPatch={}}={}){
  const c=doc({os,architecture:arch,rootfs:{type:"layers",diff_ids:Array(diffCount).fill(digest("diff"))}},types.config);
  const m=doc({schemaVersion:2,mediaType:types.manifest,config:c.descriptor,layers:[{mediaType:types.layer,digest:digest("synthetic"),size:100,...layer}]},types.manifest);
  const p={...m.descriptor,platform:{os:"linux",architecture:"amd64"},...descriptorPatch};
  const i=doc({schemaVersion:2,mediaType:types.index,manifests:duplicated?[p,p]:[p]},types.index);
  return {rootDescriptor:direct?m.descriptor:i.descriptor,rootBytes:direct?m.bytes:i.bytes,platformBytes:direct?undefined:m.bytes,configBytes:c.bytes};
}
test("valid synthetic index binds exact child and config; never authorizes",()=>{
  const r=checkImageMetadata(fixture());assert.equal(r.metadata,"CONSISTENT");assert.equal(r.compressedBytes,100);assert.equal(r.layerCount,1);assert.equal(r.provenanceVerified,false);assert.equal(r.layerBytesVerified,false);assert.equal(r.executionAuthorized,false);assert.equal(r.release,"HOLD");
});
test("direct manifest requires config platform and no spurious child",()=>{
  const f=fixture({direct:true});assert.equal(checkImageMetadata(f).metadata,"CONSISTENT");
  assert.equal(checkImageMetadata({...f,platformBytes:Buffer.from("x")}).reason,"unexpected-platform");
});
test("raw byte tampering at index, child or config fails",()=>{
  for(const key of ["rootBytes","platformBytes","configBytes"]){const f=fixture();f[key]=Buffer.from(f[key]);f[key][0]^=1;assert.equal(checkImageMetadata(f).reason,"digest");}
});
test("wrong and ambiguous platform fails",()=>{
  for(const args of [{arch:"arm64"},{os:"windows"},{duplicated:true},{descriptorPatch:{platform:{os:"linux",architecture:"amd64",variant:"v3"}}}]) assert.equal(checkImageMetadata(fixture(args)).reason,"platform");
});
test("external URLs, embedded bytes and foreign layers fail",()=>{
  for(const layer of [{urls:["https://example.invalid"]},{data:"AA=="},{mediaType:"application/vnd.docker.image.rootfs.foreign.diff.tar.gzip"}]) assert.equal(checkImageMetadata(fixture({layer})).reason,"descriptor");
});
test("metadata and layer size limits are fail-closed",()=>{
  const f=fixture();assert.equal(checkImageMetadata({...f,rootDescriptor:{...f.rootDescriptor,size:metadataBudget.documentBytes+1}}).reason,"descriptor");
  for(const size of [0,-1,metadataBudget.compressedBytes+1,1.5]) assert.equal(checkImageMetadata(fixture({layer:{size}})).reason,"descriptor");
});
test("diff-id count mismatch fails, missing evidence is never a success",()=>{
  assert.equal(checkImageMetadata(fixture({diffCount:0})).reason,"rootfs");
  for(const malformed of [{},null,undefined,[]]) assert.equal(checkImageMetadata(malformed).metadata,"HOLD");
});
test("digest and length must match descriptor exactly",()=>{
  const f=fixture();assert.equal(checkImageMetadata({...f,rootDescriptor:{...f.rootDescriptor,size:f.rootDescriptor.size+1}}).reason,"size");
  assert.equal(checkImageMetadata(fixture({descriptorPatch:{digest:digest("other")}})).reason,"digest");
});

const candidate=(args={})=>Object.entries({"api-gw":"envoyproxy/envoy:v1.39.6",auth:"supabase/gotrue:v2.199.0",rest:"postgrest/postgrest:v14.18",db:"supabase/postgres:17.6.1.136"}).map(([service,reference])=>({service,reference,evidence:fixture(args)}));
test("all four exact references required and aggregate remains HOLD for release",()=>{
  const entries=candidate(); const r=checkCandidateMetadata(entries);
  assert.equal(r.metadata,"CONSISTENT");assert.equal(r.compressedBytes,400);assert.equal(r.release,"HOLD");assert.equal(r.executionAuthorized,false);
  assert.equal(checkCandidateMetadata(entries.slice(1)).reason,"candidate-set");
  assert.equal(checkCandidateMetadata([...entries.slice(1),entries[1]]).reason,"candidate-set");
  entries[0].reference="envoyproxy/envoy:latest";assert.equal(checkCandidateMetadata(entries).reason,"candidate-set");
});
test("four individually acceptable images can exceed aggregate budget",()=>{
  const entries=candidate({layer:{size:metadataBudget.compressedBytes/2}});
  assert.equal(checkCandidateMetadata(entries).reason,"aggregate-budget");
  entries[0].evidence=undefined;assert.equal(checkCandidateMetadata(entries).reason,"image-metadata");
});

// Recompute every enclosing descriptor after changing raw bytes. These cases
// exercise JSON interpretation, not the already-covered digest/length mismatch.
function rawDoc(bytes,type){
  bytes=Buffer.isBuffer(bytes)?bytes:Buffer.from(bytes);
  return {bytes,descriptor:{mediaType:type,digest:digest(bytes),size:bytes.length}};
}
function rebind({root,child,config,direct=false}={}){
  const f=fixture();
  const c=rawDoc(config??f.configBytes,types.config);
  const manifest=JSON.parse(f.platformBytes);
  manifest.config=c.descriptor;
  const m=rawDoc(child?child(JSON.stringify(manifest)):JSON.stringify(manifest),types.manifest);
  const index=JSON.parse(f.rootBytes);
  index.manifests[0]={...m.descriptor,platform:{os:"linux",architecture:"amd64"}};
  const r=rawDoc(root?root(JSON.stringify(index)):JSON.stringify(index),types.index);
  return {rootDescriptor:direct?m.descriptor:r.descriptor,rootBytes:direct?m.bytes:r.bytes,
    platformBytes:direct?undefined:m.bytes,configBytes:c.bytes};
}
const prepend=(text,member)=>"{"+member+","+text.slice(1);
test("raw duplicate root, child, config and direct-manifest names fail even with rebound digests",()=>{
  const f=fixture();
  const config=prepend(f.configBytes.toString(),"\"os\":\"windows\"");
  for(const entry of [
    rebind({root:s=>prepend(s,'"schemaVersion":1')}),
    rebind({child:s=>prepend(s,'"schemaVersion":1')}),
    rebind({config}),
    rebind({direct:true,child:s=>prepend(s,'"schemaVersion":1')})
  ]){
    const r=checkImageMetadata(entry);
    assert.equal(r.reason,"duplicate-key");
    assert.equal(r.metadata,"HOLD");assert.equal(r.executionAuthorized,false);
  }
});
test("escaped-equivalent and nested member names cannot bypass duplicate checking",()=>{
  const f=fixture();
  for(const child of [
    s=>prepend(s,'"schema\\u0056ersion":2'), 
    s=>prepend(s,'"annotations":{"label":1,"label":2}'),
    s=>prepend(s,'"annotations":[{"__proto__":1,"__proto__":2}]')
  ]) assert.equal(checkImageMetadata(rebind({child})).reason,"duplicate-key");
  const config=prepend(f.configBytes.toString(),'"rootfs":{"type":"layers"}');
  assert.equal(checkImageMetadata(rebind({config})).reason,"duplicate-key");
});
test("same names in distinct objects, escaped strings and JSON whitespace remain valid",()=>{
  const annotations={arr:[{label:'\\" } ] : "{',nested:{label:"a"}},{label:"b"}],
    text:'"schemaVersion": 1, "schemaVersion": 2'};
  const r=checkImageMetadata(rebind({root:s=>"\n\t"+prepend(s,'"annotations":'+JSON.stringify(annotations))+"\r\n",
    child:s=>s.replace('"schemaVersion":2','"schema\\u0056ersion" : 2')}));
  assert.equal(r.metadata,"CONSISTENT");assert.equal(r.executionAuthorized,false);
});
test("malformed UTF-8, BOM and invalid JSON grammar remain HOLD with valid digests",()=>{
  const f=fixture();
  for(const config of [Buffer.concat([Buffer.from([0xef,0xbb,0xbf]),f.configBytes]),
    Buffer.concat([Buffer.from([0xff]),f.configBytes]),Buffer.from(f.configBytes.toString()+" true"),
    Buffer.from(f.configBytes.toString().replace('"linux"','"lin\\q"'))]){
    assert.equal(checkImageMetadata(rebind({config})).reason,"json");
  }
});
test("metadata nesting limit is exact and applies to objects and arrays",()=>{
  for(const [left,right] of [["[","]"],['{"a":','}']]){
    const nested=n=>left.repeat(n)+"0"+right.repeat(n);
    const good=checkImageMetadata(rebind({root:s=>prepend(s,'"annotations":'+nested(63))}));
    assert.equal(good.metadata,"CONSISTENT");
    assert.equal(checkImageMetadata(rebind({root:s=>prepend(s,'"annotations":'+nested(64))})).reason,"json-depth");
  }
});
test("candidate-level rejection of ambiguous raw metadata never authorizes or leaks member names",()=>{
  const entries=candidate();
  entries[0].evidence=rebind({child:s=>prepend(s,'"synthetic-secret-marker":1,"synthetic-secret-marker":2')});
  assert.deepEqual(checkCandidateMetadata(entries),{metadata:"HOLD",reason:"image-metadata",release:"HOLD",executionAuthorized:false});
});
