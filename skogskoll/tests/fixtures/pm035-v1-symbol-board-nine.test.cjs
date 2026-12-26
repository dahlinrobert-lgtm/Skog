'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {build}=require('./pm035-v1-symbol-board-nine.cjs');
const prior=require('./pm035-v1-symbol-board.cjs');
const read=f=>fs.readFileSync(path.join(__dirname,f));
const a=read('pm035-symbol-library-candidate.html'),b=read('pm035-symbol-refinement-candidate.html'),c=read('pm035-protection-case-candidate.html');
const icons=s=>[...s.matchAll(/<svg\b[^>]*>[\s\S]*?<\/svg>/g)].map(m=>m[0]);
const placed=s=>s.replace(/^<svg x="[^"]+" y="[^"]+" width="[^"]+" height="[^"]+"/,'<svg');
const ids=['protected-area','authority-case'];
const row=(s,id)=>s.slice(s.indexOf('<g data-row="'+id+'">')).split('\n</g>')[0]+'\n</g>';
test('all three source pins fail closed; only two review widths',()=>{
 for(let i=0;i<3;i++){const args=[a,b,c];args[i]=Buffer.concat([args[i],Buffer.from('x')]);assert.throws(()=>build(...args),/source pin mismatch/);}
 assert.throws(()=>build(a,b,c,321),/invalid review width/);
});
for(const width of [320,390]){
 test(width+' exactly nine rows, two instances each; deterministic and offline',()=>{
  const svg=build(a,b,c,width);
  assert.equal(svg,build(a,b,c,width));
  assert.equal((svg.match(/<g data-row=/g)||[]).length,9);
  assert.equal((svg.match(/<svg x=/g)||[]).length,18);
  assert.doesNotMatch(svg,/Reserverad|Ingen ikon|Väntar på #2396|<script\b|<image\b|\b(?:src|href)\s*=|url\(/i);
  assert.match(svg,new RegExp('width="'+width+'" height="1233"'));
 });
 test(width+' exact artwork, equal 1× and 2× placement',()=>{
  const svg=build(a,b,c,width);
  for(const id of ids){
   const source=icons(c.toString()).filter(s=>s.includes('data-candidate="'+id+'"'));
   const r=row(svg,id),actual=icons(r);
   assert.equal(actual.length,2);
   assert.deepEqual(actual.map(placed),source);
   assert.match(actual[0],/^<svg x="17" y="\d+" width="36" height="24"/);
   assert.match(actual[1],/^<svg x="72" y="\d+" width="72" height="48"/);
  }
 });
 test(width+' unchanged seven rows, evidence legend, and rest of old board',()=>{
  const old=prior.build(a,b,width),svg=build(a,b,c,width);
  let normalized=svg;
  for(const id of ids)normalized=normalized.replace(row(svg,id),row(old,id));
  normalized=normalized.replace('Områden och ärenden','Områden och ärenden – väntande')
    .replace('9 motiv från main · designprov','7 motiv från main · 2 reserverade')
    .replace('Nio befintliga motiv, separat källstatus. Skyddssymbolen är ingen faktisk gräns eller bevis på avverkningsförbud.','Sju befintliga motiv, två reserverade platser, separat källstatus.');
  assert.equal(normalized,old);
  assert.match(row(svg,ids[0]),/Förslag[\s\S]*Ej bevis på förbud/);
  assert.match(row(svg,ids[1]),/Förslag[\s\S]*Inte beslut\/tillstånd/);
  assert.match(svg,/Ingen kundvisningsrättighet verifierad/);
 });
}
