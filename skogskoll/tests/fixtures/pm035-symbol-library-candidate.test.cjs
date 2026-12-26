const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const here = __dirname;
const board = fs.readFileSync(path.join(here,'pm035-symbol-library-candidate.html'),'utf8');
const previous = fs.readFileSync(path.join(here,'pm035-feed-symbols-candidate.html'),'utf8');
const svgs = v => [...v.matchAll(/<svg\b[^>]*>[\s\S]*?<\/svg>/g)].map(m=>m[0]);
const candidates = ['satellite','birch','mixed','consultation','prescribed-fire'];
const get = id=>svgs(board).filter(s=>s.includes('data-icon="'+id+'"'));
test('five new and two existing labelled cards',()=>{
  assert.deepEqual([...board.matchAll(/data-card="([^"]+)"/g)].map(m=>m[1]),['planned','completed',...candidates]);
  for(const name of ['Avverkningsanmälan','Utförd avverkning','Satellitobservation','Björk','Blandskog','Samråd','Naturvårdsbränning']) assert.ok(board.includes('<h2>'+name+'</h2>'));
});
test('existing event artwork exact and twice displayed',()=>{
  for(const id of ['planned','completed']){
    const needle='data-event-icon="'+id+'"';
    const original=svgs(previous).find(s=>s.includes(needle));
    assert.ok(original);
    assert.deepEqual(svgs(board).filter(s=>s.includes(needle)),[original,original]);
  }
});
test('identical large/mobile candidates, square cells and accessible visible labels',()=>{
  for(const id of candidates){
    const matches=get(id); assert.equal(matches.length,2);assert.equal(matches[0],matches[1]);
    assert.match(matches[0],/aria-hidden="true" focusable="false"/);
    const cells=[...matches[0].matchAll(/<rect x="([^"]+)" y="([^"]+)" width="([^"]+)" height="([^"]+)" fill="(#[0-9a-f]{6})"\/>/g)];
    assert.ok(cells.length>20);
    assert.equal(cells.length,(matches[0].match(/<rect /g)||[]).length);
    for(const c of cells){assert.equal(c[3],c[4]);assert.ok(Number(c[3])>0);assert.ok(Number(c[1])>=0&&Number(c[2])>=0);}
  }
});
test('birch geometry reused exactly in mixed forest and spruce from previous fixture',()=>{
  const birch=get('birch')[0].replace(/^<svg[^>]*>/,'').replace(/<\/svg>$/,'');
  const spruce=svgs(previous).find(s=>s.includes('class="feed-symbol"')&&s.includes('viewBox="0 0 29 34"')).replace(/^<svg[^>]*>/,'').replace(/<\/svg>$/,'');
  assert.ok(get('mixed')[0].includes('<g>'+spruce+'</g><g transform="translate(29 0)">'+birch+'</g>'));
  for(const id of ['satellite','consultation','prescribed-fire'])assert.ok(get(id)[0].includes(spruce));
});
test('status caveats are visible, no claims of real records',()=>{
  for(const label of ['Möjlig förändring; inte bekräftad avverkning.','Registrerat samråd, inte tillstånd eller utförd åtgärd.','inte en aktiv skogsbrand eller utförandebevis.','Trädslag endast när uppgiften är kvalificerad.','Inga verkliga händelser','Kandidaterna är inte produktionsgodkända'])assert.ok(board.includes(label));
});
test('offline static document without external fetch or script',()=>{
  assert.match(board,/default-src 'none'/);
  assert.doesNotMatch(board,/<script\b|<iframe\b|<(?:img|link)\b|\b(?:src|href)\s*=|url\(/i);
  assert.match(board,/\.mobile svg\{display:block;width:36px;height:24px\}/);
});
