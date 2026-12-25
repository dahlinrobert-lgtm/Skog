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
import { createCustomerViewFixture,fixtureViewRecordHash,fixtureViewAreaRevision } from "./customer-view-parity-fixture.mjs";

export const PREVIEW="pm021-customer-view-preview.html";
const digest=v=>createHash("sha256").update(v).digest("hex");
const cspHash=v=>createHash("sha256").update(v).digest("base64");
const date=d=>"2026-01-"+String(d).padStart(2,"0")+"T10:00:00Z";
const point=(x,y)=>({type:"Point",coordinates:[x,y]});
const rect=(x,y,X,Y)=>({type:"Polygon",coordinates:[[[x,y],[X,y],[X,Y],[x,Y],[x,y]]]});
const payload=(geometry,revision_label)=>({geometry,revision_label});

export function buildData(){
 const dir=mkdtempSync(join(tmpdir(),"skog-pm021-preview-"));
 try{
  const path=join(dir,"baseline.sqlite");createBaselineFixture(path);
  const source="synthetic:harvest-notifications",product="synthetic-harvest",layer="fixture",evidence="fixture-only:no-real-rights";
  const p1={A:payload(point(20,64),"a1"),B:payload(point(21,64),"b1")};
  const p2={A:payload(point(20.01,64),"a2"),B:payload(point(21.01,64),"b2"),C:payload(rect(20.02,64,20.03,64.01),"c2")};
  const p3={...p2,A:payload(point(21.02,64),"a3")};
  const sets=[p1,p2,p3];
  let head=null;
  for(let i=0;i<sets.length;i++){
   const n=i+1,time=date(n),records=Object.entries(sets[i]).map(([source_id,p])=>({
    source_id,content_hash:fixtureViewRecordHash(p),source_event_at:null,source_published_at:null}));
   const r=mapWorkerScanToSnapshotEnvelope({
    pollRun:{id:"run-"+n,source,status:"success",fetched_count:records.length,finished_at:time},
    scanSession:{id:"scan-"+n,source,status:"complete",source_count:records.length,fetched_count:records.length,next_offset:records.length,completed_at:time},
    metadata:{product,layer,endpoint:"https://fixture.invalid/never-called",query_definition:"fixture scope",coverage_key:"fixture-area-v1",
     schema_version:"1",identity_version:"fixture-v1",customer_visibility:"approved",rights_evidence_ref:evidence}
   });
   assert.equal(r.valid,true);
   const committed=commitBaselineFixture(path,{expectedHead:head,envelope:r.envelope,records,
    pin:{count:records.length,records_sha256:fixtureRecordDigest(records)}});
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
  const api=createCustomerViewFixture({baselinePath:path,resolvePrincipal:()=>({user_id:"synthetic-owner",authenticated:true}),clock:()=>date(4),
   readPolicy:()=>({baseline_head:head,areas,rights:[{source,product,layer,customer_visibility:"approved",rights_evidence_ref:evidence,valid_from:date(1),valid_until:date(10)}]}),
   readGeometry:()=>({baseline_head:head,areas:areas.map((a,i)=>({area_id:a.id,revision:a.revision,shape:areaSpecs[i][2]})),
    events:state.events.map(e=>({event_id:e.event_id,snapshot_id:e.snapshot_id,run_id:e.run_id,source_id:e.source_id,
     payload:structuredClone((e.detected_at===date(2)?p2:p3)[e.source_id])}))})});
  const days=[1,2,3].map(d=>date(d).slice(0,10));
  const responses=[];
  for(const [areaId] of areaSpecs)for(const day of days){
   const q={watch_area_id:areaId,day},view=api.view(q);assert.equal(view.status,"ok");
   const details=view.feed.map((e,i)=>{
    const detail=api.detail({...q,event_id:e.event_id});
    assert.deepEqual(detail,{status:"ok",event:e,feature:view.map.features[i]});return detail;
   });
   responses.push({q,view,details});
  }
  return {areas:areaSpecs.map(([id,label])=>({id,label})),days,responses};
 }finally{rmSync(dir,{recursive:true,force:true});}
}
// Narrow JSON-data equality adapter for the browser bundle. No Node builtins.
// The embedded response contract contains only plain JSON objects/arrays/values.
export function jsonSame(a,b){
 if(Object.is(a,b))return true;
 if(a===null||b===null||typeof a!=="object"||typeof b!=="object"||
  Object.getPrototypeOf(a)!==Object.getPrototypeOf(b)||Array.isArray(a)!==Array.isArray(b))return false;
 if(Array.isArray(a)&&a.length!==b.length)return false;
 const ak=Object.keys(a).sort(),bk=Object.keys(b).sort();
 return ak.length===bk.length&&ak.every((key,i)=>key===bk[i]&&jsonSame(a[key],b[key]));
}
export function browserSelectionSource(source){
 const imp='import { isDeepStrictEqual as same } from "node:util";';
 const exp="export function createCustomerViewSelectionFixture(";
 assert.equal(source.split(imp).length,2,"selection import drift");
 assert.equal(source.split(exp).length,2,"selection export drift");
 const body=source.replace(imp,"const same="+jsonSame.toString()+";").replace(exp,"function createCustomerViewSelectionFixture(");
 assert(!/^\s*(?:import|export)\s/m.test(body),"unexpected module dependency");
 return body;
}
function browserApp(data){
 const el=id=>document.getElementById(id);
 let revision=0,blocked=false;
 const lookup=q=>data.responses.find(r=>r.q.watch_area_id===q.watch_area_id&&r.q.day===q.day);
 const model=createCustomerViewSelectionFixture({
  view:q=>blocked?{status:"unavailable"}:structuredClone(lookup(q)?.view??{status:"not_found"}),
  detail:q=>blocked?{status:"unavailable"}:structuredClone(lookup(q)?.details.find(d=>d.event.event_id===q.event_id)??{status:"not_found"}),
  readRevision:()=>revision.toString(16).padStart(64,"0")
 });
 const option=(select,value,label)=>{const o=document.createElement("option");o.value=value;o.textContent=label;select.append(o);};
 for(const a of data.areas)option(el("area"),a.id,a.label);
 for(const d of data.days)option(el("day"),d,d);
 el("area").value=data.areas[0].id;el("day").value=data.days[1];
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
   if(!rows.length){const p=document.createElement("p");p.textContent=s.status==="empty"?"Inga händelser i detta syntetiska urval.":s.status==="loading"?"Laddar testurval…":"Testdata visas inte just nu.";parent.append(p);}
  }
  el("status").textContent=s.status==="ready"?"Syntetiskt urval: "+s.feed.length+" händelser.":s.status==="empty"?"Syntetiskt urval: inga händelser.":s.status==="loading"?"Laddar testurval…":"Okänt – testdata otillgängliga.";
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
export function buildPreview(){
 const source=readFileSync(new URL("./pm021-customer-view-selection-fixture.mjs",import.meta.url),"utf8");
 const tokens=readFileSync(new URL("../../assets/css/tokens.css",import.meta.url),"utf8");
 const style="\n"+tokens+"\n"+[
 "*{box-sizing:border-box}body{margin:0;background:var(--skk-canvas);color:var(--skk-ink);font:16px/1.5 system-ui,sans-serif}",
 "header{background:var(--skk-forest-950);color:white;padding:22px max(16px,calc((100% - 1040px)/2))}h1{font-size:clamp(1.5rem,4vw,2.1rem);margin:0}header p{margin:4px 0 0;color:#e7efe8}",
 "main{max-width:1072px;margin:auto;padding:16px}.controls,.card{background:var(--skk-surface);border:1px solid var(--skk-border);border-radius:var(--skk-radius-card);padding:16px;min-width:0}",
 ".controls{display:grid;grid-template-columns:1fr 1fr auto;gap:12px;align-items:end}label{display:block;font-weight:650}select,button{font:inherit;min-height:44px;border:1px solid var(--skk-border);border-radius:8px;padding:8px 12px;color:var(--skk-ink);background:white;max-width:100%}select{width:100%}button{cursor:pointer;text-align:left}button:focus-visible,select:focus-visible{outline:3px solid var(--skk-forest-800);outline-offset:3px}",
 ".panes{display:grid;grid-template-columns:1fr 1.15fr 1fr;gap:12px}h2{font-size:1.15rem;margin:0 0 8px}p{margin:8px 0;overflow-wrap:anywhere}.items{display:grid;gap:8px}.items button{width:100%;overflow-wrap:anywhere}",
 ".schematic{min-height:180px;border-radius:10px;padding:18px;background:repeating-linear-gradient(45deg,#e7efe8,#e7efe8 20px,#f3f6f1 20px,#f3f6f1 40px);display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:14px}.schematic button{min-width:44px;text-align:center;border-radius:50%;font-weight:750}",
 "button[aria-pressed=true]{background:var(--skk-forest-800);color:white;border-color:var(--skk-forest-950)}.detail{margin-top:12px}.muted{color:var(--skk-muted);font-size:.9rem}",
 "@media(max-width:720px){.controls,.panes{grid-template-columns:1fr}.controls button{width:100%}.schematic{min-height:140px}}"
 ].join("\n")+"\n";
 const data=JSON.stringify(buildData()).replace(/</g,"\\u003c");
 const script="\n"+browserSelectionSource(source)+"\nconst ready=("+browserApp.toString()+")("+data+");\n";
 const policy="default-src 'none'; script-src 'sha256-"+cspHash(script)+"'; style-src 'sha256-"+cspHash(style)+"'; connect-src 'none'; base-uri 'none'; form-action 'none'; object-src 'none'";
 return [
  "<!doctype html>",'<html lang="sv">',"<head>",'<meta charset="utf-8">',
  '<meta http-equiv="Content-Security-Policy" content="'+policy+'">',
  '<meta name="viewport" content="width=device-width, initial-scale=1">',
  "<title>Skogssikt – syntetiskt händelseval</title>",
  "<!-- Generated from selection fixture SHA-256 "+digest(source)+"; no production integration. -->",
  "<style>"+style+"</style>","</head>","<body>",
  "<header><h1>Skogssikt</h1><p>Isolerad förhandsvisning · endast syntetiska testdata</p></header>",
  '<main><section class="controls" aria-label="Testurval"><div><label for="area">Bevakningsområde</label><select id="area"></select></div><div><label for="day">Vald upptäcktsdag (UTC)</label><select id="day"></select></div><button id="availability" type="button">Simulera otillgängliga data</button></section>',
  '<p id="status" role="status">Laddar testurval…</p>',
  '<div class="panes"><section class="card"><h2>Flöde</h2><div id="feed" class="items"></div></section><section class="card"><h2>Karta</h2><p class="muted">Schematisk testkarta, inte geografiskt kartunderlag.</p><div id="map" class="schematic"></div></section><section class="card"><h2>Historik</h2><div id="history" class="items"></div></section></div>',
  '<section class="card detail"><h2>Vald händelse</h2><p id="detail" aria-live="polite">Ingen händelse vald.</p></section>',
  '<p class="muted">Välj en händelse i någon av vyerna. Samma testhändelse ska markeras i alla tre. Ingen inloggning, datahämtning eller verklig karttjänst.</p></main>',
  "<script>"+script+"</script>","</body>","</html>",""
 ].join("\n");
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
 if(process.argv.length!==3||!["--stdout","--check"].includes(process.argv[2])){console.error("Use --stdout or --check; no browser launch.");process.exitCode=2;}
 else if(process.argv[2]==="--stdout")process.stdout.write(buildPreview());
 else{assert.equal(readFileSync(new URL("./"+PREVIEW,import.meta.url),"utf8"),buildPreview());console.log("PASS: deterministic preview bytes");}
}
