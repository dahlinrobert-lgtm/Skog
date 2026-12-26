'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const previous=fs.readFileSync(path.join(__dirname,'pm035-symbol-library-candidate.html'),'utf8');
const candidate=fs.readFileSync(path.join(__dirname,'pm035-symbol-refinement-candidate.html'),'utf8');
const list=s=>[...s.matchAll(/<svg\b[^>]*>[\s\S]*?<\/svg>/g)].map(m=>m[0]);
const ids=['satellite','prescribed-fire'];
const get=(id,attr)=>list(candidate).filter(s=>s.includes(attr+'="'+id+'"'));
const tree=s=>s.match(/<g transform="([^"]+)">([\s\S]*?)<\/g>/);
test('exact merged reference pin and exact old artwork duplicated',()=>{
  assert.equal(crypto.createHash('sha256').update(previous).digest('hex'),'c1be18ed7674f997b65fb6cb1332cccc8ce4ffbb92c59fb2e15b3d92759ef827');
  for(const id of ids){
    const orig=list(previous).find(s=>s.includes('data-icon="'+id+'"'));
    assert.ok(orig);assert.deepEqual(get(id,'data-icon'),[orig,orig]);
  }
});
test('new drawings same enlarged/mobile artwork and same viewBox',()=>{
  for(const id of ids){
    const v=get(id,'data-refinement');
    assert.equal(v.length,2);assert.equal(v[0],v[1]);
    assert.match(v[0],/viewBox="0 0 48 32" aria-hidden="true" focusable="false"/);
    const cells=[...v[0].matchAll(/<rect x="([^"]+)" y="([^"]+)" width="([^"]+)" height="([^"]+)" fill="(#[0-9a-f]{6})"\/>/g)];
    assert.equal(cells.length,id==='satellite'?109:67);
    assert.equal(cells.length,(v[0].match(/<rect /g)||[]).length);
    for(const c of cells){assert.equal(c[3],c[4]);assert.ok(Number(c[3])>0);}
  }
});
test('exact spruce artwork preserved, fire tree placement unchanged',()=>{
  for(const id of ids){
    let before=tree(get(id,'data-icon')[0]),after=tree(get(id,'data-refinement')[0]);
    assert.equal(after[2],before[2]);
    assert.equal(after[1],id==='satellite'?'translate(27 13) scale(.54)':before[1]);
  }
});
test('satellite has equal rectangular left/right panels and central separate lens',()=>{
  let svg=get('satellite','data-refinement')[0].replace(/<g[\s\S]*?<\/g>/,'');
  const map=new Map([...svg.matchAll(/<rect x="([^"]+)" y="([^"]+)" width="2" height="2" fill="([^"]+)"\/>/g)].map(m=>[m[1]+','+m[2],m[3]]));
  assert.equal(map.size,87);
  for(let x=4;x<=14;x+=2)for(let y=5;y<=11;y+=2)assert.equal(map.get(x+','+y),map.get((x+26)+','+y));
  assert.equal(map.get('22,9'),'#2c424a');
});
test('fire has nine ground cells, readable distinct colour bands; no geometry collision',()=>{
  for(const id of ids){
    const svg=get(id,'data-refinement')[0],g=tree(svg);
    const outside=svg.replace(g[0],'');
    const seen=new Set();
    const [tx,ty,scale]=id==='satellite'?[27,13,.54]:[1,1,.9];
    const canopy=[...g[2].matchAll(/<rect x="([^"]+)" y="([^"]+)" width="([^"]+)" height="([^"]+)"/g)].map(m=>[tx+(+m[1])*scale,ty+(+m[2])*scale,(+m[3])*scale,(+m[4])*scale]);
    for(let m of outside.matchAll(/<rect x="([^"]+)" y="([^"]+)" width="2" height="2"/g)){
      const x=+m[1],y=+m[2];assert.ok(x>=0&&y>=0&&x+2<=48&&y+2<=32);
      assert.ok(!seen.has(x+','+y));seen.add(x+','+y);
      for(const [a,b,w,h] of canopy)assert.ok(x+2<=a||a+w<=x||y+2<=b||b+h<=y,'tree and new motif must not overlap');
      if(id==='prescribed-fire')assert.ok(x>=27);
    }
    if(id==='prescribed-fire')for(let x=27;x<=43;x+=2)assert.ok(seen.has(x+',28'));
  }
});
test('offline-only candidate with source caveats and no production assertion',()=>{
  assert.match(candidate,/default-src 'none'/);
  assert.doesNotMatch(candidate,/<script\b|<iframe\b|<(?:img|link)\b|\b(?:src|href)\s*=|url\(/i);
  for(const s of ['Möjlig förändring; inte bekräftad avverkning.','inte en aktiv skogsbrand eller utförandebevis.','befintliga symboler, källstatus och produktion är oförändrade.'])assert.ok(candidate.toLowerCase().includes(s.toLowerCase()));
});
