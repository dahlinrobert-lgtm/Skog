// Deterministic, network-free preview builder. No production/browser execution.
// Real existing synthetic customer-view fixture produces all embedded responses.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdtempSync, rmSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { mapWorkerScanToSnapshotEnvelope } from "../../src/snapshot-envelope-adapter.mjs";
import { createBaselineFixture,commitBaselineFixture,readBaselineFixture,fixtureRecordDigest } from "./durable-baseline-fixture.mjs";
import { createObservedDayViewFixture } from "./pm025-observed-day-view-fixture.mjs";
import { createCustomerViewFixture,fixtureViewRecordHash,fixtureViewAreaRevision } from "./customer-view-parity-fixture.mjs";

export const PREVIEW="pm025-observed-day-preview.html";
const digest=v=>createHash("sha256").update(v).digest("hex");
const cspHash=v=>createHash("sha256").update(v).digest("base64");
const date=d=>"2026-01-"+String(d).padStart(2,"0")+"T10:00:00Z";
const point=(x,y)=>({type:"Point",coordinates:[x,y]});
const rect=(x,y,X,Y)=>({type:"Polygon",coordinates:[[[x,y],[X,y],[X,Y],[x,Y],[x,y]]]});
const payload=(geometry,revision_label)=>({geometry,revision_label});

export function buildObservedData(){
 const dir=mkdtempSync(join(tmpdir(),"skog-pm025-preview-"));
 try{
  const path=join(dir,"baseline.sqlite");createBaselineFixture(path);
  const source="synthetic:harvest-notifications",product="synthetic-harvest",layer="fixture",evidence="fixture-only:no-real-rights";
  const p1={A:payload(point(20,64),"a1"),B:payload(point(21,64),"b1")};
  const p2={A:payload(point(20.01,64),"a2"),B:payload(point(21.01,64),"b2"),C:payload(rect(20.02,64,20.03,64.01),"c2")};
  const sets=[p1,p2,p2,p2];
  let head=null;
  for(let i=0;i<sets.length;i++){
   const n=i+1,time=date(n),records=Object.entries(sets[i]).map(([source_id,p])=>({
    source_id,content_hash:fixtureViewRecordHash(p),source_event_at:null,source_published_at:null}));
   const partial=n===2,k=partial?records.length-1:records.length;
   const r=mapWorkerScanToSnapshotEnvelope({
    pollRun:{id:"run-"+n,source,status:partial?"warning":"success",fetched_count:k,finished_at:time},
    scanSession:{id:"scan-"+n,source,status:partial?"running":"complete",source_count:records.length,fetched_count:k,next_offset:k,completed_at:time},
    metadata:{product,layer,endpoint:"https://fixture.invalid/never-called",query_definition:"fixture scope",coverage_key:"fixture-area-v1",
     schema_version:"1",identity_version:"fixture-v1",customer_visibility:"approved",rights_evidence_ref:evidence}
   });
   assert.equal(r.valid,true);
   const candidate={expectedHead:head,envelope:r.envelope,records,pin:{count:records.length,records_sha256:fixtureRecordDigest(records)}};
   if(partial){
    const before=readBaselineFixture(path);assert.equal(r.envelope.status,"partial");
    assert.throws(()=>commitBaselineFixture(path,candidate),/incomplete/);assert.deepEqual(readBaselineFixture(path),before);continue;
   }
   const committed=commitBaselineFixture(path,candidate);
   if(i===0)assert.deepEqual(committed.events,[]);
   head=committed.head;
  }
  const state=readBaselineFixture(path);
  const areaSpecs=[["area-a","Område A",{type:"polygon",geometry:rect(19.9,63.9,20.1,64.1)}],
   ["area-b","Område B",{type:"polygon",geometry:rect(20.9,63.9,21.1,64.1)}]];
  const areas=areaSpecs.map(([id,,shape])=>{
   const a={id,user_id:"synthetic-owner",enabled:true,created_at:date(1)};
   return {...a,revision:fixtureViewAreaRevision(a,shape)};
  });
  const dependencies={baselinePath:path,resolvePrincipal:()=>({user_id:"synthetic-owner",authenticated:true}),clock:()=>date(6),
   readPolicy:()=>({baseline_head:head,areas,rights:[{source,product,layer,customer_visibility:"approved",rights_evidence_ref:evidence,valid_from:date(1),valid_until:date(10)}]}),
   readGeometry:()=>({baseline_head:head,areas:areas.map((a,i)=>({area_id:a.id,revision:a.revision,shape:areaSpecs[i][2]})),
    events:state.events.map(e=>({event_id:e.event_id,snapshot_id:e.snapshot_id,run_id:e.run_id,source_id:e.source_id,
     payload:structuredClone(p2[e.source_id])}))})};
  const api=createObservedDayViewFixture(dependencies),legacy=createCustomerViewFixture(dependencies);
  const days=[1,2,3,4,5].map(d=>date(d).slice(0,10));
  const responses=[];
  for(const [areaId] of areaSpecs)for(const day of days){
   const q={watch_area_id:areaId,day},view=api.view(q);
   if(view.status!=="ok"){assert.deepEqual(view,{status:"unavailable"});responses.push({q,view,details:[]});continue;}
   const {observation,...projection}=view;assert.deepEqual(projection,legacy.view(q));assert.equal(observation.whole_day_verified,false);
   const details=view.feed.map((e,i)=>{
    const detail=api.detail({...q,event_id:e.event_id});
    assert.deepEqual(detail,{...legacy.detail({...q,event_id:e.event_id}),observation});
    assert.deepEqual(detail,{status:"ok",event:e,feature:view.map.features[i],observation});return detail;
   });
   responses.push({q,view,details});
  }
  return {areas:areaSpecs.map(([id,label])=>({id,label})),days,responses};
 }finally{rmSync(dir,{recursive:true,force:true});}
}
import { browserSelectionSource, buildPreview as buildPriorPreview } from "./pm021-customer-view-preview-build.mjs";
function browserApp(data){
 const el=id=>document.getElementById(id);
 let revision=0,blocked=false;
 const lookup=q=>data.responses.find(r=>r.q.watch_area_id===q.watch_area_id&&r.q.day===q.day);
 const model=createObservedPreviewSelection({
  makeSelection:createCustomerViewSelectionFixture,
  view:q=>blocked?{status:"unavailable"}:structuredClone(lookup(q)?.view??{status:"not_found"}),
  detail:q=>blocked?{status:"unavailable"}:structuredClone(lookup(q)?.details.find(d=>d.event.event_id===q.event_id)??{status:"not_found"}),
  readRevision:()=>revision.toString(16).padStart(64,"0")
 });
 const option=(select,value,label)=>{const o=document.createElement("option");o.value=value;o.textContent=label;select.append(o);};
 for(const a of data.areas)option(el("area"),a.id,a.label);
 for(const d of data.days)option(el("day"),d,d);
 el("area").value=data.areas[0].id;el("day").value=data.days[2];
 function name(e){return e.event_type==="first_seen"?"Första observation":e.event_type==="changed"?"Ändrad observation":"Syntetisk observation";}
 function render(){
  const s=model.snapshot(),focus=document.activeElement?.dataset;
  const buttons=[];
  const describe=(e,i)=>String(i+1)+" · "+name(e);
  for(const origin of ["feed","map","history"]){
   const parent=el(origin);
   parent.replaceChildren();
   const rows=origin==="map"?s.map.features.map(f=>s.feed.find(e=>e.event_id===f.id)):s[origin];
   for(const [i,e] of rows.entries()){
    const b=document.createElement("button");b.type="button";b.dataset.origin=origin;b.dataset.eventId=e.event_id;
    b.setAttribute("aria-pressed",String(s.selection[origin]===e.event_id));
    b.textContent=origin==="map"?String(i+1):describe(e,i);
    b.setAttribute("aria-label",describe(e,i)+" · "+e.detected_at.slice(0,10));
    b.addEventListener("click",async()=>{const p=model.selectEvent({origin,event_id:e.event_id});render();await p;render();});
    parent.append(b);buttons.push(b);
   }
   if(!rows.length){const p=document.createElement("p");p.textContent=s.observation?.status==="baseline_only"?"Första baslinjen – inga historiska händelser.":s.status==="empty"?"Inga registrerade testhändelser i urvalet.":s.status==="loading"?"Laddar testurval…":"Testdata visas inte just nu.";parent.append(p);}
  }
  el("status").textContent=s.status==="loading"?"Laddar testurval…":!s.observation?"Okänt – ingen verifierad observation för vald dag.":s.observation.status==="baseline_only"?"Första baslinjen – inga historiska händelser.":s.feed.length?"Jämförbar observation – "+s.feed.length+(s.feed.length===1?" registrerad testhändelse.":" registrerade testhändelser."):"Jämförbar observation – inga registrerade testhändelser i urvalet.";
  el("coverage").textContent="Hela dygnets täckning är inte verifierad.";
  el("detail").textContent=s.detail?name(s.detail.event)+" · "+s.detail.event.detected_at.slice(0,10)+" · "+data.areas.find(a=>a.id===s.detail.event.watch_area_id).label+" · Test-ID "+s.detail.event.event_id.slice(0,12):s.detailStatus==="loading"?"Laddar testdetalj…":"Ingen händelse vald.";
  el("availability").textContent=blocked?"Återställ syntetiskt testläge":"Simulera otillgängliga data";
  if(focus?.origin&&focus?.eventId)buttons.find(b=>b.dataset.origin===focus.origin&&b.dataset.eventId===focus.eventId)?.focus();
 }
 async function load(){
  const p=model.changeScope({watch_area_id:el("area").value,day:el("day").value});render();await p;render();
 }
 el("area").addEventListener("change",load);el("day").addEventListener("change",load);
 el("availability").addEventListener("click",async()=>{blocked=!blocked;revision++;model.invalidate();await load();});
 return load();
}
export function buildObservedPreview(){
 const source=readFileSync(new URL("./pm021-customer-view-selection-fixture.mjs",import.meta.url),"utf8");
 const wrapper=readFileSync(new URL("./pm025-observed-preview-selection.mjs",import.meta.url),"utf8");
 const exp="export function createObservedPreviewSelection(";
 assert.equal(wrapper.split(exp).length,2);
 const browserWrapper=wrapper.replace(exp,"function createObservedPreviewSelection(");
 assert(!/^\s*(?:import|export)\s/m.test(browserWrapper));
 const data=JSON.stringify(buildObservedData()).replace(/</g,"\\u003c");
 const script="\n"+browserSelectionSource(source)+"\n"+browserWrapper+"\nconst ready=("+browserApp.toString()+")("+data+");\n";
 const prior=buildPriorPreview(),oldScript=prior.match(/<script>([\s\S]*?)<\/script>/)[1];
 const replace=(html,from,to)=>{assert.equal(html.split(from).length,2,"preview template drift");return html.replace(from,()=>to);};
 let html=replace(prior,oldScript,script);
 html=replace(html,"script-src 'sha256-"+cspHash(oldScript)+"'","script-src 'sha256-"+cspHash(script)+"'");
 html=replace(html,"Skogssikt – syntetiskt händelseval","Skogssikt – syntetisk observationsstatus");
 html=replace(html,"; no production integration. -->","; observation adapter SHA-256 "+digest(wrapper)+"; no production integration. -->");
 html=replace(html,"Isolerad förhandsvisning · endast syntetiska testdata","Isolerad observationsvy · endast syntetiska testdata");
 html=replace(html,"Vald upptäcktsdag (UTC)","Vald observationsdag (UTC)");
 html=replace(html,'<p id="status" role="status">Laddar testurval…</p>','<p id="status" role="status">Laddar testurval…</p><p id="coverage" class="muted">Hela dygnets täckning är inte verifierad.</p>');
 return html;
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
 if(process.argv.length!==3||!["--stdout","--check"].includes(process.argv[2])){console.error("Use --stdout or --check; no browser launch.");process.exitCode=2;}
 else if(process.argv[2]==="--stdout")process.stdout.write(buildObservedPreview());
 else{assert.equal(readFileSync(new URL("./"+PREVIEW,import.meta.url),"utf8"),buildObservedPreview());console.log("PASS: deterministic preview bytes");}
}
