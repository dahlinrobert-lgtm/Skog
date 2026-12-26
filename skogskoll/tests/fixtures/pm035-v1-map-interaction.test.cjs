'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm');
const a=require('./pm035-v1-map-interaction.cjs'),sources=a.readSources();
const widths=[320,390],data=w=>a.makeData(sources,w);
test('five exact source pins and declared widths fail closed',()=>{
 for(const key of Object.keys(sources)){
  assert.throws(()=>a.makeData({...sources,[key]:Buffer.concat([sources[key],Buffer.from('x')])},320),/pin/);
  const c={...sources};delete c[key];assert.throws(()=>a.makeData(c,320),/set/);
 }
 assert.throws(()=>a.makeData({...sources,extra:Buffer.from('x')},320));
 for(const w of [0,319,391,'320'])assert.throws(()=>a.makeData(sources,w));
});
test('original 12 exact IDs, nine motifs and original six overview markers',()=>{
 for(const w of widths){const d=data(w),m=a.model(d),p=m.project(m.initial());
  assert.deepEqual(p.visible.map(x=>x.id).sort(),[...'ABCDEFGHIJKL']);
  assert.deepEqual(p.markers.map(x=>x.id),['ABCD','EFG','H','I','JK','L']);
  assert.equal(Object.keys(d.art).length,9);assert.equal(p.markers.reduce((n,x)=>n+x.members.length,0),12);
 }
});
test('native direct group choice zooms to distinct exact member identities, no automatic selection',()=>{
 for(const w of widths)for(const id of ['ABCD','EFG','JK']){
  const m=a.model(data(w)),s=m.transition(m.initial(),{type:'marker',id}),p=m.project(s);
  assert.equal(s.focus,id);assert.equal(s.selected,null);assert.deepEqual(p.markers.map(x=>x.id),[...id]);
  const selected=m.transition(s,{type:'marker',id:id[0]});assert.equal(m.project(selected).selected.id,id[0]);
  const out=m.transition(selected,{type:'out'});assert.equal(out.focus,null);assert.equal(m.project(out).selected.id,id[0]);
 }
});
test('fixed overview group counts recomputed per filter without transferring source status',()=>{
 for(const w of widths){const m=a.model(data(w));
  for(const [filter,ids] of [['harvest','ABK'],['satellite','EJ'],['other','CDFGHIL']]){
   const p=m.project(m.transition(m.initial(),{type:'filter',id:filter}));
   assert.equal(p.visible.map(r=>r.id).sort().join(''),ids);
   assert.equal(p.markers.reduce((n,r)=>n+r.members.length,0),ids.length);
   for(const r of p.markers)assert.equal(Object.hasOwn(r,'status'),false);
  }
  const s=m.transition(m.initial(),{type:'filter',id:'satellite'});
  assert.equal(m.transition(s,{type:'marker',id:'E'}).selected,'E');
 }
});
test('filter and focus hide but preserve exact prior ID; no replacement on restore',()=>{
 for(const w of widths){const m=a.model(data(w));
  let s=m.transition(m.initial(),{type:'marker',id:'EFG'});s=m.transition(s,{type:'marker',id:'F'});
  const hidden=m.transition(s,{type:'filter',id:'satellite'});assert.equal(hidden.selected,'F');assert.equal(m.project(hidden).selected,null);assert.equal(m.project(hidden).unavailable,'filtered');
  assert.equal(m.project(m.transition(hidden,{type:'filter',id:'all'})).selected.id,'F');
  const out=m.transition(s,{type:'out'}),focus=m.transition(out,{type:'marker',id:'ABCD'});assert.equal(m.project(focus).unavailable,'outside');assert.equal(focus.selected,'F');
  const clear=m.transition(focus,{type:'clear'});assert.equal(clear.selected,null);
 }
});
test('partial hides map objects, list and detail; same ID restores, no writes or false zero',()=>{
 for(const w of widths){const d=data(w),m=a.model(d);
  let s=m.transition(m.initial(),{type:'marker',id:'H'});let partial=m.transition(s,{type:'partial'}),p=m.project(partial);
  assert.equal(partial.selected,'H');assert.equal(p.selected,null);assert.equal(p.unavailable,'partial');assert.deepEqual(p.markers,[]);assert.deepEqual(p.visible,[]);assert.equal(p.writeAllowed,false);
  const r=a.view(d,partial);assert.doesNotMatch(r.markup,/class="marker"|data-action="select"|Skyddat naturområde/);assert.match(r.markup,/Inte bevis på noll förändringar/);
  assert.equal(m.project(m.transition(partial,{type:'restore'})).selected.id,'H');
  assert.throws(()=>m.transition(partial,{type:'marker',id:'H'}));
 }
});
test('filter with no matching objects in focus is distinguished from incomplete source',()=>{
 for(const w of widths){const m=a.model(data(w)),s=m.transition(m.transition(m.initial(),{type:'marker',id:'EFG'}),{type:'filter',id:'harvest'});
  assert.ok(m.project(s).available);assert.equal(m.project(s).visible.length,0);
  assert.match(a.view(data(w),s).markup,/Inga matchande objekt i detta utsnitt/);
  assert.doesNotMatch(a.view(data(w),s).markup,/Inte bevis på noll förändringar/);
 }
});
test('exhaustive bounded states: all marker targets within map, no overlap, selection is visible or explicitly unavailable',()=>{
 for(const w of widths){const d=data(w),m=a.model(d);let count=0;
  for(const focus of [null,'ABCD','EFG','JK'])for(const filter of Object.keys(m.filters))for(const read of ['available','partial'])for(const selected of [null,...'ABCDEFGHIJKL']){
   const s={focus,filter,read,selected},p=m.project(s);count++;
   for(const [i,r] of p.markers.entries()){
    assert.ok(r.cx-r.w/2>=12&&r.cx+r.w/2<=w-12&&r.cy-r.h/2>=0&&r.cy+r.h/2<=235);
    for(const q of p.markers.slice(i+1))assert.ok(Math.abs(r.cx-q.cx)>=(r.w+q.w)/2||Math.abs(r.cy-q.cy)>=(r.h+q.h)/2,'overlap '+w+' '+r.id+'/'+q.id);
   }
   assert.equal(p.markers.reduce((n,r)=>n+r.members.length,0),p.visible.length);
   if(selected!==null)assert.ok(p.selected?.id===selected||p.unavailable);
   if(read==='partial')assert.equal(p.markers.length,0);
  }
  assert.equal(count,416);
 }
});
test('reject invalid commands and stale/invisible marker IDs',()=>{
 const m=a.model(data(320)),s=m.initial();
 for(const x of [{type:'marker',id:'X'},{type:'marker',id:'F'},{type:'filter',id:'__proto__'},{type:'out'},{type:'restore'},{type:'write'},null])assert.throws(()=>m.transition(s,x));
 for(const x of [{...s,extra:true},{...s,focus:'H'},{...s,read:'unknown'},{...s,selected:'X'}])assert.throws(()=>m.project(x));
});
test('exact artwork reused in preview, distinct status text and H geometry only visible in scope',()=>{
 for(const w of widths){const d=data(w),m=a.model(d),s=m.transition(m.transition(m.initial(),{type:'marker',id:'EFG'}),{type:'marker',id:'F'}),r=a.view(d,s);
  const motif=d.art.birch.svg;
  const marker=r.preview.match(/<g data-marker="F">[\s\S]*?<\/svg>/)[0];
  const embedded=marker.match(/<svg x="[^"]+" y="[^"]+" width="\d+" height="\d+"[\s\S]*?<\/svg>/)[0].replace(/^<svg x="[^"]+" y="[^"]+" width="\d+" height="\d+"/,'<svg');
  assert.equal(embedded,motif);assert.match(r.preview,/Okänd \/ ofullständig/);
  assert.doesNotMatch(r.preview,/data-geometry="synthetic-area"/);
  assert.match(a.view(d,m.initial()).preview,/data-geometry="synthetic-area"/);
 }
});
test('standalone HTML direct marker overlay, native list alternative, no external resource',()=>{
 const h=a.html(data(320));assert.match(h,/class="marker"/);assert.match(h,/Välj även i lista/);assert.match(h,/connect-src 'none'/);
 assert.doesNotMatch(h,/<script[^>]+src=|<link[^>]+href=|\bfetch\(|localStorage|<iframe/);
 assert.equal((h.match(/<script>/g)||[]).length,1);
});
test('execute embedded standalone listener with minimal fake DOM: marker, filter, partial, restore, zoom out',()=>{
 const h=a.html(data(320)),script=h.match(/<script>([\s\S]*?)<\/script>/)[1];let cb,focus=0;
 const root={innerHTML:'',addEventListener:(type,fn)=>{assert.equal(type,'click');cb=fn;},contains:()=>true,querySelectorAll:()=>[],querySelector:()=>({focus:()=>focus++})};
 vm.runInNewContext(script,{document:{getElementById:()=>root}});
 const click=(action,id)=>cb({target:{closest:()=>({dataset:{action,id}})}});
 assert.match(root.innerHTML,/data-id="EFG"/);
 click('marker','EFG');assert.match(root.innerHTML,/Detaljvy/);click('marker','F');assert.match(root.innerHTML,/Källstatus: Okänd \/ ofullständig/);
 click('filter','satellite');assert.match(root.innerHTML,/Valt objekt döljs av filtret/);
 click('partial');assert.match(root.innerHTML,/Valt objekt otillgängligt/);click('restore');assert.match(root.innerHTML,/Valt objekt döljs av filtret/);
 click('filter','all');assert.match(root.innerHTML,/Källstatus: Okänd \/ ofullständig/);click('out');assert.match(root.innerHTML,/Kartöversikt/);assert.equal(focus,7);
});
