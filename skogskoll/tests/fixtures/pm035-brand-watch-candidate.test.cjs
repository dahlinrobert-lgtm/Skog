// Manual offline E candidate. No browser, provider, or production claims.
const {test}=require("node:test");
const assert=require("node:assert/strict");
const {readFileSync}=require("node:fs");
const {join}=require("node:path");
const {pathToFileURL}=require("node:url");
const {createHash}=require("node:crypto");
const dir=join(__dirname,"../browser/customer-journey");
const read=n=>readFileSync(join(dir,n),"utf8");
const hash=s=>createHash("sha256").update(s).digest("hex");
const d=read("pm035-brand-events-candidate.html"),e=read("pm035-brand-watch-candidate.html");
const original=read("pm035-brand-events-ui.mjs"),ui=read("pm035-brand-watch-ui.mjs");
const css=read("pm035-brand-watch-candidate.css");
const pins=["8f028c99fff26c073d1ec1193180b37bdec0aca2c05a2647e87c08a9ddbcd8b6","65f8755ad4cffa2e6853163bb4e32ebcff9dc23538518ac90ceebdecd1d8a3bd","bd1ce04f06f7a67bd498d5d9b1c9c12d0d71ca420688021bf9ccd5b6dc6f5436"];
function validate(...a){assert.deepEqual(a.map(hash),pins);}
test("pinned D and E; all existing IDs, CSP, primary navigation and controls retained",()=>{
  assert.equal(hash(d),"7872b63383f47ab947a8e8301e417a7e5f59ea14efde3cb27576a08baae3d5a7");
  assert.equal(hash(original),"0d3adc4851f27b467f29a4db24544dc613548d520a0e43f579dac58f906ca940");
  assert.equal(hash(read("pm035-brand-events-candidate.css")),"e204c887128f0d565dcc9ad6314c4ad47ab17cfdd1bd341d6548f974e91c6a1b");
  validate(e,ui,css);
  const ids=h=>[...h.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]).sort();
  assert.deepEqual(ids(e),[...ids(d),"watch-search-route"].sort());
  assert.equal(new Set(ids(e)).size,ids(e).length);
  for(const re of [/<svg[\s\S]*?<\/svg>/,/<meta http-equiv="Content-Security-Policy"[^>]+>/,/<nav class="pm035-primary"[\s\S]*?<\/nav>/,/<div class="property-search"[\s\S]*?id="property-confirm"[^>]+>/])assert.equal(e.match(re)[0],d.match(re)[0]);
  assert.ok(e.indexOf('id="areas"')<e.indexOf('id="property-query"'));
  for(const id of ["pause","resume","refresh-areas","add","rename","remove","property-confirm"])assert.equal(e.match(new RegExp('<button id="'+id+'"[^>]*>[^<]+</button>'))[0],d.match(new RegExp('<button id="'+id+'"[^>]*>[^<]+</button>'))[0]);
  assert.match(e,/Syntetisk testmiljö/);
  assert.doesNotMatch(css,/@import|url\s*\(|!important|content\s*:|display\s*:\s*none/i);
});
test("handler delta is limited to watch status projection and route; D eventList, existing writes and render guards intact",()=>{
  const delta='\n  el("watch-status").dataset.areaState=selected?(selected.enabled===true?"active":selected.enabled===false?"paused":"unknown"):"none";\n  el("watch-search-route").disabled=busy||!s.account||s.status==="denied";';
  const route=ui.match(/el\("watch-search-route"\)\.onclick=async\(\)=>\{[\s\S]*?\n\};\n/)[0];
  assert.ok(route.includes('await run(()=>model.navigate("watch"))'));
  assert.ok(route.includes('epoch===expected&&current?.account===account'));
  assert.doesNotMatch(route,/model\.(searchProperty|confirmProperty|addArea|setEnabled)/);
  assert.equal(ui.replace(delta,"").replace(route,""),original);
});
for(const [label,index,before,after] of [
  ["synthetic notice",0,"Syntetisk testmiljö","Produktionsmiljö"],
  ["CSP",0,"connect-src 'none'","connect-src *"],
  ["confirmation",0,'id="property-confirm" disabled','id="property-confirm"'],
  ["unknown false active",1,'?"paused":"unknown"','?"paused":"active"'],
  ["route auto-search",1,'model.navigate("watch")','model.searchProperty("TEST 1:1")'],
  ["route stale focus",1,"epoch===expected&&",""],
  ["denial control",1,'busy||!s.account||s.status==="denied"','busy'],
  ["hidden status",2,"padding: 8px 12px;","display: none;"],
  ["external asset",2,"padding: 12px;","background: url(https://example.invalid/x);"]
]) test("reject "+label,()=>{const a=[e,ui,css],v=a[index].replace(before,after);assert.notEqual(v,a[index]);a[index]=v;assert.throws(()=>validate(...a));});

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
test("E actual handler: watch status, route only, search preview/confirmation, denial and account isolation",async()=>{
  const oldDoc=globalThis.document,oldOption=globalThis.Option,s=shim(e);
  globalThis.document=s.document;globalThis.Option=s.Option;
  const el=id=>s.document.getElementById(id),nav=v=>s.views.find(b=>b.dataset.view===v).onclick();
  const idle=async()=>{for(let i=0;i<400&&el("status").dataset.status==="loading";i++)await new Promise(r=>setTimeout(r,5));assert.notEqual(el("status").dataset.status,"loading");};
  const route=el("watch-search-route");
  try{
    await import(pathToFileURL(join(dir,"pm035-brand-watch-ui.mjs")).href);
    assert.equal(route.disabled,true);
    await el("login-a").onclick();
    assert.equal(el("watch-status").dataset.areaState,"none");
    await el("add").onclick();
    assert.equal(el("watch-status").textContent,"Aktiv");
    assert.equal(el("watch-status").dataset.areaState,"active");
    assert.equal(el("areas").children.length,1);
    el("pause").focus();await el("pause").onclick();
    assert.equal(el("watch-status").dataset.areaState,"paused");assert.equal(el("watch-status").textContent,"Pausad");
    assert.equal(s.document.activeElement,el("resume"));assert.equal(el("events").children.length,0);
    await el("resume").onclick();assert.equal(el("watch-status").dataset.areaState,"active");
    await nav("map");assert.equal(route.disabled,false);
    route.focus();const pending=route.onclick();assert.equal(route.disabled,true);await pending;
    assert.equal(el("watch").hidden,false);assert.equal(s.document.activeElement,el("property-query"));
    assert.deepEqual(el("property-candidates").children,[]);assert.equal(el("property-preview").hidden,true);
    assert.equal(el("property-confirm").disabled,true);assert.equal(el("areas").children.length,1);
    el("property-search").onclick();await idle();
    assert.ok(el("property-candidates").children.length>0);
    await el("property-candidates").children[0].children[0].onclick();
    assert.equal(el("property-preview").hidden,false);assert.equal(el("property-confirm").disabled,false);
    el("property-buffer").value="500";el("property-buffer").oninput();assert.equal(el("property-confirm").disabled,true);
    el("property-buffer").value="0";el("property-buffer").oninput();assert.equal(el("property-confirm").disabled,false);
    el("property-confirm").onclick();await idle();assert.equal(el("areas").children.length,2);
    await nav("map");route.focus();const interrupted=route.onclick();await el("logout").onclick();await interrupted;
    assert.equal(el("workspace").hidden,true);assert.notEqual(s.document.activeElement,el("property-query"));assert.equal(el("areas").children.length,0);
    await el("login-b").onclick();assert.equal(el("areas").children.length,0);
    await nav("map");await el("revoke").onclick();assert.equal(route.disabled,true);await route.onclick();
    assert.equal(el("watch").hidden,true);assert.equal(el("property-preview").hidden,true);
  }finally{globalThis.document=oldDoc;globalThis.Option=oldOption;}
});
