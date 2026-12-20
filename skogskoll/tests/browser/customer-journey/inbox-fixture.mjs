// In-memory, synthetic inbox. No clock timers, real delivery, DB or network.
// One fixed chronological rehearsal per account; receipt keys are area + event.
export function createInboxFixture(days){
  let processed=-1,baselines=new Set(),receipts=new Map(),status="idle";
  const list=allowed=>[...receipts.values()].filter(r=>allowed.has(r.areaId)).map(r=>structuredClone(r));
  function advance(day,complete,areas){
    const i=days.indexOf(day);
    if(i<0||i>processed+1){status="invalid";return;}
    if(i<=processed){status="already_processed";return;}
    if(!complete){processed=i;status="partial";return;}
    const next=new Set(baselines),pending=new Map(receipts);
    let count=0;
    for(const a of areas){
      if(!a||typeof a.areaId!=="string"||!Array.isArray(a.events))throw Error("unverified inbox input");
      if(!next.has(a.areaId)){next.add(a.areaId);continue;}
      for(const e of a.events){
        if(!e||e.day!==day||typeof e.eventId!=="string"||typeof e.label!=="string")throw Error("unverified inbox event");
        const id=JSON.stringify([a.areaId,e.eventId]);
        if(pending.has(id)){
          const old=pending.get(id);
          if(old.day!==day||old.label!==e.label||old.type!==e.type)throw Error("conflicting receipt");
          continue;
        }
        pending.set(id,{id,areaId:a.areaId,eventId:e.eventId,day,label:e.label,type:e.type,read:false});count++;
      }
    }
    baselines=next;receipts=pending;processed=i;status=count?"new":"complete";
  }
  function markRead(id,allowed){
    const r=receipts.get(id);
    if(!r||!allowed.has(r.areaId))return false;
    receipts.set(id,{...r,read:true});return true;
  }
  return Object.freeze({advance,list,markRead,state:()=>({status,nextDay:days[processed+1]??null})});
}
