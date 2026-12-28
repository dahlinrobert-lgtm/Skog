/** D2.2f.4. Isolated diagnostic lifecycle; no DOM, network, map payload or authority.
 * The caller supplies independently current canonical synthetic context.
 * Renderer port is synchronous, instance-scoped, diagnostic-only:
 * clear(), stage(view) (off-display), commit() (atomic diagnostic replacement).
 */
const SCHEMA = "synthetic-consumer-context-v1";
const MAX_TEXT = 4096;
const NAME = /^synthetic-[a-z0-9]{1,24}$/;
const HEX = /^[0-9a-f]{64}$/;
const STATES = new Set(["RECENT_SCOPE_ONLY", "MISSING_SCOPE", "NO_BASELINE",
  "INCOMPLETE", "STALE", "PAUSED", "RECOVERY_PENDING"]);
const MAP = new Set(["NOT_PROVIDED", "QUARANTINE", "SYNTHETIC_BOUND_ONLY"]);
const KEYS = ["asOf", "attemptTick", "context", "lastCompleteTick", "mapBuildTick",
  "mapStatus", "observationReceipt", "result", "schema", "scope", "source", "status"].sort();
const tick = x => Number.isSafeInteger(x) && x >= 0 && x <= 10000;
const name = x => typeof x === "string" && x === x.trim() && NAME.test(x);
const digest = x => typeof x === "string" && x.length === 64 && HEX.test(x);

function decode(raw, source, scope) {
  // ASCII-only bounded canonical fixture wire form; reject duplicate/extra keys,
  // order/whitespace drift, non-integer ticks and all map/case/authority payloads.
  if (typeof raw !== "string" || raw.length < 1 || raw.length > MAX_TEXT ||
      /[^\x20-\x7e]/.test(raw)) throw Error("context bounds");
  const x = JSON.parse(raw);
  if (!x || Array.isArray(x) || typeof x !== "object" ||
      Object.keys(x).length !== KEYS.length ||
      !KEYS.every(k => Object.hasOwn(x, k)) ||
      JSON.stringify(Object.fromEntries(KEYS.map(k => [k, x[k]]))) !== raw)
    throw Error("context schema/canonical");
  if (x.schema !== SCHEMA || x.source !== source || x.scope !== scope || !digest(x.context) ||
      !tick(x.asOf) || !STATES.has(x.status) || !MAP.has(x.mapStatus))
    throw Error("context identity/status");
  const optionalTick = v => v === null || (tick(v) && v <= x.asOf);
  if (![x.attemptTick, x.lastCompleteTick, x.mapBuildTick].every(optionalTick) ||
      (x.lastCompleteTick === null ? x.observationReceipt !== null : !digest(x.observationReceipt)) ||
      (x.lastCompleteTick !== null && (x.attemptTick === null || x.attemptTick < x.lastCompleteTick)) ||
      (x.mapStatus === "NOT_PROVIDED" ? x.mapBuildTick !== null : x.mapBuildTick === null) ||
      (x.status === "RECENT_SCOPE_ONLY" && x.lastCompleteTick === null) ||
      (x.mapStatus === "SYNTHETIC_BOUND_ONLY" &&
        (x.status !== "RECENT_SCOPE_ONLY" || x.mapBuildTick < x.lastCompleteTick)) ||
      (["MISSING_SCOPE", "NO_BASELINE"].includes(x.status) && x.lastCompleteTick !== null) ||
      (x.status === "MISSING_SCOPE" && x.attemptTick !== null) ||
      !["NOT_PROJECTED", "VERIFIED_ZERO_FIXTURE"].includes(x.result) ||
      (x.result === "VERIFIED_ZERO_FIXTURE" &&
        (x.status !== "RECENT_SCOPE_ONLY" || x.lastCompleteTick !== x.attemptTick)))
    throw Error("context semantics");
  return Object.freeze(x);
}

const noAuthority = Object.freeze({ acquisition: false, notification: false,
  deletion: false, customerRelease: false, mapRender: false });

export function createSyntheticConsumer({source, scope, renderer}) {
  if (!name(source) || !name(scope) || !renderer ||
      !["clear", "stage", "commit"].every(k => typeof renderer[k] === "function"))
    throw Error("fixture consumer configuration");
  let enabled = true, focused = true, busy = false, token = null, expected = null;
  let committed = null, committedRaw = null, staged = null, phase = "UNKNOWN";
  let reason = "NO_VERIFIED_VIEW", clearFailed = false;
  const visible = () => enabled && focused;
  function exclusive(fn) {
    if (busy) throw Error("renderer reentry");
    busy = true;
    try { return fn(); } finally { busy = false; }
  }
  function stop(next, why) {
    token = expected = staged = committed = committedRaw = null;
    phase = next;
    reason = why;
    clearFailed = false;
    try { renderer.clear(); }
    catch { clearFailed = true; phase = "HOLD"; reason = "RENDERER_CLEAR_FAILED"; }
    return !clearFailed;
  }
  function current(t) { return token !== null && token === t && visible(); }
  function guarded(t, context, f) {
    if (!current(t)) return false; // late responses cannot touch the display
    if (context !== expected) { stop("HOLD", "CONTEXT_CHANGED"); return false; }
    try { return f(); }
    catch { stop("HOLD", "VALIDATION_OR_RENDERER_FAILED"); return false; }
  }
  function diagnostic(x) {
    return Object.freeze({ audience: "INTERNAL_SYNTHETIC_ONLY", source, scope,
      status: x.status, asOf: x.asOf, lastCompleteTick: x.lastCompleteTick,
      attemptTick: x.attemptTick, mapBuildTick: x.mapBuildTick,
      observationReceipt: x.observationReceipt, result: x.result,
      mapStatus: x.mapStatus, authority: noAuthority });
  }
  return Object.freeze({
    begin(currentContext) { return exclusive(() => {
      if (!stop(visible() ? "UNKNOWN" : "HIDDEN", "NEW_GENERATION") || !visible()) return null;
      try { decode(currentContext, source, scope); }
      catch { stop("HOLD", "INVALID_CONTEXT"); return null; }
      // Object identity, not caller-provided serial or AbortController.
      token = Object.freeze({});
      expected = currentContext;
      phase = "LOADING"; reason = "AWAITING_CURRENT_VIEW";
      return token;
    }); },
    stage(t, candidate, currentContext) { return exclusive(() => guarded(t, currentContext, () => {
      if (phase !== "LOADING" || candidate !== expected) throw Error("candidate mismatch");
      const x = decode(candidate, source, scope);
      staged = diagnostic(x);
      renderer.stage(staged);
      phase = "STAGED"; reason = "NOT_COMMITTED";
      return true;
    })); },
    commit(t, currentContext) { return exclusive(() => guarded(t, currentContext, () => {
      if (phase !== "STAGED" || staged === null) throw Error("not staged");
      renderer.commit();
      committed = staged; committedRaw = expected;
      token = expected = staged = null; // consume generation; duplicate callbacks ignored
      phase = "DIAGNOSTIC"; reason = "SYNTHETIC_ONLY";
      return true;
    })); },
    fail(t) { return exclusive(() => {
      if (!current(t)) return false;
      stop("HOLD", "LOAD_FAILED"); return true;
    }); },
    checkCurrent(currentContext) { return exclusive(() => {
      // Explicit external context update also invalidates a committed view.
      const prior = token === null ? committedRaw : expected;
      if (prior === null) return false;
      if (currentContext !== prior) { stop("HOLD", "CONTEXT_CHANGED"); return false; }
      return true;
    }); },
    setVisibility(nextEnabled, nextFocused) { return exclusive(() => {
      if (typeof nextEnabled !== "boolean" || typeof nextFocused !== "boolean")
        throw Error("visibility flags");
      if (enabled === nextEnabled && focused === nextFocused) return !clearFailed;
      enabled = nextEnabled; focused = nextFocused;
      return stop(visible() ? "UNKNOWN" : "HIDDEN", "VISIBILITY_CHANGED");
    }); },
    snapshot() {
      return Object.freeze({ phase, reason, visible: visible(), clearFailed,
        diagnostic: committed, authority: noAuthority });
    }
  });
}
