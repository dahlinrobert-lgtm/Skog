/** D2.2f.7: byte admission rehearsal, NOT a renderer or a rights decision. */
import { createHash } from "node:crypto";
import { createSyntheticConsumer } from "./synthetic-consumer-lifecycle.mjs";

const hash = x => createHash("sha256").update(x).digest("hex");
const digest = x => typeof x === "string" && /^[a-f0-9]{64}$/.test(x);
const alias = x => typeof x === "string" && /^synthetic-[a-z0-9]{1,24}$/.test(x);
const canonical = x => Array.isArray(x) ? "["+x.map(canonical).join(",")+"]" :
  x !== null && typeof x === "object" ? "{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canonical(x[k])).join(",")+"}" : JSON.stringify(x);
const exact = (x, keys) => x !== null && typeof x === "object" && !Array.isArray(x) &&
  Object.keys(x).length === keys.length && keys.every(k=>Object.hasOwn(x,k));
const assert = ok => {if(!ok) throw Error("fixture rejection")};
const authority = Object.freeze({acquisition:false,notification:false,deletion:false,customerRelease:false,mapRender:false});
const result = ready => Object.freeze({ready,reason:ready?"SYNTHETIC_BYTES_BOUND":"HOLD",authority});
function parse(bytes,max) {
  assert(Buffer.isBuffer(bytes) && bytes.length>0 && bytes.length<=max);
  assert(bytes.every(b=>b>=32&&b<=126));
  return JSON.parse(bytes.toString("ascii"));
}
function exactWire(x,bytes) {assert(canonical(x)===bytes.toString("ascii"))}
function feature(x) {
  assert(exact(x,["id","kind","coordinates","radius_m"]) && alias(x.id));
  assert(Array.isArray(x.coordinates)&&x.coordinates.length===2);
  const [lon,lat]=x.coordinates;
  assert(Number.isFinite(lon)&&Number.isFinite(lat)&&Math.abs(lon)<=180&&Math.abs(lat)<=90);
  assert((x.kind==="REFERENCE_POINT_FIXTURE"&&x.radius_m===null)||
    (x.kind==="REFERENCE_CIRCLE_FIXTURE"&&Number.isSafeInteger(x.radius_m)&&x.radius_m>0&&x.radius_m<=10000));
}
export function reviewSyntheticPreviewPayload(input) {
  try {
    const {currentContext,ticketBytes,expectedTicketSha256,payloadBytes}=input;
    assert(typeof currentContext==="string"&&currentContext.length<=4096);
    const t=parse(ticketBytes,4096);
    assert(digest(expectedTicketSha256)&&hash(ticketBytes)===expectedTicketSha256);
    assert(exact(t,["schema","crs","source","scope","context_sha256","payload_sha256","payload_bytes","quality_sha256","rights_sha256"]));
    assert(t.schema==="synthetic-preview-ticket-v1"&&t.crs==="OGC:CRS84"&&alias(t.source)&&alias(t.scope));
    assert([t.context_sha256,t.payload_sha256,t.quality_sha256,t.rights_sha256].every(digest));
    assert(t.context_sha256===hash(currentContext));
    assert(Number.isSafeInteger(t.payload_bytes)&&t.payload_bytes>0&&t.payload_bytes<=65536);
    exactWire(t,ticketBytes);
    // Reuse the canonical lifecycle gate rather than a second context decoder.
    const c=createSyntheticConsumer({source:t.source,scope:t.scope,renderer:{clear(){},stage(){},commit(){}}});
    const token=c.begin(currentContext);
    assert(token && c.stage(token,currentContext,currentContext)&&c.commit(token,currentContext));
    const v=c.snapshot().diagnostic;
    assert(v.status==="RECENT_SCOPE_ONLY"&&v.mapStatus==="SYNTHETIC_BOUND_ONLY");
    const p=parse(payloadBytes,65536);
    assert(payloadBytes.length===t.payload_bytes&&hash(payloadBytes)===t.payload_sha256);
    assert(exact(p,["schema","crs","context_sha256","quality_sha256","rights_sha256","features"]));
    assert(p.schema==="synthetic-preview-payload-v1"&&p.crs===t.crs&&
      ["context_sha256","quality_sha256","rights_sha256"].every(k=>p[k]===t[k]));
    assert(Array.isArray(p.features)&&p.features.length<=32);
    const ids=new Set();
    for(const f of p.features) {feature(f);assert(!ids.has(f.id));ids.add(f.id)}
    assert(p.features.length===0 ? v.result==="VERIFIED_ZERO_FIXTURE" : v.result==="NOT_PROJECTED");
    exactWire(p,payloadBytes);
    return result(true);
  } catch {return result(false)}
}
