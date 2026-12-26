'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {build}=require('./pm035-v1-map-legend.cjs');
const prior=require('./pm035-v1-symbol-board-nine.cjs');
const read=f=>fs.readFileSync(path.join(__dirname,f));
const a=read('pm035-symbol-library-candidate.html'),b=read('pm035-symbol-refinement-candidate.html'),c=read('pm035-protection-case-candidate.html');
const ids=['planned','completed','consultation','prescribed-fire','satellite','birch','mixed','protected-area','authority-case'];
const icons=s=>[...s.matchAll(/<svg x="[^"]+" y="[^"]+" width="[^"]+" height="[^"]+"[^>]*>[\s\S]*?<\/svg>/g)].map(m=>m[0]);
const art=s=>s.replace(/^<svg x="[^"]+" y="[^"]+" width="[^"]+" height="[^"]+"/,'<svg');
const section=(s,key,id)=>s.slice(s.indexOf('<g data-'+key+'="'+id+'">')).split('\n</g>')[0];
test('all pins and widths inherited fail closed',()=>{
 for(let i=0;i<3;i++){const args=[a,b,c];args[i]=Buffer.concat([args[i],Buffer.from('x')]);assert.throws(()=>build(...args),/source pin mismatch/);}
 assert.throws(()=>build(a,b,c,321),/invalid review width/);
});
for(const w of [320,390]){
 test(w+' deterministic nine map markers and nine legend rows, each exact source artwork',()=>{
  const svg=build(a,b,c,w),old=prior.build(a,b,c,w);
  assert.equal(svg,build(a,b,c,w));
  assert.equal((svg.match(/data-map-marker=/g)||[]).length,9);
  assert.equal((svg.match(/data-legend-row=/g)||[]).length,9);
  assert.equal(icons(svg).length,18);
  for(const id of ids){
   const source=icons(section(old,'row',id))[0];
   for(const key of ['map-marker','legend-row']){
    const found=icons(section(svg,key,id));
    assert.equal(found.length,1,id+' '+key);
    assert.equal(art(found[0]),art(source));
    assert.equal(found[0].match(/width="\d+" height="\d+"/)[0],source.match(/width="\d+" height="\d+"/)[0]);
   }
  }
 });
 test(w+' map IDs unique and mapped to text legend, status stays outside map',()=>{
  const svg=build(a,b,c,w);
  const map=svg.slice(svg.indexOf('data-panel="synthetic-map"'),svg.indexOf('Motiv och källstatus'));
  for(let i=0;i<ids.length;i++){
   const k=String.fromCharCode(65+i);
   assert.match(section(svg,'map-marker',ids[i]),new RegExp('>'+k+'</text>'));
   assert.match(section(svg,'legend-row',ids[i]),new RegExp('>'+k+' · '));
   assert.match(section(svg,'legend-row',ids[i]),/Källstatus \(exempel\)/);
  }
  assert.doesNotMatch(map,/Källstatus \(exempel\)|Komplett observation|Registrerad uppgift|Okänd \/ ofullständig|Möjlig observation/);
  assert.match(map,/data-geometry="synthetic-area"[^>]+stroke="#355c6c"/);
  assert.doesNotMatch(section(svg,'map-marker','protected-area'),/data-geometry=/);
  assert.match(map,/Påhittad yta vid H · ingen verklig gräns/);
 });
 test(w+' source distinctions remain explicit, rights disclaimed, no external calls',()=>{
  const svg=build(a,b,c,w);
  for(const s of ['Offline designprov – påhittad karta','Registrerad uppgift','Möjlig observation','Komplett observation','Okänd / ofullständig','Inget påstående om noll förändringar','Ingen kundvisningsrättighet verifierad.','Inga verkliga uppgifter eller observationer.','Ej bevis på förbud','Utförande kräver eget bevis','Inte beslut eller tillstånd','Björkmotiv (ej verifierat)','Okänt trädslag får inte påstås'])assert.ok(svg.includes(s),s);
  assert.doesNotMatch(svg,/<script\b|<image\b|<foreignObject\b|\b(?:src|href)\s*=|url\(/i);
 });
}
