'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const a=require('./pm035-v2-recognition.cjs'),old=require('./pm035-v2-change-motifs.cjs'),sources=a.readSources(),ids=Object.keys(old.motifs);
test('three exact prior pins and inherited pins reject modification',()=>{
 a.verify(sources);
 for(const n of Object.keys(sources))assert.throws(()=>a.verify({...sources,[n]:Buffer.concat([sources[n],Buffer.from('x')])}),/pin mismatch/);
 assert.throws(()=>a.verify({...sources,extra:Buffer.from('x')}),/source set mismatch/);
});
test('original colour art exact byte reuse before the separate plate',()=>{
 for(const id of ids){const art=old.art(id,17,29,1);assert.equal(a.symbol(id,17,29,'bare'),art);assert.ok(a.symbol(id,17,29,'plate').endsWith(art));}
});
test('mono projection changes fill only and preserves every occupied pixel',()=>{
 for(const id of ids){
  const original=old.art(id,17,29,1),mono=a.symbol(id,17,29,'mono').slice(a.symbol(id,17,29,'mono').indexOf('<g '));
  assert.equal(mono,original.replace(/fill="#[0-9a-f]{6}"/g,'fill="'+a.ink+'"'));
 }
});
test('contrast formula and worst-case occupied pixel metric are bounded, not recognition',()=>{
 assert.equal(a.ratio('#000000','#ffffff'),21);assert.equal(a.ratio('#000000','#000000'),1);
 assert.equal(a.ratio('#20362e','#f7f6f1'),a.ratio('#f7f6f1','#20362e'));assert.throws(()=>a.ratio('bad','#ffffff'));
 for(const id of ids)for(const theme of Object.keys(a.themes)){
  const bare=a.measures(id,theme,'bare'),plate=a.measures(id,theme,'plate'),mono=a.measures(id,theme,'mono');
  assert.equal(bare.pixels,old.grid(id).flat().filter(x=>x!==null).length);
  assert.ok(bare.below3>0&&plate.below3>0&&plate.below3<=bare.below3);
  assert.equal(mono.below3,0);assert.ok(mono.min>11&&mono.min<12);
 }
});
test('all 36 evidence/read/method combinations; no inferred type from observation or partial',()=>{
 let count=0;
 for(const read of ['complete','partial','unavailable'])for(const evidence of ['qualified_method','observation_only','none'])for(const method of [...ids,'unknown']){
  const d=a.disposition(read,evidence,method);count++;
  if(read!=='complete'){assert.equal(d.marker,null);assert.match(d.status,/Inte bevis på noll/);}
  else if(evidence==='none')assert.equal(d.marker,null);
  else if(evidence==='observation_only'||method==='unknown'){assert.equal(d.marker,'neutral');assert.equal(d.label,'Metod okänd');}
  else {assert.equal(d.marker,method);assert.match(d.status,/Fiktivt/);}
 }assert.equal(count,36);
 for(const x of ['unknown','__proto__',null])assert.throws(()=>a.disposition(x,'none','unknown'));
 assert.throws(()=>a.disposition('complete','unknown','unknown'));assert.throws(()=>a.disposition('complete','none','fake'));
});
test('neutral glyph neither a V2 motif nor an omission of source-status language',()=>{
 const s=a.neutral(10,20);assert.match(s,/\?/);assert.doesNotMatch(s,/data-motif|clearcut|thinning|selective/);
 const board=a.board(sources,320);assert.match(board,/Metod okänd/);assert.match(board,/Inte bevis på noll förändringar/);assert.match(board,/Inga kundrättigheter eller klassbevis verifierade/);
});
test('two fixed counterbalanced forms each have all 12 conditions once',()=>{
 const A=a.trials('A'),B=a.trials('B'),key=r=>[r.id,r.theme,r.mode].join('|');
 assert.deepEqual(A.map(r=>r.number),Array.from({length:12},(_,i)=>i+1));assert.deepEqual(B.map(r=>key(r)),A.map(key).reverse());
 assert.equal(new Set(A.map(key)).size,12);for(const id of ids)assert.equal(A.filter(r=>r.id===id).length,4);assert.throws(()=>a.trials('C'));
});
test('participant sheet has no embedded answer annotation or runtime hooks',()=>{
 for(const w of [320,390])for(const form of ['A','B']){
  const s=a.blind(sources,w,form);assert.equal((s.match(/data-trial=/g)||[]).length,12);assert.equal((s.match(/Svar:/g)||[]).length,12);
  assert.doesNotMatch(s,/data-motif|clearcut|thinning|selective|data-scale|<script|<image\b|\bhref=|<foreignObject|<iframe/);
 }
});
test('light/dark sample projections and previews deterministic; no external resources',()=>{
 for(const w of [320,390]){
  let s=a.board(sources,w);assert.equal((s.match(/data-motif=/g)||[]).length,18);
  assert.equal((s.match(/overflow="hidden"/g)||[]).length,8);
  assert.doesNotMatch(s,/<script|<image\b|\bhref=|<foreignObject|<iframe/);
  assert.equal(s,a.board(sources,w));
 }
 assert.equal(a.board(sources,390),fs.readFileSync(path.join(__dirname,'pm035-v2-recognition-preview.svg'),'utf8'));
 assert.equal(a.blind(sources,390,'A'),fs.readFileSync(path.join(__dirname,'pm035-v2-recognition-blind-a.svg'),'utf8'));
 assert.throws(()=>a.board(sources,321));assert.throws(()=>a.blind(sources,390,'C'));
});
