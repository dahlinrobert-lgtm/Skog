'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const read=f=>fs.readFileSync(path.join(__dirname,f),'utf8');
const prior=read('pm035-symbol-refinement-candidate.html');
const html=read('pm035-protection-case-candidate.html');
const icons=[...html.matchAll(/<svg\b[^>]*>[\s\S]*?<\/svg>/g)].map(m=>m[0]);
const ids=['protected-area','authority-case'];
const get=id=>icons.filter(s=>s.includes('data-candidate="'+id+'"'));
const tree=s=>s.match(/<g transform="([^"]+)">([\s\S]*?)<\/g>/);
const rects=s=>[...s.matchAll(/<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)" fill="(#[0-9a-f]{6})"\/>/g)].map(m=>[+m[1],+m[2],+m[3],+m[4],m[5]]);
test('exact merged input pin',()=>{
  assert.equal(crypto.createHash('sha256').update(prior).digest('hex'),'4ebdd86406e97bfd4618e7432c997b8b302f0942f7fa5a6b1eaa92249d00a530');
});
test('two candidates, identical enlarged/mobile artwork and same viewBox',()=>{
  assert.equal(icons.length,4);
  for(const id of ids){const v=get(id);assert.equal(v.length,2);assert.equal(v[0],v[1]);assert.match(v[0],/viewBox="0 0 48 32" aria-hidden="true" focusable="false"/);}
  assert.match(html,/\.small svg\{width:36px;height:24px/);
});
test('exact previously used spruce internals; no species inference',()=>{
  const orig=tree(prior)[2];
  assert.equal(rects(orig).length,22);
  for(const id of ids){const g=tree(get(id)[0]);assert.equal(g[2],orig);assert.equal(g[1],id==='protected-area'?'translate(13 4) scale(.72)':'translate(26 8) scale(.66)');}
  assert.match(html,/Händelseträdet är generiskt, inte uppgift om trädslag/);
});
test('only square cells, valid enclosing geometry and no overlap',()=>{
  for(const id of ids){
    const svg=get(id)[0],g=tree(svg),outside=svg.replace(g[0],'');
    const [tx,ty,scale]=g[1].match(/translate\(([\d.]+) ([\d.]+)\) scale\(([\d.]+)\)/).slice(1).map(Number);
    const local=rects(outside);assert.equal(local.length,id==='protected-area'?32:133);
    const all=[...local,...rects(g[2]).map(([x,y,w,h,c])=>[tx+x*scale,ty+y*scale,w*scale,h*scale,c])];
    assert.equal(all.length,(svg.match(/<rect /g)||[]).length);
    for(let i=0;i<all.length;i++){const [x,y,w,h]=all[i];assert.ok(w>0&&w===h&&x>=0&&y>=0&&x+w<=48&&y+h<=32);for(const [a,b,u,v] of all.slice(i+1))assert.ok(x+w<=a||a+u<=x||y+h<=b||b+v<=y,'cell overlap');}
  }
});
test('protected perimeter segments and neutral paper document, no extra shapes',()=>{
  const A=rects(get(ids[0])[0].replace(tree(get(ids[0])[0])[0],''));
  assert.ok(A.every(([x,y,w,h,c])=>c==='#355c6c'&&w===2&&h===2&&(x<=8||x>=36||y===2||y===28)));
  for(const [x,y] of [[10,2],[34,2],[10,28],[34,28],[6,12],[38,12]])assert.ok(A.some(r=>r[0]===x&&r[1]===y));
  const D=rects(get(ids[1])[0].replace(tree(get(ids[1])[0])[0],''));
  assert.ok(D.every(([x,y,w,h,c])=>x>=3&&x<=23&&y>=3&&y<=27&&w===2&&h===2&&['#355c6c','#b5c6c3','#e5e9e3'].includes(c)));
  assert.ok(!D.some(r=>r[0]===23&&r[1]===3),'folded corner unfilled');
  for(const svg of icons)assert.doesNotMatch(svg,/<(?:path|polygon|circle|text|image|use|foreignObject)\b/i);
});
test('semantic caveats stay visible, no external content or production integration',()=>{
  for(const s of ['Skyddat naturområde','Myndighetsärende','Inte bevis på avverkningsförbud.','Inte beslut, godkännande, tillstånd eller utförd åtgärd.','Inga verkliga områden eller ärenden.','Befintliga symboler, källstatus och produktion är oförändrade.'])assert.ok(html.includes(s),s);
  assert.match(html,/default-src 'none'/);
  assert.doesNotMatch(html,/<script\b|<iframe\b|<(?:img|link)\b|\b(?:src|href)\s*=|url\(/i);
});
