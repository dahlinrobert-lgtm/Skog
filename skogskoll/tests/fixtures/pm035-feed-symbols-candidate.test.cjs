'use strict';
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { test } = require('node:test');
const vm = require('node:vm');
const base = fs.readFileSync(path.join(__dirname,'pm035-integrated-layout.html'),'utf8');
const candidate = fs.readFileSync(path.join(__dirname,'pm035-feed-symbols-candidate.html'),'utf8');
const strip = s => s.replace(/<!-- FEED-EVENT-ICON-(planned|completed) -->[\s\S]*?<!-- \/FEED-EVENT-ICON-\1 -->/g,'').replace(/<!-- FEED-SYMBOLS-([abc]) -->[\s\S]*?<!-- \/FEED-SYMBOLS-\1 -->/g,'').replace(/<!-- FEED-SYMBOLS-LEGEND -->[\s\S]*?<!-- \/FEED-SYMBOLS-LEGEND -->/g,'').replace(/\n\/\* FEED-SYMBOLS-STYLE \*\/[\s\S]*?\/\* \/FEED-SYMBOLS-STYLE \*\/\n/,'').replace('<title>Skogssikt – PM-035 flödessymbolprov</title>','<title>Skogssikt – PM-035 integrerat fyrvyprov</title>');
test('candidate consists solely of marked card decorations, legend, style and title',()=>assert.equal(strip(candidate),base));
test('existing navigation, filter, logo and journey script is unchanged and parses',()=>{
  const scripts=s=>[...s.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
  assert.ok(scripts(base).length>0); assert.deepEqual(scripts(candidate),scripts(base));
  scripts(candidate).forEach(s=>new vm.Script(s));
});
test('Start and Flow use identical synthetic metadata per area',()=>{
  for(const [id,count,type,ha,label,dots] of [['a',2,'spruce','1.0','100 % gran',1],['b',2,'mixed','7.0','50 % gran / 50 % tall',2],['c',1,'pine','14.0','100 % tall',3]]){
    const cards=[...candidate.matchAll(new RegExp('<!-- FEED-SYMBOLS-'+id+' -->([\\s\\S]*?)<!-- /FEED-SYMBOLS-'+id+' -->','g'))].map(m=>m[1]);
    assert.equal(cards.length,count); assert.equal(new Set(cards).size,1);
    const card=cards[0]; assert.ok(card.includes('Fiktiva exempelvärden')); assert.ok(card.includes('data-species="'+type+'"'));assert.ok(card.includes(label));
    assert.ok(card.includes('data-area-ha="'+ha+'" data-area-dots="'+dots+'"'));assert.ok(card.includes(ha.replace('.',',')+' ha'));
    assert.equal([...card.matchAll(/<circle /g)].length,dots);
    assert.ok([...card.matchAll(/<rect [^>]+>/g)].every(m=>(m[0].includes('width="3" height="3"')||m[0].includes('width="1.65" height="1.65"'))));
    assert.equal([...card.matchAll(/<svg [^>]+>/g)].length,2);
    assert.ok([...card.matchAll(/<svg [^>]+>/g)].every(m=>m[0].includes('aria-hidden="true" focusable="false"')));
  }
});
test('legend has explicit nonoverlapping thresholds and fail-closed unknown semantics',()=>{
  for(const s of ['Över 0 till och med 5 ha','Över 5 till och med 10 ha','Över 10 till och med 20 ha','Över 20 ha','Saknat eller ej kvalificerat underlag: ingen träd-/arealsymbol','texten ”Okänt”'])assert.ok(candidate.includes(s));
});

test('detailed pine is identical in all three placements, 73 fine square cells and brown trunk',()=>{
  const trees=[...candidate.matchAll(/<svg class="feed-symbol(?: tree-pair)?"[^>]*>([\s\S]*?)<\/svg>/g)].map(m=>m[1]).filter(s=>s.includes('width="1.65"')).map(s=>s.includes('translate(30 0)')?s.split('<g transform="translate(30 0)">')[1]:s.replace(/<\/g>/g,''));
  assert.equal(trees.length,3); assert.equal(new Set(trees.map(s=>s.replace(/<\/g>/g,''))).size,1);
  for(const s of trees){const cells=[...s.matchAll(/<rect x="([^"]+)" y="([^"]+)" width="1.65" height="1.65" fill="([^"]+)"\/>/g)].map(m=>[Number(m[1]),Number(m[2]),m[3]]);assert.equal(cells.length,73);assert.equal(new Set(cells.map(([x,y])=>x+','+y)).size,73);for(let y=3;y<=15;y++){assert.ok(cells.some(([x,yy,c])=>x===13.65&&yy===0.5+2*y&&c==='#895b3e'));assert.ok(cells.some(([x,yy,c])=>x===15.55&&yy===0.5+2*y&&c==='#a4744f'));}}
});
test('planned and completed pine event icons are restricted to matching synthetic event titles',()=>{
  const tags=[...candidate.matchAll(/<b><!-- FEED-EVENT-ICON-(planned|completed) -->(<svg[^>]*>[\s\S]*?<\/svg>)<!-- \/FEED-EVENT-ICON-\1 -->([^<]+)<\/b>/g)];assert.equal(tags.length,3);
  assert.equal(tags.filter(m=>m[1]==='planned'&&m[3]==='Ny avverkningsanmälan').length,2);
  assert.equal(tags.filter(m=>m[1]==='completed'&&m[3]==='Utförd avverkning – fiktivt exempel').length,1);
  assert.equal(new Set(tags.filter(m=>m[1]==='planned').map(m=>m[2])).size,1);
  for(const m of tags){assert.ok(m[2].includes('aria-hidden="true" focusable="false"'));assert.ok(m[2].includes('viewBox="0 0 48 32"'));assert.ok([...m[2].matchAll(/<rect [^>]+>/g)].every(r=>['1.65','0.8','1.8'].some(s=>r[0].includes('width="'+s+'" height="'+s+'"'))));}
  assert.ok(candidate.includes('En osäker satellitobservation får ingen av dessa symboler.'));
  assert.ok(candidate.includes('Tallen i händelseikonen är en symbol för ett träd, inte en uppgift om trädslag.'));
});
test('approved pine reused byte-identically as standing and felled event icon with detailed axe/stump',()=>{
  assert.ok(candidate.includes('.feed-symbol{width:24px;height:28px;flex:none;display:block}'));
  const solo=[...candidate.matchAll(/<svg class="feed-symbol" viewBox="([^"]+)"[^>]*>/g)];assert.equal(solo.length,3);assert.ok(solo.every(m=>m[1]==='0 0 29 34'));
  const pine=[...candidate.matchAll(/<svg class="feed-symbol" viewBox="0 0 29 34"[^>]*>([\s\S]*?)<\/svg>/g)].find(m=>m[1].includes('width="1.65"'))[1];assert.equal([...pine.matchAll(/<rect /g)].length,73);
  const standing=[...candidate.matchAll(/<g data-event-tree="standing" transform="translate\(11 1\) scale\(\.88\)">([\s\S]*?)<\/g><g data-axe="planned">([\s\S]*?)<\/g>/g)];
  const felled=[...candidate.matchAll(/<g data-event-tree="felled" transform="translate\(43 5\) rotate\(90\) scale\(\.9\)">([\s\S]*?)<\/g><g data-stump="completed">([\s\S]*?)<\/g>/g)];
  assert.equal(standing.length,2);assert.equal(felled.length,1);for(const m of [...standing,...felled])assert.equal(m[1],pine);
  assert.ok(standing.every(m=>[...m[2].matchAll(/<rect /g)].length===207&&m[2].includes('#b2bdb6')&&m[2].includes('#895b3e')));
  assert.equal(standing[0][2],standing[1][2]);
  const axe=[...standing[0][2].matchAll(/<rect x="([^"]+)" y="([^"]+)" width="0.8" height="0.8" fill="([^"]+)"\/>/g)].map(m=>[+m[1],+m[2],m[3]]);assert.equal(axe.length,207);assert.equal(new Set(axe.map(([x,y])=>x+','+y)).size,207);assert.ok(axe.some(([x,y,c])=>x===34&&y===7.2&&c==='#e0e6df'));assert.ok(axe.some(([x,y,c])=>x===42.8&&y===28.8&&c==='#895b3e'));assert.equal(Math.min(...axe.map(c=>c[1])),3.2);assert.equal(Math.max(...axe.map(c=>c[1])),28.8);assert.ok(axe.every(([x,y])=>x>=34&&x+.8<=48&&y>=0&&y+.8<=32));assert.equal([...felled[0][2].matchAll(/<rect /g)].length,14);
  assert.ok(candidate.includes('Stående tall med upprätt yxa betyder avverkningsanmälan – utförande ej verifierat.'));assert.ok(!candidate.includes('Bågsåg på hel liggande stock betyder'));
});
