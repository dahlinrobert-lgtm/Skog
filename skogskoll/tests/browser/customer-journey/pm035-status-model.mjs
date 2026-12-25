// PM035 versioned status candidate derived from the pinned journey model. No hosted SDK or network/storage.
import { createTwoAccountClients } from "../supabase-fixture.mjs";
import { createWatchAreaRepository } from "../../../src/watch-area-repository.mjs";
import { geometryMatchesWatchArea } from "../../../src/geometry-match.mjs";
import { mapWorkerScanToSnapshotEnvelope } from "../../../src/snapshot-envelope-adapter.mjs";
import {searchSyntheticProperties,previewSyntheticProperty,matchSyntheticPropertyPoint} from "./property-fixture.mjs";
import {createInboxFixture} from "./inbox-fixture.mjs";
import { buildFeedEvents } from "../../../src/change-feed-contract.mjs";

export const days=Object.freeze(["2026-01-01","2026-01-02","2026-01-03"]);
export const views=Object.freeze(["watch","overview","map","history","feed","inbox"]);
const metadata={product:"synthetic",endpoint:"https://fixture.invalid/never-called",
  layer:"synthetic",query_definition:"fixture only",coverage_key:"fixture-v1",
  schema_version:"1",identity_version:"1",customer_visibility:"approved",
  rights_evidence_ref:"fixture-only-not-real-rights"};
const source="synthetic:customer-journey";
const row=(source_id,x,y,label,hash)=>({source_id,geometry:{type:"Point",coordinates:[x,y]},label,content_hash:hash});
const before=[row("near-change",0.01,0.01,"Ändrad yta","fixture-old"),
  row("unchanged",0.02,0.02,"Oförändrad yta","fixture-same"),row("absent",0,0,"Tidigare yta","fixture-absent")];
const after=[row("near-change",0.01,0.01,"Ändrad yta","fixture-new"),
  before[1],row("near-new",0.03,0.03,"Ny yta","fixture-first"),row("remote",2,2,"Avlägsen yta","fixture-remote")];
function envelope(day,rows,partial=false){
  const time=day+"T10:00:00Z",n=rows.length,fetched=partial?n-1:n;
  const r=mapWorkerScanToSnapshotEnvelope({
    pollRun:{id:"run-"+day,source,status:partial?"warning":"success",fetched_count:fetched,finished_at:time},
    scanSession:{id:"scan-"+day,source,status:partial?"running":"complete",source_count:n,fetched_count:fetched,next_offset:fetched,completed_at:time},
    metadata});
  if(!r.valid) throw Error("fixture-invalid");
  return r.envelope;
}
const snapshots=[envelope(days[0],before),envelope(days[1],after,true),envelope(days[2],after)];
const identity=Object.freeze({
  A:Object.freeze({id:"fixture-owner",email:"fixture@example.invalid"}),
  B:Object.freeze({id:"fixture-other",email:"fixture-other@example.invalid"})
});
const credentials=key=>({email:identity[key].email,password:"fixture-only-not-a-password"});
const isActive=area=>area?.enabled===true;
const blank=(status,view="watch",day=days[2])=>({status,view,day,account:null,areas:[],selected:null,feed:[],history:[],map:[],detail:null,propertySearch:null,propertyPreview:null,inbox:[],inboxState:null,notificationTarget:null,statusFeedback:null,sessionRevision:null});

// Shared isolated in-memory fixture, with distinct synthetic owners. No production RLS claim.
// wrapRepository is an offline test seam for injected failures, omitted by both HTML candidates.
export function createStatusJourney({wrapRepository=(repo)=>repo}={}){
  const clients=createTwoAccountClients();
  const accounts=new Map(["A","B"].map((key,i)=>{
    const client=clients[i],owner=identity[key].id;
    return [key,{client,owner,repo:wrapRepository(createWatchAreaRepository(client),key),rights:true,
      properties:new Map(),inbox:createInboxFixture(days),rows:[],blocked:false,feedback:null}];
  }));
  let account=null,view="watch",day=days[2],selected=null,detail=null,propertySearch=null,propertyPreview=null,notificationTarget=null,sessionRevision=0,tail=Promise.resolve();
  const active=()=>accounts.get(account);
  function serial(fn){const run=tail.then(fn);tail=run.catch(()=>{});return run;}
  const allowedAreas=(a,areas)=>new Set(a.rights?areas.filter(isActive).map(x=>x.id):[]);
  // No cached row is treated as active after a failed list. Explicit refresh retries.
  async function readAreas(a){
    if(!a.blocked){
      try{a.rows=await a.repo.list(a.owner);}
      catch{a.blocked=true;a.feedback="unknown";}
    }
    if(a.blocked)a.feedback="unknown";
    return a.rows.map(x=>({...x,enabled:a.blocked||typeof x.enabled!=="boolean"?null:x.enabled}));
  }
  async function accountAreas(a){return (await readAreas(a)).map(x=>({...x,id:account+":"+x.id,...(a.properties.has(x.id)?{property:structuredClone(a.properties.get(x.id))}:{})}));}
  function resetRead(a){a.rows=[];a.blocked=false;a.feedback=null;}
  async function snapshot(){
    if(!active() || !(await active().client.auth.getSession()).data.session) return blank("signed-out");
    const a=active(),areas=await accountAreas(a),area=areas.find(x=>x.id===selected);
    const result={...blank("choose-area",view,day),account,areas,selected:area?.id??null,propertySearch:structuredClone(propertySearch),propertyPreview:structuredClone(propertyPreview),inbox:a.inbox.list(allowedAreas(a,areas)),inboxState:a.rights?a.inbox.state():{status:"denied",nextDay:null},notificationTarget,statusFeedback:a.feedback,sessionRevision};
    if(!a.rights)return {...result,status:"denied"};
    if(a.blocked)return {...result,status:"status-unknown",inbox:[]};
    if(view==="inbox")return {...result,status:"inbox"};
    if(!area)return result;
    if(area.enabled===false)return {...result,status:"paused"};
    if(!isActive(area))return {...result,status:"status-unknown"};
    const f=feedFor(area,day);return {...result,status:f.status,feed:f.feed,history:f.feed.map(e=>({...e})),map:f.feed.map(e=>({...e})),detail:f.feed.find(e=>e.eventId===detail)??null};
  }
  function feedFor(area,day){
    const ix=days.indexOf(day);
    const compared=buildFeedEvents({previousSnapshot:ix===0?null:snapshots[0],
      currentSnapshot:snapshots[ix],previousRecords:before,currentRecords:ix===0?before:after});
    if(!compared.eligible)return {status:"unavailable",feed:[]};
    if(compared.baseline)return {status:"baseline",feed:[]};
    const feed=compared.events.flatMap(e=>{
      const record=after.find(r=>r.source_id===e.source_id&&r.content_hash===e.content_hash);
      if(!record)throw Error("fixture-unavailable");
      let relation=null;
      if(area.property){
        if(JSON.stringify(area.geometry)!==JSON.stringify(area.property.geometry))throw Error("fixture-geometry-mismatch");
        const match=matchSyntheticPropertyPoint(record.geometry.coordinates,area.property);
        if(match.status!=="ok")throw Error("fixture-unavailable");
        if(match.relation==="outside")return [];
        relation=match.relation;
      }else if(!geometryMatchesWatchArea(record.geometry,area))return [];
      return [{eventId:"fixture:"+e.snapshot_id+":"+e.source_id,type:e.event_type,
        label:record.label+(relation? " · "+({inside:"inom",boundary:"gränspunkt",nearby:"nära"})[relation]:""),day,coordinates:[...record.geometry.coordinates]}];
    });
    return {status:feed.length?"ready":"empty",feed};
  }
  async function state(){try{return await snapshot();}catch{return blank("unavailable",view,day);}}
  const change=fn=>serial(async()=>{
    notificationTarget=null;if(active())active().feedback=null;
    try{await fn();}catch(err){if(!active()?.blocked)throw err;}
    return state();
  });
  const requireAccount=()=>{if(!active())throw Error("signed-out");return active();};
  const owned=async id=>{const a=requireAccount();const area=(await readAreas(a)).find(x=>account+":"+x.id===id);if(a.blocked||!area)throw Error("unknown-area");return [a,area];};
  async function changeStatus(id,expected,next,expectedSession){
    if(!Number.isSafeInteger(expectedSession)||expectedSession!==sessionRevision)throw Error("stale-session");
    const [a,area]=await owned(id);
    if(!a.rights||typeof expected!=="boolean"||typeof next!=="boolean"||expected===next||area.enabled!==expected)throw Error("stale-status");
    detail=null;
    let confirmed=false;
    try{const receipt=await a.repo.setEnabled(area.id,next,a.owner);confirmed=receipt?.id===area.id&&receipt?.enabled===next;}
    catch{/* Confirm by an owner-scoped read, never optimistic. */}
    const rows=await readAreas(a),observed=rows.find(x=>x.id===area.id);
    a.feedback=a.blocked||typeof observed?.enabled!=="boolean"?"unknown":confirmed&&observed.enabled===next?"changed":"refreshed";
  }
  return Object.freeze({
    state:()=>serial(state),
    login:key=>change(async()=>{
      if(!accounts.has(key))throw Error("unknown-account");sessionRevision++;
      if(active()){await active().client.auth.signOut();resetRead(active());}
      account=null;selected=null;detail=null;propertySearch=null;propertyPreview=null;notificationTarget=null;view="watch";day=days[2];
      const next=accounts.get(key);resetRead(next);await next.client.auth.signInWithPassword(credentials(key));account=key;
    }),
    logout:()=>change(async()=>{sessionRevision++;if(active()){await active().client.auth.signOut();resetRead(active());}account=null;selected=null;detail=null;propertySearch=null;propertyPreview=null;notificationTarget=null;view="watch";day=days[2];}),
    navigate:next=>change(()=>{requireAccount();if(!views.includes(next))throw Error("unknown-view");view=next;}),
    chooseDay:next=>change(()=>{requireAccount();if(!days.includes(next))throw Error("unknown-day");day=next;detail=null;}),
    addArea:(name,kind)=>change(async()=>{
      const a=requireAccount();if(a.blocked)throw Error("unverified-area-list");
      if(typeof name!=="string"||!name.trim()||name.length>60)throw Error("invalid-name");
      const shapes={
        radius:{type:"radius",center:[0,0],radiusM:10000},
        polygon:{type:"polygon",geometry:{type:"Polygon",coordinates:[[[-0.05,-0.05],[0.05,-0.05],[0.05,0.05],[-0.05,0.05],[-0.05,-0.05]]]}},
        distant:{type:"radius",center:[5,5],radiusM:10000}};
      if(!Object.hasOwn(shapes,kind))throw Error("unknown-shape");
      selected=account+":"+(await a.repo.create({name,...shapes[kind]})).id;detail=null;
    }),
    searchProperty:query=>change(()=>{const a=requireAccount();propertyPreview=null;propertySearch=a.rights?searchSyntheticProperties(query):{status:"denied",candidates:[]};}),
    previewProperty:(id,bufferM)=>change(()=>{const a=requireAccount();propertyPreview=null;
      if(a.rights&&propertySearch?.status==="ok"&&propertySearch.candidates.some(x=>x.id===id))propertyPreview=previewSyntheticProperty(id,bufferM);
    }),
    confirmProperty:(id,bufferM)=>change(async()=>{const a=requireAccount();if(a.blocked)throw Error("unverified-area-list");const preview=propertyPreview;
      propertyPreview=null;propertySearch=null;
      if(!a.rights||!preview||preview.id!==id||preview.bufferM!==bufferM){propertySearch={status:"invalid_confirmation",candidates:[]};return;}
      const area=await a.repo.create({name:preview.municipality+" "+preview.designation,type:"polygon",geometry:structuredClone(preview.geometry)});
      a.properties.set(area.id,structuredClone(preview));selected=account+":"+area.id;detail=null;
    }),
    select:id=>change(async()=>{await owned(id);selected=id;detail=null;}),
    rename:(id,name)=>change(async()=>{const [a,area]=await owned(id);
      if(typeof name!=="string"||!name.trim()||name.length>60)throw Error("invalid-name");
      const {enabled,...ordinary}=area;await a.repo.update(area.id,{...ordinary,name});}),
    setEnabled:(id,expected,next,expectedSession)=>change(()=>changeStatus(id,expected,next,expectedSession)),
    refreshAreas:()=>change(async()=>{const a=requireAccount();detail=null;a.blocked=false;a.feedback="refreshed";await readAreas(a);}),
    remove:id=>change(async()=>{const [a,area]=await owned(id);await a.repo.remove(area.id);a.properties.delete(area.id);if(selected===id)selected=null;detail=null;}),
    processInboxDay:next=>change(async()=>{
      const a=requireAccount();if(!a.rights)return;
      const areas=await accountAreas(a),allowed=allowedAreas(a,areas);
      if(a.blocked)throw Error("unverified-area-list");
      if(!days.includes(next)||next!==a.inbox.state().nextDay){a.inbox.advance(next,false,[]);return;}
      if(next===days[1]){a.inbox.advance(next,false,[]);return;}
      const inputs=areas.filter(x=>allowed.has(x.id)).map(x=>{const f=feedFor(x,next);if(f.status==="unavailable")throw Error("unverified snapshot");return {areaId:x.id,events:f.feed};});
      a.inbox.advance(next,true,inputs);
    }),
    markNotificationRead:id=>change(async()=>{const a=requireAccount();const areas=await accountAreas(a);a.inbox.markRead(id,allowedAreas(a,areas));}),
    selectNotification:id=>change(async()=>{const a=requireAccount(),areas=await accountAreas(a);const r=a.inbox.list(allowedAreas(a,areas)).find(x=>x.id===id);
      if(!r)throw Error("unknown notification");
      const f=feedFor(areas.find(x=>x.id===r.areaId),r.day);
      if(!f.feed.some(e=>e.eventId===r.eventId))throw Error("notification no longer visible");
      selected=r.areaId;day=r.day;view="overview";detail=null;notificationTarget=r.eventId;
    }),
    openDetail:id=>change(async()=>{const s=await snapshot();detail=s.feed.some(e=>e.eventId===id)?id:null;}),
    revoke:()=>change(()=>{requireAccount().rights=false;detail=null;propertySearch=null;propertyPreview=null;})
  });
}
