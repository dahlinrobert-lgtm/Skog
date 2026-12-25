// Reproducible source-review evidence, NOT an acceptance test and NOT in the CI test glob.
// This intentionally characterizes the pre-fix PM-021-C history UI. Do not retain a
// known defect as a desired behavior when implementing the later regression.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";
import { createLocalMatchPreview as sourcePreview } from "../../src/watch-area-preview.mjs";
import { createLocalMatchPreview as pagesPreview } from "../../../docs/skogskoll/src/watch-area-preview.mjs";

const source=readFileSync(new URL("../../index.html",import.meta.url),"utf8");
const pages=readFileSync(new URL("../../../docs/skogskoll/index.html",import.meta.url),"utf8");
function parts(html){
 const history=html.match(/<section[^>]*id="history"[\s\S]*?<\/section>/)?.[0];
 const map=html.match(/<section[^>]*id="map-preview"[\s\S]*?<\/section>/)?.[0];
 const handler=html.match(/const matchPreview=createLocalMatchPreview\(\);[\s\S]*?(?=const flowDate=)/)?.[0];
 const areas=html.match(/function getAreas\(\)\{return remoteAreas\}/)?.[0];
 const escape=html.split("\n").find(x=>x.startsWith("const escapeHtml=value=>"));
 assert(history&&map&&handler&&areas&&escape,"review fragments unavailable");
 return {history,map,handler,areas,escape};
}
assert.deepEqual(parts(source),parts(pages),"source/Pages review parity");
function observe(html,createPreview){
 const p=parts(html),handlers=new Map(),storageData=new Map();
 const storage={getItem:k=>storageData.get(k)??null,setItem:(k,v)=>storageData.set(k,v)};
 const preview=createPreview({storage});
 let injectedFailure=false;
 const mockPreview={saveObservations:rows=>preview.saveObservations(rows),run(args){
  if(injectedFailure)throw Error("synthetic run error");
  return preview.run(args);
 }};
 const elements=Object.fromEntries(["seedMatchDemo","clearMatchDemo","runMatchPreview","matchPreviewStatus","matchPreviewResults"].map(id=>[id,{
  textContent:"",innerHTML:"",addEventListener:(event,fn)=>handlers.set(id+":"+event,fn)
 }]));
 const area={id:"synthetic-area",name:"Syntetiskt område",type:"radius",center:[19.67,63.75],radiusM:500};
 const env={createLocalMatchPreview:()=>mockPreview,remoteAreas:[area],byId(id){assert(Object.hasOwn(elements,id));return elements[id];}};
 runInNewContext(p.escape+"\n"+p.areas+"\n"+p.handler,env,{timeout:1000});
 const click=id=>handlers.get(id+":click")();
 const status=()=>elements.matchPreviewStatus.textContent,results=()=>elements.matchPreviewResults.innerHTML;
 click("seedMatchDemo");
 assert.equal(preview.listObservations().length,2);
 click("runMatchPreview");
 const filtered=preview.run({areas:[area]});
 assert.equal(filtered.length,1);assert.equal(filtered[0].match,true);
 assert.match(status(),/1 matchande område\/post-par/);
 assert.match(results(),/syntetisk testdata/);
 storage.setItem("skogskoll.alertPreferences.v1",JSON.stringify({matchPref:false}));
 click("runMatchPreview");
 const all=preview.run({areas:[area]});
 assert.equal(all.length,2);assert.equal(all.filter(x=>x.match===true).length,1);
 assert.match(status(),/2 matchande område\/post-par/); // observed misleading label
 assert.match(results(),/Ingen geografisk match/);
 const previous=results();
 env.remoteAreas=[];click("runMatchPreview");
 assert.match(status(),/Skapa först minst ett lokalt bevakningsområde/);
 assert.equal(results(),previous); // observed stale cards
 env.remoteAreas=[area];injectedFailure=true;click("runMatchPreview");
 assert.match(status(),/Matchningstestet misslyckades/);
 assert.equal(results(),previous); // injected failure, not observed live
 injectedFailure=false;
 click("clearMatchDemo");assert.equal(results(),"");assert.equal(preview.listObservations().length,0);
 assert.match(p.history,/<strong>0<\/strong><span class="small">Verifierade larm<\/span>/);
 assert.match(p.history,/Inte ansluten/);
 assert.match(p.map,/ska visa samma valda dag och händelse/);
 return {filteredPairs:1,unfilteredPairs:2,geographicallyMatchingPairs:1,displayedMatchingCount:2,
  staleCardsAfterNoAreas:true,staleCardsAfterInjectedFailure:true,clearRemovesCards:true,disconnectedHistoryDisplaysZero:true,
  mapFutureDayLinkText:true};
}
const a=observe(source,sourcePreview),b=observe(pages,pagesPreview);
assert.deepEqual(a,b);
console.log(JSON.stringify({kind:"PRE_FIX_CHARACTERIZATION_ONLY",sourcePagesParity:true,observations:a,actualBrowserRuns:0,actualProviderCalls:0,acceptance:"NOT_RUN"},null,2));
