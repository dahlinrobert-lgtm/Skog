import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";
import { createTwoAccountClients } from "./browser/supabase-fixture.mjs";
import { createWatchAreaRepository as sourceRepository } from "../src/watch-area-repository.mjs";
import { createWatchAreaRepository as pagesRepository } from "../../docs/skogskoll/src/watch-area-repository.mjs";
import { createLocalMatchPreview as sourcePreview } from "../src/watch-area-preview.mjs";
import { createLocalMatchPreview as pagesPreview } from "../../docs/skogskoll/src/watch-area-preview.mjs";
const read=p=>readFileSync(new URL(p,import.meta.url),"utf8");
const source=read("../index.html"),pages=read("../../docs/skogskoll/index.html");
const credentials=email=>({email,password:"fixture-only-not-a-password"});
const radius={type:"radius",name:"Circle",center:[0,0],radiusM:1000};
const polygon={type:"polygon",name:"Polygon",geometry:{type:"Polygon",coordinates:[[[0,0],[1,0],[1,1],[0,1],[0,0]]]}};
const owner="fixture-owner",other="fixture-other";
function cut(html,start,end){
 const a=html.indexOf(start),b=html.indexOf(end,a+start.length);
 assert.ok(a>=0&&b>a);return html.slice(a,b);
}
function fragments(html){
 const escape=html.split("\n").find(x=>x.startsWith("const escapeHtml=value=>"));
 assert.ok(escape);
 return [escape,cut(html,"let selectedAreaId=null;","let customerMap="),
  cut(html,'byId("areaType").addEventListener',"const prefFields="),
  cut(html,'byId("runMatchPreview").addEventListener',"const flowDate="),
  cut(html,"async function refreshRemoteAreas(){","\nfunction "),
  cut(html,"function renderAuth(session){","\nfunction validRecoveryEmail")];
}
function deferred(){let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject};}
async function fixture(make){
 const [a,b]=createTwoAccountClients(),calls=[];
 const from=a.from.bind(a);
 a.from=table=>{
  const q=from(table),update=q.update.bind(q);
  q.update=payload=>{
   const call={payload:{...payload},filters:[]};calls.push(call);
   const chain=update(payload),eq=chain.eq.bind(chain);
   chain.eq=(key,value)=>{call.filters.push([key,value]);return eq(key,value);};return chain;
  };return q;
 };
 const sa=(await a.auth.signInWithPassword(credentials("fixture@example.invalid"))).data.session;
 const sb=(await b.auth.signInWithPassword(credentials("fixture-other@example.invalid"))).data.session;
 return {a,b,sa,sb,ra:make(a),rb:make(b),calls};
}
function view(html,makePreview,repo){
 const elements=new Map(),listeners=new Map(),memory=new Map();
 const storage={getItem:k=>memory.get(k)??null,setItem:(k,v)=>memory.set(k,String(v))};
 const preview=makePreview({storage});
 preview.saveObservations([{id:"near",label:"Test",geometry:{type:"Point",coordinates:[0.001,0.001]}}]);
 const byId=id=>{
  if(!elements.has(id))elements.set(id,{value:"",innerHTML:"",textContent:"",disabled:false,addEventListener:(event,fn)=>listeners.set(id+":"+event,fn)});
  return elements.get(id);
 };
 const ctx={byId,watchAreaRepository:repo,matchPreview:preview};
 runInNewContext(fragments(html).join("\n"),ctx,{timeout:1000});
 const evaluate=code=>runInNewContext(code,ctx,{timeout:1000});
 return {ctx,byId,preview,evaluate,prefs:value=>storage.setItem('skogskoll.alertPreferences.v1',JSON.stringify({matchPref:value})),session:session=>{ctx.nextSession=session;evaluate("renderAuth(nextSession)")},
  refresh:()=>evaluate("refreshRemoteAreas()"),areas:()=>evaluate("getAreas()"),
  click:(id,event)=>listeners.get(id+":click")(event),
  toggle:(id,expected)=>listeners.get("savedAreas:click")({target:{closest:selector=>selector==="[data-enabled]"?{dataset:{enabled:id,expected}}:null}}),
  status:()=>byId("areaStatus").textContent,html:()=>byId("savedAreas").innerHTML};
}
test("source and Pages status controls, handlers and repository/preview byte parity",()=>{
 assert.deepEqual(fragments(source),fragments(pages));
 for(const name of ["watch-area-repository","watch-area-preview"])assert.equal(read("../src/"+name+".mjs"),read("../../docs/skogskoll/src/"+name+".mjs"));
});
for(const [label,html,makeRepo,makePreview] of [["source",source,sourceRepository,sourcePreview],["Pages",pages,pagesRepository,pagesPreview]]){
 test(label+" status patch writes only enabled, checks owner and id, and preserves both geometries",async()=>{
  const {ra,rb,calls}=await fixture(makeRepo);
  const a=await ra.create(radius),p=await ra.create(polygon),b=await rb.create({...radius,name:"Other"});
  assert.deepEqual((await ra.list(owner)).map(r=>r.id),[a.id,p.id]);
  assert.deepEqual((await rb.list(other)).map(r=>r.id),[b.id]);
  for(const item of [a,p]){
   const paused=await ra.setEnabled(item.id,false,owner);
   assert.deepEqual(calls.at(-1),{payload:{enabled:false},filters:[["id",item.id],["user_id",owner]]});
   assert.deepEqual(paused,{...item,enabled:false});
   assert.deepEqual(await ra.setEnabled(item.id,true,owner),item);
  }
  await assert.rejects(ra.setEnabled(b.id,false,owner),/unknown fixture row/);
  await assert.rejects(rb.setEnabled(a.id,false,other),/unknown fixture row/);
  assert.equal((await rb.list())[0].enabled,true);
  assert.equal((await ra.list())[0].enabled,true);
 });
 test(label+" invalid inputs, stale expected identity and signed-out calls reject before status write",async()=>{
  const {ra,a,calls}=await fixture(makeRepo);
  const item=await ra.create(radius);
  for(const [id,enabled,expected] of [["",false,owner],[item.id,"false",owner],[item.id,false,""],[item.id,false,other]]){
   await assert.rejects(ra.setEnabled(id,enabled,expected));assert.equal(calls.length,0);
  }
  await assert.rejects(ra.list(other),/Session changed/);
  await a.auth.signOut();
  await assert.rejects(ra.setEnabled(item.id,false,owner),/Authentication required/);
  assert.equal(calls.length,0);
 });
 test(label+" rejects unconfirmed id, owner or status in returned mutation row",async()=>{
  const correct={id:"r",user_id:owner,name:"Test",geom:{type:"Point",coordinates:[0,0]},radius_m:1000,enabled:false};
  for(const row of [null,{...correct,id:"wrong"},{...correct,user_id:other},{...correct,enabled:true}]){
   const q={update(){return this},eq(){return this},select(){return this},single:async()=>({data:row,error:null})};
   const repo=makeRepo({auth:{getUser:async()=>({data:{user:{id:owner}}})},from:()=>q});
   await assert.rejects(repo.setEnabled("r",false,owner),/could not be confirmed/);
  }
 });
 test(label+" actual UI toggles paused and active without changing other fields; stale clicks and pending duplicate rejected",async()=>{
  const {ra,sa,calls}=await fixture(makeRepo);
  const circle=await ra.create(radius),poly=await ra.create(polygon),gate=deferred();
  let first=true;
  const repo={list:id=>ra.list(id),setEnabled:async(...args)=>{if(first){first=false;await gate.promise;}return ra.setEnabled(...args)}};
  const h=view(html,makePreview,repo);h.session(sa);await h.refresh();
  assert.match(h.html(),/Pausa bevakning/);
  h.click("runMatchPreview");assert.match(h.byId("matchPreviewResults").innerHTML,/Circle/);
  const pending=h.toggle(circle.id,"true");
  assert.match(h.html(),/data-enabled="[^"]+" data-expected="true"[^>]+disabled/);
  assert.equal(h.byId("matchPreviewResults").innerHTML,"");
  h.click("runMatchPreview");assert.match(h.byId("matchPreviewStatus").textContent,/Statusändring pågår/);
  await h.toggle(poly.id,"true");assert.equal(calls.length,0);
  gate.resolve();await pending;
  assert.equal(calls.length,1);assert.match(h.status(),/har pausats/);assert.match(h.html(),/Återaktivera bevakning/);
  await h.toggle(circle.id,"true");assert.equal(calls.length,1);
  h.click("runMatchPreview");assert.doesNotMatch(h.byId("matchPreviewResults").innerHTML,/Circle/);
  await h.toggle(circle.id,"false");assert.match(h.status(),/har återaktiverats/);
  await h.toggle(poly.id,"true");await h.toggle(poly.id,"false");
  assert.deepEqual(await ra.list(),[circle,poly]);
 });
 test(label+" unconfirmed write reconciles with an authoritative read without claiming success",async()=>{
  const {ra,sa}=await fixture(makeRepo);const item=await ra.create(radius);
  const repo={list:id=>ra.list(id),setEnabled:async(...args)=>{await ra.setEnabled(...args);throw Error("response lost");}};
  const h=view(html,makePreview,repo);h.session(sa);await h.refresh();await h.toggle(item.id,"true");
  assert.match(h.status(),/kunde inte bekräftas. Listan har uppdaterats/);
  assert.match(h.html(),/Återaktivera bevakning/);
  assert.equal(h.areas()[0].enabled,false);
 });
 test(label+" failed write and read mark only affected area unknown, block toggle and preview until refresh",async()=>{
  const {ra,sa}=await fixture(makeRepo);const item=await ra.create(radius);
  let failRead=false,writes=0;
  const repo={list:id=>failRead?Promise.reject(Error("read failed")):ra.list(id),setEnabled:async()=>{writes++;throw Error("write failed");}};
  const h=view(html,makePreview,repo);h.session(sa);await h.refresh();failRead=true;
  await h.toggle(item.id,"true");assert.match(h.status(),/Status okänd/);
  assert.equal(h.areas()[0].enabled,null);assert.doesNotMatch(h.html(),/data-enabled/);
  await h.toggle(item.id,"true");assert.equal(writes,1);
  h.click("runMatchPreview");assert.match(h.byId("matchPreviewStatus").textContent,/Status okänd/);assert.equal(h.byId("matchPreviewResults").innerHTML,"");
  for(const matchPref of [true,false]){h.prefs(matchPref);assert.deepEqual(h.preview.run({areas:h.areas()}),[]);}
  failRead=false;await h.click("refreshAreas");assert.match(h.status(),/har uppdaterats/);
  assert.match(h.html(),/Pausa bevakning/);
 });
 test(label+" late old-account mutation success cannot update new account or clear its pending operation",async()=>{
  const {ra,rb,sa,sb}=await fixture(makeRepo);
  const a=await ra.create(radius),b=await rb.create({...polygon,name:"Other account"});
  const ga=deferred(),gb=deferred();
  const repo={list:id=>id===owner?ra.list(id):rb.list(id),setEnabled:async(id,enabled,expected)=>{
   const actual=expected===owner?ra:rb,gate=expected===owner?ga:gb;
   const result=await actual.setEnabled(id,enabled,expected);await gate.promise;return result;
  }};
  const h=view(html,makePreview,repo);h.session(sa);await h.refresh();
  const pa=h.toggle(a.id,"true");h.session(null);h.session(sb);await h.refresh();
  const pb=h.toggle(b.id,"true");ga.resolve();await pa;
  assert.equal(h.areas()[0].id,b.id);assert.match(h.status(),/Uppdaterar/);assert.equal(h.byId("refreshAreas").disabled,true);
  gb.resolve();await pb;assert.match(h.status(),/har pausats/);assert.equal(h.areas()[0].enabled,false);
 });
 test(label+" late old-account mutation rejection after sign-out and same-owner re-login is ignored",async()=>{
  const {ra,sa}=await fixture(makeRepo);const item=await ra.create(radius),gate=deferred();
  let reads=0;
  const repo={list:id=>{reads++;return ra.list(id)},setEnabled:()=>gate.promise};
  const h=view(html,makePreview,repo);h.session(sa);await h.refresh();
  const pending=h.toggle(item.id,"true");h.session(null);h.session(sa);await h.refresh();
  const status=h.status();gate.reject(Error("old request failed"));await pending;
  assert.equal(reads,2);assert.equal(h.status(),status);assert.equal(h.areas()[0].enabled,true);
 });
 test(label+" unknown status excluded in mixed results in both preference modes, legacy still supported",async()=>{
  const {ra,sa}=await fixture(makeRepo);const a=await ra.create(radius),b=await ra.create({...radius,name:"Other active"});
  const h=view(html,makePreview,{list:async()=>[{...a,enabled:null},b,{...b,id:"legacy",name:"Legacy",enabled:undefined}]});
  h.session(sa);await h.refresh();
  for(const mode of [true,false]){
   h.prefs(mode);h.click("runMatchPreview");
   assert.match(h.byId("matchPreviewResults").innerHTML,/Other active/);
   assert.match(h.byId("matchPreviewResults").innerHTML,/Legacy/);
   assert.doesNotMatch(h.byId("matchPreviewResults").innerHTML,/Circle/);
   assert.match(h.byId("matchPreviewStatus").textContent,/okänd status utelämnades/);
  }
 });
 test(label+" stale old-account or older concurrent list response cannot overwrite current rows",async()=>{
  const {ra,rb,sa,sb}=await fixture(makeRepo);const a=await ra.create(radius),b=await rb.create(polygon);
  const ga=deferred(),gb=deferred();let count=0;
  const repo={list:id=>id===owner?ga.promise:++count===1?gb.promise:rb.list(id)};
  const h=view(html,makePreview,repo);h.session(sa);const old=h.refresh();h.session(sb);
  const older=h.refresh();await h.refresh();ga.resolve([a]);gb.resolve([]);
  assert.equal(await old,false);assert.equal(await older,false);
  assert.equal(h.areas()[0].id,b.id);
 });
}
