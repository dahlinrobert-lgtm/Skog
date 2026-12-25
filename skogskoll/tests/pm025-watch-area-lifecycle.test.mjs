import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";
import { createClient } from "./browser/supabase-fixture.mjs";
import { createWatchAreaRepository as sourceRepository } from "../src/watch-area-repository.mjs";
import { createWatchAreaRepository as pagesRepository } from "../../docs/skogskoll/src/watch-area-repository.mjs";
import { createLocalMatchPreview as sourcePreview } from "../src/watch-area-preview.mjs";
import { createLocalMatchPreview as pagesPreview } from "../../docs/skogskoll/src/watch-area-preview.mjs";

const read=path=>readFileSync(new URL(path,import.meta.url),"utf8");
const source=read("../index.html"),pages=read("../../docs/skogskoll/index.html");
const credentials={email:"fixture@example.invalid",password:"fixture-only-not-a-password"};
const radius={type:"radius",center:[0,0],radiusM:1000};
const polygon={type:"polygon",geometry:{type:"Polygon",coordinates:[[[0,0],[1,0],[1,1],[0,1],[0,0]]]}};
const observations=[{id:"near",geometry:{type:"Point",coordinates:[0.001,0.001]}},{id:"far",geometry:{type:"Point",coordinates:[10,10]}}];
function extract(html,start,end){
 const a=html.indexOf(start),b=html.indexOf(end,a+start.length);
 assert.ok(a>=0&&b>a);return html.slice(a,b);
}
function fragments(html){
 const escape=html.split("\n").find(x=>x.startsWith("const escapeHtml=value=>"));
 assert.ok(escape);
 return {escape,editor:extract(html,"function getCurrentArea(){","function clearAreaEditor()"),
  save:extract(html,'byId("saveArea").addEventListener','byId("cancelAreaEdit")'),
  history:extract(html,'byId("runMatchPreview").addEventListener',"const flowDate=")};
}
function storage(){
 const data=new Map();return {getItem:k=>data.get(k)??null,setItem:(k,v)=>data.set(k,String(v))};
}
async function repository(make){
 const client=createClient(),payloads=[];
 const {data:{session}}=await client.auth.signInWithPassword(credentials);
 const from=client.from.bind(client);
 client.from=table=>{
  const query=from(table),update=query.update.bind(query);
  query.update=payload=>{payloads.push({...payload});return update(payload);};
  return query;
 };
 return {repo:make(client),client,session,payloads};
}
function view(html,options){
 const elements=new Map(),listeners=new Map();
 const byId=id=>{
  if(!elements.has(id))elements.set(id,{value:"",innerHTML:"",textContent:"",addEventListener:(event,fn)=>listeners.set(id+":"+event,fn)});
  return elements.get(id);
 };
 const ctx={byId,currentSession:null,areaStatusPending:null,...options};
 const f=fragments(html);
 runInNewContext([f.escape,f.editor,f.save,f.history,"renderAreas();"].join("\n"),ctx,{timeout:1000});
 return {ctx,byId,click:id=>listeners.get(id+":click")(),render:()=>runInNewContext("renderAreas()",ctx,{timeout:1000})};
}
test("source and Pages lifecycle handlers and actual modules are identical",()=>{
 assert.deepEqual(fragments(source),fragments(pages));
 for(const name of ["watch-area-repository","watch-area-preview"]) assert.equal(read("../src/"+name+".mjs"),read("../../docs/skogskoll/src/"+name+".mjs"));
});
for(const [label,html,makeRepo,makePreview] of [["source",source,sourceRepository,sourcePreview],["Pages",pages,pagesRepository,pagesPreview]]){
 for(const area of [radius,polygon]){
  test(label+" ordinary "+area.type+" update preserves current paused or active state, including stale editor",async()=>{
   const {repo,session,payloads}=await repository(makeRepo);
   const item=await repo.create({...area,name:"Old name"});
   assert.equal(item.enabled,true);
   const oldAreas=await repo.list();
   let refreshed=0,cleared=0;
   const h=view(html,{getAreas:()=>oldAreas,selectedAreaId:item.id,currentSession:session,watchAreaRepository:repo,
    refreshRemoteAreas:async()=>{refreshed++},clearAreaEditor:()=>{cleared++}});
   h.byId("areaName").value="Edited name";h.byId("areaType").value=area.type;
   h.byId("lat").value="0";h.byId("lon").value="0";h.byId("radius").value="2000";
   h.byId("polygonJson").value=JSON.stringify(area.geometry??null);
   // Explicit existing repository contract, used only inside this synthetic test.
   await repo.update(item.id,{...area,name:"Paused by another operation",enabled:false});
   assert.equal((await repo.list())[0].enabled,false);
   await h.click("saveArea");
   let saved=(await repo.list())[0];
   assert.equal(saved.enabled,false);assert.equal(saved.name,"Edited name");
   assert.equal(Object.hasOwn(payloads.at(-1),"enabled"),false);
   assert.equal(payloads.at(-1).user_id,"fixture-owner");
   assert.equal(refreshed,1);assert.equal(cleared,1);
   assert.equal(h.byId("areaStatus").textContent,"Ändringarna har sparats i ditt konto.");
   // Similarly, a status change to active must not be overwritten by ordinary editor.
   await repo.update(item.id,{...area,name:"Re-enabled by another operation",enabled:true});
   await h.click("saveArea");
   saved=(await repo.list())[0];assert.equal(saved.enabled,true);
   assert.equal(Object.hasOwn(payloads.at(-1),"enabled"),false);
   if(area.type==="radius")assert.equal(saved.radiusM,2000);
   else assert.deepEqual(JSON.parse(JSON.stringify(saved.geometry)),area.geometry);
  });
 }
 test(label+" saved-list labels active, paused and unknown with explicit status controls",()=>{
  let areas=[{...radius,id:"a",name:"<active>",enabled:true},{...polygon,id:"b",name:"Paused",enabled:false},{...radius,id:"legacy",name:"Legacy"}];
  const h=view(html,{getAreas:()=>areas});
  const cards=h.byId("savedAreas").innerHTML.split("</article>");
  assert.match(cards[0],/&lt;active&gt;.*Aktiv/);assert.match(cards[1],/Paused.*Pausad/);assert.match(cards[2],/Legacy.*Status okänd/);
  assert.match(cards[0],/Pausa bevakning/);assert.match(cards[1],/Återaktivera bevakning/);assert.doesNotMatch(cards[2],/data-enabled/);
  areas=[];h.render();assert.match(h.byId("savedAreas").innerHTML,/Inga sparade bevakningar ännu/);
 });
 for(const matchPref of [true,false]){
  test(label+" preview excludes both paused geometries, including stored legacy areas, matchPref="+matchPref,()=>{
   const s=storage(),preview=makePreview({storage:s});
   const areas=[{...radius,id:"a",enabled:true},{...polygon,id:"b",enabled:false},{...radius,id:"c",enabled:false},{...polygon,id:"legacy"}];
   preview.saveObservations(observations);s.setItem("skogskoll.alertPreferences.v1",JSON.stringify({matchPref}));
   s.setItem("skogskoll.watchAreas.v1",JSON.stringify(areas));
   for(const results of [preview.run({areas}),preview.run()]){
    assert.equal(results.length,matchPref?2:4);
    assert.deepEqual(new Set(results.map(r=>r.areaId)),new Set(["a","legacy"]));
    assert.equal(results.filter(r=>r.match).length,2);
   }
   assert.deepEqual(preview.run({areas:areas.filter(a=>a.enabled===false)}),[]);
   assert.equal(preview.listAreas().length,4);
  });
 }
 test(label+" history distinguishes no saved, all paused, empty active and clears stale results",()=>{
  const s=storage(),preview=makePreview({storage:s});
  preview.saveObservations(observations);
  let areas=[{...radius,id:"a",name:"Active area",enabled:true}],runs=0;
  const h=view(html,{getAreas:()=>areas,matchPreview:{run(args){runs++;return preview.run(args)}}});
  h.click("runMatchPreview");assert.match(h.byId("matchPreviewResults").innerHTML,/Active area/);
  areas=[{...radius,id:"p",name:"Paused area",enabled:false},{...polygon,id:"q",name:"Paused polygon",enabled:false}];
  h.click("runMatchPreview");assert.equal(runs,1);assert.equal(h.byId("matchPreviewResults").innerHTML,"");
  assert.match(h.byId("matchPreviewStatus").textContent,/Inga aktiva bevakningsområden/);
  areas=[];h.click("runMatchPreview");assert.equal(runs,1);assert.match(h.byId("matchPreviewStatus").textContent,/Inget sparat bevakningsområde/);
  areas=[{...radius,id:"a",name:"Active area",enabled:true}];preview.saveObservations([]);
  h.click("runMatchPreview");assert.equal(runs,2);assert.match(h.byId("matchPreviewStatus").textContent,/0 visade testpar/);
  preview.saveObservations(observations);h.click("runMatchPreview");assert.equal(runs,3);assert.match(h.byId("matchPreviewResults").innerHTML,/Active area/);
 });
 test(label+" failed ordinary save leaves editor and existing paused state intact",async()=>{
  const {repo,session}=await repository(makeRepo);
  const item=await repo.create({...radius,name:"Paused",enabled:false});let cleared=0,refreshed=0;
  const h=view(html,{getAreas:()=>[item],selectedAreaId:item.id,currentSession:session,
   watchAreaRepository:{update:async()=>{throw Error("synthetic write failure")}},
   refreshRemoteAreas:async()=>{refreshed++},clearAreaEditor:()=>{cleared++}});
  h.byId("areaName").value="Unsaved";h.byId("areaType").value="radius";h.byId("lat").value="0";h.byId("lon").value="0";h.byId("radius").value="1000";
  await h.click("saveArea");
  assert.match(h.byId("areaStatus").textContent,/synthetic write failure/);
  assert.equal(cleared,0);assert.equal(refreshed,0);assert.equal((await repo.list())[0].enabled,false);
 });
}
