"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {createHash, webcrypto} = require("node:crypto");

const source = fs.readFileSync(path.join(__dirname, "../docs/project-manager/app.js"), "utf8");
// Actual polling/auth code; renderer has its own DOM regression suite. Replace only
// rendering side effects so we can count commits and inject rendering failure.
const marker = "  const render = (data, publication) => {";
assert.equal(source.split(marker).length, 2);
const instrumented = source.replace(marker, marker + "\n    globalThis.renderSpy(data, publication); return;")
  .replace("  const authConfig = window.PROJECT_MANAGER_AUTH;", "  globalThis.testPollDelay = pollDelay;\n  const authConfig = window.PROJECT_MANAGER_AUTH;");

class Node {
  constructor() { this.children = []; this.textContent = ""; this.hidden = false; this.disabled = false; this.handlers = {}; }
  appendChild(child) { this.children.push(child); return child; }
  replaceChildren(...children) { this.children = children; }
  addEventListener(name, fn) { this.handlers[name] = fn; }
  setAttribute(name, value) { this[name] = value; }
}
const account = {homeAccountId:"owner", tenantId:"tenant", username:"test"};
const config = {containerUrl:"https://example.test/private", latestUrl:"https://example.test/private/latest.json",
  storageScope:"scope", storageApiVersion:"version", tenantId:"tenant", clientId:"app", redirectUri:"https://example.test"};
function fixture(id, stamp, changes = {}) {
  const data = {schema_version:1, snapshot_type:"read_only_github_inventory", observed_at_utc:stamp, status:"success",
    expected_repositories:1, successful_repositories:1, failed_repositories:0, errors:[],
    security:{read_only:true, no_repository_writes:true, no_secrets_in_output:true},
    projects:[{project_id:"skog",repository:"dahlinrobert-lgtm/Skog",status:"success",open_work_items:[],latest_workflow_runs:[]}],
    source_registry:{schema_version:1,status:"success",source_repository:"dahlinrobert-lgtm/Skog",
      source_ref:"main",source_path:"data-platform/config/sources.yml",expected_sources:1,sources:[{source_id:"s"}]},
    priority_backlog:{status:"success",task_count:1,tasks:[{id:"PM-001"}]}, ...changes};
  const bytes = Buffer.from(JSON.stringify(data));
  return {data, bytes, pointer:{latest_schema_version:1,snapshot_type:"read_only_github_inventory",source_workflow_run_id:id,
    payload_blob:"snapshots/"+id+"/dashboard-data.json",manifest_blob:"snapshots/"+id+"/manifest.json",
    payload_bytes:bytes.length,payload_sha256:createHash("sha256").update(bytes).digest("hex"),
    inventory_observed_at_utc:stamp,published_at_utc:stamp}};
}
const first = fixture(100,"2026-12-19T10:00:00Z");
const second = fixture(101,"2026-12-19T10:05:00Z");
const third = fixture(102,"2026-12-19T10:10:00Z");
const delay = () => new Promise(resolve => setImmediate(resolve));
async function settle(predicate) {
  for (let i=0;i<200;i++) { if(predicate()) return; await delay(); }
  assert.fail("asynchronous refresh did not settle");
}
function harness(initial = first, signedIn=true) {
  const nodes = new Map(), timers = new Map(), requests=[], commits=[];
  const h={now:Date.parse("2026-12-19T10:15:00Z"),fixture:initial,pointerError:0,payloadError:0,tokenError:false,
    tokenAccount:account, popups:0, timerId:0, failRender:false, holdPointer:null};
  const el=id=>{if(!nodes.has(id))nodes.set(id,new Node());return nodes.get(id)};
  class FakeDate extends Date {
    constructor(...args){ super(...(args.length?args:[h.now])); }
    static now(){return h.now;}
  }
  class InteractionRequiredAuthError extends Error {}
  class MSAL {
    getActiveAccount(){return signedIn?account:null;}
    getAllAccounts(){return signedIn?[account]:[];}
    setActiveAccount(){}
    async acquireTokenSilent(){ if(h.tokenError) throw new InteractionRequiredAuthError("test");return {accessToken:"synthetic",account:h.tokenAccount}; }
    async acquireTokenPopup(){h.popups++;return {accessToken:"synthetic",account};}
    async loginPopup(){h.popups++;return {account};}
    async logoutPopup(){}
  }
  const context={window:{PROJECT_MANAGER_AUTH:config,msal:{PublicClientApplication:MSAL,InteractionRequiredAuthError}},
    document:{getElementById:el,createElement:()=>new Node(),createTextNode:()=>new Node()},
    URL,Intl,Date:FakeDate,TextDecoder,Uint8Array,AbortController,crypto:webcrypto,
    setTimeout(fn,ms){const id=++h.timerId;timers.set(id,{fn,ms});return id;},
    clearTimeout(id){timers.delete(id);},
    renderSpy(data,p){commits.push(p.source_workflow_run_id);if(h.failRender&&p.source_workflow_run_id===102)throw Error("render failed");},
    fetch:async(url,options)=>{
      assert.equal(options.method,"GET");assert.equal(options.redirect,"error");assert.equal(options.headers.Authorization,"Bearer synthetic");
      requests.push(url);
      const pointer=url===config.latestUrl;
      if(pointer&&h.holdPointer) await h.holdPointer;
      const status=(pointer?h.pointerError:h.payloadError)||200;
      return {ok:status===200,status,json:async()=>h.fixture.pointer,
        arrayBuffer:async()=>Uint8Array.from(h.fixture.bytes).buffer};
    }
  };
  vm.runInNewContext(instrumented,context);
  return Object.assign(h,{el,timers,requests,commits,context,
    refresh:()=>el("refresh-button").handlers.click(),
    logout:()=>el("logout-button").handlers.click(),
    ready:()=>settle(()=>!el("refresh-button").disabled||(!el("login-button").hidden && el("dashboard-content").hidden)),
    next:()=>{assert.equal(timers.size,1);const [id,t]=[...timers][0];timers.delete(id);return t.fn();}});
}
(async()=>{
  const h=harness();await h.ready();
  assert.deepEqual(h.commits,[100]);assert.equal(h.requests.length,2);assert.equal(h.timers.size,1);
  assert.equal(h.el("dashboard-content").hidden,false);
  assert.equal(h.el("refresh-button")["aria-busy"],"false");
  assert.match(h.el("refresh-notice").textContent,/Ny snapshot inläst/);
  const pd=h.context.testPollDelay;
  const cases=[
    ["2026-12-18T14:59:30Z",30_000], // Friday 15:59:30 Stockholm
    ["2026-12-18T15:00:00Z",60_000], // Friday 16:00
    ["2026-12-18T23:59:00Z",60_000], // Saturday 00:59
    ["2026-12-19T00:00:00Z",3_600_000], // Saturday 01:00
    ["2026-12-19T08:30:00Z",1_800_000], // Saturday 09:30
    ["2026-12-19T09:00:00Z",60_000], // Saturday 10:00
    ["2026-12-20T09:00:00Z",60_000], // Sunday
    ["2026-12-21T09:00:00Z",3_600_000], // Monday
    ["2026-07-06T14:00:00Z",60_000] // summer Monday 16:00
  ];
  for (const [stamp,ms] of cases) assert.equal(pd(new Date(stamp)),ms,stamp);
  // A real click starts a held pointer-only request; verify feedback before and after it settles.
  let releaseSame;h.holdPointer=new Promise(r=>releaseSame=r);
  h.now+=1000;h.refresh();
  assert.equal(h.el("refresh-button").disabled,true);
  assert.equal(h.el("refresh-button")["aria-busy"],"true");
  assert.equal(h.el("refresh-button").textContent,"Kontrollerar …");
  assert.match(h.el("refresh-notice").textContent,/Kontrollerar senaste/);
  await settle(()=>h.requests.length===3);h.refresh();assert.equal(h.requests.length,3);
  releaseSame();h.holdPointer=null;await h.ready();
  assert.equal(h.requests.length,3);assert.deepEqual(h.commits,[100]);
  assert.equal(h.el("refresh-button").disabled,false);
  assert.equal(h.el("refresh-button")["aria-busy"],"false");
  assert.equal(h.el("refresh-button").textContent,"Kontrollera nu");
  assert.match(h.el("refresh-notice").textContent,/11:15:01/);
  assert.match(h.el("refresh-notice").textContent,/Ingen ny snapshot publicerad/);
  h.fixture=second;await h.next();assert.deepEqual(h.commits,[100,101]);assert.equal(h.requests.length,5);
  assert.match(h.el("refresh-notice").textContent,/Ny snapshot inläst/);
  h.fixture=first;await h.next();assert.deepEqual(h.commits,[100,101]);assert.match(h.el("refresh-notice").textContent,/misslyckades/);
  h.fixture={...second,pointer:{...second.pointer,payload_sha256:"a".repeat(64)}};await h.next();assert.deepEqual(h.commits,[100,101]);
  h.fixture={...third,bytes:Buffer.from("invalid")};await h.next();assert.deepEqual(h.commits,[100,101]);
  h.fixture={...third,pointer:{...third.pointer,payload_sha256:"a".repeat(64)}};await h.next();assert.deepEqual(h.commits,[100,101]);
  h.fixture=fixture(102,third.data.observed_at_utc,{status:"partial"});await h.next();assert.deepEqual(h.commits,[100,101]);
  h.fixture={...third,pointer:{...third.pointer,payload_blob:"../outside.json"}};await h.next();assert.deepEqual(h.commits,[100,101]);
  h.fixture={...third,pointer:{...third.pointer,inventory_observed_at_utc:"2026-12-19T10:11:00Z"}};await h.next();assert.deepEqual(h.commits,[100,101]);
  h.fixture=fixture(102,second.data.observed_at_utc);await h.next();assert.deepEqual(h.commits,[100,101]);
  h.fixture=third;h.failRender=true;await h.next();assert.deepEqual(h.commits,[100,101,102,101]);h.failRender=false;
  h.pointerError=500;await h.next();assert.equal(h.el("dashboard-content").hidden,false);assert.match(h.el("refresh-notice").textContent,/misslyckades/);
  assert.equal(h.el("refresh-button")["aria-busy"],"false");assert.equal(h.el("refresh-button").disabled,false);
  h.pointerError=0;await h.next();assert.equal(h.commits.at(-1),102);assert.match(h.el("refresh-notice").textContent,/Senast kontrollerad/);
  h.now+=86_400_000;await h.next();assert.equal(h.commits.at(-1),102);assert.equal(h.commits.filter(x=>x===102).length,3); // stale refresh from cache
  h.pointerError=403;await h.next();assert.equal(h.el("dashboard-content").hidden,true);assert.equal(h.timers.size,0);

  const t=harness();await t.ready();t.tokenError=true;await t.next();assert.equal(t.popups,0);assert.equal(t.el("dashboard-content").hidden,true);assert.equal(t.timers.size,0);
  const wrong=harness();await wrong.ready();wrong.tokenAccount={...account,homeAccountId:"other"};await wrong.next();assert.equal(wrong.el("dashboard-content").hidden,true);assert.equal(wrong.timers.size,0);
  const denied=harness();await denied.ready();denied.fixture=second;denied.payloadError=401;await denied.next();assert.equal(denied.el("dashboard-content").hidden,true);
  const pending=harness();await pending.ready();let release;pending.holdPointer=new Promise(r=>release=r);
  pending.fixture=second;pending.refresh();await settle(()=>pending.requests.length===3);
  pending.refresh();assert.equal(pending.requests.length,3);
  await pending.logout();release();await delay();await delay();assert.deepEqual(pending.commits,[100]);assert.equal(pending.timers.size,0);assert.equal(pending.el("dashboard-content").hidden,true);
  assert.equal(pending.el("refresh-button")["aria-busy"],"false");assert.equal(pending.el("refresh-button").disabled,true);assert.equal(pending.el("refresh-notice").textContent,"");
  const timed=harness();await timed.ready();let unhold;timed.holdPointer=new Promise(r=>unhold=r);
  timed.fixture=second;timed.refresh();await settle(()=>timed.requests.length===3);
  assert.equal(timed.timers.size,1);const [timeoutId,timeout]=[...timed.timers][0];
  assert.equal(timeout.ms,30_000);timed.timers.delete(timeoutId);timeout.fn();unhold();
  await timed.ready();assert.deepEqual(timed.commits,[100]);assert.equal(timed.el("dashboard-content").hidden,false);
  assert.match(timed.el("refresh-notice").textContent,/misslyckades/);assert.equal(timed.timers.size,1);
  assert.equal(timed.el("refresh-button")["aria-busy"],"false");assert.equal(timed.el("refresh-button").disabled,false);
  const initialBad=harness(fixture(100,first.data.observed_at_utc,{failed_repositories:1}));await initialBad.ready();assert.equal(initialBad.commits.length,0);assert.equal(initialBad.timers.size,0);
  const anonymous=harness(first,false);assert.equal(anonymous.requests.length,0);assert.equal(anonymous.timers.size,0);
  assert.equal(h.timers.size,0);
  console.log("Verified polling checks passed (Stockholm cadence, pointer-only, integrity, partial, errors, auth loss, stale, logout race, no overlap).");
})().catch(err=>{console.error(err);process.exitCode=1;});
