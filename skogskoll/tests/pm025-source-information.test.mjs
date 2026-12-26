import test from "node:test";
import assert from "node:assert/strict";
import { projectSourceInformation, renderSourceInformation } from "./fixtures/pm025-source-information.mjs";

const base = () => ({
  mode:"synthetic", source_key:"skogsstyrelsen.harvest_notifications",
  dataset_id:"fixture.harvest", dataset_name:"Fiktiv avverkningsprodukt",
  producer:"Fiktiv producent", distributor:"Fiktiv distributör", processing:"Fiktivt urval",
  rights:{assessment:"documented",licence:"CC0 (syntetiskt prov)",
    licence_url:"https://example.invalid/licence/cc0",licence_scope:"Fiktivt exakt lager",
    reviewed_on:"2026-01-03",attribution_status:"recommended",attribution_text:"Fiktiv källangivelse",
    customer_display_status:"pending_product_layer_check"},
  observation:{source_date:"2026-01-02",scope:"Fiktivt område A",latest_attempt_status:"complete",
    latest_attempt_at:"2026-01-03T08:00:00Z",last_complete_at:"2026-01-03T08:00:00Z"},
  as_of:"2026-01-03T12:00:00Z",freshness_limit_hours:24
});
const project = x => projectSourceInformation(x);
const rows = model => Object.fromEntries(model.rows);
const forbidden = mut => { const x=base();mut(x);assert.throws(()=>project(x),{name:"TypeError"}); };
function source(x,source_key,dataset_id){x.source_key=source_key;x.dataset_id=dataset_id;return x;}
function unknownRights(x){Object.assign(x.rights,{assessment:"unknown",licence:null,licence_url:null,
  licence_scope:null,reviewed_on:null,attribution_status:"pending_dataset_review",
  attribution_text:"Fiktiv preliminär kredit",customer_display_status:"unknown"});return x;}
function mockContainer(){
  const d={createElement(tag){return {tag,textContent:"",children:[],
    set innerHTML(_){assert.fail("unsafe innerHTML");},
    set href(_){assert.fail("unexpected URL binding");},
    append(...children){this.children.push(...children);},
    replaceChildren(...children){this.children=children;}};}};
  return Object.assign(d.createElement("main"),{ownerDocument:d});
}
const texts = n => [n.textContent,...n.children.flatMap(texts)].filter(Boolean);
test("complete observation: source date, review date and UTC observation are distinct",()=>{
  const m=project(base()),v=rows(m);
  assert.equal(v["Källans eget datum"],"2026-01-02");
  assert.equal(v["Rättighetskontroll (prov)"],"2026-01-03");
  assert.equal(v["Senaste kompletta observation (UTC)"],"2026-01-03T08:00:00Z");
  assert.equal(v["Geografiskt scope (prov)"],"Fiktivt område A");
  assert.equal(m.freshness,"within_fixture_limit");assert.equal(m.ageHours,4);
  assert.equal(m.customerDisplayAuthorized,false);assert.equal(m.fixture,true);
});
test("partial attempt never advances complete observation",()=>{
  const x=base();Object.assign(x.observation,{latest_attempt_status:"partial",latest_attempt_at:"2026-01-03T11:00:00Z"});
  const m=project(x);assert.equal(rows(m)["Senaste försök"],"Ofullständig");
  assert.equal(rows(m)["Senaste kompletta observation (UTC)"],"2026-01-03T08:00:00Z");
  assert.equal(m.ageHours,4);
});
test("failed attempt retains a stale complete observation",()=>{
  const x=base();Object.assign(x.observation,{latest_attempt_status:"failed",latest_attempt_at:"2026-01-03T11:00:00Z",last_complete_at:"2026-01-01T08:00:00Z"});
  const m=project(x);assert.equal(rows(m)["Senaste försök"],"Misslyckad");
  assert.equal(m.ageHours,52);assert.equal(m.freshness,"over_fixture_limit");
});
test("partial first observation is not complete and does not imply no change",()=>{
  const x=base();x.observation.latest_attempt_status="partial";x.observation.last_complete_at=null;
  const m=project(x);assert.equal(m.ageHours,null);assert.equal(m.freshness,"unknown");
  assert.equal(rows(m)["Senaste kompletta observation (UTC)"],"Okänt");
});
test("unknown source date and no observed attempt remain unknown",()=>{
  const x=unknownRights(source(base(),"naturvardsverket.protected_areas","fixture.protected"));
  Object.assign(x.observation,{source_date:null,latest_attempt_status:"unknown",latest_attempt_at:null,last_complete_at:null});
  const m=project(x),v=rows(m);
  assert.equal(v["Licens (prov)"],"Okänt");assert.equal(v["Källangivelse (prov)"],"Okänt");
  assert.equal(v["Senaste försök"],"Okänt");assert.equal(v["Källans eget datum"],"Okänt");
  assert.equal(m.freshness,"unknown");assert.equal(m.customerDisplayAuthorized,false);
});
test("recommended credit vs required credit are separately displayed",()=>{
  const x=source(base(),"lansstyrelsen.actions_in_water","fixture.water");
  x.rights.attribution_status="required";x.rights.licence="Fiktivt återanvändningsvillkor";
  assert.equal(rows(project(x)).Attribution,"Krävs i provet");
  assert.equal(rows(project(base())).Attribution,"Rekommenderas i provet");
});
test("not-required credit can still be voluntarily shown",()=>{
  const x=base();x.rights.attribution_status="not_required";
  assert.equal(rows(project(x)).Attribution,"Krävs inte i provet");
  assert.equal(rows(project(x))["Källangivelse (prov)"],"Fiktiv källangivelse");
});
test("conditional licence does not imply released or approved",()=>{
  const x=source(base(),"skogsstyrelsen.volume.omdrev3","fixture.volume");
  x.rights.assessment="conditional";x.rights.customer_display_status="conditional";
  assert.equal(rows(project(x)).Rättighetsbedömning,"Villkorad i provet");
  assert.equal(project(x).customerDisplayAuthorized,false);
});
test("download product and direct product stay separate",()=>{
  const a=source(base(),"lantmateriet.fastighetsindelning_nedladdning_vector","fixture.property-download");
  a.rights.licence="CC BY 4.0 (syntetiskt prov)";a.rights.attribution_status="required";
  a.rights.customer_display_status="approved";
  const b=unknownRights(source(base(),"lantmateriet.fastighetsindelning_direkt","fixture.property-direct"));
  b.rights.customer_display_status="pending_written_or_ordered_scope";
  assert.equal(rows(project(a))["Kundvisningsstatus (prov)"],"Simulerat godkänd");
  assert.equal(rows(project(b))["Kundvisningsstatus (prov)"],"Separat prövning återstår");
  assert.equal(project(a).customerDisplayAuthorized,false);assert.equal(project(b).customerDisplayAuthorized,false);
  b.dataset_id=a.dataset_id;assert.throws(()=>project(b),TypeError);
});
test("complete time must equal attempt time; partial/failed cannot advance it",()=>{
  forbidden(x=>x.observation.last_complete_at="2026-01-03T07:00:00Z");
  forbidden(x=>x.observation.latest_attempt_status="partial");
  forbidden(x=>x.observation.latest_attempt_status="failed");
  forbidden(x=>x.observation.last_complete_at=null);
});
test("date and timestamp validity, future observations and review dates rejected",()=>{
  for(const time of ["2026-02-30T12:00:00Z","2026-01-03T13:00:00Z","2026-01-03T08:00:00+00:00","2026-01-03T08:00:00.001Z"])
    forbidden(x=>{x.observation.latest_attempt_at=time;x.observation.last_complete_at=time;});
  forbidden(x=>x.rights.reviewed_on="2026-01-04");
  forbidden(x=>x.observation.source_date="2026-02-30");
  forbidden(x=>x.observation.source_date="2026-01-04");
});
test("unknown attempt cannot carry a timestamp or silently erase prior complete",()=>{
  forbidden(x=>x.observation.latest_attempt_status="unknown");
  const x=base();x.observation.latest_attempt_status="unknown";x.observation.latest_attempt_at=null;
  assert.equal(rows(project(x))["Senaste kompletta observation (UTC)"],"2026-01-03T08:00:00Z");
});
test("freshness equality is in range, fractional/excessive thresholds rejected",()=>{
  const x=base();x.freshness_limit_hours=4;
  assert.equal(project(x).freshness,"within_fixture_limit");
  x.as_of="2026-01-03T12:00:01Z";assert.equal(project(x).freshness,"over_fixture_limit");
  for(const n of [0,721,1.5,NaN,"4"]) forbidden(x=>x.freshness_limit_hours=n);
});
test("closed input, exact IDs, hostile object shapes, no live mode",()=>{
  for(const mut of [x=>x.mode="live",x=>x.source_key="__proto__",x=>x.source_key={toString(){assert.fail("coercion");}},
    x=>x.dataset_id="fixture.property-direct",x=>x.payload={},
    x=>x.rights.secret="private",x=>delete x.observation.scope,x=>x.observation.scope="\n",
    x=>x.dataset_name="x".repeat(241),x=>Object.defineProperty(x,"producer",{get(){assert.fail("getter");}})])
    forbidden(mut);
});
test("ambiguous or contradictory rights records rejected",()=>{
  for(const mut of [x=>x.rights.assessment="unknown",x=>x.rights.attribution_text=null,
    x=>x.rights.reviewed_on=null,x=>x.rights.licence_scope=null,
    x=>{x.rights.customer_display_status="approved";x.rights.assessment="conditional";},
    x=>{x.rights.customer_display_status="approved";x.rights.attribution_status="pending_dataset_review";},
    x=>{x.rights.customer_display_status="approved";x.rights.licence_url=null;}]) forbidden(mut);
});
test("no active, arbitrary, credentialed or query-bearing URL is accepted",()=>{
  for(const url of ["https://real.example/licence/cc0","javascript:alert(1)","https://user@example.invalid/licence/cc0",
    "https://example.invalid/licence/cc0?secret=x","https://example.invalid/licence/cc0#x"])
    forbidden(x=>x.rights.licence_url=url);
});
test("strict projection does not mutate input and freezes output",()=>{
  const x=base(),before=structuredClone(x),m=project(x);
  assert.deepEqual(x,before);assert.ok(Object.isFrozen(m));assert.ok(Object.isFrozen(m.rows[0]));
  assert.deepEqual(Object.keys(m),["fixture","customerDisplayAuthorized","freshness","ageHours","title","rows"]);
});
test("DOM renders only plain text, semantic heading and definition list",()=>{
  const c=mockContainer(),x=base();x.dataset_name="<img src=x onerror=alert(1)>";
  assert.equal(renderSourceInformation(c,x),true);
  assert.deepEqual(c.children[0].children.map(n=>n.tag),["h2","p","dl"]);
  const t=texts(c);assert.ok(t.includes(x.dataset_name));
  assert.ok(t.includes("Syntetisk testdata – ingen verklig kundvisning godkänd."));
  assert.ok(t.includes("https://example.invalid/licence/cc0"));
  assert.equal(c.children[0].children[2].children.length,42);
});
test("DOM rejects invalid record and clears old source information before returning",()=>{
  const c=mockContainer();renderSourceInformation(c,base());
  const x=base();x.mode="live";assert.equal(renderSourceInformation(c,x),false);
  assert.deepEqual(texts(c),["Ogiltigt provunderlag – ingen källinformation visas."]);
});
