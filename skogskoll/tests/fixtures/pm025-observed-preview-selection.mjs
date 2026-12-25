// Explicitly test-only. Observation metadata stays outside the existing strict selection contract.
export function createObservedPreviewSelection({view,detail,readRevision,makeSelection}){
 if(![view,detail,readRevision,makeSelection].every(f=>typeof f==="function"))throw TypeError("fixture dependencies required");
 const unavailable=()=>({status:"unavailable"});
 const sameScope=(a,b)=>a?.watch_area_id===b?.watch_area_id&&a?.day===b?.day;
 const validObservation=o=>o!==null&&typeof o==="object"&&!Array.isArray(o)&&
  Object.getPrototypeOf(o)===Object.prototype&&Object.keys(o).sort().join(",")==="status,whole_day_verified"&&
  ["baseline_only","comparable_snapshot_observed"].includes(o.status)&&o.whole_day_verified===false;
 let epoch=0,candidate=null,accepted=null;
 const model=makeSelection({readRevision,
  async view(q){
   const ticket=epoch,raw=await view(q);
   if(ticket!==epoch||raw?.status!=="ok")return unavailable();
   const {observation,...projection}=raw;
   if(!validObservation(observation)||!Array.isArray(projection.feed)||
    (observation.status==="baseline_only"&&projection.feed.length!==0))return unavailable();
   candidate={ticket,scope:structuredClone(q),observation:structuredClone(observation)};
   // Only the original exact projection is passed to the existing coordinator.
   return projection;
  },
  async detail(q){
   const tag=accepted;
   if(!tag||!sameScope(tag.scope,q))return unavailable();
   const raw=await detail(q);
   if(accepted!==tag||tag.ticket!==epoch||raw?.status!=="ok")return unavailable();
   const {observation,...projection}=raw;
   if(!validObservation(observation)||observation.status!==tag.observation.status)return unavailable();
   return projection;
  }
 });
 function snapshot(){
  const s=model.snapshot();
  if(s.status==="ready"||s.status==="empty"){
   if(accepted?.ticket===epoch&&sameScope(accepted.scope,s.scope))
    return {...s,observation:structuredClone(accepted.observation)};
   // A narrow interval before the observation is adopted must never expose unqualified rows.
   return {...s,status:"loading",feed:[],history:[],map:{type:"FeatureCollection",features:[]},
    selectedEventId:null,selection:{feed:null,history:null,map:null},detail:null,detailStatus:"idle",observation:null};
  }
  if(s.status==="blocked"||s.status==="idle"){accepted=null;candidate=null;}
  return {...s,observation:null};
 }
 async function changeScope(q){
  const ticket=++epoch;accepted=null;candidate=null;
  const r=await model.changeScope(q);
  if(ticket!==epoch||r.status==="superseded")return {status:"superseded"};
  const s=model.snapshot();
  if((s.status==="ready"||s.status==="empty")&&candidate?.ticket===ticket&&sameScope(candidate.scope,s.scope))
   accepted=candidate;
  candidate=null;
  return {status:r.status,state:snapshot()};
 }
 async function selectEvent(q){
  if(!accepted||snapshot().observation===null)return {status:"not_ready"};
  const r=await model.selectEvent(q);
  return r.status==="superseded"?r:{status:r.status,state:snapshot()};
 }
 return Object.freeze({changeScope,selectEvent,snapshot,invalidate(){epoch++;candidate=null;accepted=null;model.invalidate();}});
}
