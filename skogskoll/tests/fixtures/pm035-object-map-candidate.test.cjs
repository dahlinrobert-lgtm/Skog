'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const q=require('./pm035-object-map-candidate.cjs'),parent=require('./pm035-flow-start-filter-candidate.cjs');
test('nominal 25 square, same synthetic scale, explicit overflow and missing geometry',()=>{
 const a=q.preview('X01'),b=q.preview('X02'),c=q.preview('X03');
 assert.equal(a.size,25);assert.equal(a.background,'white');assert.equal(q.proposedTouchTarget,44);
 assert.equal(a.scale,b.scale);assert.equal(a.points[1][0]-a.points[0][0],12);
 assert.equal(b.points[1][0]-b.points[0][0],30);assert(!a.clipped);assert(b.clipped);assert(!c.canOpen);assert.deepEqual(c.points,[]);
 assert.equal(q.preview('toString').kind,'unavailable');
});
for(const width of [320,390]){
 const m=q.model(width),f=parent.filterModel(parent.makeData(width)),go=(s,type,id)=>m.transition(s,{type,id}),p=m.project;
 test(width+' feed order unchanged for every filter',()=>{
  for(const municipality of ['Alla kommuner','Boden','Luleå','Nordmaling','Umeå'])for(const category of ['all','forest','nature','animals']){
   let s=go(go(m.initial(),'municipality',municipality),'category',category);
   assert.deepEqual(p(s).orderedIds,f.project(s.flow).current.map(r=>r.id));
   assert.equal(p(s).stage,'feed');assert.equal(p(s).basemap,'none');assert.equal(p(s).actualMap,false);
  }
 });
 test(width+' preview, half, full and back retain exact object and filter',()=>{
  let s=go(go(m.initial(),'municipality','Luleå'),'openPreview','X01');
  assert.equal(p(s).stage,'half');assert.equal(p(s).basemap,'synthetic_placeholder');
  s=go(s,'mapTap');assert.equal(p(s).stage,'full');assert(p(s).returnStrip);
  s=go(s,'back');assert.equal(p(s).stage,'half');s=go(s,'back');
  assert.equal(p(s).stage,'feed');assert.equal(p(s).selectedId,'X01');assert.equal(s.flow.municipality,'Luleå');
 });
 test(width+' same ordered object navigation, swipe up previous/down next, no wrap and no skip',()=>{
  let s=go(m.initial(),'openPreview','X01'),order=p(s).orderedIds;
  assert.equal(go(s,'swipeUp'),s);
  s=go(s,'mapTap');
  for(let i=1;i<order.length;i++){
   s=go(s,'swipeDown');assert.equal(p(s).selectedId,order[i]);assert.equal(p(s).stage,'full');
   assert.equal(p(s).basemap,q.preview(order[i]).canOpen?'synthetic_placeholder':'none');
  }
  assert.equal(go(s,'swipeDown'),s);
  for(let i=order.length-2;i>=0;i--){s=go(s,'swipeUp');assert.equal(p(s).selectedId,order[i]);}
  assert.equal(go(s,'previous'),s);
 });
 test(width+' pan mode does not turn swipe or tap into object navigation; explicit buttons work',()=>{
  let s=go(go(m.initial(),'openPreview','X01'),'gesture','pan');
  assert.equal(go(s,'swipeDown'),s);assert.equal(go(s,'mapTap'),s);
  s=go(s,'next');assert.equal(p(s).selectedId,p(s).orderedIds[1]);
  s=go(s,'gesture','browse');s=go(s,'previous');assert.equal(p(s).selectedId,'X01');
  s=go(s,'mapTap');assert.equal(p(s).stage,'full');
 });
 test(width+' partial closes map and never substitutes or silently reopens object',()=>{
  let s=go(go(go(m.initial(),'openPreview','X01'),'toggle','X01'),'mapTap');
  s=go(s,'partial');assert.equal(p(s).stage,'feed');assert.equal(p(s).selectedId,'X01');assert.equal(p(s).selection,null);
  assert.deepEqual(p(s).orderedIds,[]);assert(!p(s).completeEmpty);assert(s.flow.journey.watched.includes('X01'));assert.equal(go(s,'swipeDown'),s);
  s=go(s,'restore');assert.equal(p(s).stage,'feed');assert.equal(p(s).selection.id,'X01');
 });
 test(width+' filters close hidden selections without deleting saved objects; no standalone route',()=>{
  let s=go(go(m.initial(),'openPreview','X01'),'toggle','X01');
  s=go(s,'category','animals');assert.equal(p(s).stage,'feed');assert.equal(p(s).selectedId,null);assert(s.flow.journey.watched.includes('X01'));
  assert.throws(()=>go(s,'openPreview','X01'));assert.throws(()=>go(s,'openPreview','X09'));
  assert.throws(()=>go(s,'nav','explore'));assert.throws(()=>go(s,'map','X09'));
  s=go(s,'nav','watch');assert.equal(p(s).stage,'feed');
 });
 test(width+' unavailable geometry never invents marker; explicit selected feed navigation shares order',()=>{
  let s=go(m.initial(),'select','X03');assert.equal(p(s).preview.kind,'unavailable');
  assert.throws(()=>go(s,'openPreview','X03'));const order=p(s).orderedIds,i=order.indexOf('X03');
  s=go(s,'next');assert.equal(p(s).selectedId,order[i+1]);assert.equal(p(s).stage,'feed');assert.equal(p(s).networkAllowed,false);
  assert.throws(()=>p({...s,stage:'full',flow:{...s.flow,journey:{...s.flow.journey,selected:null}}}));
 });
}
