/** D2.2f.6: inert host for a hidden, minimized synthetic diagnostic surface.
 * Independent current context supplied by owner fixture, never from response.
 * Port functions synchronous, instance-scoped, return true on acknowledgment.
 * Async preparation is detached and must not mutate port/display.
 * No browser, network client, geometry, payload, real data or release.
 */
import { createSyntheticConsumer } from "./synthetic-consumer-lifecycle.mjs";

const TEXT = Object.freeze({
  UNKNOWN: "Aktualitet ännu inte verifierad.",
  LOADING: "Kontrollerar aktuell observation.",
  PREPARING: "Kontrollerar intern förhandsvisning.",
  HIDDEN: "Förhandsvisningen är avstängd.",
  HOLD: "Underlaget kan inte verifieras. Ingen godkänd visning.",
  SUPPRESSION_FAILED: "Visningen kunde inte döljas. Isolera ytan.",
  RECENT_SCOPE_ONLY: "Aktuell observation för detta sökområde. Endast syntetiskt prov.",
  MISSING_SCOPE: "Observation för sökområdet saknas.",
  NO_BASELINE: "Verifierad baslinje saknas.",
  INCOMPLETE: "Observationen är ofullständig.",
  STALE: "Senaste fullständiga observationen är föråldrad.",
  PAUSED: "Insamlingen är pausad i provet.",
  RECOVERY_PENDING: "Dataluckan är ännu inte avstämd."
});

function ack(fn, ...args) {
  if (fn(...args) !== true) throw Error("host port acknowledgment");
}
// Drop full source identifiers, alias, receipt and any upstream context.
// No raw diary title, number, free text, data rows, count or map features.
function minimize(x) {
  return Object.freeze({ audience:"INTERNAL_SYNTHETIC_ONLY",status:x.status,
    lastCompleteTick:x.lastCompleteTick,attemptTick:x.attemptTick,
    mapBuildTick:x.mapBuildTick,mapStatus:x.mapStatus,result:x.result });
}

export function createSyntheticPreviewHost({source,scope,port}) {
  if(!port || !["hide","clear","stage","commit","reveal"].every(k=>typeof port[k]==="function"))
    throw Error("fixture host configuration");
  let current=null, active=null, enabled=true, focused=true, busy=false;
  let suppression="UNKNOWN", phase="UNKNOWN", reason="NO_CURRENT_CONTEXT", status="UNKNOWN";
  const consumer=createSyntheticConsumer({source,scope,renderer:{
    clear:()=>ack(()=>port.clear()),
    stage:x=>ack(v=>port.stage(v),minimize(x)),
    commit:()=>ack(()=>port.commit())
  }});
  const visible=()=>enabled&&focused;
  function exclusive(fn) {
    if(busy) throw Error("host reentry");
    busy=true;try{return fn()}finally{busy=false}
  }
  function publish(p,r,s=p) {phase=p;reason=r;status=s;}
  function hide() {
    try {ack(()=>port.hide());suppression="HIDDEN";return true}
    catch {suppression="UNKNOWN";publish("HOLD","HOST_SUPPRESSION_FAILED","SUPPRESSION_FAILED");return false}
  }
  // Abort listeners can run synchronously. Schedule outside the host lock;
  // object identity is revoked first and remains the actual generation gate.
  function cancel(old) {if(old)queueMicrotask(()=>old.controller.abort());}
  function stop(next,why) {
    // Revoke object identity before calling any callback. Hide independently
    // of clear. A hide failure never claims physical suppression.
    const old=active;active=null;
    const hidden=hide();
    consumer.checkCurrent(null); // clears staged or committed lifecycle state
    cancel(old);
    if(hidden) publish(consumer.snapshot().clearFailed?"HOLD":next,
      consumer.snapshot().clearFailed?"RENDERER_CLEAR_FAILED":why);
    return hidden&&!consumer.snapshot().clearFailed;
  }
  function valid(g) { return active===g && current===g.expected && visible(); }
  function fail(g,why) {
    if(!valid(g))return false;
    stop("HOLD",why);return false;
  }
  // Suppress any pre-existing unqualified visual state even before first load.
  exclusive(()=>hide());
  return Object.freeze({
    setCurrent(raw) { return exclusive(()=>{
      if(typeof raw!=="string"||raw.length<1||raw.length>4096||/[^\x20-\x7e]/.test(raw)) {
        current=null;stop("HOLD","INVALID_CURRENT_CONTEXT");return false;
      }
      if(raw===current)return suppression!=="UNKNOWN";
      current=raw;return stop(visible()?"UNKNOWN":"HIDDEN","CONTEXT_CHANGED");
    });},
    setVisibility(nextEnabled,nextFocused) {return exclusive(()=>{
      if(typeof nextEnabled!=="boolean"||typeof nextFocused!=="boolean")throw Error("visibility");
      if(enabled===nextEnabled&&focused===nextFocused)return suppression!=="UNKNOWN";
      enabled=nextEnabled;focused=nextFocused;
      const hidden=stop(visible()?"UNKNOWN":"HIDDEN","VISIBILITY_CHANGED");
      const ok=consumer.setVisibility(enabled,focused);
      if(!ok && suppression==="HIDDEN")publish("HOLD","RENDERER_CLEAR_FAILED");
      return hidden&&ok;
    });},
    async load(request,prepare=async()=>true) {
      // Only normalized diagnostic wire string admitted by existing lifecycle.
      // No callback gets the independently current context as an argument.
      const g=exclusive(()=>{
        if(!visible())return null;
        if(typeof request!=="function"||typeof prepare!=="function") {stop("HOLD","INVALID_REQUEST");return null}
        const old=active;active=null;
        if(!hide()) {consumer.checkCurrent(null);cancel(old);return null}
        cancel(old);
        const token=consumer.begin(current);
        if(!token) {publish("HOLD",consumer.snapshot().reason);return null}
        const next={token,expected:current,controller:new AbortController()};
        active=next;publish("LOADING","AWAITING_RESPONSE");return next;
      });
      if(!g)return false;
      try {
        const candidate=await request({signal:g.controller.signal});
        const staged=exclusive(()=>{
          if(!valid(g))return false;
          if(!consumer.stage(g.token,candidate,current))return fail(g,"INVALID_OR_STALE_RESPONSE");
          publish("PREPARING","DETACHED_PREPARATION");return true;
        });
        if(!staged)return false;
        // Detached async work returns only an explicit ready acknowledgment.
        // No DOM, no renderer callbacks, no raw candidate passed into it.
        const ready=await prepare({signal:g.controller.signal});
        return exclusive(()=>{
          if(!valid(g))return false;
          if(ready!==true)return fail(g,"PREPARATION_FAILED");
          if(!consumer.commit(g.token,current))return fail(g,"COMMIT_FAILED");
          try {
            ack(()=>port.reveal());suppression="DIAGNOSTIC_ONLY";
          } catch {return fail(g,"REVEAL_FAILED")}
          active=null;publish("DIAGNOSTIC","SYNTHETIC_ONLY",consumer.snapshot().diagnostic.status);
          return true;
        });
      } catch {
        return exclusive(()=>fail(g,"REQUEST_OR_PREPARATION_FAILED"));
      }
    },
    snapshot() {
      const model=consumer.snapshot();
      return Object.freeze({phase,reason,suppression,visible:visible(),clearFailed:model.clearFailed,
        diagnostic:phase==="DIAGNOSTIC"&&suppression==="DIAGNOSTIC_ONLY"?minimize(model.diagnostic):null,
        status:Object.freeze({role:"status",ariaLive:"polite",ariaAtomic:true,text:TEXT[status]||TEXT.HOLD}),
        authority:model.authority});
    }
  });
}
