'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {build}=require('./pm035-v1-symbol-board.cjs');
const a=fs.readFileSync(path.join(__dirname,'pm035-symbol-library-candidate.html'));
const b=fs.readFileSync(path.join(__dirname,'pm035-symbol-refinement-candidate.html'));
const list=s=>[...s.matchAll(/<svg\b[^>]*>[\s\S]*?<\/svg>/g)].map(m=>m[0]);
const ids=['planned','completed','consultation','prescribed-fire','satellite','birch','mixed','protected-area','authority-case'];
test('only exact main sources and allowed preview widths',()=>{
 assert.throws(()=>build(Buffer.concat([a,Buffer.from(' ')]),b),/library source pin mismatch/);
 assert.throws(()=>build(a,Buffer.concat([b,Buffer.from(' ')])),/refinement source pin mismatch/);
 assert.throws(()=>build(a,b,360),/invalid review width/);
});
test('both review widths contain fixed seven artwork rows and two reserved rows',()=>{
 for(const size of [320,390]){
  let s=build(a,b,size);assert.match(s,new RegExp('width="'+size+'" height="'));
  assert.deepEqual([...s.matchAll(/data-row="([^"]+)"/g)].map(m=>m[1]),ids);
  assert.equal((s.match(/Ingen ikon/g)||[]).length,2);
  assert.equal((s.match(/Väntar på #2396/g)||[]).length,2);
  assert.doesNotMatch(s,/data-candidate=|data-icon="protected-area"|data-icon="authority-case"/);
 }
});
test('every nested SVG reproduces exact selected source twice with nominal scale',()=>{
 let expected=[];
 for(const id of ids.slice(0,7)){
  let ref=id==='satellite'||id==='prescribed-fire';
  let sel=ref?'data-refinement':id==='planned'||id==='completed'?'data-event-icon':'data-icon';
  let svg=list((ref?b:a).toString()).find(s=>s.split('>')[0].includes(sel+'="'+id+'"'));
  assert.ok(svg);expected.push(svg,svg);
 }
 for(const size of [320,390]){
  let s=build(a,b,size);
  let entries=[...s.matchAll(/<svg x="[^"]+" y="[^"]+" width="([^"]+)" height="([^"]+)"[^>]*>[\s\S]*?<\/svg>/g)];
  assert.deepEqual(entries.map(m=>m[0].replace(/^<svg x="[^"]+" y="[^"]+" width="[^"]+" height="[^"]+"/,'<svg')),expected);
  assert.deepEqual(entries.map(m=>[+m[1],+m[2]]),ids.slice(0,7).flatMap(id=>{let [w,h]=id==='birch'?[24,28]:id==='mixed'?[48,28]:[36,24];return [[w,h],[2*w,2*h]]}));
 }
});
test('status words are separate and do not claim real source evidence',()=>{
 const s=build(a,b);for(const v of ['Preliminärt ägarval','Nytt alternativ','Inte utförd åtgärd','Kräver utförandebevis','Inte tillstånd','Inte aktiv brand','Möjlig förändring','Ingen antagen andel','Ingen faktisk gräns','Inte beslut/tillstånd','Registrerad uppgift','Möjlig observation','Komplett observation','Okänd / ofullständig','Ingen kundvisningsrättighet verifierad.'])assert.ok(s.includes(v),v);
 assert.equal((s.match(/data-legend="evidence"/g)||[]).length,1);
});
test('static output, no external fetchable resources or production hooks',()=>{
 let s=build(a,b);assert.doesNotMatch(s,/<script\b|<foreignObject\b|<image\b|\bhref=|url\(|\bonclick=/i);
 assert.match(s,/Designprov – inga verkliga händelser/);
});
