import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createStatusJourney,days} from "./browser/customer-journey/pm035-status-model.mjs";
import {createStatusWorkspace} from "./browser/customer-journey/pm035-status-workspace.mjs";

const workspace=(wrapRepository,wrapTransport)=>createStatusWorkspace({model:createStatusJourney({wrapRepository}),wrapTransport});
const selected=s=>s.areas.find(a=>a.id===s.selected);
function parity(s,n){
  assert.equal(s.feed.length,n);
  assert.deepEqual(s.feed,s.map);
  assert.deepEqual(s.feed,s.history);
}
function clear(s){parity(s,0);assert.equal(s.detail,null);}
async function add(c,kind="radius"){
  await c.login("A");
  return c.addArea("Min testskog",kind);
}
async function replay(c){
  await c.navigate("inbox");
  const baseline=await c.processInboxDay(days[0]);assert.deepEqual(baseline.inbox,[]);
  const partial=await c.processInboxDay(days[1]);assert.equal(partial.inboxState.status,"partial");assert.deepEqual(partial.inbox,[]);
  return c.processInboxDay(days[2]);
}
for(const kind of ["radius","polygon"])test(kind+": status-only pause/resume, rename preserves pause and map/feed/history parity",async()=>{
  const calls=[];
  const c=workspace((repo,key)=>({...repo,setEnabled:async(...a)=>{calls.push([key,...a]);return repo.setEnabled(...a);},
    update:async(id,area)=>{assert.equal(Object.hasOwn(area,"enabled"),false);return repo.update(id,area);}}));
  const ready=await add(c,kind),id=ready.selected,a=selected(ready);
  assert.equal(a.enabled,true);assert.equal(ready.status,"ready");parity(ready,2);
  assert.ok((await c.openDetail(ready.feed[0].eventId)).detail);
  const paused=await c.setEnabled(id,true,false);assert.equal(paused.status,"paused");assert.equal(paused.statusFeedback,"changed");clear(paused);
  assert.deepEqual(selected(paused),{...a,enabled:false});
  assert.deepEqual(calls,[["A",id.slice(2),false,"fixture-owner"]]);
  const renamed=await c.rename(id,"Nytt namn");assert.equal(renamed.status,"paused");assert.deepEqual(selected(renamed),{...a,enabled:false,name:"Nytt namn"});
  clear(await c.openDetail(ready.feed[0].eventId));
  const resumed=await c.setEnabled(id,false,true);assert.equal(resumed.status,"ready");assert.deepEqual(selected(resumed),{...a,name:"Nytt namn"});
  assert.deepEqual(resumed.feed,ready.feed);parity(resumed,2);
  assert.deepEqual(calls,[["A",id.slice(2),false,"fixture-owner"],["A",id.slice(2),true,"fixture-owner"]]);
  const first=await c.chooseDay(days[0]);assert.equal(first.status,"baseline");clear(first);
  const partial=await c.chooseDay(days[1]);assert.equal(partial.status,"unavailable");clear(partial);
});
test("property geometry and buffer preserved, status gate suppresses receipt visibility without deleting or re-marking",async()=>{
  const c=workspace();await c.login("A");await c.searchProperty("TEST 1:1");
  const p=await c.previewProperty("fixture-property-north",500);
  const s=await c.confirmProperty(p.propertyPreview.id,500);
  assert.equal(s.feed.length,3);const id=s.selected,area=selected(s);
  const received=await replay(c);assert.equal(received.inbox.length,3);
  const read=await c.markNotificationRead(received.inbox[0].id);
  const paused=await c.setEnabled(id,true,false);assert.deepEqual(paused.inbox,[]);
  const unavailable=await c.openNotification(received.inbox[0].id);clear(unavailable);assert.deepEqual(unavailable.inbox,[]);
  const resumed=await c.setEnabled(id,false,true);assert.deepEqual(resumed.inbox,read.inbox);
  assert.deepEqual(selected(resumed),area);
  assert.deepEqual((await c.processInboxDay(days[2])).inbox,read.inbox);
});
test("paused throughout a complete later day creates no new receipt and resume does not backfill processed day",async()=>{
  const c=workspace();const s=await add(c);
  await c.navigate("inbox");await c.processInboxDay(days[0]);await c.setEnabled(s.selected,true,false);
  await c.processInboxDay(days[1]);assert.deepEqual((await c.processInboxDay(days[2])).inbox,[]);
  await c.setEnabled(s.selected,false,true);assert.deepEqual((await c.processInboxDay(days[2])).inbox,[]);
});
test("duplicate/stale/revoked/foreign status requests do not reach writes; shared owners remain isolated",async()=>{
  const writes=[];
  const m=createStatusJourney({wrapRepository:(repo,key)=>({...repo,setEnabled:async(...a)=>{writes.push([key,...a]);return repo.setEnabled(...a);}})});
  const a=await add(m),id=a.selected;
  await m.setEnabled(id,true,false,a.sessionRevision);
  for(const [expected,next] of [[true,false],[false,false],[null,true],[false,null]])await assert.rejects(m.setEnabled(id,expected,next,a.sessionRevision));
  await m.login("B");const b=await m.addArea("B:s skog","polygon");
  assert.notEqual(b.selected,id);assert.deepEqual(b.areas.map(x=>x.id),[b.selected]);
  await assert.rejects(m.setEnabled(id,false,true,b.sessionRevision));
  await m.setEnabled(b.selected,true,false,b.sessionRevision);
  await m.logout();await assert.rejects(m.setEnabled(id,false,true,b.sessionRevision));
  const again=await m.login("A");assert.deepEqual(again.areas.map(x=>[x.id,x.enabled]),[[id,false]]);
  assert.notEqual(again.sessionRevision,a.sessionRevision);await assert.rejects(m.setEnabled(id,false,true,a.sessionRevision),/stale-session/);
  await m.revoke();await assert.rejects(m.setEnabled(id,false,true,again.sessionRevision));
  assert.deepEqual(writes.map(x=>[x[0],x[2],x[3]]),[["A",false,"fixture-owner"],["B",false,"fixture-other"]]);
});
test("explicit null/undefined is unknown in V2 workspace and never contributes to feeds or inbox",async()=>{
  let override=false,value,transportCalls=0;
  const c=workspace(repo=>({...repo,list:async(...a)=>(await repo.list(...a)).map(r=>override?{...r,enabled:value}:r)}),
    fn=>async req=>{transportCalls++;return fn(req);});
  const s=await add(c),receipts=await replay(c);assert.equal(receipts.inbox.length,2);
  const known=await c.navigate("watch");assert.equal(known.status,"ready");
  for(value of [null,undefined]){
    override=true;const beforeCalls=transportCalls;
    const u=await c.state();assert.equal(u.status,"status-unknown");assert.equal(selected(u).enabled,null);clear(u);
    assert.deepEqual((await c.navigate("inbox")).inbox,[]);
    clear(await c.openNotification(receipts.inbox[0].id));
    const refused=await c.setEnabled(s.selected,false,true);assert.notEqual(refused.statusFeedback,"changed");
    assert.equal(transportCalls,beforeCalls);
    override=false;const recovered=await c.refreshAreas();assert.equal(recovered.areas[0].enabled,true);
    assert.deepEqual(recovered.inbox,receipts.inbox);
    await c.navigate("watch");
  }
});
test("unconfirmed write plus list failure marks cached rows unknown until explicit refresh; no stale projections",async()=>{
  let failList=false,failWrite=false,reads=0;
  const c=workspace(repo=>({...repo,
    list:async(...a)=>{reads++;if(failList)throw Error("synthetic read failure");return repo.list(...a);},
    setEnabled:async(...a)=>{const saved=await repo.setEnabled(...a);if(failWrite){failList=true;throw Error("synthetic ack lost");}return saved;}}));
  const s=await add(c);failWrite=true;
  const u=await c.setEnabled(s.selected,true,false);assert.equal(u.status,"status-unknown");assert.equal(u.statusFeedback,"unknown");assert.equal(selected(u).enabled,null);clear(u);
  const count=reads;assert.equal((await c.state()).status,"status-unknown");assert.equal(reads,count);
  assert.deepEqual((await c.navigate("inbox")).inbox,[]);
  assert.equal((await c.processInboxDay(days[0])).status,"status-unknown");
  const still=await c.refreshAreas();assert.equal(still.status,"status-unknown");assert.equal(still.inboxState.nextDay,days[0]);
  failList=false;const recovered=await c.refreshAreas();assert.equal(recovered.statusFeedback,"refreshed");assert.equal(recovered.areas[0].enabled,false);
  await c.navigate("watch");assert.equal((await c.state()).status,"paused");
});
test("pre-write owner list failure prevents any status write and displays unknown rather than stale active",async()=>{
  let failList=false,writes=0;
  const c=workspace(repo=>({...repo,list:async(...a)=>{if(failList)throw Error("synthetic read failure");return repo.list(...a);},
    setEnabled:async(...a)=>{writes++;return repo.setEnabled(...a);}}));
  const s=await add(c);failList=true;
  const u=await c.setEnabled(s.selected,true,false);assert.equal(writes,0);assert.equal(u.status,"status-unknown");
  assert.equal(selected(u).enabled,null);assert.equal(u.statusFeedback,"unknown");clear(u);
  failList=false;assert.equal((await c.refreshAreas()).areas[0].enabled,true);
});
test("unconfirmed write and successful reread is not reported as confirmed mutation",async()=>{
  const c=workspace(repo=>({...repo,setEnabled:async()=>{throw Error("synthetic rejected write");}}));
  const s=await add(c),r=await c.setEnabled(s.selected,true,false);
  assert.equal(r.statusFeedback,"refreshed");assert.equal(selected(r).enabled,true);parity(r,2);
});
for(const key of ["A","B"])test("delayed status response cannot restore old display after login "+key,{timeout:5000},async()=>{
  let resume,start;
  const waiting=new Promise(r=>{start=r;});
  const c=workspace((repo,owner)=>({...repo,setEnabled:async(...a)=>{if(owner==="A")await new Promise(r=>{resume=r;start();});return repo.setEnabled(...a);}}));
  const s=await add(c),pending=c.setEnabled(s.selected,true,false);
  await waiting;
  try{
    clear(c.snapshot());
    const login=c.login(key);
    assert.equal(c.snapshot().account,null);assert.deepEqual(c.snapshot().areas,[]);clear(c.snapshot());
    resume();resume=null;
    assert.deepEqual(await pending,{status:"superseded"});
    const result=await login;assert.equal(result.account,key);clear(result);
    assert.deepEqual(result.areas.map(a=>[a.id,a.enabled]),key==="A"?[[s.selected,false]]:[]);
    assert.equal(result.statusFeedback,null);
  }finally{if(resume)resume();}
});
const directory=new URL("./browser/customer-journey/",import.meta.url);
const htmls=["pm035-status-app-candidate.html","pm035-status-web-candidate.html"];
function read(name){return readFileSync(new URL(name,directory),"utf8");}
test("app/web candidates retain same controls, exact CSP, logo and navigation; V1/V2 entry pages unchanged",()=>{
  for(const [candidate,old] of htmls.map((file,i)=>[file,["pm035-shell-candidate.html","pm035-web-candidate.html"][i]])){
    const h=read(candidate),before=read(old);
    assert.equal(h.match(/<svg[\s\S]*?<\/svg>/)[0],before.match(/<svg[\s\S]*?<\/svg>/)[0]);
    assert.equal(h.match(/<meta http-equiv="Content-Security-Policy"[^>]+>/)[0],before.match(/<meta http-equiv="Content-Security-Policy"[^>]+>/)[0]);
    assert.deepEqual([...h.matchAll(/data-view="([^"]+)"/g)].map(m=>m[1]),[...before.matchAll(/data-view="([^"]+)"/g)].map(m=>m[1]));
    assert.equal((h.match(/<script\b/g)??[]).length,1);assert.match(h,/src="\.\/pm035-status-ui\.mjs"/);
    const ids=[...h.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);assert.equal(new Set(ids).size,ids.length);
    for(const id of ["pause","resume","refresh-areas","watch-status","watch-feedback"])assert.ok(ids.includes(id));
    assert.ok(!ids.includes("disable"));assert.match(h,/id="watch-feedback" role="status"/);
    assert.doesNotMatch(h,/\b(?:src|href)="https?:/);
  }
  assert.doesNotMatch(read("pm035-entry.html"),/pm035-status-(?:app|web)-candidate/);
});
// Minimal in-process DOM shim exercising actual shared module, not browser rendering/focus conformance.
function syntheticDOM(html){
  const nodes=new Map(),views=[];
  const document={body:null,activeElement:null,
    createElement:tag=>new Node(tag),getElementById:id=>{assert(nodes.has(id),id);return nodes.get(id);},
    querySelectorAll:selector=>{assert.equal(selector,"[data-view]");return views;}};
  class Node{
    constructor(tag){this.tagName=tag;this.children=[];this.dataset={};this.attributes={};this.hidden=false;this.disabled=false;this.textContent="";this.value="";}
    append(...nodes){this.children.push(...nodes);}
    replaceChildren(...nodes){this.children=[...nodes];}
    setAttribute(k,v){this.attributes[k]=String(v);}
    removeAttribute(k){delete this.attributes[k];}
    addEventListener(k,fn){this["on"+k]=fn;}
    focus(){document.activeElement=this;}
  }
  document.body=new Node("body");document.activeElement=document.body;
  for(const m of html.matchAll(/<([a-z0-9-]+)\b([^>]*?)\bid="([^"]+)"([^>]*?)>/g)){
    const node=new Node(m[1]),attrs=m[2]+" "+m[4];node.id=m[3];
    node.hidden=/\bhidden\b/.test(attrs);node.disabled=/\bdisabled\b/.test(attrs);node.value=attrs.match(/\bvalue="([^"]*)"/)?.[1]??"";
    nodes.set(m[3],node);
  }
  for(const m of html.matchAll(/<button\b[^>]*\bdata-view="([^"]+)"/g)){const node=new Node("button");node.dataset.view=m[1];views.push(node);}
  nodes.get("kind").value="radius";
  return {document,Option:class extends Node{constructor(text,value){super("option");this.textContent=text;this.value=value;}}};
}
for(const [i,name] of htmls.entries())test(name+": actual shared UI handler pause/resume, labels, pending state, focus fallback and logout",async()=>{
  const originalDocument=globalThis.document,originalOption=globalThis.Option,shim=syntheticDOM(read(name));
  globalThis.document=shim.document;globalThis.Option=shim.Option;
  try{
    await import(new URL("pm035-status-ui.mjs?variant="+i,directory));
    const el=id=>shim.document.getElementById(id);
    await el("login-a").onclick();await el("add").onclick();
    assert.equal(el("watch-status").textContent,"Aktiv");assert.equal(el("pause").hidden,false);assert.equal(el("resume").hidden,true);
    assert.equal(el("pause").attributes["aria-label"],"Pausa bevakning: Min testbevakning");
    el("pause").focus();
    const pending=el("pause").onclick();assert.equal(el("pause").disabled,true);assert.equal(el("resume").disabled,true);
    await pending;assert.equal(el("watch-status").textContent,"Pausad");assert.equal(el("resume").hidden,false);assert.equal(el("pause").hidden,true);
    assert.equal(el("watch-feedback").textContent,"Bevakningsstatus bekräftad.");assert.equal(shim.document.activeElement,el("resume"));
    assert.deepEqual(el("events").children,[]);assert.deepEqual(el("map-grid").children,[]);
    await el("resume").onclick();assert.equal(el("watch-status").textContent,"Aktiv");assert.equal(shim.document.activeElement,el("pause"));
    await el("logout").onclick();assert.equal(el("workspace").hidden,true);assert.equal(el("areas").children.length,0);
  }finally{globalThis.document=originalDocument;globalThis.Option=originalOption;}
});
