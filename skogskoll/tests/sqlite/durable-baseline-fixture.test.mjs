import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdtempSync, rmSync, unlinkSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { spawn, spawnSync } from "node:child_process";
import { DatabaseSync } from "node:sqlite";
import { mapWorkerScanToSnapshotEnvelope } from "../../src/snapshot-envelope-adapter.mjs";
import { createBaselineFixture, readBaselineFixture, commitBaselineFixture, fixtureRecordDigest }
  from "../fixtures/durable-baseline-fixture.mjs";

const source="synthetic:harvest-notifications";
const metadata={product:"synthetic-harvest",endpoint:"https://fixture.invalid/never-called",
  layer:"fixture",query_definition:"fixture scope",coverage_key:"fixture-area-v1",
  schema_version:"1",identity_version:"fixture-v1",customer_visibility:"approved",
  rights_evidence_ref:"fixture-only:no-real-rights"};
const record=(id,value)=>({source_id:id,content_hash:createHash("sha256").update(value).digest("hex"),
  source_event_at:null,source_published_at:null});
const old=[record("A","old"),record("B","same"),record("C","absent")];
const after=[record("A","new"),old[1],record("D","new")];
function input(day,records=old,{partial=false,overrides={},run="run-"+day}={}) {
  const count=records.length,n=partial?count-1:count;
  const time="2026-01-"+String(day).padStart(2,"0")+"T10:00:00Z";
  const result=mapWorkerScanToSnapshotEnvelope({
    pollRun:{id:run,source,status:partial?"warning":"success",fetched_count:n,finished_at:time},
    scanSession:{id:"scan-"+day,source,status:partial?"running":"complete",source_count:count,
      fetched_count:n,next_offset:n,completed_at:time},
    metadata:{...metadata,...overrides}
  });
  assert.equal(result.valid,true);
  return {envelope:result.envelope,records,pin:{count,records_sha256:fixtureRecordDigest(records)}};
}
function fixture(t) {
  const dir=mkdtempSync(join(tmpdir(),"skog-synthetic-baseline-"));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const path=join(dir,"baseline.sqlite");
  createBaselineFixture(path);
  return path;
}
function commit(path,expectedHead,day,records,options) {
  return commitBaselineFixture(path,{expectedHead,...input(day,records,options)});
}
const summary = x=>x.events.map(e=>[e.source_id,e.event_type]);

test("silent baseline persisted; restart compares with last complete and retains events",t=>{
  const path=fixture(t);
  const a=commit(path,null,1);
  assert.equal(a.baseline,true); assert.deepEqual(a.events,[]);
  assert.equal(readBaselineFixture(path).head,a.head);
  const b=commit(path,a.head,3,after);
  assert.deepEqual(summary(b),[["A","changed"],["D","first_seen"]]);
  assert.ok(b.events.every(e=>/^[a-f0-9]{64}$/.test(e.event_id)));
  const state=readBaselineFixture(path);
  assert.equal(state.snapshots,2); assert.equal(state.head,b.head);
  assert.deepEqual(state.events,b.events);
});

test("partial, denied rights, incompatible scope and invalid pin leave exact persisted head unchanged",t=>{
  const path=fixture(t),a=commit(path,null,1),before=readBaselineFixture(path);
  for(const candidate of [input(2,after,{partial:true}),input(2,after,{overrides:{customer_visibility:"not_assessed"}}),
    input(2,after,{overrides:{endpoint:"https://fixture.invalid/other"}}),
    {...input(2,after),pin:{count:3,records_sha256:"0".repeat(64)}}]) {
    assert.throws(()=>commitBaselineFixture(path,{expectedHead:a.head,...candidate}));
    assert.deepEqual(readBaselineFixture(path),before);
  }
  assert.deepEqual(summary(commit(path,a.head,3,after)),[["A","changed"],["D","first_seen"]]);
});

test("duplicate ID, missing count, raw date, real source and false comparison key reject",t=>{
  const path=fixture(t),a=commit(path,null,1),before=readBaselineFixture(path);
  const x=input(2,after);
  const variants=[
    {...x,records:[after[0],after[0],after[2]]},
    {...x,records:[after[0]],pin:{count:1,records_sha256:fixtureRecordDigest([after[0]])}},
    {...x,records:[{...after[0],source_event_at:"2026-01-02T00:00:00Z"},...after.slice(1)]},
    {...x,envelope:{...x.envelope,source:"real-source"}},
    {...x,envelope:{...x.envelope,comparability_key:"fake"}},
    {...x,envelope:{...x.envelope,diagnostics:{...x.envelope.diagnostics,poll_run_fetched_count:2}}},
  ];
  for(const v of variants) {
    assert.throws(()=>commitBaselineFixture(path,{expectedHead:a.head,...v}));
    assert.deepEqual(readBaselineFixture(path),before);
  }
});

test("exact replay after reopen is silent; conflicting snapshot and reused run rejected",t=>{
  const path=fixture(t),a=commit(path,null,1),b=commit(path,a.head,2,after);
  const before=readBaselineFixture(path);
  const replay=commit(path,a.head,2,[...after].reverse());
  assert.deepEqual(replay,{status:"replay",head:b.head,events:[]});
  assert.equal(commit(path,null,1).status,"replay");
  assert.throws(()=>commit(path,b.head,2,[record("X","wrong")]),/snapshot_reuse_conflict/);
  assert.throws(()=>commit(path,b.head,3,after,{run:"run-2"}),/run_reuse_conflict/);
  assert.deepEqual(readBaselineFixture(path),before);
});

test("stale writer cannot advance and prior capture is rejected",t=>{
  const path=fixture(t),a=commit(path,null,1),b=commit(path,a.head,3,after);
  const before=readBaselineFixture(path);
  assert.throws(()=>commit(path,a.head,4,after),/stale_head/);
  assert.throws(()=>commit(path,b.head,2,after),/comparison_not_eligible/);
  assert.deepEqual(readBaselineFixture(path),before);
});

test("absence is not deletion; reappearance after gap not emitted as first_seen",t=>{
  const path=fixture(t),a=commit(path,null,1),b=commit(path,a.head,2,after);
  const back=[...after,record("C","changed during gap")];
  const c=commit(path,b.head,3,back);
  assert.equal(c.suppressed,1); assert.deepEqual(c.events,[]);
  const d=commit(path,c.head,4,[...after,record("C","changed continuously")]);
  assert.deepEqual(summary(d),[["C","changed"]]);
  assert.ok(readBaselineFixture(path).events.every(e=>["changed","first_seen"].includes(e.event_type)));
});

test("real child process death after insert but before COMMIT recovers previous head",t=>{
  const path=fixture(t),a=commit(path,null,1),before=readBaselineFixture(path);
  const moduleUrl=new URL("../fixtures/durable-baseline-fixture.mjs",import.meta.url).href;
  const script="import {commitBaselineFixture} from "+JSON.stringify(moduleUrl)+
    ";const [path,raw]=process.argv.slice(1);commitBaselineFixture(path,{...JSON.parse(raw),beforeCommit:()=>process.exit(77)});";
  const p=spawnSync(process.execPath,["--input-type=module","-e",script,path,JSON.stringify({expectedHead:a.head,...input(2,after)})],
    {encoding:"utf8",timeout:10000});
  assert.equal(p.status,77,p.stderr);
  assert.deepEqual(readBaselineFixture(path),before);
  const b=commit(path,a.head,2,after);
  assert.deepEqual(summary(b),[["A","changed"],["D","first_seen"]]);
});

test("failure after insert rolls back; immutable rows cannot be changed through normal SQL",t=>{
  const path=fixture(t),a=commit(path,null,1),before=readBaselineFixture(path);
  assert.throws(()=>commitBaselineFixture(path,{expectedHead:a.head,...input(2,after),
    beforeCommit:()=>{throw new Error("synthetic failure");}}),/synthetic failure/);
  const db=new DatabaseSync(path);
  try {
    assert.throws(()=>db.exec("UPDATE commits SET result='{}'"),/immutable/);
    assert.throws(()=>db.exec("DELETE FROM commits"),/immutable/);
  } finally { db.close(); }
  assert.deepEqual(readBaselineFixture(path),before);
});

test("missing DB is not silently reinitialized; explicit creation does not replace existing DB",t=>{
  const path=fixture(t); commit(path,null,1);
  assert.throws(()=>createBaselineFixture(path),/EEXIST/);
  unlinkSync(path);
  assert.throws(()=>commit(path,null,1),/fixture_file_missing_or_invalid/);
  assert.throws(()=>readBaselineFixture(path),/fixture_file_missing_or_invalid/);
});

test("two actual writer processes using same head admit only one",async t=>{
  const path=fixture(t),a=commit(path,null,1);
  const moduleUrl=new URL("../fixtures/durable-baseline-fixture.mjs",import.meta.url).href;
  const script="import {commitBaselineFixture} from "+JSON.stringify(moduleUrl)+
    ";const [path,raw]=process.argv.slice(1);try{const r=commitBaselineFixture(path,JSON.parse(raw));console.log(r.status)}catch(e){console.log(e.message);process.exitCode=2}";
  function run(day) {
    return new Promise((resolve,reject)=>{
      const p=spawn(process.execPath,["--input-type=module","-e",script,path,JSON.stringify({expectedHead:a.head,...input(day,after)})],
        {stdio:["ignore","pipe","pipe"]});
      let out="",err="";
      p.stdout.on("data",b=>out+=b); p.stderr.on("data",b=>err+=b);
      p.on("error",reject);
      const timer=setTimeout(()=>{p.kill();reject(new Error("child timeout"));},10000);
      p.on("close",code=>{clearTimeout(timer);resolve({code,out:out.trim(),err});});
    });
  }
  const both=await Promise.all([run(2),run(3)]);
  assert.deepEqual(both.map(x=>x.code).sort(),[0,2]);
  assert.deepEqual(both.map(x=>x.out).sort(),["committed","stale_head"]);
  assert.equal(readBaselineFixture(path).snapshots,2);
});

test("tampered result after bypassed append-only trigger fails closed on reopen",t=>{
  const path=fixture(t),a=commit(path,null,1);
  commit(path,a.head,2,after);
  const db=new DatabaseSync(path);
  try {db.exec("DROP TRIGGER commits_no_update; UPDATE commits SET result='{}' WHERE seq=2");}
  finally {db.close();}
  assert.throws(()=>readBaselineFixture(path),/fixture_history_mismatch/);
  assert.throws(()=>commit(path,a.head,3,after),/fixture_history_mismatch/);
});

test("invalid first baseline cannot initialize history with a zero or partial snapshot",t=>{
  const path=fixture(t),before=readBaselineFixture(path);
  assert.throws(()=>commit(path,null,1,old,{partial:true}));
  assert.throws(()=>commitBaselineFixture(path,{expectedHead:null,...input(1),records:[],pin:{count:0,records_sha256:"0".repeat(64)}}));
  assert.deepEqual(readBaselineFixture(path),before);
  assert.equal(commit(path,null,1).baseline,true);
});
