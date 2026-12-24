import test from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {checkImageMetadata,checkCandidateMetadata,metadataBudget,checkMetadataReceipts,checkSyntheticRegistryRoutePlan} from "./fixtures/local-auth-image-metadata.mjs";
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

// All inputs here are generated bytes and synthetic receipt claims, never network logs.
function receiptFixture({direct=false,layer={}}={}){
  const records=[];
  const push=(service,stage,target,d,body)=>{
    const startedMs=records.length*1000;
    records.push({service,stage,target,method:"GET",status:200,redirected:false,credentialed:false,
      encoding:"identity",startedMs,finishedMs:startedMs+500,mediaType:d.mediaType,
      responseDigest:d.digest,contentLength:body.length,body});
  };
  for(const {service,reference,evidence:f} of candidate({direct,layer})){
    push(service,"root",reference,f.rootDescriptor,f.rootBytes);
    let manifest=JSON.parse(f.rootBytes);
    if(!direct){
      const d=manifest.manifests[0];
      push(service,"platform",d.digest,d,f.platformBytes);
      manifest=JSON.parse(f.platformBytes);
    }
    push(service,"config",manifest.config.digest,manifest.config,f.configBytes);
  }
  return records;
}
test("bounded synthetic receipt chain accepts eight direct, twelve indexed or a mixed sequence",()=>{
  const mixed=[...receiptFixture({direct:true}).slice(0,2),...receiptFixture().slice(3)];
  mixed.forEach((r,i)=>{r.startedMs=i*1000;r.finishedMs=r.startedMs+500;});
  for(const records of [receiptFixture({direct:true}),receiptFixture(),mixed]){
    const result=checkMetadataReceipts(records);
    assert.deepEqual(result,{receipts:"CONSISTENT",calls:records.length,
      metadataBytes:records.reduce((n,r)=>n+r.body.length,0),elapsedMs:records.at(-1).finishedMs,
      compressedBytes:400,provenanceVerified:false,transportVerified:false,layerBytesVerified:false,
      release:"HOLD",executionAuthorized:false});
  }
});
test("receipt count, order, exact tag, service and stage prohibit retry or fallback",()=>{
  const records=receiptFixture();
  assert.equal(checkMetadataReceipts([...records,records[0]]).reason,"receipt-count");
  assert.equal(checkMetadataReceipts(receiptFixture({direct:true}).slice(1)).reason,"receipt-count");
  for(const mutate of [
    r=>{[r[0],r[1]]=[r[1],r[0]];},r=>{r[0].target="envoyproxy/envoy:latest";},
    r=>{r[0].service="other";},r=>{r[1].stage="layer";},r=>{r[1].target=digest("wrong");},
    r=>{r.splice(2,1);},r=>{r[3]=r[0];}
  ]){
    const r=receiptFixture();mutate(r);
    assert.equal(checkMetadataReceipts(r).receipts,"HOLD");
  }
});
test("receipt transport claims must be explicit safe metadata-only values",()=>{
  for(const patch of [{method:"HEAD"},{status:302},{redirected:true},{credentialed:true},
    {encoding:"gzip"},{status:401},{redirected:undefined},{credentialed:0}]){
    const r=receiptFixture();Object.assign(r[0],patch);
    assert.equal(checkMetadataReceipts(r).reason,"receipt-transport");
  }
  const r=receiptFixture();r[0].url="https://example.invalid/";
  assert.equal(checkMetadataReceipts(r).reason,"receipt-shape");
  const hidden=receiptFixture();Object.defineProperty(hidden[0],"extra",{value:true});
  assert.equal(checkMetadataReceipts(hidden).reason,"receipt-shape");
  const accessor=receiptFixture();let invoked=false;Object.defineProperty(accessor[0],"method",{get(){invoked=true;return "GET";}});
  assert.equal(checkMetadataReceipts(accessor).reason,"receipt-shape");assert.equal(invoked,false);
});
test("receipt time claims enforce exact call and total boundaries and no overlap",()=>{
  const r=receiptFixture({direct:true});
  r.forEach((v,i)=>{v.startedMs=i*20_000;v.finishedMs=(i+1)*20_000;});
  r.at(-1).startedMs=280_000;r.at(-1).finishedMs=300_000;
  assert.equal(checkMetadataReceipts(r).receipts,"CONSISTENT");
  r.at(-1).startedMs=280_001;r.at(-1).finishedMs=300_001;
  assert.equal(checkMetadataReceipts(r).reason,"receipt-time");
  for(const patch of [{startedMs:-1},{finishedMs:20_001},{finishedMs:-1},{startedMs:0.1},
    {startedMs:NaN},{finishedMs:Infinity}]){
    const x=receiptFixture();Object.assign(x[0],patch);
    assert.equal(checkMetadataReceipts(x).reason,"receipt-time");
  }
  const x=receiptFixture();x[1].startedMs=499;
  assert.equal(checkMetadataReceipts(x).reason,"receipt-time");
});
test("receipt raw body, length, media type and digest are bound rather than trusted",()=>{
  for(const patch of [{body:Buffer.alloc(metadataBudget.documentBytes+1)},
    {body:Buffer.alloc(0)},{contentLength:0},{body:"text"}]){
    const r=receiptFixture();Object.assign(r[0],patch);
    assert.equal(checkMetadataReceipts(r).reason,"receipt-size");
  }
  for(const patch of [{responseDigest:digest("wrong")},{mediaType:types.layer}]){
    const r=receiptFixture();Object.assign(r[0],patch);
    assert.equal(checkMetadataReceipts(r).reason,"receipt-metadata");
  }
  const r=receiptFixture();r[1].responseDigest=digest("wrong");
  assert.equal(checkMetadataReceipts(r).reason,"receipt-binding");
});
test("receipt validation reuses existing platform, schema and aggregate image budget gates",()=>{
  const r=receiptFixture({layer:{size:metadataBudget.compressedBytes/2}});
  assert.equal(checkMetadataReceipts(r).reason,"receipt-metadata");
  const x=receiptFixture({direct:true});
  const old=JSON.parse(x[1].body),c=doc({...old,architecture:"arm64"},types.config);
  const oldM=JSON.parse(x[0].body),m=doc({...oldM,config:c.descriptor},types.manifest);
  Object.assign(x[0],{body:m.bytes,responseDigest:m.descriptor.digest,contentLength:m.bytes.length});
  Object.assign(x[1],{body:c.bytes,target:c.descriptor.digest,responseDigest:c.descriptor.digest,contentLength:c.bytes.length});
  assert.equal(checkMetadataReceipts(x).reason,"receipt-metadata");
});
test("receipt rejection is fixed shape and does not leak arbitrary caller fields",()=>{
  const r=receiptFixture();r[0].target="synthetic-secret-marker";
  assert.deepEqual(checkMetadataReceipts(r),{receipts:"HOLD",reason:"receipt-order",release:"HOLD",executionAuthorized:false});
  assert.equal(JSON.stringify(checkMetadataReceipts(r)).includes("synthetic-secret-marker"),false);
  for(const input of [null,{},[],Array(8).fill(null)])assert.equal(checkMetadataReceipts(input).receipts,"HOLD");
});

// Synthetic .invalid URLs are data strings only. Independently build expected
// route claims from the generated receipt fixture; no real endpoints or tokens.
const syntheticRepositories={"api-gw":"envoyproxy/envoy",auth:"supabase/gotrue",
  rest:"postgrest/postgrest",db:"supabase/postgres"};
const syntheticTags={"api-gw":"v1.39.6",auth:"v2.199.0",rest:"v14.18",db:"17.6.1.136"};
function routeFixture(direct=false){
  const receipts=receiptFixture({direct});
  const routes=receipts.map(r=>({
    service:r.service,stage:r.stage,target:r.target,responseDigest:r.responseDigest,
    url:"https://registry.fixture.invalid/v2/"+syntheticRepositories[r.service]+"/"+
      (r.stage==="config"?"blobs":"manifests")+"/"+(r.stage==="root"?syntheticTags[r.service]:r.target),
    method:"GET",redirected:false,credentialed:false
  }));
  const challenges=Object.entries(syntheticRepositories).map(([service,repo])=>({
    service,scheme:"Bearer",realm:"https://token.fixture.invalid/token",
    audience:"registry.fixture.invalid",scope:"repository:"+repo+":pull"
  }));
  return {receipts,routes,challenges};
}
const assess=x=>checkSyntheticRegistryRoutePlan(x.receipts,x.routes,x.challenges);
test("synthetic registry origin plan binds direct and indexed raw receipts without authorizing transport",()=>{
  for(const direct of [true,false]){
    const x=routeFixture(direct);
    assert.deepEqual(assess(x),{routePlan:"CONSISTENT",routes:direct?8:12,challengeIntents:4,
      originVerified:false,transportVerified:false,provenanceVerified:false,
      tokenExchangeAuthorized:false,release:"HOLD",executionAuthorized:false});
    x.challenges=[];assert.equal(assess(x).challengeIntents,0);
  }
});
test("synthetic route origin rejects cross-origin and noncanonical URL variations",()=>{
  const base="https://registry.fixture.invalid/v2/envoyproxy/envoy/manifests/v1.39.6";
  for(const url of [
    base.replace("https:","http:"),base.replace("registry.fixture.invalid","registry.fixture.invalid.evil.invalid"),
    base.replace("registry.fixture.invalid","registry.fixture.invalid@evil.invalid"),
    base.replace("registry.fixture.invalid","user@registry.fixture.invalid"),
    base.replace("registry.fixture.invalid","registry.fixture.invalid:443"),
    base.replace("registry.fixture.invalid","REGISTRY.fixture.invalid"),
    base.replace("/v2/","/v2/../v2/"),base.replace("envoyproxy","%65nvoyproxy"),
    base+"?scope=other",base+"#fragment",base.replace("v1.39.6","latest"),
    base.replace("envoyproxy/envoy","supabase/gotrue")
  ]){
    const x=routeFixture();x.routes[0].url=url;
    assert.equal(assess(x).reason,"route-origin");
  }
});
test("synthetic route plan cannot detach response digest or permit layer route and reorder",()=>{
  for(const mutate of [
    x=>{x.routes[0].responseDigest=digest("wrong");},
    x=>{x.routes[1].target=digest("wrong");},
    x=>{[x.routes[0],x.routes[1]]=[x.routes[1],x.routes[0]];},
    x=>{x.routes[0].service="rest";},
  ]){
    const x=routeFixture();mutate(x);assert.equal(assess(x).reason,"route-binding");
  }
  const x=routeFixture();x.routes[2].url=x.routes[2].url.replace(x.routes[2].target,digest("layer"));
  assert.equal(assess(x).reason,"route-origin");
  const y=routeFixture();y.routes[2].url=y.routes[2].url.replace("/blobs/","/manifests/");
  assert.equal(assess(y).reason,"route-origin");
});
test("synthetic route requires full valid receipts, exact shape and no credential or redirect",()=>{
  for(const patch of [{credentialed:true},{redirected:true},{method:"POST"}]){
    const x=routeFixture();Object.assign(x.routes[0],patch);assert.equal(assess(x).reason,"route-transport");
  }
  const x=routeFixture();x.routes.pop();assert.equal(assess(x).reason,"route-count");
  const y=routeFixture();y.receipts[0].credentialed=true;assert.equal(assess(y).reason,"route-receipt");
  const z=routeFixture();z.routes[0].authorization="synthetic-secret";assert.equal(assess(z).reason,"route-shape");
  const k=routeFixture();let invoked=false;Object.defineProperty(k.routes[0],"url",{get(){invoked=true;return "";}});
  assert.equal(assess(k).reason,"route-shape");assert.equal(invoked,false);
});
test("synthetic challenge intent restricts realm audience scheme and exact repository pull-only scope",()=>{
  for(const patch of [
    {scheme:"Basic"},{realm:"http://token.fixture.invalid/token"},
    {realm:"https://token.fixture.invalid.evil.invalid/token"},
    {realm:"https://token.fixture.invalid/token?service=other"},
    {realm:"https://attacker@token.fixture.invalid/token"},
    {audience:"other"},{scope:"repository:envoyproxy/envoy:pull,push"},
    {scope:"repository:envoyproxy/envoy:*"},{scope:"repository:supabase/gotrue:pull"},
    {scope:"repository:envoyproxy/envoy:pull repository:supabase/gotrue:pull"}
  ]){
    const x=routeFixture();Object.assign(x.challenges[0],patch);assert.equal(assess(x).reason,"challenge-scope");
  }
});
test("synthetic challenge plan refuses duplicate service unknown service and extra token fields",()=>{
  const x=routeFixture();x.challenges[1]=x.challenges[0];assert.equal(assess(x).reason,"challenge-service");
  const y=routeFixture();y.challenges[0].service="unknown";assert.equal(assess(y).reason,"challenge-service");
  const z=routeFixture();z.challenges[0].token="synthetic-secret";assert.equal(assess(z).reason,"challenge-shape");
  const w=routeFixture();w.challenges.push(w.challenges[0]);assert.equal(assess(w).reason,"route-count");
});
test("synthetic route failure returns fixed sanitized shape and cannot convey an origin proof",()=>{
  const x=routeFixture();x.routes[0].url="https://synthetic-secret.invalid/";
  assert.deepEqual(assess(x),{routePlan:"HOLD",reason:"route-origin",release:"HOLD",executionAuthorized:false});
  assert.equal(JSON.stringify(assess(x)).includes("synthetic-secret"),false);
  assert.equal(checkSyntheticRegistryRoutePlan(null,null,null).routePlan,"HOLD");
});
