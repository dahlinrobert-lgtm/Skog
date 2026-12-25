import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";
import { createLocalMatchPreview as sourcePreview } from "../src/watch-area-preview.mjs";
import { createLocalMatchPreview as pagesPreview } from "../../docs/skogskoll/src/watch-area-preview.mjs";

const source=readFileSync(new URL("../index.html",import.meta.url),"utf8");
const pages=readFileSync(new URL("../../docs/skogskoll/index.html",import.meta.url),"utf8");
function parts(html){
 const history=html.match(/<section[^>]*id="history"[\s\S]*?<\/section>/)?.[0];
 const handler=html.match(/const matchPreview=createLocalMatchPreview\(\);[\s\S]*?(?=const flowDate=)/)?.[0];
 const areas=html.match(/function getAreas\(\)\{return remoteAreas\}/)?.[0];
 const escape=html.split("\n").find(x=>x.startsWith("const escapeHtml=value=>"));
 assert(history&&handler&&areas&&escape,"missing history fragments");
 return {history,handler,areas,escape};
}
function harness(html,createPreview){
 const p=parts(html),handlers=new Map(),storageData=new Map();
 const storage={getItem:k=>storageData.get(k)??null,setItem:(k,v)=>storageData.set(k,v)};
 const preview=createPreview({storage});
 let injectedFailure=false,runs=0;
 const wrapper={saveObservations:rows=>preview.saveObservations(rows),run(args){
  runs++;if(injectedFailure)throw Error("synthetic run error");
  return preview.run(args);
 }};
 const elements=Object.fromEntries(["seedMatchDemo","clearMatchDemo","runMatchPreview","matchPreviewStatus","matchPreviewResults"].map(id=>[id,{
  textContent:"",innerHTML:"",addEventListener:(event,fn)=>handlers.set(id+":"+event,fn)
 }]));
 const area={id:"synthetic-area",name:"Syntetiskt område",type:"radius",center:[19.67,63.75],radiusM:500};
 const env={createLocalMatchPreview:()=>wrapper,remoteAreas:[area],areaStatusPending:null,byId(id){assert(Object.hasOwn(elements,id));return elements[id];}};
 runInNewContext(p.escape+"\n"+p.areas+"\n"+p.handler,env,{timeout:1000});
 const click=id=>handlers.get(id+":click")();
 return {area,preview,click,env,fail:v=>{injectedFailure=v;},runs:()=>runs,
  prefs:v=>storage.setItem("skogskoll.alertPreferences.v1",JSON.stringify({matchPref:v})),
  status:()=>elements.matchPreviewStatus.textContent,results:()=>elements.matchPreviewResults.innerHTML};
}
function count(h,shown,matched){
 assert.ok(h.status().startsWith(`Matchningstest klart: ${shown} visade testpar, varav ${matched} geografiska matchningar.`));
 assert.match(h.status(),/Beräkningen kördes lokalt; inga nätverksanrop eller aviseringar gjordes/);
 assert.equal((h.results().match(/<article class="history-item">/g)||[]).length,shown);
}
test("history source and Pages markup and executed handler stay identical",()=>assert.deepEqual(parts(source),parts(pages)));
for(const [label,html,make] of [["source",source,sourcePreview],["Pages",pages,pagesPreview]]){
 test(label+": disconnected history marks verified alerts unknown, not zero",()=>{
  const {history}=parts(html);
  assert.match(history,/<strong>Okänt – data saknas<\/strong><span class="small">Verifierade larm<\/span>/);
  assert.doesNotMatch(history,/<strong>0<\/strong><span class="small">Verifierade larm/);
  assert.match(history,/Inte ansluten/);
  assert.match(history,/lokala syntetiska observationer och dina sparade bevakningsområden/);
  assert.match(history,/id="matchPreviewStatus"[^>]*aria-live="polite"/);
 });
 test(label+": default and explicitly enabled match preference counts actual matches",()=>{
  const h=harness(html,make);h.click("seedMatchDemo");h.click("runMatchPreview");count(h,1,1);
  assert.match(h.results(),/syntetisk testdata/);assert.doesNotMatch(h.results(),/Ingen geografisk match/);
  h.prefs(true);h.click("runMatchPreview");count(h,1,1);
 });
 test(label+": unfiltered test shows two pairs but only one geographic match",()=>{
  const h=harness(html,make);h.click("seedMatchDemo");h.prefs(false);h.click("runMatchPreview");count(h,2,1);
  assert.match(h.results(),/Ingen geografisk match/);
  assert.equal((h.results().match(/syntetisk testdata/g)||[]).length,2);
  h.prefs(true);h.click("runMatchPreview");count(h,1,1);
 });
 test(label+": empty match result differs from disconnected real alert status",()=>{
  const h=harness(html,make);h.click("seedMatchDemo");h.env.remoteAreas=[{...h.area,center:[0,0]}];
  h.click("runMatchPreview");count(h,0,0);assert.match(h.results(),/Inga matchningar för de sparade lokala testposterna/);
  assert.match(parts(html).history,/Okänt – data saknas/);
  h.prefs(false);h.click("runMatchPreview");count(h,2,0);
 });
 test(label+": no saved areas clears prior cards without running matching and recovers",()=>{
  const h=harness(html,make);h.click("seedMatchDemo");h.click("runMatchPreview");count(h,1,1);
  h.env.remoteAreas=[];h.click("runMatchPreview");assert.equal(h.results(),"");assert.equal(h.runs(),1);
  assert.match(h.status(),/Inget sparat bevakningsområde tillgängligt/);assert.doesNotMatch(h.status(),/lokalt bevakningsområde/);
  h.env.remoteAreas=[h.area];h.click("runMatchPreview");count(h,1,1);
 });
 test(label+": injected match failure clears old cards and subsequent success recovers",()=>{
  const h=harness(html,make);h.click("seedMatchDemo");h.click("runMatchPreview");count(h,1,1);
  h.fail(true);h.click("runMatchPreview");assert.equal(h.results(),"");assert.match(h.status(),/Matchningstestet misslyckades: synthetic run error/);
  h.fail(false);h.click("runMatchPreview");count(h,1,1);
 });
 test(label+": seed and clear reset cards and preserve synthetic marking and escaped content",()=>{
  const h=harness(html,make);h.click("seedMatchDemo");h.env.remoteAreas=[{...h.area,name:'<b>syntetiskt</b>'}];
  h.click("runMatchPreview");count(h,1,1);assert.match(h.results(),/&lt;b&gt;syntetiskt&lt;\/b&gt;/);
  assert.doesNotMatch(h.results(),/<b>syntetiskt<\/b>/);
  h.click("seedMatchDemo");assert.equal(h.results(),"");assert.equal(h.preview.listObservations().length,2);
  h.click("runMatchPreview");count(h,1,1);h.click("clearMatchDemo");
  assert.equal(h.results(),"");assert.equal(h.preview.listObservations().length,0);
  assert.match(h.status(),/Lokala testposter rensade/);
  h.click("runMatchPreview");count(h,0,0);
 });
}
