// Offline, test-only observation qualification of an existing authorized day view.
// One complete snapshot is NOT proof of complete coverage of a civil day.
// Never import this into the production or browser path.
import { readBaselineObservationFixture } from "./durable-baseline-fixture.mjs";
import { createCustomerViewFixture } from "./customer-view-parity-fixture.mjs";

const unavailable=()=>({status:"unavailable"});
const day=v=>typeof v==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(v)&&Number.isFinite(Date.parse(v))&&new Date(v).toISOString().slice(0,10)===v;

// Immutable test fixture chain plus current already-validated policy.
// No client-controlled receipt list, source scope, thresholds or time.
export function createObservedDayViewFixture({baselinePath,resolvePrincipal,clock,readPolicy,readGeometry}){
 if(![resolvePrincipal,clock,readPolicy,readGeometry].every(x=>typeof x==="function"))throw TypeError("fixture dependencies required");
 function read(request,detail){
  try{
   // Capture one synchronous dependency frame, reused by the existing owner/right/geometry gate.
   let principal,now,policy;
   const view=createCustomerViewFixture({baselinePath,
    resolvePrincipal:()=>principal=structuredClone(resolvePrincipal()),clock:()=>now=clock(),
    readPolicy:()=>policy=structuredClone(readPolicy()),readGeometry});
   const result=detail?view.detail(request):view.view(request);
   if(result.status!=="ok")return result;
   // An ok empty event-list only says no released events; it is not observation evidence.
   if(!day(request.day))return unavailable();
   const state=readBaselineObservationFixture(baselinePath);
   if(!state.head||state.head!==policy.baseline_head)return unavailable();
   const area=policy.areas.find(a=>a.id===request.watch_area_id);
   if(!area||area.enabled!==true||area.user_id!==principal.user_id)return unavailable();
   const captures=state.observations.filter(o=>o.captured_at.slice(0,10)===request.day);
   if(!captures.length)return unavailable();
   // Only the exact existing approved source-scope/evidence and time window qualify.
   // Conservative for this fixture: every committed capture on the selected day must qualify.
   if(!captures.every(o=>{
    const rights=policy.rights.find(r=>r.source===o.source&&r.product===o.product&&r.layer===o.layer);
    return rights?.customer_visibility==="approved"&&rights.rights_evidence_ref===o.rights_evidence_ref&&
      rights.valid_from<=o.captured_at&&o.captured_at<=now&&now<rights.valid_until&&area.created_at<=o.captured_at;
   }))return unavailable();
   const observation={status:captures.every(o=>o.baseline)?"baseline_only":"comparable_snapshot_observed",
    whole_day_verified:false};
   // The existing authorized view/detail is the only event projection.
   // No internal receipt metadata, counts, IDs, additional events, or alert authority.
   return {...result,observation};
  }catch{return unavailable();}
 }
 return Object.freeze({view:request=>read(request,false),detail:request=>read(request,true)});
}
