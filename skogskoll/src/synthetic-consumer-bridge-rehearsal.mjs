/** D2.2f.5: offline Node-only parity bridge. No transport, UI or authority.
 * The current diary view must come from independently replayed D2.2f.2,
 * not from the arriving response. This adapter cannot itself prove freshness.
 */
import { createHash } from "node:crypto";
import { mapWorkerScanToSnapshotEnvelope } from "./snapshot-envelope-adapter.mjs";

const HEX = /^[0-9a-f]{64}$/;
const NAME = /^synthetic-[a-z0-9]{1,24}$/;
const validHash = x => typeof x === "string" && x.length === 64 && HEX.test(x);
const validName = x => typeof x === "string" && x === x.trim() && NAME.test(x);
const tick = x => Number.isSafeInteger(x) && x >= 0 && x <= 10000;
const sha = text => createHash("sha256").update(text, "ascii").digest("hex");
function must(ok, why) { if (!ok) throw Error(why); }
function objectKeys(x, keys) {
  return x !== null && typeof x === "object" && !Array.isArray(x) &&
    Object.keys(x).length === keys.length && keys.every(k => Object.hasOwn(x,k));
}
// Sort nested keys as Python d.raw does, allow only ASCII fixture values and
// safe integer numbers. No prototype mutation or permissive normalization.
function canonical(x) {
  if (x === null || typeof x === "boolean") return JSON.stringify(x);
  if (typeof x === "string") {
    must(!/[^\x20-\x7e]/.test(x), "non-ASCII fixture value"); return JSON.stringify(x);
  }
  if (typeof x === "number") {
    must(Number.isSafeInteger(x), "non-integer fixture number"); return JSON.stringify(x);
  }
  if (Array.isArray(x)) return "["+x.map(canonical).join(",")+"]";
  must(x && typeof x === "object", "fixture object");
  return "{"+Object.keys(x).sort().map(k=>canonical(k)+":"+canonical(x[k])).join(",")+"}";
}
function pinned(raw,pin,max) {
  must(typeof raw==="string" && raw.length>0 && raw.length<=max &&
    !/[^\x20-\x7e]/.test(raw) && validHash(pin) && sha(raw)===pin, "wire identity/bound");
  // nesting bounded explicitly before recursive canonicalization
  let depth=0, quoted=false, escaped=false;
  for(const ch of raw) {
    if(quoted) { if(escaped) escaped=false; else if(ch==="\\") escaped=true; else if(ch==='"') quoted=false; }
    else if(ch==='"') quoted=true;
    else if(ch==="{"||ch==="[") { depth++; must(depth<=12,"wire depth"); }
    else if(ch==="}"||ch==="]") depth--;
  }
  const val=JSON.parse(raw);
  must(canonical(val)===raw,"wire canonical"); return val;
}
function exact(candidate,pin,current,currentPin,max) {
  must(candidate===current && pin===currentPin, "stale or altered response");
  return pinned(current,currentPin,max);
}
const statuses = new Set(["RECENT_SCOPE_ONLY","MISSING_SCOPE","NO_BASELINE","INCOMPLETE","STALE","PAUSED","RECOVERY_PENDING"]);
const mapStatuses = new Set(["NOT_PROVIDED","QUARANTINE","SYNTHETIC_BOUND_ONLY"]);
function context({source,scope,binding,asOf,status,lastCompleteTick,attemptTick,observationReceipt,mapBuildTick,mapStatus,result}) {
  const raw=canonical({schema:"synthetic-consumer-context-v1",source,scope,context:binding,asOf,status,
    lastCompleteTick,attemptTick,observationReceipt,mapBuildTick,mapStatus,result});
  must(raw.length<=4096,"context bound"); return raw;
}

export function adaptDiaryView(candidate,pin,current,currentPin,aliasRaw,aliasPin,selectedScope) {
  const v=exact(candidate,pin,current,currentPin,16384);
  const a=pinned(aliasRaw,aliasPin,4096);
  must(objectKeys(v,["schema","audience","clock","roster","evidence","as_of_tick","coverage","scopes","map","authority"]) &&
    v.schema==="synthetic-diary-consumer-v1" && v.audience==="INTERNAL_SYNTHETIC_ONLY" &&
    v.clock==="SYNTHETIC_FIXTURE_TICKS_NOT_REAL_TIME" && validHash(v.roster) && validHash(v.evidence) &&
    tick(v.as_of_tick) && Array.isArray(v.scopes) && v.scopes.length>=1 && v.scopes.length<=8 &&
    objectKeys(v.authority,["acquisition","notification","deletion","customer_release"]) &&
    Object.values(v.authority).every(x=>x===false) &&
    objectKeys(v.map,["status","label","reasons","built_tick","geography_tick","geography_age_ticks","declared_bindings","verified_bindings","receipt","geography_receipt","render_allowed","payload_verified"]) &&
    mapStatuses.has(v.map.status) && v.map.render_allowed===false && v.map.payload_verified===false,
    "diary fixture view");
  must(objectKeys(a,["schema","roster","aliases"]) && a.schema==="synthetic-scope-alias-v1" &&
    a.roster===v.roster && Array.isArray(a.aliases) && a.aliases.length===v.scopes.length && validHash(selectedScope),
    "alias roster");
  const names=new Set(); let selected=null, previous="";
  for(let i=0;i<v.scopes.length;i++) {
    const row=v.scopes[i], alias=a.aliases[i];
    must(objectKeys(row,["scope","county","query","mode","status","label","stream_available","gap_unresolved","paused","last_complete_tick","last_complete_receipt","age_ticks","last_attempt_tick","last_attempt_code","last_reconcile_tick","last_derived_tick"]) &&
      validHash(row.scope) && row.scope>previous && statuses.has(row.status) &&
      objectKeys(alias,["scope","alias"]) && alias.scope===row.scope && validName(alias.alias) && !names.has(alias.alias),
      "alias scope identity/order");
    previous=row.scope; names.add(alias.alias);
    if(row.scope===selectedScope) selected={row,name:alias.alias};
  }
  must(selected!==null,"undeclared scope");
  // For the whole trusted view, coverage remains declared scope counts, never
  // a result/unique-case count or all-country freshness. Do not expose counts.
  const recent=v.scopes.filter(r=>r.status==="RECENT_SCOPE_ONLY").length;
  const unavailable=v.scopes.filter(r=>r.status==="MISSING_SCOPE").length;
  const status=recent===v.scopes.length?"ALL_PLANNED_RECENT_ONLY":recent?"MIXED_COVERAGE":"NO_RECENT_SCOPE";
  const label={ALL_PLANNED_RECENT_ONLY:"ALL_DECLARED_SCOPES_RECENT_ONLY",
    MIXED_COVERAGE:"SOME_DECLARED_SCOPES_NOT_RECENT",NO_RECENT_SCOPE:"NO_DECLARED_SCOPE_RECENT"}[status];
  must(objectKeys(v.coverage,["status","label","denominator","planned","recent","unavailable","not_recent"]) &&
    v.coverage.status===status && v.coverage.label===label && v.coverage.denominator==="DECLARED_SCOPES_ONLY" &&
    v.coverage.planned===v.scopes.length && v.coverage.recent===recent && v.coverage.unavailable===unavailable &&
    v.coverage.not_recent===v.scopes.length-recent,"declared coverage");
  const {row,name}=selected;
  const binding=sha(canonical({schema:"synthetic-diary-bridge-binding-v1",
    view_sha256:currentPin,aliases_sha256:aliasPin,scope_sha256:selectedScope}));
  return context({source:"synthetic-diary",scope:name,binding,asOf:v.as_of_tick,status:row.status,
    lastCompleteTick:row.last_complete_tick,attemptTick:row.last_attempt_tick,
    observationReceipt:row.last_complete_receipt,mapBuildTick:v.map.built_tick,
    mapStatus:v.map.status,result:"NOT_PROJECTED"});
}

// Second neutral source: exact pinned invented worker/scan/metadata fixture,
// actual existing neutral envelope adapter. Fake observation tick supplied
// independently as part of the current fixture; never derive from captured_at.
export function adaptNeutralFixture(candidate,pin,current,currentPin) {
  const x=exact(candidate,pin,current,currentPin,8192);
  must(objectKeys(x,["schema","scope","asOf","attemptTick","pollRun","scanSession","metadata"]) &&
    x.schema==="synthetic-neutral-bridge-v1" && x.scope==="synthetic-neutralscope" &&
    tick(x.asOf) && tick(x.attemptTick) && x.attemptTick<=x.asOf &&
    objectKeys(x.pollRun,["id","source","status","fetched_count","finished_at"]) &&
    objectKeys(x.scanSession,["id","source","status","source_count","fetched_count","next_offset","completed_at"]) &&
    objectKeys(x.metadata,["product","endpoint","layer","query_definition","coverage_key","schema_version","identity_version"]) &&
    x.pollRun.source==="synthetic-neutral" && x.scanSession.source==="synthetic-neutral" &&
    validName(x.pollRun.id) && validName(x.scanSession.id) &&
    canonical(x.metadata)===canonical({product:"synthetic-product",endpoint:"https://synthetic.invalid/fixture",
      layer:"synthetic-layer",query_definition:"synthetic-query",coverage_key:"synthetic-neutralscope",
      schema_version:"synthetic-v1",identity_version:"synthetic-v1"}) &&
    x.pollRun.finished_at==="2000-01-01T00:00:00.000Z" &&
    [null,"2000-01-01T00:00:00.000Z"].includes(x.scanSession.completed_at) &&
    ["success","warning","failed"].includes(x.pollRun.status) &&
    ["complete","running","failed","abandoned"].includes(x.scanSession.status) &&
    [x.pollRun.fetched_count,x.scanSession.source_count,x.scanSession.fetched_count,x.scanSession.next_offset].every(n=>Number.isSafeInteger(n)&&n>=0&&n<=10000),
    "neutral fixture scope");
  const r=mapWorkerScanToSnapshotEnvelope(x);
  must(r.valid && r.envelope && r.envelope.customer_visibility==="not_assessed" &&
    r.envelope.rights_evidence_ref===null,"neutral envelope");
  const complete=r.envelope.status==="complete";
  const status=complete?(x.asOf-x.attemptTick<=2?"RECENT_SCOPE_ONLY":"STALE"):"INCOMPLETE";
  // A neutral zero is only the complete reconciled synthetic population;
  // no diary result count, no customer release, no actual source coverage.
  const result=status==="RECENT_SCOPE_ONLY" && r.envelope.diagnostics.source_count===0?
    "VERIFIED_ZERO_FIXTURE":"NOT_PROJECTED";
  return context({source:"synthetic-neutral",scope:x.scope,binding:currentPin,asOf:x.asOf,status,
    lastCompleteTick:complete?x.attemptTick:null,attemptTick:x.attemptTick,
    observationReceipt:complete?currentPin:null,mapBuildTick:null,mapStatus:"NOT_PROVIDED",result});
}
