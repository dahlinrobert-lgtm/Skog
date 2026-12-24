// Offline-only descriptor consistency and conservative compressed-size accounting.
// No registry requests, layer bytes, runtime calls, signature/provenance or authorization.
import { createHash } from "node:crypto";
const MiB=1024*1024;
export const metadataBudget=Object.freeze({documentBytes:MiB, layers:128, compressedBytes:8*1024*MiB});
const digestPattern=/^sha256:[a-f0-9]{64}$/;
const media={
  index:["application/vnd.oci.image.index.v1+json","application/vnd.docker.distribution.manifest.list.v2+json"],
  manifest:["application/vnd.oci.image.manifest.v1+json","application/vnd.docker.distribution.manifest.v2+json"],
  config:["application/vnd.oci.image.config.v1+json","application/vnd.docker.container.image.v1+json"],
  layer:["application/vnd.oci.image.layer.v1.tar+gzip","application/vnd.oci.image.layer.v1.tar+zstd","application/vnd.oci.image.layer.v1.tar","application/vnd.docker.image.rootfs.diff.tar.gzip"],
};
function fail(code){throw new Error(code);}
function descriptor(d,types,max=Number.MAX_SAFE_INTEGER){
  if(!d || !types.includes(d.mediaType) || !digestPattern.test(d.digest) ||
      !Number.isSafeInteger(d.size)||d.size<=0||d.size>max||
      Object.hasOwn(d,"urls")||Object.hasOwn(d,"data")) fail("descriptor");
}
// Check raw member names before JSON.parse loses duplicates. JSON.parse remains the
// grammar authority; the scanner only tracks strings, containers and member names.
// The depth cap is a conservative local policy, not an OCI specification limit.
function strictMetadataJson(raw){
  const text=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(raw);
  const stack=[];
  for(let i=0;i<text.length;i++){
    const ch=text[i];
    if(ch==='"'){
      const start=i;
      for(i++;i<text.length;i++){
        if(text[i]==="\\")i++;
        else if(text[i]==='"')break;
      }
      if(i>=text.length)fail("json");
      let next=i+1;
      while(next<text.length && " \t\r\n".includes(text[next]))next++;
      if(text[next]===":"){
        const names=stack.at(-1);
        if(!(names instanceof Set))fail("json");
        const name=JSON.parse(text.slice(start,i+1));
        if(names.has(name))fail("duplicate-key");
        names.add(name);
      }
    }else if(ch==="{"||ch==="["){
      if(stack.length>=64)fail("json-depth");
      stack.push(ch==="{"?new Set():null);
    }else if(ch==="}"||ch==="]"){
      if(!stack.length||(ch==="}")!==(stack.at(-1) instanceof Set))fail("json");
      stack.pop();
    }
  }
  if(stack.length)fail("json");
  return JSON.parse(text);
}
function read(raw,d,types){
  descriptor(d,types,metadataBudget.documentBytes);
  if(!Buffer.isBuffer(raw)||raw.length!==d.size) fail("size");
  if("sha256:"+createHash("sha256").update(raw).digest("hex")!==d.digest) fail("digest");
  let value;
  try { value=strictMetadataJson(raw); }
  catch(e) { fail(["duplicate-key","json-depth"].includes(e?.message)?e.message:"json"); }
  if(!value||typeof value!=="object"||Array.isArray(value)) fail("json");
  if(Object.hasOwn(value,"mediaType")&&value.mediaType!==d.mediaType) fail("media-type");
  return value;
}
export function checkImageMetadata(input){
  try{
    if(!input||typeof input!=="object"||Array.isArray(input)) fail("invalid-input");
    const {rootDescriptor,rootBytes,platformBytes,configBytes}=input;
    const root=read(rootBytes,rootDescriptor,[...media.index,...media.manifest]);
    if(root.schemaVersion!==2) fail("schema");
    let manifest=root, selected=rootDescriptor;
    if(media.index.includes(rootDescriptor.mediaType)){
      if(!Array.isArray(root.manifests)||root.manifests.length>128) fail("index");
      const matches=root.manifests.filter(d=>d?.platform?.os==="linux"&&d?.platform?.architecture==="amd64");
      if(matches.length!==1||matches[0].platform.variant) fail("platform");
      selected=matches[0];
      manifest=read(platformBytes,selected,media.manifest);
    }else if(platformBytes!==undefined) fail("unexpected-platform");
    if(manifest.schemaVersion!==2||Object.hasOwn(manifest,"artifactType")||Object.hasOwn(manifest,"subject")) fail("schema");
    const config=read(configBytes,manifest.config,media.config);
    if(config.os!=="linux"||config.architecture!=="amd64"||config.variant) fail("platform");
    if(!Array.isArray(manifest.layers)||manifest.layers.length===0||manifest.layers.length>metadataBudget.layers) fail("layers");
    if(config.rootfs?.type!=="layers"||!Array.isArray(config.rootfs.diff_ids)||
       config.rootfs.diff_ids.length!==manifest.layers.length||
       !config.rootfs.diff_ids.every(d=>digestPattern.test(d))) fail("rootfs");
    let compressedBytes=0;
    for(const layer of manifest.layers){
      descriptor(layer,media.layer,metadataBudget.compressedBytes);
      compressedBytes+=layer.size;
      if(compressedBytes>metadataBudget.compressedBytes) fail("budget");
    }
    return {metadata:"CONSISTENT",platformDigest:selected.digest,compressedBytes,
      layerCount:manifest.layers.length,provenanceVerified:false,layerBytesVerified:false,release:"HOLD",executionAuthorized:false};
  }catch(e){
    const fixed=["descriptor","size","digest","json","duplicate-key","json-depth","media-type","schema","index","platform","unexpected-platform","layers","rootfs","budget"];
    return {metadata:"HOLD",reason:fixed.includes(e?.message)?e.message:"invalid-input",provenanceVerified:false,layerBytesVerified:false,release:"HOLD",executionAuthorized:false};
  }
}

const expectedReferences=Object.freeze({
  "api-gw":"envoyproxy/envoy:v1.39.6",
  auth:"supabase/gotrue:v2.199.0",
  rest:"postgrest/postgrest:v14.18",
  db:"supabase/postgres:17.6.1.136",
});
export function checkCandidateMetadata(entries){
  const hold=reason=>({metadata:"HOLD",reason,release:"HOLD",executionAuthorized:false});
  if(!Array.isArray(entries)||entries.length!==4) return hold("candidate-set");
  const seen=new Set(), reports=[];
  let compressedBytes=0;
  for(const entry of entries){
    if(!entry||!Object.hasOwn(expectedReferences,entry.service)||seen.has(entry.service)||
       entry.reference!==expectedReferences[entry.service]) return hold("candidate-set");
    seen.add(entry.service);
    const report=checkImageMetadata(entry.evidence);
    if(report.metadata!=="CONSISTENT") return hold("image-metadata");
    compressedBytes+=report.compressedBytes;
    if(compressedBytes>metadataBudget.compressedBytes) return hold("aggregate-budget");
    reports.push({service:entry.service,platformDigest:report.platformDigest});
  }
  return {metadata:"CONSISTENT",reports,compressedBytes,provenanceVerified:false,
    layerBytesVerified:false,release:"HOLD",executionAuthorized:false};
}

// Synthetic receipt contract only: no URL, host, token, request implementation,
// filesystem or clock access. All timing/status/transport fields are claims supplied
// by the caller, not wire evidence. A future acquisition adapter needs separate review.
export const receiptBudget=Object.freeze({
  calls:12, bodyBytes:12*MiB, callMs:20_000, totalMs:300_000,
});
const receiptFields=["service","stage","target","method","status","redirected","credentialed",
  "encoding","startedMs","finishedMs","mediaType","responseDigest","contentLength","body"];
export function checkMetadataReceipts(receipts){
  const hold=reason=>({receipts:"HOLD",reason,release:"HOLD",executionAuthorized:false});
  try{
    if(!Array.isArray(receipts)||receipts.length<8||receipts.length>receiptBudget.calls)fail("receipt-count");
    let i=0,bytes=0,previousEnd=0;
    const entries=[];
    function take(service,stage,target,types,expected){
      const r=receipts[i++];
      if(!r||Object.getPrototypeOf(r)!==Object.prototype||
         Reflect.ownKeys(r).length!==receiptFields.length||
         !receiptFields.every(k=>{const d=Object.getOwnPropertyDescriptor(r,k);return d?.enumerable===true&&Object.hasOwn(d,"value");}))fail("receipt-shape");
      if(r.service!==service||r.stage!==stage||r.target!==target)fail("receipt-order");
      if(r.method!=="GET"||r.status!==200||r.redirected!==false||
         r.credentialed!==false||r.encoding!=="identity")fail("receipt-transport");
      if(!Number.isSafeInteger(r.startedMs)||!Number.isSafeInteger(r.finishedMs)||
         r.startedMs<previousEnd||r.finishedMs<r.startedMs||
         r.finishedMs-r.startedMs>receiptBudget.callMs||
         r.finishedMs>receiptBudget.totalMs)fail("receipt-time");
      previousEnd=r.finishedMs;
      if(!Buffer.isBuffer(r.body)||r.body.length<1||r.body.length>metadataBudget.documentBytes||
         r.contentLength!==r.body.length)fail("receipt-size");
      bytes+=r.body.length;
      if(bytes>receiptBudget.bodyBytes)fail("receipt-budget");
      const d={mediaType:r.mediaType,digest:r.responseDigest,size:r.contentLength};
      descriptor(d,types,metadataBudget.documentBytes);
      if(expected){
        descriptor(expected,types,metadataBudget.documentBytes);
        if(d.mediaType!==expected.mediaType||d.digest!==expected.digest||d.size!==expected.size)fail("receipt-binding");
      }
      const value=read(r.body,d,types);
      return {d,body:r.body,value};
    }
    // A conservative canonical service order makes repeats/fallbacks and omissions
    // unrepresentable in an accepted receipt. Targets are logical reference/digest
    // strings, not network addresses.
    for(const [service,reference] of Object.entries(expectedReferences)){
      const root=take(service,"root",reference,[...media.index,...media.manifest]);
      let manifest=root,platformBytes;
      if(media.index.includes(root.d.mediaType)){
        if(!Array.isArray(root.value.manifests)||root.value.manifests.length>128)fail("receipt-binding");
        const matches=root.value.manifests.filter(d=>d?.platform?.os==="linux"&&d?.platform?.architecture==="amd64");
        if(matches.length!==1||matches[0].platform.variant)fail("receipt-binding");
        manifest=take(service,"platform",matches[0].digest,media.manifest,matches[0]);
        platformBytes=manifest.body;
      }
      const config=manifest.value.config;
      descriptor(config,media.config,metadataBudget.documentBytes);
      const c=take(service,"config",config.digest,media.config,config);
      entries.push({service,reference,evidence:{rootDescriptor:root.d,rootBytes:root.body,platformBytes,configBytes:c.body}});
    }
    if(i!==receipts.length)fail("receipt-order");
    const result=checkCandidateMetadata(entries);
    if(result.metadata!=="CONSISTENT")fail("receipt-metadata");
    return {receipts:"CONSISTENT",calls:i,metadataBytes:bytes,elapsedMs:previousEnd,
      compressedBytes:result.compressedBytes,provenanceVerified:false,transportVerified:false,
      layerBytesVerified:false,release:"HOLD",executionAuthorized:false};
  }catch(e){
    const fixed=["receipt-count","receipt-shape","receipt-order","receipt-transport","receipt-time",
      "receipt-size","receipt-budget","receipt-binding","receipt-metadata"];
    return hold(fixed.includes(e?.message)?e.message:"receipt-metadata");
  }
}

// Documentary-only origin/challenge rehearsal. These reserved .invalid origins
// are deliberately fictional, not registry endpoints. No HTTP, DNS, token
// acquisition, raw header parsing, credential forwarding or real origin proof.
const syntheticRegistryOrigin="https://registry.fixture.invalid";
const syntheticTokenRealm="https://token.fixture.invalid/token";
const routeFields=["service","stage","target","responseDigest","url","method","redirected","credentialed"];
const challengeFields=["service","scheme","realm","audience","scope"];
function plainFields(value,fields){
  return value!==null&&typeof value==="object"&&Object.getPrototypeOf(value)===Object.prototype&&
    Reflect.ownKeys(value).length===fields.length&&fields.every(k=>{
      const d=Object.getOwnPropertyDescriptor(value,k);
      return d?.enumerable===true&&Object.hasOwn(d,"value");
    });
}
export function checkSyntheticRegistryRoutePlan(receipts,routes,challenges){
  const hold=reason=>({routePlan:"HOLD",reason,release:"HOLD",executionAuthorized:false});
  try{
    // Do not accept origin claims detached from the already validated raw-byte chain.
    if(checkMetadataReceipts(receipts).receipts!=="CONSISTENT")fail("route-receipt");
    if(!Array.isArray(routes)||routes.length!==receipts.length||
       !Array.isArray(challenges)||challenges.length>4)fail("route-count");
    for(let i=0;i<receipts.length;i++){
      const r=receipts[i],route=routes[i];
      if(!plainFields(route,routeFields))fail("route-shape");
      if(route.service!==r.service||route.stage!==r.stage||route.target!==r.target||
         route.responseDigest!==r.responseDigest)fail("route-binding");
      const reference=expectedReferences[r.service],split=reference.lastIndexOf(":");
      const repository=reference.slice(0,split),tag=reference.slice(split+1);
      const path=r.stage==="config"?"blobs":"manifests";
      const selector=r.stage==="root"?tag:r.target;
      // Exact raw URL equality, not URL normalization or hostname suffix matching.
      // The digest and stage came from the validated receipt chain (config only,
      // never a layer digest). No arbitrary URL is passed to a network client.
      if(route.url!==syntheticRegistryOrigin+"/v2/"+repository+"/"+path+"/"+selector)fail("route-origin");
      if(route.method!=="GET"||route.redirected!==false||route.credentialed!==false)fail("route-transport");
    }
    const seen=new Set();
    for(const c of challenges){
      if(!plainFields(c,challengeFields))fail("challenge-shape");
      if(typeof c.service!=="string"||!Object.hasOwn(expectedReferences,c.service)||
         seen.has(c.service))fail("challenge-service");
      seen.add(c.service);
      const reference=expectedReferences[c.service],repository=reference.slice(0,reference.lastIndexOf(":"));
      if(c.scheme!=="Bearer"||c.realm!==syntheticTokenRealm||
         c.audience!=="registry.fixture.invalid"||c.scope!=="repository:"+repository+":pull")fail("challenge-scope");
    }
    // A structured challenge intent does NOT support a credentialed receipt, a
    // real token exchange or a verified origin. Those require separate design.
    return {routePlan:"CONSISTENT",routes:routes.length,challengeIntents:seen.size,
      originVerified:false,transportVerified:false,provenanceVerified:false,
      tokenExchangeAuthorized:false,release:"HOLD",executionAuthorized:false};
  }catch(e){
    const fixed=["route-receipt","route-count","route-shape","route-binding","route-origin","route-transport",
      "challenge-shape","challenge-service","challenge-scope"];
    return hold(fixed.includes(e?.message)?e.message:"route-invalid");
  }
}
