'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const b=require('./pm035-v1-season-board.cjs');
const sources=b.readSources();
const ids=['spring','summer','autumn','winter'];
const widths=[320,390,720];
test('exact four ordered seasons and independently labelled moods',()=>{
 assert.deepEqual(Object.keys(b.palettes),ids);
 assert.deepEqual(ids.map(id=>b.palettes[id].name),['Vår','Sommar','Höst','Vinter']);
 assert.equal(new Set(ids.map(id=>b.palettes[id].mood)).size,4);
});
test('all four source bytes verified and no extra source accepted',()=>{
 assert.doesNotThrow(()=>b.verify(sources));
 assert.throws(()=>b.verify({...sources,extra:Buffer.from('x')}),/source set/);
 for(const name of Object.keys(sources)){
  const copy={...sources};delete copy[name];assert.throws(()=>b.verify(copy),/source set/);
  assert.throws(()=>b.verify({...sources,[name]:Buffer.concat([sources[name],Buffer.from('x')])}),/source pin/);
  assert.throws(()=>b.verify({...sources,[name]:sources[name].toString()}),/source pin/);
 }
});
test('deterministic complete and bounded pixel matrices',()=>{
 for(const id of ids){
  const scene=b.scene(id),again=b.scene(id);
  assert.deepEqual(scene,again);assert.equal(scene.length,b.H);
  const colors=new Set(Object.values(b.palettes[id]));
  for(const row of scene){assert.equal(row.length,b.W);assert.ok(row.every(c=>/^#[0-9A-F]{6}$/.test(c)&&colors.has(c)));}
 }
 assert.equal(new Set(ids.map(id=>JSON.stringify(b.scene(id)))).size,4);
});
test('no unknown season or review width accepted',()=>{
 for(const id of ['','now','__proto__','Spring',null])assert.throws(()=>b.scene(id),/unknown illustration/);
 for(const w of [0,319,321,389,391,719,721,'390',null])assert.throws(()=>b.build(sources,w),/unsupported review width/);
});
test('shared conifer, trunk and stream anchors remain in corresponding positions',()=>{
 for(const id of ids){
  const p=b.palettes[id],s=b.scene(id);
  assert.equal(s[4][10],p.spruce);
  assert.equal(s[22][34],p.bark);
  assert.equal(s[22][22],p.water);
  assert.equal(s[22][32],p.bank);
 }
});
test('seasonal foliage changes shape, not just hue; winter has no leaf pixels',()=>{
 const count=(id,role)=>b.scene(id).flat().filter(c=>c===b.palettes[id][role]).length;
 const canopy=id=>count(id,'leaf')+count(id,'leafShade');
 assert.ok(canopy('spring')>0&&canopy('spring')<canopy('summer'));
 assert.equal(canopy('winter'),0);
 assert.ok(canopy('autumn')>0);
 assert.ok(count('winter','detail')>0);
});
test('reference logo content is preserved byte for byte inside its scaled viewport',()=>{
 const ref=sources['pm035-pixel-tree-reference.svg'].toString().trimEnd();
 for(const w of widths){
  const svg=b.build(sources,w),logo=svg.match(/<svg x="12" y="12"[\s\S]*?<\/svg>/)[0];
  assert.equal(logo.replace(' x="12" y="12"','').replace('width="36" height="36"','width="216" height="216"'),ref);
 }
});
test('four complete pixel panels with integer scale, row coverage and no overlaps',()=>{
 for(const w of widths){
  const svg=b.build(sources,w),art=[...svg.matchAll(/<g data-illustration="([^"]+)" transform="translate\((\d+) (\d+)\) scale\((\d+)\)" shape-rendering="crispEdges">([\s\S]*?)<\/g>/g)];
  assert.deepEqual(art.map(m=>m[1]),ids);
  const boxes=[];
  for(const [,id,xs,ys,ss,body] of art){
   const x=+xs,y=+ys,scale=+ss;assert.ok(scale>=1&&x>=0&&x+b.W*scale<=w);
   const rows=Array.from({length:b.H},()=>Array(b.W).fill(null));
   for(const [,a,c,d,fill] of body.matchAll(/<rect x="(\d+)" y="(\d+)" width="(\d+)" height="1" fill="(#[0-9A-F]{6})"\/>/g)){
    const xx=+a,yy=+c,ww=+d;assert.ok(ww>0&&xx+ww<=b.W&&yy<b.H);
    for(let i=xx;i<xx+ww;i++){assert.equal(rows[yy][i],null);rows[yy][i]=fill;}
   }
   assert.deepEqual(rows,b.scene(id));boxes.push([x,y,x+b.W*scale,y+b.H*scale]);
  }
  for(let i=0;i<boxes.length;i++)for(let j=i+1;j<boxes.length;j++){let a=boxes[i],c=boxes[j];assert.ok(a[2]<=c[0]||c[2]<=a[0]||a[3]<=c[1]||c[3]<=a[1]);}
 }
});
test('explicit non-observation semantics and no runtime or external asset references',()=>{
 for(const w of widths){
  const svg=b.build(sources,w);for(const label of ['Vår','Sommar','Höst','Vinter','Illustrationer – inte aktuellt naturläge.','Ingen plats, tid eller observation avses.'])assert.ok(svg.includes(label));
  assert.doesNotMatch(svg,/<script\b|<image\b|<foreignObject\b|\bhref=|\bonload=|<a\b|<animate\b/i);
  assert.equal((svg.match(/https?:/g)||[]).length,2); // SVG namespaces only.
  assert.ok(svg.includes('aria-labelledby="board-title board-desc"'));
 }
});
test('checked-in visual review is exact generated 720px output',()=>{
 assert.equal(fs.readFileSync(path.join(__dirname,'pm035-v1-season-board-preview.svg'),'utf8'),b.build(sources,720));
});
