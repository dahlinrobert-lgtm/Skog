import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createMembershipFixture,signSyntheticNotice} from "./fixtures/customer-membership-payment-fixture.mjs";
import {membershipPresentation} from "./fixtures/customer-membership-view-fixture.mjs";
const start=Date.parse("2026-01-01T00:00:00Z");
const baseRequest={feature:"feature.forest.personal_feed",areaId:"area-A",datasetId:"fixture-dataset",purpose:"customer_display"};
function harness(){
  const secret=Buffer.alloc(32,42),provider=new Map();
  let time=start,principal=null,providerFails=false,policy=true,owner=true;
  const m=createMembershipFixture({webhookSecret:secret,clock:()=>time,resolvePrincipal:()=>principal,
    readProvider:c=>{if(providerFails)throw Error("synthetic outage");return provider.get(c.checkoutId);},
    readOwner:({userId,areaId})=>owner&&areaId==="area-"+userId,
    readDatasetPolicy:({datasetId,purpose})=>policy&&datasetId==="fixture-dataset"&&purpose==="customer_display"});
  const login=(id="A",overrides={})=>{principal={userId:id,sessionId:"session-"+id,sessionActive:true,emailVerified:true,...overrides};};
  const refs=c=>{const n=c.checkoutId.split("-").at(-1);return {checkoutId:c.checkoutId,customerRef:"fixture-customer-"+n,subscriptionRef:"fixture-subscription-"+n};};
  const evidence=(c,overrides={})=>provider.set(c.checkoutId,{...refs(c),plan:"fixture.forest",revision:1,status:"active_paid",periodStart:start,periodEnd:start+86400000,observedAt:time,...overrides});
  const notice=(c,id="event-1",overrides={})=>Buffer.from(JSON.stringify({eventId:id,...refs(c),...overrides}));
  const send=(raw,stamp=time,sig=signSyntheticNotice(secret,stamp,raw))=>m.receiveNotice(raw,stamp,sig);
  const checkout=(id="A")=>{login(id);m.register();return m.beginCheckout();};
  const paid=()=>{const c=checkout();evidence(c);assert.equal(send(notice(c)).result,"accepted");return c;};
  return {m,login,logout:()=>{principal=null;},checkout,paid,evidence,notice,send,
    advance:ms=>{time+=ms;},failProvider:v=>{providerFails=v;},policy:v=>{policy=v;},owner:v=>{owner=v;}};
}
test("verified active principal required for member registration, checkout and reads",()=>{
  const h=harness();assert.equal(h.m.register().status,"signed_out");
  assert.equal(h.m.beginCheckout().status,"denied");
  for(const flags of [{emailVerified:false},{sessionActive:false},{userId:""}]){
    h.login("A",flags);assert.equal(h.m.register().status,"signed_out");
    assert.equal(h.m.authorizeRead(baseRequest).allowed,false);
  }
  h.login();assert.equal(h.m.status().status,"unregistered");
  assert.equal(h.m.register().status,"free");assert.equal(h.m.register().status,"free");
  assert.equal(h.m.authorizeRead(baseRequest).reason,"entitlement_required");
});
test("checkout is server-bound, same pending intent, and return never unlocks the customer",()=>{
  const h=harness(),c=h.checkout();assert.match(c.url,/^https:\/\/checkout\.fixture\.invalid\//);
  assert.deepEqual(h.m.beginCheckout(),c);
  assert.equal(h.m.checkoutReturn(c.checkoutId).status,"pending");
  assert.equal(h.m.checkoutReturn(c.checkoutId+"?paid=true").status,"not_found");
  assert.equal(h.m.authorizeRead(baseRequest).allowed,false);
});
test("signed notice alone is insufficient without matching authoritative paid evidence",()=>{
  const h=harness(),c=h.checkout();assert.equal(h.send(h.notice(c)).result,"unavailable");
  assert.equal(h.m.status().status,"unavailable");assert.equal(h.m.authorizeRead(baseRequest).allowed,false);
  h.evidence(c,{status:"pending"});assert.equal(h.send(h.notice(c)).result,"accepted");
  assert.equal(h.m.status().status,"pending");assert.equal(h.m.authorizeRead(baseRequest).allowed,false);
});
test("verified payment enables only the fixture feature and only for own approved dataset",()=>{
  const h=harness(),c=h.paid();assert.equal(h.m.checkoutReturn(c.checkoutId).status,"paid");
  assert.deepEqual(h.m.authorizeRead(baseRequest),{allowed:true,reason:"fixture_only"});
  assert.equal(h.m.authorizeRead({...baseRequest,feature:"feature.forest.history"}).allowed,false);
  assert.equal(h.m.authorizeRead({...baseRequest,areaId:"area-B"}).reason,"watch_area_not_found");
  h.policy(false);assert.equal(h.m.authorizeRead(baseRequest).reason,"dataset_not_publishable");
  h.policy(true);assert.equal(h.m.authorizeRead({...baseRequest,purpose:"customer_export"}).allowed,false);
});
test("tampered, stale and malformed notices cannot activate",()=>{
  const h=harness(),c=h.checkout();h.evidence(c);
  const raw=h.notice(c);
  assert.equal(h.send(raw,start,"0".repeat(64)).result,"rejected");
  assert.equal(h.send(raw,start-300001).result,"rejected");
  assert.equal(h.send(Buffer.from("{")).result,"rejected");
  assert.equal(h.send(h.notice(c,"bad",{paid:true})).result,"rejected");
  assert.equal(h.m.status().status,"pending");
});
test("two customers cannot replay checkout or payment ownership across accounts",()=>{
  const h=harness(),a=h.paid(),b=h.checkout("B");
  assert.equal(h.m.checkoutReturn(a.checkoutId).status,"not_found");
  assert.equal(h.m.authorizeRead({...baseRequest,areaId:"area-B"}).allowed,false);
  h.evidence(b,{customerRef:"fixture-customer-1"});
  assert.equal(h.send(h.notice(b,"event-B")).result,"unavailable");
  assert.equal(h.m.status().paidAccess,false);
  h.login("A");assert.equal(h.m.status().paidAccess,true);
});
test("duplicate notice is idempotent and conflicting event ID fails closed",()=>{
  const h=harness(),a=h.paid();
  assert.equal(h.send(h.notice(a)).result,"duplicate");
  const b=h.checkout("B");h.evidence(b);
  assert.equal(h.send(h.notice(b)).result,"conflict");
  assert.equal(h.m.status().status,"unavailable");h.login("A");assert.equal(h.m.status().status,"unavailable");
});
test("failure, refund, dispute, cancellation and expiry revoke access without deleting membership",()=>{
  for(const state of ["payment_failed","refunded","disputed","cancelled","expired"]){
    const h=harness(),c=h.paid();h.evidence(c,{revision:2,status:state});
    assert.equal(h.send(h.notice(c,"event-revoke")).result,"accepted");
    assert.equal(h.m.status().status,state);assert.equal(h.m.authorizeRead(baseRequest).allowed,false);
    assert.equal(h.m.register().status,state);
  }
});
test("late notice reconciles current state; stale or contradictory authoritative revision cannot restore access",()=>{
  const h=harness(),c=h.paid();
  h.evidence(c,{revision:2,status:"refunded"});h.send(h.notice(c,"refund"));
  assert.equal(h.send(h.notice(c,"late-success")).result,"accepted");
  assert.equal(h.m.status().status,"refunded");
  h.evidence(c,{revision:1});assert.equal(h.send(h.notice(c,"stale")).result,"unavailable");
  assert.equal(h.m.status().paidAccess,false);
  h.evidence(c,{revision:2,status:"active_paid"});
  assert.equal(h.send(h.notice(c,"contradiction")).result,"unavailable");
});
test("period boundary and stale reconciliation evidence deny protected reads",()=>{
  const h=harness(),c=h.checkout();h.evidence(c,{periodEnd:start+1000});h.send(h.notice(c));
  h.advance(1000);assert.equal(h.m.status().status,"expired");
  const q=harness();q.paid();q.advance(300000);assert.equal(q.m.status().status,"unavailable");
  assert.equal(q.m.authorizeRead(baseRequest).allowed,false);
});
test("provider outage on verified notice is fail closed, logout and return never bypass session",()=>{
  const h=harness(),c=h.paid();h.failProvider(true);
  assert.equal(h.send(h.notice(c,"outage")).result,"unavailable");
  assert.equal(h.m.authorizeRead(baseRequest).allowed,false);h.logout();
  assert.equal(h.m.status().status,"signed_out");assert.equal(h.m.checkoutReturn(c.checkoutId).status,"not_found");
});
test("membership UI exposes checkout affordance and paid badge only from coherent server status",()=>{
  const h=harness(),c=h.checkout();
  assert.deepEqual(membershipPresentation(h.m.status()),{label:"Inväntar betalningsbekräftelse",showCheckout:true,showPaidBadge:false});
  h.evidence(c);h.send(h.notice(c));
  assert.equal(membershipPresentation(h.m.status()).showPaidBadge,true);
  for(const malformed of [null,{status:"pending",paidAccess:true,canStartCheckout:true},{status:"unknown",paidAccess:true,canStartCheckout:false}]){
    assert.equal(membershipPresentation(malformed).showPaidBadge,false);
  }
});

test("membership preview has local-only assets and no actual payment redirect, form or network",()=>{
  const dir=new URL("./browser/customer-journey/",import.meta.url);
  const html=readFileSync(new URL("membership.html",dir),"utf8");
  const js=readFileSync(new URL("membership-ui.mjs",dir),"utf8");
  assert.match(html,/connect-src 'none'/);assert.match(html,/form-action 'none'/);
  assert.doesNotMatch(html,/https?:\/\/|<form|type="password"/i);
  assert.doesNotMatch(js,/\b(?:fetch|WebSocket|XMLHttpRequest|location\.assign|window\.open)\s*\(/);
  assert.match(js,/render\("pending"\)/);
});
