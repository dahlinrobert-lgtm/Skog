'use strict';
// Manual, offline rehearsal; needs an already provisioned sharp installation.
// Run: node skogskoll/tests/fixtures/pm035-icon-raster-rehearsal.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const sharp = require('sharp');

const source = fs.readFileSync(path.join(__dirname, 'pm035-pixel-tree-reference.svg'), 'utf8');
assert.equal(crypto.createHash('sha256').update(source).digest('hex'),
  '39c53e88a3b77692a96483292a8f9ccb8eb42e7867771025aebefb5c2b6fdda8');
const colors = ['#c5e87c','#91c64e','#60953d'];
const palettes = {
  spring: colors, summer: ['#a5cf55','#659c38','#39713c'],
  autumn: ['#f3c65a','#db9139','#b66532'], winter: ['#ffffff','#b8dce9','#79a9bd']
};
const prototype = fs.readFileSync(path.join(__dirname, 'pm035-visual-prototype.html'), 'utf8');
for (const [season,palette] of Object.entries(palettes)) {
  assert(prototype.includes(season + ':[' + palette.map(c => "'" + c + "'").join(',') + ']'));
}
const rgb = h => Buffer.from(h.slice(1), 'hex');
const bg = rgb('#102c20');
const cells = [...source.matchAll(/<rect x="([\d.]+)" y="([\d.]+)" width="17.5" height="17.5" fill="(#[\da-f]{6})"\/>/g)]
  .map(m => ({x: +m[1]+8.75, y: +m[2]+8.75, tone: colors.indexOf(m[3])}));
assert.equal(cells.length,22);
assert(cells.every(c=> c.tone >= 0));
const gaps = [];
for (const a of cells) for(const b of cells) {
  if ((a.x===b.x && b.y-a.y===19.5) || (a.y===b.y && b.x-a.x===19.5))
    gaps.push({x:(a.x+b.x)/2,y:(a.y+b.y)/2});
}
// Horizontal 14 + vertical 15 neighboring pairs.
assert.equal(gaps.length,29);
const sizes=[16,24,32,44,48,192,512];
async function run(){
 const rows=[];
 for(const [season,palette] of Object.entries(palettes)) {
  for(const size of sizes){
   let svg=source.replace('width="216" height="216" viewBox','width="'+size+'" height="'+size+'" viewBox')
   .replace(/fill="(#[\da-f]{6})"/g,(whole,c)=> colors.includes(c)?'fill="'+palette[colors.indexOf(c)]+'"':whole);
   const png=await sharp(Buffer.from(svg)).png().toBuffer();
   const {data,info}=await sharp(png).ensureAlpha().raw().toBuffer({resolveWithObject:true});
   assert.equal(info.width,size);assert.equal(info.height,size);assert.equal(info.channels,4);
   const sample=({x,y})=>{const off=(Math.floor(y*size/216)*size+Math.floor(x*size/216))*4;return data.subarray(off,off+4);};
   const exact=(p,c)=>p[3]===255&&p.subarray(0,3).equals(c);
   const visibleCenters=cells.filter(c=>{const p=sample(c);return p[3]===255&&!p.subarray(0,3).equals(bg)}).length;
   const exactCenters=cells.filter(c=>exact(sample(c),rgb(palette[c.tone]))).length;
   const exactGaps=gaps.filter(g=>exact(sample(g),bg)).length;
   assert.equal(visibleCenters,22);
   if(size>=192)assert.equal(exactCenters,22);
   if(size===512)assert.equal(exactGaps,gaps.length);
   rows.push({season,size,visibleCenters,exactCenters,exactGaps,adjacentGaps:gaps.length,cellPx:+(17.5*size/216).toFixed(3),gapPx:+(2*size/216).toFixed(3)});
  }
 }
 console.log(JSON.stringify({renderer:{sharp:sharp.versions.sharp,rsvg:sharp.versions.rsvg,cairo:sharp.versions.cairo},rows},null,2));
}
run().catch(e=>{console.error(e);process.exitCode=1;});
