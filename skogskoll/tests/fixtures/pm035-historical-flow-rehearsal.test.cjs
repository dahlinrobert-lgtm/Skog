'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {fixture,reduce,view}=require('./pm035-historical-flow-rehearsal.cjs');
const init=()=>reduce(null,fixture());
test('complete first synthetic baseline is not a new event or a source claim',()=>{
  const v=view(init());
  assert.equal(v.rows.length,20);
  assert.match(v.label,/Fiktiv historisk/);
  assert.equal(v.newAlerts,0);assert.equal(v.deletions,0);
  assert.equal(v.actualData,false);assert.equal(v.customerPublication,false);
  assert.equal(v.transferAuthorized,false);assert.deepEqual(v.mapMarkers,[]);
  for(const r of v.rows){
    assert.equal(r.synthetic,true);
    assert.match(r.observed,/Fiktivt observationsdatum/);
    assert.match(r.notification,/okänt/);assert.match(r.area,/okänd/);
    assert.match(r.evidence,/ej verifierat/);assert.match(r.freshness,/inte aktuellt/);
  }
});
test('filters preserve historical baseline and do not claim geographic coverage',()=>{
  const s=init();
  for(const m of ['2582','2580','all','unknown'])for(const c of ['all','forest','nature','animals','unknown']){
    const v=view(s,m,c);
    assert.equal(v.rows.length,['2582','all'].includes(m)&&['all','forest'].includes(c)?20:0);
    assert.equal(v.coverage,'unknown');assert.equal(v.newAlerts,0);assert.equal(v.deletions,0);
  }
  assert.equal(view(s).rows.length,20);
});
test('no prior complete and any incomplete attempt yields HOLD with no rows',()=>{
  for(const a of [null,undefined,{status:'HOLD',projected_rows:0},{...fixture(),status:'partial'}]){
    const v=view(reduce(null,a));assert.equal(v.lastAttempt,'HOLD');assert.deepEqual(v.rows,[]);
  }
});
test('bad attempt preserves last complete, does not imply deletion or freshness',()=>{
  const s=init();
  for(const a of [null,{status:'HOLD'}, {...fixture(),projected_rows:19,rows:fixture().rows.slice(0,19)}]){
    const next=reduce(s,a);
    assert.deepEqual(next.lastComplete,s.lastComplete);
    const v=view(next);assert.equal(v.lastAttempt,'HOLD');assert.equal(v.rows.length,20);
    assert.equal(v.deletions,0);assert.equal(v.newAlerts,0);
  }
});
test('actual/local review status, arbitrary snapshot, or authority additions never accepted',()=>{
  for(const a of [{...fixture(),status:'local_review_only'}, {...fixture(),snapshot:'20261202T180727Z'},
    {...fixture(),transfer_authorized:true},{...fixture(),customer_publication:true},
    {...fixture(),alerts:true},{...fixture(),source_records_verified:133809},
    {...fixture(),projected_rows:true}, {...fixture(),extra:'unexpected'}]){
    assert.equal(view(reduce(null,a)).lastAttempt,'HOLD');
  }
});
test('reject foreign municipality, geometry, raw identity, dates, area and reordered/sparse rows',()=>{
  for(const patch of [{municipality_code:'2580'},{geometry:{}},{id:'raw-id'},
    {notification_date:'2026-01-01'},{reported_area_ha:0},{observed_date:'2026-12-02'},
    {execution:'completed'},{source:'<script>'},{row:true}]){
    const f=fixture();Object.assign(f.rows[0],patch);
    assert.equal(view(reduce(null,f)).rows.length,0);
  }
  const f=fixture();[f.rows[0],f.rows[1]]=[f.rows[1],f.rows[0]];
  assert.equal(view(reduce(null,f)).rows.length,0);
  const sparse=fixture();delete sparse.rows[0];
  assert.equal(view(reduce(null,sparse)).rows.length,0);
});
test('replay idempotent and input mutation cannot affect stored fixture',()=>{
  const f=fixture(),s=reduce(null,f);f.rows[0].row=99;
  assert.equal(view(s).rows[0].displayOrdinal,1);
  assert.deepEqual(reduce(s,fixture()),s);
});
test('fabricated prior invalid and malformed state cannot display rows',()=>{
  for(const s of [null,{lastComplete:{...fixture(),status:'local_review_only'}},{lastComplete:{rows:[]},lastAttempt:'synthetic_complete'}]){
    assert.equal(view(s).rows.length,0);
    assert.equal(view(reduce(s,null)).rows.length,0);
  }
});
