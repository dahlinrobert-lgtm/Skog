// Historical opt-in diagnostic for #2267 main. Not a post-fix acceptance test.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { runInNewContext } from "node:vm";

if (process.argv.length !== 3 || process.argv[2] !== "--characterize") throw Error("Explicit --characterize required");
const root = new URL("../../../", import.meta.url);
const read = path => readFileSync(new URL(path, root), "utf8");
const pins = {
  "skogskoll/index.html": "5ff1b27f04b1e66769f670cb3d9d82ac31a2050f3f807cdaf70a225243e9b6ee",
  "docs/skogskoll/index.html": "07027953baeb9f52b443380baa86ce1e16ea437a3833c679128e3dec16a29392",
  "skogskoll/src/watch-area-preview.mjs": "48b03c9818ef5c0f0371897be2c4180f2a87980355377dcbd972afa933f7977c",
  "skogskoll/src/watch-area-repository.mjs": "a3891010c95242d27e89cc04106e995b704a38197b83bbe3a728ad5fc08bc21f",
  "skogskoll/src/geometry-match.mjs": "ff3c87e8b0d95ff8d90b752efd98f22f359250212e4c5c720b0203a26416ed7e",
  "skogskoll/tests/browser/supabase-fixture.mjs": "76d4da7c3bdbad9dc3e7b6140faabfb0d560e04807a2858cbf66d98159a477f3"
};
for (const [path, expected] of Object.entries(pins)) {
  assert.equal(createHash("sha256").update(read(path)).digest("hex"), expected, "historical pin: "+path);
}
const source = read("skogskoll/index.html");
const pages = read("docs/skogskoll/index.html");
const extract = (html,start,end) => {
  const a=html.indexOf(start), b=html.indexOf(end,a+start.length);
  assert.ok(a>=0 && b>a);
  return html.slice(a,b);
};
const sections = [
  ["function getCurrentArea(){","function clearAreaEditor()"],
  ['byId("saveArea").addEventListener','byId("cancelAreaEdit")'],
  ['byId("runMatchPreview").addEventListener',"const flowDate="]
].map(([a,b])=>{
  const code=extract(source,a,b);
  assert.equal(code,extract(pages,a,b));
  return code;
});
assert.equal(read("skogskoll/src/watch-area-preview.mjs"),read("docs/skogskoll/src/watch-area-preview.mjs"));
const {createWatchAreaRepository}=await import("../../src/watch-area-repository.mjs");
const {createLocalMatchPreview}=await import("../../src/watch-area-preview.mjs");
const {createClient}=await import("../browser/supabase-fixture.mjs");
const client=createClient();
const {data:{session}}=await client.auth.signInWithPassword({email:"fixture@example.invalid",password:"fixture-only-not-a-password"});
const repo=createWatchAreaRepository(client);
const radius={type:"radius",center:[0,0],radiusM:1000};
const polygon={type:"polygon",geometry:{type:"Polygon",coordinates:[[[0,0],[1,0],[1,1],[0,1],[0,0]]]}};
const paused=await repo.create({...radius,name:"Paused circle",enabled:false});
const pausedPolygon=await repo.create({...polygon,name:"Paused polygon",enabled:false});
const active=await repo.create({...radius,name:"Active circle",enabled:true});
assert.ok(!paused.enabled && !pausedPolygon.enabled && active.enabled);
const values=new Map();
const storage={getItem:k=>values.get(k)??null,setItem:(k,v)=>values.set(k,v)};
const preview=createLocalMatchPreview({storage});
preview.saveObservations([{id:"near",geometry:{type:"Point",coordinates:[0.001,0.001]}},{id:"far",geometry:{type:"Point",coordinates:[10,10]}}]);
for(const mode of [true,false]){
  storage.setItem("skogskoll.alertPreferences.v1",JSON.stringify({matchPref:mode}));
  const results=preview.run({areas:await repo.list()});
  assert.equal(results.length,mode?3:6);
  assert.deepEqual(new Set(results.filter(r=>r.match).map(r=>r.areaId)),new Set([paused.id,pausedPolygon.id,active.id]));
  assert.equal(results.filter(r=>!r.match).length,mode?0:3);
  console.log("REPRODUCED paused match rows, matchPref="+mode);
}
for (const [area, geometry] of [[paused,radius],[pausedPolygon,polygon]]){
  const elements=new Map(), listeners=new Map();
  const byId=id=>{
    if(!elements.has(id))elements.set(id,{value:"",innerHTML:"",textContent:"",addEventListener:(event,fn)=>listeners.set(id+":"+event,fn)});
    return elements.get(id);
  };
  byId("areaName").value="Edited "+area.name;
  byId("areaType").value=geometry.type;
  byId("lat").value="0";byId("lon").value="0";byId("radius").value="1000";
  byId("polygonJson").value=JSON.stringify(geometry.geometry??null);
  const oldAreas=await repo.list();
  let refreshed=0,cleared=0;
  const context={byId,selectedAreaId:area.id,currentSession:session,watchAreaRepository:repo,
    getAreas:()=>oldAreas,escapeHtml:v=>String(v),
    refreshRemoteAreas:async()=>{refreshed++},clearAreaEditor:()=>{cleared++}};
  runInNewContext(sections[0]+sections[1]+"\nrenderAreas();",context);
  assert.ok(!byId("savedAreas").innerHTML.includes("data-pause")&&!byId("savedAreas").innerHTML.includes("data-resume"));
  await listeners.get("saveArea:click")();
  const row=(await repo.list()).find(r=>r.id===area.id);
  assert.equal(row.name,"Edited "+area.name);
  assert.equal(row.enabled,true);
  assert.equal(refreshed,1);assert.equal(cleared,1);
  assert.equal(byId("areaStatus").textContent,"Ändringarna har sparats i ditt konto.");
  console.log("REPRODUCED ordinary "+geometry.type+" edit reactivates paused area");
}
console.log("PASS historical characterization: 4 scenarios; not desired behaviour");
