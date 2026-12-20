// Run from the repository root: node --test tests/test_project_manager_mail_tasks.cjs
const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const app = fs.readFileSync("docs/project-manager/app.js", "utf8");
const html = fs.readFileSync("docs/project-manager/index.html", "utf8");
const repo = "dahlinrobert-lgtm/skogskoll-project-manager-history";
const body = app.slice(app.indexOf("  const MAIL_REPO"),app.indexOf("  const render = (data, publication)"));
const date = app.slice(app.indexOf("  const planningDate"),app.indexOf("  const planningWeek"));
assert.ok(body.includes("const renderMailTasks") && date.includes("const planningDate"));
function setup() {
  const events=[];
  const list={replaceChildren(){events.push(["clear"]);}};
  const ctx=vm.createContext({byId:()=>list,setText:(...a)=>events.push(["text",...a]),
    empty:(...a)=>events.push(["empty",...a]), formatDate:()=> "fixture date",
    renderItem:(_,...a)=>events.push(["item",...a])});
  vm.runInContext(date+body+"\nthis.taskFn=mailTasks;this.renderFn=renderMailTasks;",ctx);
  return {tasks:data=>JSON.parse(JSON.stringify(ctx.taskFn(data))),render:(...a)=>ctx.renderFn(...a),events};
}
const issue=(number,title,over={})=>({number,title,kind:"issue",state:"open",
  html_url:"https://github.com/"+repo+"/issues/"+number,...over});
const source=(items=[],over={})=>({projects:[{repository:repo,private:true,status:"success",open_work_items:items,...over}]});
const p0=issue(2,"[PM-MAIL][P0][2027-01-03] Synthetic expiry");
const p1=issue(3,"[PM-MAIL][P1][NO-DATE] Synthetic schedule");
const p2=issue(4,"[PM-MAIL][P2][2027-01-01] Synthetic review");
test("private issues in priority order, excludes PR and normal issue",()=>{
  const {tasks}=setup();assert.deepEqual(tasks(source([p2,p1,p0,issue(5,"Other"),
    issue(6,"[PM-MAIL][P0][NO-DATE] Ignore PR",{kind:"pull_request"})])).map(r=>r.number),[2,3,4]);
});
test("fails closed for missing, public or duplicated repo",()=>{
  const {tasks}=setup();
  assert.equal(tasks({projects:[]}),null);
  assert.equal(tasks(source([p0],{private:false})),null);
  assert.equal(tasks(source([p0],{status:"partial"})),null);
  const a=source([p0]);a.projects.push(a.projects[0]);assert.equal(tasks(a),null);
});
test("fails closed for invalid issue, duplicate ID, malformed priority/date and injected URL",()=>{
  const {tasks}=setup();
  for(const rows of [[p0,p0],[{...p0,state:"closed"}],[{...p0,title:"[PM-MAIL][P9][NO-DATE] Bad"}],
    [{...p0,title:"[PM-MAIL][P0][2027-02-31] Bad"}],[{...p0,html_url:"https://github.com/other/repo/issues/2"}]])
    assert.equal(tasks(source(rows)),null);
});
test("valid zero distinct from unknown, stale observation explicit",()=>{
  const {render,events}=setup();
  render(source(),false,false);assert.ok(events.some(e=>e[0]==="empty"&&e[2].includes("Inga matchande")));
  events.length=0;render(source([p0]),true,true);assert.ok(events.some(e=>e[0]==="text"&&e[2].includes("Historisk eller partiell")));
  assert.ok(events.some(e=>e[0]==="item"&&e[1]==="Synthetic expiry"));
  events.length=0;render(source([],{private:false}),false,false);assert.ok(events.some(e=>e[0]==="text"&&e[2].includes("Okänt antal")));
});
test("panel is gated, logout and failed render clear summary/list, general work split",()=>{
  assert.ok(html.indexOf('id="dashboard-content" hidden') < html.indexOf('id="mail-task-list"'));
  assert.ok(html.includes('app.js?v=20261221-mail-tasks-v1'));
  assert.ok(app.includes('"work-list", "mail-task-list"'));
  assert.ok(app.includes('"ai-review-summary", "mail-task-summary"'));
  assert.ok(app.includes('const generalWork = work.filter'));
});
