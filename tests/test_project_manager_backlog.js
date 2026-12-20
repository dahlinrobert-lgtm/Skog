"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

// Minimal DOM for actual render helper; no auth, browser network or Azure.
class Node {
  constructor(tag) { this.tagName = tag; this.children = []; this.textContent = ""; }
  setAttribute(name, value) { this[name] = value; }
  appendChild(child) { this.children.push(child); return child; }
  replaceChildren(...children) { this.children = children; }
}
const elements = new Map();
const document = {
  getElementById(id) { if (!elements.has(id)) elements.set(id, new Node("div")); return elements.get(id); },
  createElement(tag) { return new Node(tag); },
  createTextNode(value) { const node = new Node("#text"); node.textContent = value; return node; }
};
const source = fs.readFileSync(path.join(__dirname, "../docs/project-manager/app.js"), "utf8");
const marker = "  const render = (data, publication) => {";
assert.equal(source.split(marker).length, 2);
const sandbox = {document, URL};
vm.runInNewContext(source.replace(marker, "  globalThis.testRender = renderPriorityBacklog; globalThis.testSourceEvidence = renderSourceEvidence; globalThis.testAIReviews = renderAIReviews; return;\n" + marker), sandbox);
const render = sandbox.testRender;
const list = document.getElementById("priority-backlog-list");
const flatten = (node) => [node, ...node.children.flatMap(flatten)];
const texts = (node) => flatten(node).map(n => n.textContent).join("\n");
const longStatus = "Historisk status " + "x".repeat(19000) + " SLUTSTATUS";
const longNext = "Historiskt nästa steg " + "y".repeat(7400) + " SLUTSTEG";
const task = (id, priority, extra = {}) => ({id, title: "Test", priority, status: "Öppen", goal: "Delmål A", next_step: "Granska", source_url: "https://github.com/example/repo/blob/main/docs/PROJECT_BACKLOG.md", ...extra});
const rows = [
  task("PM-032", "P3"), task("PM-024", "P2", {duplicate_id: true}),
  task("PM-027", "P0 – högsta", {status: longStatus, next_step: longNext, evidence: "Bevis"}),
  task("PM-024", "P1", {duplicate_id: true, source_url: "javascript:alert(1)"}),
  task("PM-999", "P10", {status: "<img src=x onerror=alert(1)>", next_step: null})
];
render({status: "success", task_count: rows.length, source_repository: "example/repo", source_path: "docs/PROJECT_BACKLOG.md", source_commit: "abc123456", duplicate_ids: ["PM-024"], tasks: rows});
assert.deepEqual(list.children.filter(n => n.tagName === "section").map(n => n.children[0].textContent), ["P0 · Högsta prioritet (1)", "P1 · Prioriterad utveckling (1)", "P2 · Senare utveckling (1)", "P3 · Långsiktig utveckling (1)", "Övrig / okänd prioritet (1)"]);
const all = flatten(list);
assert.equal(all.filter(n => n.tagName === "article").length, rows.length);
assert.equal(all.filter(n => n.tagName === "details").length, rows.length);
const p0 = list.children[0].children[1];
const detail = p0.children.find(n => n.tagName === "details");
assert.ok(!detail.open);
assert.ok(p0.children.filter(n => n.tagName !== "details").every(n => !texts(n).includes("SLUTSTATUS") && !texts(n).includes("SLUTSTEG")));
assert.ok(texts(p0).includes("fortsättning i detaljer"));
assert.ok(texts(detail).includes(longStatus) && texts(detail).includes(longNext));
assert.ok(texts(detail).includes("Delmål A") && texts(detail).includes("Bevis"));
assert.ok(texts(list).includes("Dubblett-ID i källbackloggen: PM-024"));
assert.equal(all.filter(n => n.textContent === "VARNING: ID förekommer på flera uppgifter").length, 2);
assert.ok(all.filter(n => n.tagName === "a").every(n => n.href.startsWith("https://github.com/")));
assert.ok(texts(list).includes("<img src=x onerror=alert(1)>"));
assert.ok(!all.some(n => n.tagName === "img"));
assert.ok(texts(list).includes("Nästa steg: ej angiven"));
render({status: "partial", tasks: rows});
assert.ok(texts(list).includes("Ingen verifierad prioriterad backlogg tillgänglig."));
assert.ok(!flatten(list).some(n => n.tagName === "article"));
render(null);
assert.ok(texts(list).includes("Ingen verifierad prioriterad backlogg tillgänglig."));
console.log("Compact backlog render checks passed (old snapshot, priority order, full details, duplicate IDs, unsafe links, partial/missing).");

const m = (id, status, extra = {}) => ({id, title: "Test", status, note: "Granskning", acceptance: "Exakt artefakt", dependencies: [], evidence_urls: [], ...extra});
const taskWithMilestones = task("PM-027", "P0", {milestones: [
  m("PM-027-A", "verified", {evidence_urls: ["https://github.com/example/repo/actions/runs/123"]}),
  m("PM-027-B", "partial", {dependencies: ["PM-027-A"]}),
  m("PM-027-C", "blocked", {dependencies: ["PM-029"]})
]});
const renderTask = (t) => render({status:"success", task_count:1, tasks:[t], duplicate_ids:["PM-027"], id_collisions:[{id:"PM-027", headings:9, structured_tasks:1}]});
renderTask(taskWithMilestones);
assert.ok(texts(list).includes("1 av 3 helt verifierade"));
assert.ok(texts(list).includes("PM-027-C · Test · Blockerat"));
assert.ok(texts(list).includes("PM-027: 9 rubriker, 1 strukturerade uppgifter"));
const bar = flatten(list).find(n => n.tagName === "progress");
assert.equal(bar.value, 1);
assert.equal(bar.max, 3);
assert.ok(flatten(list).some(n => n.href === "https://github.com/example/repo/actions/runs/123"));
for (const milestones of [
  [m("PM-027-A", "verified")],
  [m("PM-027-A", "verified", {evidence_urls:["https://evil.example/123"]})],
  [m("PM-027-A", "partial"), m("PM-027-A", "blocked")],
  [m("PM-027-A", "partial", {dependencies:["PM-027-A"]})],
  [m("PM-027-A", "verified", {dependencies:["PM-029"], evidence_urls:["https://github.com/example/repo/pull/42"]})],
  [m("PM-027-B", "partial", {dependencies:["PM-027-Z"]})],
  [m("PM-027-A", "unrecognised")],
  []
]) {
  renderTask({...taskWithMilestones, milestones});
  assert.ok(texts(list).includes("ingen framstegsberäkning"));
  assert.ok(!flatten(list).some(n => n.tagName === "progress"));
}
renderTask(task("PM-027", "P0"));
assert.ok(texts(list).includes("ej strukturerade i denna snapshot"));
assert.ok(!flatten(list).some(n => n.tagName === "progress"));
console.log("Milestone render checks passed.");

renderTask({...taskWithMilestones, milestones: [m("PM-027-A", "unknown"), m("PM-027-B", "unknown")]});
assert.ok(texts(list).includes("2 ej individuellt bedömda"));
assert.ok(texts(list).includes("ingen framstegsberäkning innan individuell statusbedömning"));
assert.ok(!flatten(list).some(n => n.tagName === "progress"));
renderTask({...taskWithMilestones, milestones: [m("PM-027-A", "unknown"), m("PM-027-B", "partial")]});
assert.ok(texts(list).includes("0 av 2 helt verifierade enligt backloggen · 1 okända"));
assert.ok(flatten(list).some(n => n.tagName === "progress"));
console.log("Unassessed planning milestones render checks passed.");

const overview = document.getElementById("priority-milestone-overview");
const t2 = task("PM-033", "P1", {milestones:[m("PM-033-A","unknown"),m("PM-033-B","unknown")]});
const renderMany = (tasks) => render({status:"success", task_count:tasks.length, tasks});
renderMany([taskWithMilestones,t2,task("PM-032","P3")]);
assert.ok(texts(overview).includes("2 av 3 uppgifter har strukturerade delmål"));
assert.ok(texts(overview).includes("1 av 5 helt verifierade"));
assert.ok(texts(overview).includes("P1 · 1/1 uppgifter med delmål · 2 ej individuellt bedömda"));
assert.ok(texts(overview).includes("P3 · 0/1 uppgifter med delmål"));
renderMany([t2]);
assert.ok(texts(overview).includes("2 ej individuellt bedömda"));
assert.ok(!texts(overview).includes("0 av 2 helt verifierade"));
renderMany([t2,t2]);
assert.ok(texts(overview).includes("ingen samlad framstegsberäkning"));
renderMany([taskWithMilestones,task("PM-027","P1")]);
assert.ok(texts(overview).includes("ingen samlad framstegsberäkning"));
renderMany([task("PM-032","P3")]);
assert.ok(texts(overview).includes("ej tillgänglig"));
render({status:"partial",tasks:[t2]});
assert.equal(overview.children.length,0);
console.log("Aggregate milestone overview checks passed.");

const renderEvidence = sandbox.testSourceEvidence;
const eList = document.getElementById("source-evidence-list");
const eSummary = document.getElementById("source-evidence-summary");
const sourceFixture = () => ({
  source_registry: {status:"success", source_repository:"dahlinrobert-lgtm/Skog", source_ref:"main", expected_sources:2,
    sources:[{source_id:"x.a", name:"A", cadence:"daily"}, {source_id:"x.b", name:"B", cadence:"on_demand"}]},
  projects:[{repository:"dahlinrobert-lgtm/Skog", source_snapshot_evidence:{
    schema_version:1, status:"success", tree_truncated:false, source_repository:"dahlinrobert-lgtm/Skog", source_ref:"main",
    security:{read_only:true, source_feature_data_downloaded:false, source_repository_writes:false},
    coverage:{registered_sources:2,sources_with_adapter_evidence:1,sources_without_adapter_evidence:1,status:"adapter_coverage_incomplete"},
    sources:[
      {source_id:"x.a", cadence:"daily", adapter_configured:true, freshness:{status:"fresh",cadence:"daily",observed_at_utc:"2026-12-18T10:00:00Z",age_hours:1,stale_after_hours:48},
       latest_complete_snapshot:{status:"manifest_complete",records:0,captured_at_utc:"2026-12-18T10:00:00Z"}, latest_attempt:{status:"completed",conclusion:"failure",url:"https://github.com/example/repo/actions/runs/123"},
       snapshot_inventory:{count:1},scope:{type:"local_pilot"},limitations:["<img src=x onerror=alert(1)>"]},
      {source_id:"x.b", cadence:"on_demand", adapter_configured:false, freshness:{status:"not_scheduled",cadence:"on_demand"},
       latest_complete_snapshot:{status:"unknown",records:null},latest_attempt:{status:"unknown"},snapshot_inventory:{count:null}}
    ]}}]
});
renderEvidence(sourceFixture(), false, false);
assert.ok(eSummary.textContent.includes("1/2 med adapterevidens"));
assert.equal(eList.children.length,2);
assert.ok(texts(eList).includes("Poster: 0"));
assert.ok(texts(eList).includes("Poster: okänt"));
assert.ok(texts(eList).includes("completed / failure"));
assert.ok(flatten(eList).some(n => n.href === "https://github.com/example/repo/actions/runs/123"));
assert.ok(!flatten(eList).some(n => n.tagName === "img"));
renderEvidence(sourceFixture(), false, true);
assert.ok(eSummary.textContent.includes("historisk observation"));
for (const mutate of [
  d => d.projects[0].source_snapshot_evidence.sources.pop(),
  d => d.projects[0].source_snapshot_evidence.sources[1].source_id = "x.a",
  d => d.projects[0].source_snapshot_evidence.coverage.sources_with_adapter_evidence = 2,
  d => d.projects[0].source_snapshot_evidence.sources[1].latest_complete_snapshot.status = "manifest_complete",
  d => d.projects[0].source_snapshot_evidence.sources[0].freshness.status = "unrecognised",
  d => d.projects[0].source_snapshot_evidence.sources[0].latest_complete_snapshot.status = "unknown",
  d => d.projects[0].source_snapshot_evidence.tree_truncated = true,
  d => delete d.projects[0].source_snapshot_evidence
]) {
  const d = sourceFixture(); mutate(d); renderEvidence(d, false, false);
  assert.ok(eSummary.textContent.includes("ingen verifierad täckningssiffra"));
  assert.ok(!flatten(eList).some(n => n.tagName === "details"));
}
const unsafeRun = sourceFixture();
unsafeRun.projects[0].source_snapshot_evidence.sources[0].latest_attempt.url = "https://evil.example/123";
renderEvidence(unsafeRun, false, false);
assert.ok(!flatten(eList).some(n => n.tagName === "a"));
renderEvidence(sourceFixture(), true, false);
assert.ok(eSummary.textContent.includes("ingen verifierad täckningssiffra"));
console.log("Source snapshot evidence render passed (exact rows, counts, unknown, partial, stale, safe links).");

// Optional local replay of an already verified inventory; not part of CI data.
if (process.env.PM027_LOCAL_INVENTORY) {
  const data = JSON.parse(fs.readFileSync(process.env.PM027_LOCAL_INVENTORY, "utf8"));
  renderEvidence(data, false, false);
  assert.equal(eList.children.length, data.source_registry.expected_sources);
  assert.ok(!eSummary.textContent.includes("ingen verifierad täckningssiffra"));
  console.log("Local actual inventory DOM replay:", eSummary.textContent);
}

const reviewList = document.getElementById("ai-review-list");
const reviewSummary = document.getElementById("ai-review-summary");
const reviewItem = (number, title, kind = "issue") => ({number,title,kind,state:"open",updated_at:"2026-12-19T10:00:00Z",html_url:"https://evil.example/ignored"});
const reviewFixture = (items) => ({observed_at_utc:"2026-12-19T10:00:00Z",projects:[
  {repository:"dahlinrobert-lgtm/Skog", status:"success", open_work_items:items},
  {repository:"example/other", status:"success", open_work_items:[reviewItem(93,"[AI-REVIEW] wrong repo")]}
]});
const renderReviews = sandbox.testAIReviews;
renderReviews(reviewFixture([reviewItem(1,"[AI-REVIEW] <img src=x onerror=alert(1)>"),reviewItem(2,"[AI-REVIEW] draft PR","pull_request"),reviewItem(3,"other [AI-REVIEW]"),reviewItem(4,"[AI-REVIEW] new")]),false,false);
assert.ok(reviewSummary.textContent.startsWith("2 öppna"));
assert.equal(reviewList.children.length,2);
assert.ok(texts(reviewList.children[0]).includes("#4"));
assert.ok(texts(reviewList).includes("<img src=x onerror=alert(1)>"));
assert.ok(!flatten(reviewList).some(n => n.tagName === "img" || n.href === "https://evil.example/ignored"));
assert.ok(flatten(reviewList).some(n => n.href === "https://github.com/dahlinrobert-lgtm/Skog/issues/1"));
renderReviews(reviewFixture([]),false,true);
assert.ok(reviewSummary.textContent.includes("0 öppna") && reviewSummary.textContent.includes("historisk snapshot"));
for (const fixture of [reviewFixture([reviewItem(1,"[AI-REVIEW] a"),reviewItem(1,"[AI-REVIEW] b")]),reviewFixture([{title:null}]),{projects:[]},{projects:[{repository:"dahlinrobert-lgtm/Skog", status:"failed",open_work_items:[]}]}]) {
  renderReviews(fixture,false,false);
  assert.ok(reviewSummary.textContent.startsWith("Okänt antal"));
  assert.ok(!flatten(reviewList).some(n => n.tagName === "a"));
}
renderReviews(reviewFixture([]),true,false);
assert.ok(reviewSummary.textContent.startsWith("Okänt antal"));
renderReviews(reviewFixture(Array.from({length:27},(_,i)=>reviewItem(i+1,"[AI-REVIEW] test"))),false,false);
assert.ok(reviewSummary.textContent.startsWith("27 öppna"));
assert.ok(texts(reviewList).includes("Visar 25 av 27"));
console.log("AI review inbox render passed (scope, prefix, type, duplicate, stale/partial, safe text and link, bounded list).");

const ext = (items, status="success") => ({schema_version:1,repository:"dahlinrobert-lgtm/skogssikt-ai-reviews",
  observed_at_utc:"2026-12-19T10:00:00Z",status,items});
const pr = {number:2,review_id:"AI-REVIEW-20261219-003-SYNTHETIC",head_sha:"a".repeat(40),
  updated_at:"2026-12-19T10:00:00Z"};
const combined = {...reviewFixture([reviewItem(2,"[AI-REVIEW] Skog")]),ai_review_intake:ext([pr])};
renderReviews(combined,false,false);
assert.ok(reviewSummary.textContent.includes("1 öppna Skog-ärenden"));
assert.ok(reviewSummary.textContent.includes("1 öppna gransknings-PR"));
assert.equal(reviewList.children.length,2);
assert.ok(flatten(reviewList).some(n=>n.href==="https://github.com/dahlinrobert-lgtm/skogssikt-ai-reviews/pull/2"));
assert.ok(flatten(reviewList).some(n=>n.href==="https://github.com/dahlinrobert-lgtm/Skog/issues/2"));
renderReviews({...reviewFixture([]),ai_review_intake:ext([pr],"partial")},false,true);
assert.ok(reviewSummary.textContent.includes("partiell, 1 observerade PR"));
assert.ok(reviewSummary.textContent.includes("historisk snapshot"));
for (const intake of [undefined,ext([],"partial"),ext([pr,pr]),ext([{...pr,head_sha:"bad"}]),
    ext([{...pr,review_id:"<img>"}]),{...ext([pr]),repository:"example/other"},{...ext([pr]),observed_at_utc:"old"}]) {
  renderReviews({...reviewFixture([]),ai_review_intake:intake},false,false);
  assert.ok(reviewSummary.textContent.includes("okänt antal"));
  assert.ok(!flatten(reviewList).some(n=>n.tagName==="a"));
}
renderReviews({...reviewFixture([]),ai_review_intake:ext([])},false,false);
assert.ok(reviewSummary.textContent.includes("0 öppna gransknings-PR"));
console.log("Isolated review PRs: known, partial, malformed/stale, cross-repo link and ID isolation passed.");

const planningRow = {id:"PM-027-A",phase:"core",recommended_priority:"P1",assessed_on:"2026-12-20",
  reason:"Fiktivt test",evidence:["https://github.com/example/repo/pull/42"],confidence:"low",
  estimates:{ai_minutes:[30,60],extra_cost_ore:[0,0],input_tokens:null}};
const planTask = {...taskWithMilestones,planning:{schema_version:1,status:"recorded",rows:[planningRow]}};
const planningSnapshot = task => ({status:"success", task_count:1,source_repository:"example/repo",source_path:"docs/PROJECT_BACKLOG.md",tasks:[task]});
render(planningSnapshot(planTask),"2026-12-20T10:00:00Z",false);
assert.ok(texts(list).includes("Prioriteringsförslag: P1 · Bedömd denna översynsvecka"));
assert.ok(texts(list).includes("AI-arbetstid: 30–60 min"));
assert.ok(texts(list).includes("Tillkommande kostnad: 0 SEK"));
assert.ok(texts(list).includes("Input-tokens: Okänt"));
assert.ok(texts(list).includes("P0 · Högsta prioritet"));
render(planningSnapshot(planTask),"2026-12-21T06:00:00Z",false);
assert.ok(texts(list).includes("Historisk/ej aktuell bedömning"));
render(planningSnapshot(planTask),"2026-12-21T05:59:00Z",false);
assert.ok(texts(list).includes("Bedömd denna översynsvecka"));
render(planningSnapshot(planTask),"2026-12-20T10:00:00Z",true);
assert.ok(texts(list).includes("Historisk/ej aktuell bedömning"));
render(planningSnapshot(planTask),"2026-12-19T10:00:00Z",false);
assert.ok(texts(list).includes("Prioriteringsförslag: Okänt – framtida bedömning"));
assert.ok(!texts(list).includes("Tillkommande kostnad: 0 SEK"));
for (const patch of [{id:"PM-999-A"},{phase:"approved"},{assessed_on:"2026-02-30"},
 {estimates:{ai_minutes:[20,10]}},{evidence:["javascript:alert(1)"]},{confidence:"unknown"}]) {
  render(planningSnapshot({...planTask,planning:{schema_version:1,status:"recorded",rows:[{...planningRow,...patch}]}}),"2026-12-20T10:00:00Z",false);
  assert.ok(texts(list).includes("Planeringsunderlag ogiltigt eller tvetydigt"));
  assert.ok(!texts(list).includes("AI-arbetstid: 30–60 min"));
}
render(planningSnapshot({...planTask,duplicate_id:true}),"2026-12-20T10:00:00Z",false);
assert.ok(texts(list).includes("Planeringsunderlag ogiltigt eller tvetydigt"));
console.log("Planning render checks passed (weekly boundary, ranges, zero vs unknown, future/stale, invalid, original priority).");

const reviewTask = {...planTask,priority:"P1",milestones:[m("PM-027-A","partial")],
  planning:{...planTask.planning,scoring:{status:"recorded",entries:[
    {id:"PM-027-A",readiness:"reviewable",factors:{P:4,B:3,U:2,E:4,I:2},score:{numerator:20,denominator:2}}
  ]}}};
render(planningSnapshot(reviewTask),"2026-12-20T10:00:00Z",false);
assert.ok(texts(list).includes("Vägledande poäng (2P+2B+U+E)/I: 10"));
assert.ok(texts(overview).includes("1 fokuskandidater i 1 av 1 huvuduppgifter"));
assert.ok(texts(overview).includes("P1 · Kärnfas"));
render(planningSnapshot(reviewTask),"2026-12-21T06:00:00Z",false);
assert.ok(texts(overview).includes("0 fokuskandidater"));
render(planningSnapshot({...reviewTask,planning:{...reviewTask.planning,rows:[{...planningRow,phase:"deferred_candidate"}]}}),"2026-12-20T10:00:00Z",false);
assert.ok(texts(overview).includes("P1 · Uppskjutbar kandidat"));
render(planningSnapshot({...reviewTask,planning:{...reviewTask.planning,scoring:{status:"recorded",entries:[
  {...reviewTask.planning.scoring.entries[0],score:{numerator:30,denominator:2}}
]}}}),"2026-12-20T10:00:00Z",false);
assert.ok(texts(list).includes("Poängunderlag ogiltigt"));
assert.ok(texts(overview).includes("0 fokuskandidater"));
render(planningSnapshot({...reviewTask,priority:"P0"}),"2026-12-20T10:00:00Z",false);
assert.ok(texts(overview).includes("0 fokuskandidater"));
console.log("Weekly score proposal tests passed (group, deferred, stale, invalid, P0 protected).");

const bound = {...planningSnapshot(reviewTask),source_commit:"a".repeat(40)};
const when = "2026-12-20T10:00:00Z";
const weekly = {schema_version:1,status:"partial_coverage",reason:"explicit_inputs_only",
  week_start_local:"2026-12-14",observed_at_utc:when,backlog_blob_sha:bound.source_commit,
  entries:[{id:"PM-027-A",state:"stale"}]};
render(bound,when,false,weekly);
assert.ok(texts(overview).includes("1 delmål klassificerade · 1 behöver ny veckobedömning"));
for (const patch of [{backlog_blob_sha:"b".repeat(40)},{week_start_local:"2026-12-07"},
  {observed_at_utc:"2026-12-19T10:00:00Z"},{status:"held"},
  {entries:[]},{entries:[{id:"PM-027-Z",state:"stale"}]},
  {entries:[{id:"PM-027-A",state:"approved"}]}]) {
  render(bound,when,false,{...weekly,...patch});
  assert.ok(texts(overview).includes("Ordinarie veckokontroll: inte aktuellt verifierad"));
  assert.ok(!texts(overview).includes("delmål klassificerade"));
}
render(bound,when,true,weekly);
assert.ok(texts(overview).includes("Ordinarie veckokontroll: inte aktuellt verifierad"));
render(bound,when,false);
assert.ok(!texts(overview).includes("Ordinarie veckokontroll:"));
console.log("Inventory week review tests passed (bound revision, date, scope, partial and legacy).");

const proposal = {schema_version:1, id:"PM-027-A", week_start_local:"2026-12-14",
  backlog_blob_sha:bound.source_commit, proposal_id:"b".repeat(64), base_priority:"P1",
  recommended_priority:"P1", phase:"core", assessed_on:"2026-12-20",
  disposition_scope:"accept_planning_only", expires_at_utc:"2026-12-21T06:00:00Z"};
const catalog = {schema_version:1,status:"partial_coverage",week_start_local:"2026-12-14",
  backlog_blob_sha:bound.source_commit, observed_at_utc:when, proposals:[proposal]};
render(bound,when,false,undefined,catalog);
assert.ok(texts(overview).includes("Revisionsbundna beslutsförslag (1)"));
assert.ok(texts(overview).includes("Ägarbeslut och lås är inte anslutna"));
assert.ok(texts(overview).includes(proposal.proposal_id));
for (const patch of [{proposal_id:"bad"},{base_priority:"P0"},{recommended_priority:"P3"},
  {disposition_scope:"approved"},{week_start_local:"2026-12-07"},{expires_at_utc:when},{id:"PM-999-A"}]) {
  render(bound,when,false,undefined,{...catalog,proposals:[{...proposal,...patch}]});
  assert.ok(texts(overview).includes("Beslutsförslag: inte aktuellt verifierade"));
}
render(bound,when,false,undefined,{...catalog,proposals:[]});
assert.ok(texts(overview).includes("Beslutsförslag: inte aktuellt verifierade"));
render(bound,when,true,undefined,catalog);
assert.ok(texts(overview).includes("Beslutsförslag: inte aktuellt verifierade"));
render(bound,when,false);
assert.ok(!texts(overview).includes("Revisionsbundna beslutsförslag"));
console.log("Proposal catalog display checks passed (scope, time, identity format, old and stale snapshots).");
