'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {resolveSynthetic}=require('./pm035-municipality-boundary-rehearsal.cjs');
const q=require('./pm035-municipality-combobox-candidate.cjs');
const data=JSON.parse(q.candidate(390).split('\nconst data=')[1].split(';bindCombo(')[0]);
const box=(x,y,w,h)=>[[x,y],[x+w,y],[x+w,y+h],[x,y+h],[x,y]];
const feature=(code,...polygons)=>({code,polygons});
const dataset=(...features)=>({synthetic:true,axes:'synthetic_metres',referenceYear:2026,scope:'complete_fixture_only',features});
const west=feature('2582',[box(0,0,100,100)]),east=feature('2580',[box(100,0,100,100)]);
const locate=(d,x,y,radius=1)=>resolveSynthetic(d,{point:[x,y],radius});
const match=(v,code)=>assert.deepEqual(v,{synthetic:true,status:'unique',code,coverage:'complete_uncertainty_area',referenceYear:2026});
const hold=v=>assert.equal(v.status,'HOLD');
test('unique fictional municipality and adjacent municipality interiors',()=>{
 match(locate(dataset(west,east),50,50,5),'2582');
 match(locate(dataset(west,east),150,50,5),'2580');
});
test('border touch, crossing or exact tangency remain unknown',()=>{
 for(const [x,y,r] of [[100,50,1],[98,50,2],[99,50,3],[2,50,2],[50,99,2]])hold(locate(dataset(west,east),x,y,r));
 match(locate(dataset(west,east),97,50,2),'2582');
});
test('outside coverage and fictional coastline uncertainty fail closed',()=>{
 for(const [x,y,r] of [[-30,50,5],[-2,50,5],[50,-2,5],[50,1,3],[250,50,1]])hold(locate(dataset(west,east),x,y,r));
});
test('holes, enclave and island: separate shell, holes, multipolygon',()=>{
 const outer=feature('2582',[box(0,0,100,100),box(30,30,40,40)],[box(150,0,20,20)]);
 const enclave=feature('2580',[box(30,30,40,40)]);
 match(locate(dataset(outer,enclave),15,15,2),'2582');
 match(locate(dataset(outer,enclave),50,50,2),'2580');
 match(locate(dataset(outer,enclave),160,10,2),'2582');
 hold(locate(dataset(outer),50,50,2));hold(locate(dataset(outer,enclave),29,50,3));
 hold(locate(dataset(outer,enclave),140,10,12));
});
test('overlap rejects even if centre outside the second municipality',()=>{
 const overlap=feature('2580',[box(40,40,50,50)]);
 hold(locate(dataset(west,overlap),50,50,2));
 hold(locate(dataset(west,overlap),38,50,3));
 match(locate(dataset(west,overlap),20,20,2),'2582');
});
test('malformed structure, incomplete scope and non-finite uncertainty reject',()=>{
 for(const v of [null,{...dataset(west),scope:'partial'}, {...dataset(west),synthetic:false},
  dataset(west,west),dataset(feature('2582',[[[0,0],[1,1],[0,0]]])),dataset(feature('2582',[[[0,0],[10,0],[10,10],[0,10]]]))])hold(locate(v,50,50));
 for(const r of [0,-1,NaN,Infinity,20001])hold(locate(dataset(west),50,50,r));
 hold(locate(dataset(west),NaN,0));
});
test('synthetic result is deliberately rejected by the actual handoff contract',()=>{
 const v=locate(dataset(west),50,50,1);match(v,'2582');
 assert.deepEqual(q.automaticCode(data,v),{code:'0180',status:'fallback'});
});
