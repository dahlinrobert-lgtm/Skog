'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const V1=require('./pm035-entry-acceptance.cjs');
const V2=require('./pm035-entry-requalification.cjs');
const copy=()=>structuredClone(V2.assets);
const current=()=>V2.loadAssets();
const credentials=email=>({email,password:'fixture-only-not-a-password'});
async function modules(){
 V2.verifyAssets(current());
 const {createTwoAccountClients,createClient}=await import('../browser/supabase-fixture.mjs');
 const {createWatchAreaRepository}=await import('../../src/watch-area-repository.mjs');
 const {createLocalMatchPreview}=await import('../../src/watch-area-preview.mjs');
 return {createTwoAccountClients,createClient,createWatchAreaRepository,createLocalMatchPreview};
}
const radius={type:'radius',name:'Synthetic radius',center:[0,0],radiusM:10000};
const polygon={type:'polygon',name:'Synthetic polygon',geometry:{type:'Polygon',coordinates:[[[-.05,-.05],[.05,-.05],[.05,.05],[-.05,.05],[-.05,-.05]]]}};
const memoryStorage=(values=new Map())=>({getItem:k=>values.get(k)??null,setItem:(k,v)=>values.set(k,String(v))});
test('V2 is exact 18 assets, exactly three new source blobs and no release evidence',()=>{
 const p=V2.preflight(current());
 assert.deepEqual(p.changed,V2.CHANGED);assert.equal(p.assetCount,18);assert.equal(p.unchanged,15);
 assert.equal(p.assetBytes,90765);assert.equal(p.plannedHistoricalCases,33);
 for(const k of ['historicalMatrixRebound','collectorParityVerified','qualificationRebound','previewRebound','visualAcceptance','browserAuthorized','publicationAuthorized'])assert.equal(p[k],false,k);
 assert.equal(p.actualBrowserRuns,0);assert.equal(p.release,'HOLD');
});
test('historical matrix rejects exact V2 bytes; V2 refuses historical, partial or extra manifest membership',()=>{
 assert.throws(()=>V1.preflight(current()));
 assert.throws(()=>V2.revisionDelta(V1.assets));
 const missing=copy();missing.pop();assert.throws(()=>V2.revisionDelta(missing));
 const renamed=copy();renamed[0].path+='x';assert.throws(()=>V2.revisionDelta(renamed));
 const reordered=copy();[reordered[0],reordered[1]]=[reordered[1],reordered[0]];assert.throws(()=>V2.revisionDelta(reordered));
 const stale=copy(),i=stale.findIndex(a=>a.path===V2.CHANGED[0]);stale[i]=V1.assets[i];assert.throws(()=>V2.revisionDelta(stale));
 const drift=copy();drift[0].sha256='0'.repeat(64);assert.throws(()=>V2.revisionDelta(drift));
});
test('all 18 same-length byte mutations rejected; missing and extra bytes rejected',()=>{
 for(const a of V2.assets){
  const files=current(),b=Buffer.from(files.get(a.path));b[0]^=1;files.set(a.path,b);
  assert.throws(()=>V2.verifyAssets(files),a.path);
 }
 const missing=current();missing.delete(V2.CHANGED[0]);assert.throws(()=>V2.verifyAssets(missing));
 const extra=current();extra.set('unreviewed.mjs',Buffer.from(''));assert.throws(()=>V2.verifyAssets(extra));
});
test('shared in-memory owner fixture: both geometries can pause, ordinary edit preserves pause, resume preserves geometry',async()=>{
 const {createTwoAccountClients,createWatchAreaRepository}=await modules();
 const [a,b]=createTwoAccountClients();await a.auth.signInWithPassword(credentials('fixture@example.invalid'));await b.auth.signInWithPassword(credentials('fixture-other@example.invalid'));
 const A=createWatchAreaRepository(a),B=createWatchAreaRepository(b);
 for(const area of [radius,polygon]){
  const saved=await A.create(area);assert.equal(saved.enabled,true);
  const paused=await A.setEnabled(saved.id,false,'fixture-owner');assert.deepEqual(paused,{...saved,enabled:false});
  const edited=await A.update(saved.id,{...area,name:'Renamed while paused'});assert.equal(edited.enabled,false);
  const resumed=await A.setEnabled(saved.id,true,'fixture-owner');assert.deepEqual(resumed,{...edited,enabled:true});
 }
 assert.equal((await A.list('fixture-owner')).length,2);assert.deepEqual(await B.list('fixture-other'),[]);
});
test('two shared owners cannot pause or resume each other; stale and signed-out requests fail',async()=>{
 const {createTwoAccountClients,createWatchAreaRepository}=await modules();
 const [a,b]=createTwoAccountClients();await a.auth.signInWithPassword(credentials('fixture@example.invalid'));await b.auth.signInWithPassword(credentials('fixture-other@example.invalid'));
 const A=createWatchAreaRepository(a),B=createWatchAreaRepository(b);
 const x=await A.create(radius),y=await B.create(polygon);
 for(const status of [true,false]){
  await assert.rejects(A.setEnabled(y.id,status,'fixture-owner'));
  await assert.rejects(B.setEnabled(x.id,status,'fixture-other'));
  await assert.rejects(A.setEnabled(x.id,status,'fixture-other'));
 }
 assert.deepEqual(await A.list('fixture-owner'),[x]);assert.deepEqual(await B.list('fixture-other'),[y]);
 await a.auth.signOut();await assert.rejects(A.setEnabled(x.id,false,'fixture-owner'));
});
test('preview excludes paused and unknown status in both match modes; legacy undefined remains compatible',async()=>{
 const {createLocalMatchPreview}=await modules();
 const storage=memoryStorage();
 const preview=createLocalMatchPreview({storage});
 preview.saveObservations([{id:'here',geometry:{type:'Point',coordinates:[0,0]}},{id:'far',geometry:{type:'Point',coordinates:[10,10]}}]);
 for(const geometry of [radius,polygon]){
  const areas=[{...geometry,id:'active',enabled:true},{...geometry,id:'paused',enabled:false},{...geometry,id:'unknown',enabled:null},{...geometry,id:'legacy'}];
  for(const matchPref of [true,false]){
   storage.setItem('skogskoll.alertPreferences.v1',JSON.stringify({matchPref}));
   const results=preview.run({areas});assert.deepEqual([...new Set(results.map(r=>r.areaId))],['active','legacy']);
   assert.equal(results.length,matchPref?2:4);
  }
 }
});
test('legacy journey model remains compatible: disable and rename hide projections, switching account clears',async()=>{
 V2.verifyAssets(current());
 const {createWorkspace}=await import('../browser/customer-journey/workspace.mjs');
 const c=createWorkspace();await c.login('A');
 const ready=await c.addArea('Synthetic area','radius');assert.equal(ready.status,'ready');assert(ready.feed.length>0);
 const disabled=await c.disable(ready.selected);assert.equal(disabled.status,'denied');assert.equal(disabled.areas[0].enabled,false);
 const renamed=await c.rename(ready.selected,'Renamed');assert.equal(renamed.status,'denied');assert.equal(renamed.areas[0].enabled,false);
 for(const s of [disabled,renamed])for(const field of ['feed','map','history','inbox'])assert.deepEqual(s[field],[]);
 await c.logout();const second=await c.login('B');
 assert.deepEqual(second.areas,[]);assert.deepEqual(second.inbox,[]);assert.deepEqual(second.feed,[]);
});
