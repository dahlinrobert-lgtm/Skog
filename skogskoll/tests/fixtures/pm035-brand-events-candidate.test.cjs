// Manual offline D candidate: exact derivation, declared CSS and in-process DOM replay.
const {test}=require("node:test");
const assert=require("node:assert/strict");
const {readFileSync}=require("node:fs");
const {join}=require("node:path");
const {pathToFileURL}=require("node:url");
const {createHash}=require("node:crypto");
const dir=join(__dirname,"../browser/customer-journey");
const read=n=>readFileSync(join(dir,n),"utf8");
const hash=s=>createHash("sha256").update(s).digest("hex");
const c=read("pm035-brand-start-candidate.html"),d=read("pm035-brand-events-candidate.html");
const original=read("pm035-status-ui.mjs"),ui=read("pm035-brand-events-ui.mjs");
const css=read("pm035-brand-events-candidate.css");
const cssHash="e204c887128f0d565dcc9ad6314c4ad47ab17cfdd1bd341d6548f974e91c6a1b";
const htmlEdits=[
  ["<title>Skogssikt – syntetiskt Start- och varumärkesprov (app)</title>","<title>Skogssikt – syntetiskt händelsekortsprov (app)</title>"],
  ['<link rel="stylesheet" href="./pm035-brand-start-candidate.css">','<link rel="stylesheet" href="./pm035-brand-start-candidate.css">\n<link rel="stylesheet" href="./pm035-brand-events-candidate.css">'],
  ['<body class="pm035-brand-start">','<body class="pm035-brand-start pm035-brand-events">'],
  ['src="./pm035-status-ui.mjs"','src="./pm035-brand-events-ui.mjs"']
];
const oldList='    const li=document.createElement("li"),b=action(event.label+" · "+event.type,()=>model.openDetail(event.eventId));\n    li.dataset.eventId=event.eventId;b.dataset.eventId=event.eventId;li.append(b);return li;';
const newList=[
  '    const li=document.createElement("li"),b=action("",()=>model.openDetail(event.eventId));',
  '    const label=text("span",event.label);label.setAttribute("class","pm035-event-label");',
  '    const kind=text("span",event.type==="first_seen"?"Först registrerad i testjämförelsen":event.type==="changed"?"Ändrad i testjämförelsen":"Okänd händelsetyp i testunderlaget");kind.setAttribute("class","pm035-event-kind");',
  '    const day=text("span","Testsnapshot (UTC): "+event.day);day.setAttribute("class","pm035-event-day");',
  '    b.append(label,kind,day);',
  '    li.dataset.eventId=event.eventId;b.dataset.eventId=event.eventId;li.append(b);return li;'
].join("\n");
function derive(s,edits){for(const [a,b] of edits){assert.equal(s.split(a).length,2,a);s=s.replace(a,b);}return s;}
function validate(h,js,style){assert.equal(h,derive(c,htmlEdits));assert.equal(js,derive(original,[[oldList,newList]]));assert.equal(hash(style),cssHash);}
test("exact C and B handler, shell, CSS reference pins and one presentation-only handler delta",()=>{
  for(const [name,sha] of Object.entries({
    "pm035-brand-start-candidate.html":"dde451bb90b2ac85f72794afbda344b5553c55c7f58b6f374462121c77981fd6",
    "pm035-brand-start-candidate.css":"3030a6931a18a26a3f509e24b042dfd75fc34230d1238fa6d663c0ea92411a65",
    "pm035-shell-candidate.css":"bf6ee2d5db3298b3e9c1a679fb6d2e23495bc269709141faa3953bceb432f956",
    "pm035-status-ui.mjs":"58492f12f8ef13d6c974c63c9b5cbfb955feb0460fe75cc608672b0d85934821",
    "journey.css":"3a8f2303f3352f98bb999a9e1057399f6d8e21a98b3a59f402d4329564b0ff8d"
  })) assert.equal(hash(read(name)),sha,name);
  validate(d,ui,css);
  assert.doesNotMatch(css,/@import|url\s*\(|!important|content\s*:|display\s*:\s*none/i);
  assert.match(css,/min-height: var\(--skog-target\)/);
  assert.match(css,/#status\[data-status="status-unknown"\]/);
});
test("declared event and state token contrast pairs meet 4.5:1; no rendered claim",()=>{
  const shell=read("pm035-shell-candidate.css");
  const val=k=>{const h=shell.match(new RegExp("--skog-"+k+": #([0-9a-f]{6});","i"))?.[1];assert.ok(h,k);return h;};
  const lum=h=>[0,2,4].map(i=>parseInt(h.slice(i,i+2),16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
  for(const [fg,bg] of [["forest","surface"],["muted","surface"],["ink","surface"],["uncertain-ink","uncertain-bg"],["reserve-ink","reserve"]]){
    const a=lum(val(fg)),b=lum(val(bg));assert.ok((Math.max(a,b)+.05)/(Math.min(a,b)+.05)>=4.5,fg);
  }
});
for(const [label,index,before,after] of [
  ["synthetic notice",0,"Syntetisk testmiljö","Produktionsmiljö"],
  ["C CSP",0,"connect-src 'none'","connect-src *"],
  ["date claim",1,"Testsnapshot (UTC): ","Observerat i skogen: "],
  ["event interpretation",1,"Först registrerad i testjämförelsen","Bekräftad avverkning"],
  ["unknown fallback",1,"Okänd händelsetyp i testunderlaget","Bekräftad händelse"],
  ["event identity",1,"model.openDetail(event.eventId)","model.openDetail('other')"],
  ["uncertainty suppression",1,"Snapshot inte verifierad – inga resultat visas","Inga förändringar"],
  ["hidden cards",2,"display: grid;","display: none;"],
  ["unknown palette",2,"var(--skog-uncertain-bg)","var(--skog-notice-bg)"],
  ["external style",2,"margin: 0;","margin: 0; background: url(https://example.invalid/x);"]
]) test("reject "+label,()=>{const a=[d,ui,css],v=a[index].replace(before,after);assert.notEqual(v,a[index]);a[index]=v;assert.throws(()=>validate(...a));});

function shim(html){
  const nodes=new Map(),views=[];
  const document={body:null,activeElement:null,createElement:t=>new Node(t),getElementById:id=>{assert.ok(nodes.has(id),id);return nodes.get(id);},querySelectorAll:s=>{assert.equal(s,"[data-view]");return views;}};
  class Node {
    constructor(tag){this.tagName=tag;this.children=[];this.dataset={};this.attributes={};this.hidden=false;this.disabled=false;this.textContent="";this.value="";}
    append(...n){this.children.push(...n);} replaceChildren(...n){this.children=[...n];}
    setAttribute(k,v){this.attributes[k]=String(v);} removeAttribute(k){delete this.attributes[k];}
    addEventListener(k,fn){this["on"+k]=fn;} focus(){document.activeElement=this;}
  }
  document.body=new Node("body");document.activeElement=document.body;
  for(const m of html.matchAll(/<([a-z0-9-]+)\b([^>]*?)\bid="([^"]+)"([^>]*?)>/g)){
    const n=new Node(m[1]),a=m[2]+" "+m[4];n.hidden=/\bhidden\b/.test(a);n.disabled=/\bdisabled\b/.test(a);n.value=a.match(/\bvalue="([^"]*)"/)?.[1]??"";nodes.set(m[3],n);
  }
  for(const m of html.matchAll(/<button\b[^>]*\bdata-view="([^"]+)"/g)){const n=new Node("button");n.dataset.view=m[1];views.push(n);}
  nodes.get("kind").value="radius";
  return {document,views,Option:class extends Node{constructor(t,v){super("option");this.textContent=t;this.value=v;}}};
}
test("D actual handler: event cards, history/map parity, details and state clearing",async()=>{
  const oldDoc=globalThis.document,oldOption=globalThis.Option,s=shim(d);
  globalThis.document=s.document;globalThis.Option=s.Option;
  const el=id=>s.document.getElementById(id),nav=v=>s.views.find(b=>b.dataset.view===v).onclick();
  const ids=id=>el(id).children.map(x=>x.dataset.eventId);
  const empty=()=>{assert.deepEqual(ids("events"),[]);assert.deepEqual(ids("history-list"),[]);assert.deepEqual(ids("map-grid"),[]);assert.equal(el("detail").hidden,true);};
  async function day(value,status){
    el("day").value=value;el("day").onchange();
    for(let i=0;i<50&&el("status").dataset.status==="loading";i++)await new Promise(setImmediate);
    assert.equal(el("status").dataset.status,status);
  }
  try{
    await import(pathToFileURL(join(dir,"pm035-brand-events-ui.mjs")).href);
    assert.equal(el("workspace").hidden,true);
    await el("login-a").onclick();await el("add").onclick();await nav("overview");
    assert.equal(el("status").dataset.status,"ready");
    assert.equal(ids("events").length,2);assert.deepEqual(ids("events"),ids("history-list"));assert.deepEqual(ids("events"),ids("map-grid"));
    const expected=ids("events");
    for(const li of el("events").children){
      const b=li.children[0];assert.equal(b.dataset.eventId,li.dataset.eventId);
      assert.deepEqual(b.children.map(x=>x.attributes.class),["pm035-event-label","pm035-event-kind","pm035-event-day"]);
      assert.match(b.children[0].textContent,/^(Ändrad|Ny) yta/);
      assert.match(b.children[1].textContent,/^(Ändrad|Först registrerad) i testjämförelsen$/);
      assert.equal(b.children[2].textContent,"Testsnapshot (UTC): 2026-01-03");
      await b.onclick();assert.equal(el("detail").hidden,false);assert.ok(el("detail").children[1].textContent.includes(b.dataset.eventId));
    }
    await nav("feed");assert.deepEqual(ids("events"),expected);
    await nav("history");assert.deepEqual(ids("events"),expected);
    await nav("map");assert.deepEqual(ids("map-grid"),expected);assert.deepEqual(ids("events"),[]);
    await nav("overview");await day("2026-01-01","baseline");empty();
    await day("2026-01-02","unavailable");empty();
    await day("2026-01-03","ready");assert.deepEqual(ids("events"),expected);
    await nav("watch");await el("pause").onclick();await nav("feed");assert.equal(el("status").dataset.status,"paused");empty();
    await nav("watch");await el("resume").onclick();await nav("feed");assert.deepEqual(ids("events"),expected);
    await el("revoke").onclick();assert.equal(el("status").dataset.status,"denied");empty();
    await el("logout").onclick();assert.equal(el("workspace").hidden,true);empty();
    await el("login-b").onclick();await nav("feed");assert.equal(el("status").dataset.status,"choose-area");empty();
  }finally{globalThis.document=oldDoc;globalThis.Option=oldOption;}
});
