// Offline synthetic serving oracle ONLY; no HTTP, JWT, PostGIS, or production DB.
// Principal, clock and policy callbacks model trusted server dependencies.
// Match receipts are synthetic attestations, not geometric evidence.
import { readBaselineFixture } from "./durable-baseline-fixture.mjs";

const MAX = 20000;
const id = v => typeof v === "string" && /^[A-Za-z0-9:_-]{1,128}$/.test(v);
const sha = v => typeof v === "string" && /^[a-f0-9]{64}$/.test(v);
const text = v => typeof v === "string" && v.length > 0 && v.length <= 2048 && v.trim() === v;
const time = v => typeof v === "string" && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(v) &&
  Number.isFinite(Date.parse(v)) && new Date(v).toISOString() === v.replace("Z",".000Z");
const exact = (v, keys) => v !== null && typeof v === "object" && !Array.isArray(v) &&
  Object.getPrototypeOf(v) === Object.prototype &&
  JSON.stringify(Object.keys(v).sort()) === JSON.stringify([...keys].sort());
const require = condition => { if (!condition) throw new Error("invalid fixture state"); };
const scope = v => JSON.stringify([v.source,v.product,v.layer]);
const matchKey = v => JSON.stringify([v.area_id,v.area_revision,v.event_id]);
const rows = v => Array.isArray(v) && v.length <= MAX;
const unique = (map,k,v) => { require(!map.has(k)); map.set(k,v); };
const status = s => ({status:s});

function policyIndex(policy, state) {
  require(exact(policy,["baseline_head","areas","rights","matches"]) &&
    policy.baseline_head === state.head && rows(policy.areas) && rows(policy.rights) &&
    rows(policy.matches) && rows(state.events));
  const areas = new Map(), rights = new Map(), matches = new Map(), events = new Map();
  for (const e of state.events) unique(events,e.event_id,e);
  for (const a of policy.areas) {
    require(exact(a,["id","user_id","enabled","revision","created_at"]) &&
      id(a.id) && id(a.user_id) && typeof a.enabled === "boolean" &&
      sha(a.revision) && time(a.created_at));
    unique(areas,a.id,a);
  }
  for (const r of policy.rights) {
    require(exact(r,["source","product","layer","customer_visibility","rights_evidence_ref","valid_from","valid_until"]) &&
      text(r.source) && r.source.startsWith("synthetic:") && text(r.product) && text(r.layer) &&
      ["approved","revoked","not_assessed","denied"].includes(r.customer_visibility) &&
      (r.rights_evidence_ref === null || (text(r.rights_evidence_ref) && r.rights_evidence_ref.startsWith("fixture-only:"))) &&
      time(r.valid_from) && time(r.valid_until) && r.valid_from < r.valid_until);
    unique(rights,scope(r),r);
  }
  for (const m of policy.matches) {
    require(exact(m,["area_id","user_id","area_revision","event_id","matched"]) &&
      id(m.area_id) && id(m.user_id) && sha(m.area_revision) && sha(m.event_id) &&
      typeof m.matched === "boolean" && areas.has(m.area_id) && events.has(m.event_id));
    // A prior owner's or older revision's receipt is never transferable.
    unique(matches,matchKey(m),m);
  }
  return {areas,rights,matches,events};
}

function visible(e,a,index,now) {
  const r = index.rights.get(scope(e));
  const m = index.matches.get(matchKey({area_id:a.id,area_revision:a.revision,event_id:e.event_id}));
  return !!(r && m && m.matched === true && m.user_id === a.user_id &&
    r.customer_visibility === "approved" && r.rights_evidence_ref !== null &&
    r.rights_evidence_ref === e.rights_evidence_ref &&
    r.valid_from <= e.detected_at && e.detected_at <= now && now < r.valid_until &&
    a.created_at <= e.detected_at);
}

// Deliberately minimal output; no other owner's areas, raw record/hash, source ID,
// underlying snapshot/run, rights evidence, internal counts, or match receipts.
const project = (e,a) => ({
  event_id:e.event_id, watch_area_id:a.id, event_type:e.event_type,
  detected_at:e.detected_at, source_event_at:e.source_event_at,
  source_published_at:e.source_published_at, snapshot_captured_at:e.snapshot_captured_at,
  source:e.source, product:e.product, layer:e.layer
});

export function createCustomerFeedFixture({baselinePath, resolvePrincipal, readPolicy, clock}) {
  require([resolvePrincipal,readPolicy,clock].every(f=>typeof f==="function"));
  function read(request, detail) {
    if (!exact(request,detail?["watch_area_id","event_id"]:["watch_area_id"]) ||
      !id(request.watch_area_id) || (detail && !sha(request.event_id))) return status("invalid_request");
    try {
      // The request supplies neither principal nor rights nor an as-of time.
      const principal = resolvePrincipal();
      if (!exact(principal,["user_id","authenticated"]) ||
        principal.authenticated !== true || !id(principal.user_id)) return status("unauthenticated");
      const now = clock();
      require(time(now));
      const state = readBaselineFixture(baselinePath);
      // Re-read current policy on every call; never use historical approval as a grant.
      // A synchronous fixture snapshot, not distributed transactional freshness.
      const index = policyIndex(readPolicy(),state);
      const area = index.areas.get(request.watch_area_id);
      if (!area || area.user_id !== principal.user_id || area.enabled !== true) return status("not_found");
      if (detail) {
        const e = index.events.get(request.event_id);
        return e && visible(e,area,index,now) ? {status:"ok",event:project(e,area)} : status("not_found");
      }
      const events = state.events.filter(e=>visible(e,area,index,now)).map(e=>project(e,area));
      events.sort((a,b)=>a.detected_at===b.detected_at ?
        (a.event_id<b.event_id?-1:a.event_id>b.event_id?1:0) : a.detected_at>b.detected_at?-1:1);
      return {status:"ok",events};
    } catch {
      // Dependency, corruption and unknown policy are errors, never an empty feed.
      return status("unavailable");
    }
  }
  return Object.freeze({list:request=>read(request,false),detail:request=>read(request,true)});
}
