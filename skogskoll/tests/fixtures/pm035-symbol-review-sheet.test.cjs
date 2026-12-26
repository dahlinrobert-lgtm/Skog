'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {build,rows}=require('./pm035-symbol-review-sheet.cjs');
const source=fs.readFileSync(path.join(__dirname,'pm035-symbol-library-candidate.html'));
test('exact source pin, no silent drift',()=>{
  assert.throws(()=>build(Buffer.concat([source,Buffer.from(' ')])),/source pin mismatch/);
  assert.throws(()=>build(source,360),/invalid review width/);
});
test('both review widths and seven rows',()=>{
  for(const width of [320,390]){
    const svg=build(source,width);assert.match(svg,new RegExp('width="'+width+'" height="706"'));
    assert.equal((svg.match(/data-review-row=/g)||[]).length,7);
    for(const [id] of rows)assert.ok(svg.includes('data-review-row="'+id+'"'));
  }
});
test('all source SVG instances exact after removing placement attributes',()=>{
  const expected=[...source.toString().matchAll(/<svg\b[^>]*>[\s\S]*?<\/svg>/g)].map(m=>m[0]);
  for(const size of [320,390]){
    const review=build(source,size);
    const nested=[...review.matchAll(/<svg x="[^"]+" y="[^"]+" width="[^"]+" height="[^"]+"[^>]*>[\s\S]*?<\/svg>/g)].map(m=>m[0].replace(/^<svg x="[^"]+" y="[^"]+" width="[^"]+" height="[^"]+"/,'<svg'));
    assert.deepEqual(nested,expected);
  }
});
test('no external links, scripts, image references or foreign objects',()=>{
  const svg=build(source);
  assert.doesNotMatch(svg,/<script\b|<foreignObject\b|<image\b|\bhref=|url\(/i);
  assert.match(svg,/Ingen verklig händelse eller produktionsacceptans/);
});
