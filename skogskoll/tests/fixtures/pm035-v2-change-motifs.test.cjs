'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const a=require('./pm035-v2-change-motifs.cjs');
const source=a.readSources(),ids=['clearcut','thinning','selective'];
test('exact five inherited source pins, immutable reads',()=>{
 assert.equal(Object.keys(a.pins).length,5);a.verify(source);
 for(const name of Object.keys(source)){
  const mutated={...source,[name]:Buffer.concat([source[name],Buffer.from('x')])};
  assert.throws(()=>a.verify(mutated),/source pin mismatch/);
 }
 assert.throws(()=>a.verify({...source,extra:Buffer.from('x')}),/source set mismatch/);
 const missing={...source};delete missing[Object.keys(missing)[0]];assert.throws(()=>a.verify(missing),/source set mismatch/);
});
test('exact candidate names and separate immutable V1 comparator',()=>{
 assert.deepEqual(Object.keys(a.motifs),ids);
 const svg=a.originalCompleted(source),b=a.build(source,390);
 const observed=b.match(/<svg x="18" y="[^"]+" width="72" height="48"[\s\S]*?<\/svg>/)[0].replace(/^<svg x="18" y="[^"]+" width="72" height="48"/,'<svg');
 assert.equal(observed,svg);
 assert.match(b,/V1 · Utförd avverkning/);
});
test('36 by 24 grid, bounded local palette and transparency',()=>{
 const allowed=new Set([null,...Object.values(a.colors)]);
 for(const id of ids){const g=a.grid(id);assert.equal(g.length,24);assert.ok(g.every(r=>r.length===36&&r.every(c=>allowed.has(c))));
 assert.ok(g.flat().includes(null));assert.ok(g.flat().includes(a.colors.cut));}
});
test('each silhouette differs without hue, no assertion about human recognition',()=>{
 const masks=ids.map(id=>a.grid(id).map(row=>row.map(c=>c===null?'0':'1').join('')).join(''));
 assert.equal(new Set(masks).size,3);
 const high=ids.map(id=>a.grid(id).slice(0,12).flat().filter(c=>c!==null).length);
 assert.equal(high[0],0);assert.ok(high[1]>0&&high[2]>0);assert.notEqual(masks[1],masks[2]);
});
test('conceptual cut and treetop positions, not image classification',()=>{
 const c=a.colors;
 const clear=a.grid('clearcut'),thin=a.grid('thinning'),sel=a.grid('selective');
 assert.equal(clear[18].filter(x=>x===c.cut).length,9);assert.equal(clear[19].filter(x=>x===c.cut).length,3);
 assert.equal(thin[18].filter(x=>x===c.cut).length,6);assert.equal(sel[18].filter(x=>x===c.cut).length,3);
 assert.equal(thin[4][18],c.dark);assert.equal(sel[2][7],c.dark);assert.equal(sel[2][29],null);
});
test('rectangles exactly reconstruct each cell at all three integer magnifications',()=>{
 for(const id of ids)for(const scale of [1,2,3]){
  const svg=a.art(id,8,16,scale),g=Array.from({length:24},()=>Array(36).fill(null));
  assert.match(svg,new RegExp('scale\\('+scale+'\\)'));
  for(const [,sx,sy,sw,c] of svg.matchAll(/<rect x="(\d+)" y="(\d+)" width="(\d+)" height="1" fill="(#[0-9a-f]+)"\/>/g)){
   const x=+sx,y=+sy,w=+sw;assert.ok(w>0&&x+w<=36&&y<24);
   for(let i=x;i<x+w;i++){assert.equal(g[y][i],null);g[y][i]=c;}
  }
  assert.deepEqual(g,a.grid(id));
 }
});
test('all projected icon rectangles remain inside each card, with no overlapping projection',()=>{
 for(const width of [320,390]){
  let s=a.build(source,width);
  for(const id of ids){
   const parts=[...s.matchAll(new RegExp('data-motif="'+id+'" data-scale="(\\d+)" transform="translate\\((\\d+) (\\d+)\\) scale\\(\\d+\\)"','g'))];
   assert.equal(parts.length,3);let end=12;
   for(const [,scale,x] of parts){assert.ok(+x>=end);end=+x+36*+scale;assert.ok(end<=width-12);}
  }
 }
});
test('copy is explicit about illustration, missing evidence and rights',()=>{
 for(const width of [320,390]){
  const s=a.build(source,width);
  for(const phrase of ['Illustrationer – inte klassificeringar.','Källstatus är separat','Okänt underlag = ingen vald V2-typ.','Motiv är inte bevis på orsak eller metod.','Ingen kundvisningsrättighet verifierad.'])assert.ok(s.includes(phrase));
  assert.doesNotMatch(s,/<script|<iframe|<image\b|\bhref=|\bonclick=|<foreignObject|<style/);
 }
});
test('invalid motif, scale, fractional coordinates and board width rejected',()=>{
 for(const x of ['unknown','__proto__',null])assert.throws(()=>a.grid(x));
 for(const x of [0,1.5,4])assert.throws(()=>a.art('clearcut',0,0,x));
 assert.throws(()=>a.art('clearcut',1.5,0,1));assert.throws(()=>a.build(source,321));
});
test('deterministic 390 preview and repeated builds, sources unchanged',()=>{
 const hash=Object.fromEntries(Object.entries(source).map(([k,b])=>[k,b.toString('base64')]));
 assert.equal(a.build(source,390),fs.readFileSync(path.join(__dirname,'pm035-v2-change-motifs-preview.svg'),'utf8'));
 for(const width of [320,390])assert.equal(a.build(source,width),a.build(source,width));
 assert.deepEqual(Object.fromEntries(Object.entries(source).map(([k,b])=>[k,b.toString('base64')])),hash);
});
