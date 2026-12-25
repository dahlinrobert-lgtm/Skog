// Test-only interaction coordinator on the existing customer-view fixture.
// Not a network client, auth layer, production state store or browser acceptance.
import { isDeepStrictEqual as same } from "node:util";

const id=v=>typeof v==="string"&&/^[A-Za-z0-9:_-]{1,128}$/.test(v);
const sha=v=>typeof v==="string"&&/^[a-f0-9]{64}$/.test(v);
const day=v=>typeof v==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(v)&&Number.isFinite(Date.parse(v))&&new Date(v).toISOString().slice(0,10)===v;
const exact=(v,k)=>v!==null&&typeof v==="object"&&!Array.isArray(v)&&Object.getPrototypeOf(v)===Object.prototype&&same(Object.keys(v).sort(),[...k].sort());
const eventKeys=["event_id","watch_area_id","event_type","detected_at","source_event_at","source_published_at","snapshot_captured_at","source","product","layer"];
const scopes=["feed","history","map"];
const MAX=2000;
const clone=structuredClone;

function validScope(q){return exact(q,["watch_area_id","day"])&&id(q.watch_area_id)&&day(q.day);}
function validView(r,q){
 if(!exact(r,["status","day","feed","history","map"])||r.status!=="ok"||r.day!==q.day||
  !Array.isArray(r.feed)||r.feed.length>MAX||!same(r.feed,r.history)||
  !exact(r.map,["type","features"])||r.map.type!=="FeatureCollection"||
  !Array.isArray(r.map.features)||r.map.features.length!==r.feed.length)return false;
 const seen=new Set();
 return Array.from(r.feed).every((e,i)=>{
  if(!exact(e,eventKeys)||!sha(e.event_id)||seen.has(e.event_id)||e.watch_area_id!==q.watch_area_id||
   typeof e.detected_at!=="string"||e.detected_at.slice(0,10)!==q.day)return false;
  seen.add(e.event_id);
  const f=r.map.features[i];
  return exact(f,["type","id","geometry","properties"])&&f.type==="Feature"&&f.id===e.event_id&&
   f.geometry&&["Point","Polygon"].includes(f.geometry.type)&&
   same(f.properties,{event_id:e.event_id,watch_area_id:e.watch_area_id,event_type:e.event_type});
 });
}
function blank(status="idle",scope=null){
 return {status,scope,feed:[],history:[],map:{type:"FeatureCollection",features:[]},selectedEventId:null,detail:null,detailStatus:"idle"};
}

// readRevision is a trusted synthetic caller callback, not a proof of server
// freshness. It must change for principal/policy/area/baseline changes, and
// the caller must explicitly invalidate on session transitions. No polling.
export function createCustomerViewSelectionFixture({view,detail,readRevision}){
 if(![view,detail,readRevision].every(f=>typeof f==="function"))throw Error("invalid fixture dependencies");
 let state=blank(),revision=null,generation=0;
 function currentRevision(){try{const r=readRevision();return sha(r)?r:null;}catch{return null;}}
 function reset(status="idle",scope=null){generation++;revision=null;state=blank(status,scope);}
 function checkRevision(){
  if(revision!==null&&currentRevision()!==revision){reset("blocked");return false;}
  return true;
 }
 function snapshot(){
  checkRevision();
  const s=clone(state),selected=s.selectedEventId;
  return {...s,selection:{feed:selected,history:selected,map:selected}};
 }
 function result(ticket){return generation===ticket?{status:"applied",state:snapshot()}:{status:"superseded"};}
 function blocked(ticket){
  if(generation!==ticket)return {status:"superseded"};
  reset("blocked");
  return {status:"applied",state:snapshot()};
 }
 async function changeScope(q){
  reset();
  if(!validScope(q)){state=blank("blocked");return {status:"applied",state:snapshot()};}
  const scope=clone(q),ticket=generation,rev=currentRevision();
  if(rev===null)return blocked(ticket);
  revision=rev;state=blank("loading",scope);
  try{
   const r=await view(clone(scope));
   if(generation!==ticket)return {status:"superseded"};
   if(currentRevision()!==rev||!validView(r,scope))return blocked(ticket);
   const v=clone(r);
   state={...blank(v.feed.length?"ready":"empty",scope),feed:v.feed,history:v.history,map:v.map};
   return result(ticket);
  }catch{return blocked(ticket);}
 }
 async function selectEvent(q){
  if(!checkRevision()||state.status!=="ready")return {status:"not_ready"};
  // Supersede an earlier selection even when the new event is invalid.
  const ticket=++generation,rev=revision;
  state={...state,selectedEventId:null,detail:null,detailStatus:"idle"};
  if(!exact(q,["origin","event_id"])||!scopes.includes(q.origin)||!sha(q.event_id))return {status:"not_found"};
  const i=state.feed.findIndex(e=>e.event_id===q.event_id);
  if(i<0)return {status:"not_found"};
  const event=clone(state.feed[i]),feature=clone(state.map.features[i]),scope=clone(state.scope);
  state.detailStatus="loading";
  try{
   const r=await detail({...scope,event_id:event.event_id});
   if(generation!==ticket)return {status:"superseded"};
   // A denial, missing or different detail may be revocation or stale release.
   // Clear every projection rather than leave previously displayed cards/map.
   if(currentRevision()!==rev||!exact(r,["status","event","feature"])||r.status!=="ok"||
    !same(r.event,event)||!same(r.feature,feature))return blocked(ticket);
   state={...state,selectedEventId:event.event_id,detail:clone(r),detailStatus:"ready"};
   return result(ticket);
  }catch{return blocked(ticket);}
 }
 return Object.freeze({changeScope,selectEvent,snapshot,invalidate(){reset();}});
}
