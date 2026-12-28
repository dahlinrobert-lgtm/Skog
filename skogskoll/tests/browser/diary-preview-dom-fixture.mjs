/** D2.2f.8: fixture-only real DOM port. Fixed invented geometry, no fetch,
 * no production imports except the existing inert F6/F4 diagnostic modules.
 * No F7 byte verification in browser; its Node gate remains separate.
 */
import { createSyntheticPreviewHost } from "../../src/synthetic-preview-host-rehearsal.mjs";

const canonical = x => JSON.stringify(Object.fromEntries(Object.keys(x).sort().map(k=>[k,x[k]])));
const source="synthetic-diary",scope="synthetic-scope";
const raw=canonical({schema:"synthetic-consumer-context-v1",source,scope,
  context:"a".repeat(64),status:"RECENT_SCOPE_ONLY",asOf:4,lastCompleteTick:3,attemptTick:3,mapBuildTick:4,
  mapStatus:"SYNTHETIC_BOUND_ONLY",observationReceipt:"b".repeat(64),result:"NOT_PROJECTED"});
const stale=canonical({...JSON.parse(raw),status:"STALE",mapStatus:"QUARANTINE",asOf:9});
const shell=document.querySelector("#shell"),pane=document.querySelector("#pane"),
  status=document.querySelector("#status"),toggle=document.querySelector("#toggle"),
  focusSwitch=document.querySelector("#focus-switch");
let enabled=false,focused=true,fault=null,staged=null,isolated=false,current=raw;
function suppress(node) {node.hidden=true;node.inert=true;node.setAttribute("aria-hidden","true");}
function restore(node) {node.removeAttribute("aria-hidden");node.inert=false;node.hidden=false;}
function moveFocus() {if(shell.contains(document.activeElement))toggle.focus();}
const port={
  hide(){
    moveFocus();
    if(["hide","both"].includes(fault)){
      // Independent enclosing surface, including descendants and hit targets.
      // No automatic unquarantine; report failure to host even if outer gate works.
      suppress(shell);isolated=true;throw Error("fixture hide fault");
    }
    suppress(pane);return true;
  },
  clear(){
    staged=null;
    if(["clear","both"].includes(fault))throw Error("fixture clear fault");
    pane.replaceChildren();return true;
  },
  stage(diagnostic){
    if(isolated||diagnostic.status!=="RECENT_SCOPE_ONLY"||diagnostic.mapStatus!=="SYNTHETIC_BOUND_ONLY")return false;
    const fragment=document.createDocumentFragment();
    const marker=document.createElement("button");
    marker.id="reference";marker.type="button";marker.textContent="Syntetisk referenspunkt";
    marker.setAttribute("aria-expanded","false");marker.setAttribute("aria-controls","popup");
    const tooltip=document.createElement("div");tooltip.id="hint";tooltip.hidden=true;
    tooltip.setAttribute("role","tooltip");tooltip.textContent="Endast syntetisk referens.";
    marker.setAttribute("aria-describedby","hint");
    marker.addEventListener("focus",()=>{tooltip.hidden=false});
    marker.addEventListener("blur",()=>{tooltip.hidden=true});
    marker.addEventListener("mouseenter",()=>{tooltip.hidden=false});
    marker.addEventListener("mouseleave",()=>{if(document.activeElement!==marker)tooltip.hidden=true});
    const circle=document.createElement("div");circle.id="circle";circle.setAttribute("aria-hidden","true");
    const popup=document.createElement("div");popup.id="popup";popup.hidden=true;
    const description=document.createElement("p");description.textContent="Referens, inte åtgärdsplats.";
    const close=document.createElement("button");close.type="button";close.textContent="Stäng referens";
    popup.append(description,close);
    marker.addEventListener("click",()=>{popup.hidden=false;marker.setAttribute("aria-expanded","true");close.focus()});
    close.addEventListener("click",()=>{popup.hidden=true;marker.setAttribute("aria-expanded","false");marker.focus()});
    fragment.append(marker,circle,tooltip,popup);staged=fragment;return true;
  },
  commit(){if(!staged||isolated||!pane.hidden)return false;pane.replaceChildren(staged);staged=null;return true},
  reveal(){if(isolated||!enabled||!focused||!pane.hidden)return false;restore(pane);return true}
};
const host=createSyntheticPreviewHost({source,scope,port});
host.setVisibility(false,true);
host.setCurrent(raw);
function sync(){const x=host.snapshot();status.textContent=x.status.text;toggle.setAttribute("aria-pressed",String(enabled));return x;}
function enable(value){enabled=value;host.setVisibility(enabled,focused);return sync();}
function focus(value){focused=value;host.setVisibility(enabled,focused);return sync();}
function setContext(value){current=value;host.setCurrent(current);return sync();}
let pending=null,flight=null;
async function load(mode="ready"){
  const captured=current;
  const p=host.load(async()=>captured,async()=>{
    if(mode==="pending")return new Promise(resolve=>{pending=resolve;sync()});
    return mode==="ready"&&captured===raw;
  });
  sync();const ok=await p;sync();return ok;
}
toggle.addEventListener("click",()=>{enable(!enabled);if(enabled)void load()});
focusSwitch.addEventListener("click",()=>{focus(!focused)});
sync();
// Local opt-in browser harness only. All values fixed; no arbitrary payloads.
window.fixture=Object.freeze({
  load:()=>load(),enable,focus,stale:()=>setContext(stale),recent:()=>setContext(raw),
  fail:()=>load("invalid"),
  startPending(){if(flight)throw Error("one fixture flight");flight=load("pending")},
  finishPending:async()=>{if(!pending||!flight)throw Error("no pending fixture");pending(true);pending=null;const p=flight;flight=null;return p},
  hasPending:()=>pending!==null,
  fault:value=>{if(![null,"clear","hide","both"].includes(value))throw Error("fixture fault");fault=value},
  snapshot:()=>sync()
});
