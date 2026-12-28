import test from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
import {adaptDiaryView} from "../src/synthetic-consumer-bridge-rehearsal.mjs";
import {createSyntheticPreviewHost} from "../src/synthetic-preview-host-rehearsal.mjs";
import {reviewSyntheticPreviewPayload as review} from "../src/synthetic-preview-payload-rehearsal.mjs";
const hash=x=>createHash("sha256").update(x).digest("hex");
const canonical=x=>Array.isArray(x)?"["+x.map(canonical).join(",")+"]":
  x!==null&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canonical(x[k])).join(",")+"}":JSON.stringify(x);
const bytes=x=>Buffer.from(canonical(x));
const vectors=JSON.parse(readFileSync(new URL("../../tests/fixtures/synthetic-diary-consumer-bridge-v1.json",import.meta.url),"utf8")).vectors;
const context=name=>{const x=vectors.find(x=>x.name===name);return adaptDiaryView(x.view,x.view_pin,x.view,x.view_pin,x.aliases,x.alias_pin,x.scope)};
const good=context("bound-map"), stale=context("stale-map");
const marker={id:"synthetic-marker",kind:"REFERENCE_POINT_FIXTURE",coordinates:[123,-45],radius_m:null};
const circle={id:"synthetic-circle",kind:"REFERENCE_CIRCLE_FIXTURE",coordinates:[-122,46],radius_m:99};
function fixture(raw=good,mutate=()=>{},mutateTicket=()=>{}) {
  const {source,scope}=JSON.parse(raw);
  const p={schema:"synthetic-preview-payload-v1",crs:"OGC:CRS84",context_sha256:hash(raw),
    quality_sha256:hash("synthetic quality"),rights_sha256:hash("synthetic rights"),features:[marker,circle].map(x=>structuredClone(x))};
  mutate(p);
  const payloadBytes=bytes(p);
  const t={schema:"synthetic-preview-ticket-v1",crs:"OGC:CRS84",source,scope,context_sha256:hash(raw),
    quality_sha256:hash("synthetic quality"),rights_sha256:hash("synthetic rights"),payload_bytes:payloadBytes.length,payload_sha256:hash(payloadBytes)};
  mutateTicket(t);
  const ticketBytes=bytes(t);
  return {currentContext:raw,ticketBytes,payloadBytes,expectedTicketSha256:hash(ticketBytes)};
}
function decision(x,ok=false){const r=review(x);assert.equal(r.ready,ok);assert.equal(r.reason,ok?"SYNTHETIC_BYTES_BOUND":"HOLD");assert.ok(Object.values(r.authority).every(x=>x===false));assert.deepEqual(Object.keys(r).sort(),["authority","ready","reason"])}
test("bound bridge context admits only synthetic bytes, not geometry output",()=>decision(fixture(),true));
test("scope substitution, stale, and missing map fail even with correctly repinned payload",()=>{
  decision(fixture(stale));decision(fixture(context("recent")));
  decision(fixture(good,()=>{},t=>t.scope="synthetic-wrong"));
  decision({...fixture(),currentContext:undefined});decision(null);decision(undefined);
});
test("same-length coordinate replacement and newly hashed ticket do not inherit pin",()=>{
  const a=fixture(),b=fixture(good,p=>p.features[0].coordinates[0]=124);
  assert.equal(a.payloadBytes.length,b.payloadBytes.length);
  decision({...a,payloadBytes:b.payloadBytes});decision({...b,expectedTicketSha256:a.expectedTicketSha256});
});
test("payload and ticket independently bind quality, rights, context, byte count and CRS",()=>{
  for(const k of ["quality_sha256","rights_sha256","context_sha256"])decision(fixture(good,p=>p[k]=hash("different")));
  decision(fixture(good,()=>{},t=>t.payload_bytes++));
  decision(fixture(good,p=>p.crs="EPSG:4326"));decision(fixture(good,()=>{},t=>t.crs="EPSG:4326"));
});
test("strict projection suppresses free text, unknown keys, duplicate IDs and action semantics",()=>{
  for(const mutate of [p=>p.title="synthetic free text",p=>p.features[0].diary_id="synthetic-case",
    p=>p.features[1].id=p.features[0].id,p=>p.features[0].kind="ACTION_SITE",
    p=>p.features[0].id="real-id",p=>p.features[0].coordinates.push(3)])decision(fixture(good,mutate));
});
test("finite CRS84 coordinates and radius policy",()=>{
  for(const mutate of [p=>p.features[0].coordinates=[-45,123],p=>p.features[0].coordinates=[181,0],
    p=>p.features[0].coordinates=[null,0],p=>p.features[1].radius_m=-1,p=>p.features[1].radius_m=10001,
    p=>p.features[0].radius_m=1])decision(fixture(good,mutate));
});
test("byte, feature and canonical bounds; duplicate keys rejected even under new pin",()=>{
  decision({...fixture(),payloadBytes:Buffer.alloc(65537,65)});
  decision({...fixture(),ticketBytes:"not bytes"});
  decision(fixture(good,p=>p.features=Array.from({length:33},(_,i)=>({...marker,id:"synthetic-marker"+i}))));
  const a=fixture();const t=Buffer.from(a.ticketBytes.toString().replace('"crs":','"crs":"OGC:CRS84","crs":'));
  decision({...a,ticketBytes:t,expectedTicketSha256:hash(t)});
  const t2=Buffer.concat([a.ticketBytes,Buffer.from(" ")]);
  decision({...a,ticketBytes:t2,expectedTicketSha256:hash(t2)});
});
test("missing projection is not zero; explicit independent synthetic zero required",()=>{
  decision(fixture(good,p=>p.features=[]));
  const x=JSON.parse(good);x.result="VERIFIED_ZERO_FIXTURE";x.attemptTick=x.lastCompleteTick;
  const zero=canonical(x);
  decision(fixture(zero,p=>p.features=[]),true);decision(fixture(zero));
});
test("independent source context cannot share ticket even with identical geometry",()=>{
  const x=JSON.parse(good);x.source="synthetic-other";x.context=hash("other context");
  const b=fixture(canonical(x));decision(b,true);decision({...b,ticketBytes:fixture().ticketBytes,expectedTicketSha256:fixture().expectedTicketSha256});
});
test("host consumes boolean only; rejected and late payloads cannot reveal",async()=>{
  const x=JSON.parse(good);let shown=false;let committed=null;
  const h=createSyntheticPreviewHost({source:x.source,scope:x.scope,port:{
    hide(){shown=false;return true},clear(){committed=null;return true},stage(v){committed=v;return true},
    commit(){return true},reveal(){shown=true;return true}}});
  h.setCurrent(good);
  assert.equal(await h.load(async()=>good,async()=>review(fixture()).ready),true);
  assert.equal(shown,true);assert.equal("features" in committed,false);assert.equal(h.snapshot().authority.mapRender,false);
  assert.equal(await h.load(async()=>good,async()=>review({...fixture(),payloadBytes:Buffer.from("{}")}).ready),false);
  assert.equal(shown,false);
  let resolve;const waiting=new Promise(r=>resolve=r);
  const flight=h.load(async()=>good,async()=>{await waiting;return review(fixture()).ready});
  await new Promise(r=>setImmediate(r));h.setCurrent(stale);resolve();assert.equal(await flight,false);assert.equal(shown,false);
});
