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
vm.runInNewContext(source.replace(marker, "  globalThis.testRender = renderPriorityBacklog; return;\n" + marker), sandbox);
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
