'use strict';
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { test } = require('node:test');
const vm = require('node:vm');
const base = fs.readFileSync(path.join(__dirname,'pm035-integrated-layout.html'),'utf8');
const candidate = fs.readFileSync(path.join(__dirname,'pm035-feed-symbols-candidate.html'),'utf8');
const strip = s => s.replace(/<!-- FEED-SYMBOLS-([abc]) -->[\s\S]*?<!-- \/FEED-SYMBOLS-\1 -->/g,'').replace(/<!-- FEED-SYMBOLS-LEGEND -->[\s\S]*?<!-- \/FEED-SYMBOLS-LEGEND -->/g,'').replace(/\n\/\* FEED-SYMBOLS-STYLE \*\/[\s\S]*?\/\* \/FEED-SYMBOLS-STYLE \*\/\n/,'').replace('<title>Skogssikt – PM-035 flödessymbolprov</title>','<title>Skogssikt – PM-035 integrerat fyrvyprov</title>');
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
    assert.ok([...card.matchAll(/<rect [^>]+>/g)].every(m=>m[0].includes('width="3" height="3"')));
    assert.equal([...card.matchAll(/<svg [^>]+>/g)].length,2);
    assert.ok([...card.matchAll(/<svg [^>]+>/g)].every(m=>m[0].includes('aria-hidden="true" focusable="false"')));
  }
});
test('legend has explicit nonoverlapping thresholds and fail-closed unknown semantics',()=>{
  for(const s of ['Över 0 till och med 5 ha','Över 5 till och med 10 ha','Över 10 till och med 20 ha','Över 20 ha','Saknat eller ej kvalificerat underlag: ingen träd-/arealsymbol','texten ”Okänt”'])assert.ok(candidate.includes(s));
});

test('pine has a fully brown continuous stem, three branch cells and three green tips in all uses',()=>{
  const expected = [[13,1,'#895b3e'],[5,5,'#527d49'],[9,5,'#895b3e'],[13,5,'#895b3e'],[17,5,'#895b3e'],[21,5,'#527d49'],[13,9,'#895b3e'],[5,13,'#527d49'],[9,13,'#895b3e'],[13,13,'#895b3e'],[13,17,'#895b3e'],[13,21,'#895b3e'],[13,25,'#895b3e'],[13,29,'#895b3e']];
  const pineCells = [...candidate.matchAll(/<svg class="feed-symbol(?: tree-pair)?"[^>]*>([\s\S]*?)<\/svg>/g)].map(m=>m[1]).filter(s=>s.includes('#895b3e')).map(s=>s.includes('translate(30 0)')?s.split('<g transform="translate(30 0)">')[1]:s);
  assert.equal(pineCells.length,3);
  for(const s of pineCells){
    const cells=[...s.matchAll(/<rect x="(\d+)" y="(\d+)" width="3" height="3" fill="([^"]+)"\/>/g)].map(m=>[Number(m[1]),Number(m[2]),m[3]]);
    assert.deepEqual(cells,expected);
    assert.equal(cells.filter(([x,,color])=>x===13&&color==='#895b3e').length,8);
    assert.equal(cells.filter(([x,,color])=>x!==13&&color==='#895b3e').length,3);
    assert.equal(cells.filter(([,,color])=>color==='#527d49').length,3);
  }
  assert.ok(candidate.includes('genomgående brun stam och tre glesa grenar'));
});
