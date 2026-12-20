// Server-side synthetic rehearsal only. No real Auth, provider, HTTP, persistence or payment.
import {createHash,createHmac,timingSafeEqual} from "node:crypto";
const PLAN="fixture.forest";
const FEATURE="feature.forest.personal_feed";
const statuses=new Set(["pending","active_paid","payment_failed","cancelled","refunded","disputed","expired"]);
const freshness=5*60*1000;
const exact=(v,keys)=>v!==null&&typeof v==="object"&&!Array.isArray(v)&&
  JSON.stringify(Object.keys(v).sort())===JSON.stringify([...keys].sort());
const identifier=v=>typeof v==="string"&&/^[A-Za-z0-9:_-]{1,128}$/.test(v);
const time=v=>Number.isSafeInteger(v)&&v>=0;
const sha=v=>createHash("sha256").update(v).digest("hex");
const sign=(secret,stamp,raw)=>createHmac("sha256",secret).update(String(stamp)+".").update(raw).digest("hex");
const deny=reason=>({allowed:false,reason});

export function signSyntheticNotice(secret,stamp,raw){return sign(secret,stamp,raw);}

export function createMembershipFixture({resolvePrincipal,clock,readProvider,readOwner,readDatasetPolicy,webhookSecret}){
  if(![resolvePrincipal,clock,readProvider,readOwner,readDatasetPolicy].every(x=>typeof x==="function")||
     !Buffer.isBuffer(webhookSecret)||webhookSecret.length!==32)throw Error("fixture-dependencies");
  const secret=Buffer.from(webhookSecret),members=new Map(),checkouts=new Map(),receipts=new Map();
  let sequence=0;
  function principal(){
    try{
      const p=resolvePrincipal();
      return exact(p,["userId","sessionId","sessionActive","emailVerified"])&&identifier(p.userId)&&
        identifier(p.sessionId)&&p.sessionActive===true&&p.emailVerified===true?p:null;
    }catch{return null;}
  }
  function now(){const value=clock();if(!time(value))throw Error("clock");return value;}
  function activeState(member){
    if(!member)return "unregistered";
    if(!member.checkout)return "free";
    const payment=member.payment;
    if(member.blocked)return "unavailable";
    if(!payment)return "pending";
    const t=now();
    if(t<payment.observedAt||t-payment.observedAt>=freshness)return "unavailable";
    if(payment.status!=="active_paid")return payment.status;
    return t>=payment.periodStart&&t<payment.periodEnd?"paid":"expired";
  }
  function view(member){
    let status;
    try{status=activeState(member);}catch{status="unavailable";}
    return {status,canStartCheckout:status==="free"||status==="pending",
      paidAccess:status==="paid"};
  }
  function current(){const p=principal();return p?members.get(p.userId):null;}
  function status(){const p=principal();return p?view(members.get(p.userId)):{status:"signed_out",canStartCheckout:false,paidAccess:false};}
  function register(){
    const p=principal();if(!p)return status();
    if(!members.has(p.userId))members.set(p.userId,{checkout:null,payment:null,blocked:false});
    return view(members.get(p.userId));
  }
  function beginCheckout(){
    const member=current();
    if(!member||!view(member).canStartCheckout)return {status:"denied"};
    if(!member.checkout){
      const suffix=String(++sequence);
      const c={checkoutId:"fixture-checkout-"+suffix,customerRef:"fixture-customer-"+suffix,
        subscriptionRef:"fixture-subscription-"+suffix,plan:PLAN};
      member.checkout=c;checkouts.set(c.checkoutId,member);
    }
    return {status:"pending",checkoutId:member.checkout.checkoutId,
      url:"https://checkout.fixture.invalid/session/"+member.checkout.checkoutId};
  }
  function checkoutReturn(checkoutId){
    const member=current();
    if(!member||member.checkout?.checkoutId!==checkoutId)return {status:"not_found",canStartCheckout:false,paidAccess:false};
    // The browser return cannot confirm payment or mutate the member.
    return view(member);
  }
  function receiveNotice(raw,stamp,signature){
    let t,e;
    try{
      t=now();
      if(!Buffer.isBuffer(raw)||raw.length===0||raw.length>8192||!time(stamp)||Math.abs(t-stamp)>freshness||
         typeof signature!=="string"||!/^[a-f0-9]{64}$/.test(signature)||
         !timingSafeEqual(Buffer.from(signature,"hex"),Buffer.from(sign(secret,stamp,raw),"hex")))
        return {result:"rejected"};
      e=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(raw));
      if(!exact(e,["eventId","checkoutId","customerRef","subscriptionRef"])||
         !Object.values(e).every(identifier))return {result:"rejected"};
    }catch{return {result:"rejected"};}
    const member=checkouts.get(e.checkoutId),c=member?.checkout;
    if(!c||e.customerRef!==c.customerRef||e.subscriptionRef!==c.subscriptionRef)return {result:"rejected"};
    const digest=sha(raw),prior=receipts.get(e.eventId);
    if(prior){
      if(prior.digest===digest)return {result:"duplicate"};
      // Only a validly signed, bound contradiction reaches this branch.
      member.blocked=true;prior.member.blocked=true;return {result:"conflict"};
    }
    try{
      // The signed notice is only a trigger. Trusted adapter provides CURRENT status.
      // Its monotone revision is a fixture contract, not an assumption about real providers.
      const p=readProvider({...c});
      if(!exact(p,["checkoutId","customerRef","subscriptionRef","plan","revision","status",
        "periodStart","periodEnd","observedAt"])||
        p.checkoutId!==c.checkoutId||p.customerRef!==c.customerRef||p.subscriptionRef!==c.subscriptionRef||
        p.plan!==PLAN||!Number.isSafeInteger(p.revision)||p.revision<1||!statuses.has(p.status)||
        !time(p.periodStart)||!time(p.periodEnd)||p.periodStart>=p.periodEnd||
        !time(p.observedAt)||p.observedAt>t||t-p.observedAt>=freshness)throw Error("provider-evidence");
      const old=member.payment;
      if(old&&p.revision<old.revision)throw Error("stale-revision");
      if(old&&p.revision===old.revision&&(
        p.status!==old.status||p.periodStart!==old.periodStart||p.periodEnd!==old.periodEnd||
        p.observedAt<old.observedAt))throw Error("revision-conflict");
      member.payment={...p};member.blocked=false;receipts.set(e.eventId,{digest,member});
      return {result:"accepted"};
    }catch{member.blocked=true;return {result:"unavailable"};}
  }
  function authorizeRead(request){
    const p=principal();if(!p)return deny("authentication_required");
    if(!exact(request,["feature","areaId","datasetId","purpose"])||
       request.feature!==FEATURE||request.purpose!=="customer_display"||
       !identifier(request.areaId)||!identifier(request.datasetId))return deny("feature_unavailable");
    if(view(members.get(p.userId)).paidAccess!==true)return deny("entitlement_required");
    try{
      if(readOwner({userId:p.userId,areaId:request.areaId})!==true)return deny("watch_area_not_found");
      if(readDatasetPolicy({datasetId:request.datasetId,purpose:request.purpose,areaId:request.areaId})!==true)
        return deny("dataset_not_publishable");
      // Synchronous fixture only: real transactional authorization/response barrier still required.
      const after=principal();
      if(view(members.get(p.userId)).paidAccess!==true||after?.sessionId!==p.sessionId||
         after?.userId!==p.userId)return deny("entitlement_required");
      return {allowed:true,reason:"fixture_only"};
    }catch{return deny("unavailable");}
  }
  return Object.freeze({register,status,beginCheckout,checkoutReturn,receiveNotice,authorizeRead});
}
