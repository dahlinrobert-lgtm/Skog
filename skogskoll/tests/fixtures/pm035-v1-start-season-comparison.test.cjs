'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const a=require('./pm035-v1-start-season-comparison.cjs'),season=require('./pm035-v1-season-board.cjs');
const input=a.load(),base=input.base['pm035-brand-start-candidate.html'].toString(),dir=path.join(__dirname,'../browser/customer-journey');
const html=fs.readFileSync(path.join(dir,'pm035-start-season-comparison-b.html'),'utf8'),css=fs.readFileSync(path.join(dir,'pm035-start-season-comparison-b.css'),'utf8');
test('six exact baseline pins and four exact artwork pins reject drift, extra and missing',()=>{
 assert.doesNotThrow(()=>a.verify(input));
 for(const set of ['base','art'])for(const name of Object.keys(input[set])){
  const copy={...input[set]};delete copy[name];assert.throws(()=>a.verify({...input,[set]:copy}));
  assert.throws(()=>a.verify({...input,[set]:{...input[set],[name]:Buffer.concat([input[set][name],Buffer.from('x')])}}));
 }
 assert.throws(()=>a.verify({...input,base:{...input.base,extra:Buffer.from('x')}}));
 assert.throws(()=>a.verify({...input,art:{...input.art,extra:Buffer.from('x')}}));
});
test('B differs from exact A only in link and one figure after existing event list',()=>{
 assert.equal(html,a.candidate(input));assert.equal(css,a.css);
 assert.equal(html.replace('\n<link rel="stylesheet" href="./pm035-start-season-comparison-b.css">','').replace(a.figure(),''),base);
 assert.equal(html.split(a.figure()).length,2);
 assert.ok(html.includes('<ul id="events"></ul>'+a.figure()+'</div><div id="history-panel"'));
});
test('A and B preserve all IDs, scripts, CSP, existing photo reserve and primary nav',()=>{
 for(const r of [/\bid="[^"]+"/g,/<script[^>]*><\/script>/g,/<meta http-equiv="Content-Security-Policy"[^>]+>/g,/<nav class="pm035-primary"[\s\S]*?<\/nav>/g,/<div class="pm035-photo-reserve"[\s\S]*?<\/div>/g])assert.deepEqual(html.match(r),base.match(r));
 const nav=html.match(/<nav class="pm035-primary"[\s\S]*?<\/nav>/)[0];
 assert.deepEqual([...nav.matchAll(/<button[^>]+>([^<]+)<\/button>/g)].map(m=>m[1]),['Start','Flöde','Min bevakning','Utforska']);
});
test('gate is default-hidden and tied to exact existing overview/empty/visible selectors',()=>{
 assert.ok(css.includes('.pm035-season-idle { display: none; }'));
 assert.ok(css.includes(a.scope+' { display: block;'));
 for(const required of ['#workspace:not([hidden])','[data-view="overview"][aria-current="page"]','#results:not([hidden])','> #status[data-status="empty"]','#event-panel:not([hidden])']) assert.ok(a.scope.includes(required));
 assert.equal((css.match(/display: block; margin:/g)||[]).length,1);
 assert.doesNotMatch(css,/@import|url\s*\(|https?:|!important/i);
 const ui=input.base['pm035-status-ui.mjs'].toString(),model=input.base['pm035-status-model.mjs'].toString();
 assert.ok(ui.includes('el("status").dataset.status=s.status'));
 assert.ok(ui.includes('b.setAttribute("aria-current","page")'));
 assert.ok(model.includes('if(!compared.eligible)return {status:"unavailable",feed:[]}'));
 assert.ok(model.includes('if(compared.baseline)return {status:"baseline",feed:[]}'));
 assert.ok(model.includes('return {status:feed.length?"ready":"empty",feed}'));
});
test('exhaustive synthetic gate only allows B with visible, empty overview',()=>{
 let allowed=0;
 const statuses=['empty','ready','unavailable','baseline','loading','denied','paused','status-unknown','choose-area','inbox','unknown',null,undefined];
 for(const variant of ['A','B','other'])for(const status of statuses)for(let mask=0;mask<16;mask++){
  const g={variant,status,workspaceVisible:!!(mask&1),overview:!!(mask&2),resultsVisible:!!(mask&4),eventVisible:!!(mask&8)};
  const wanted=variant==='B'&&status==='empty'&&mask===15;
  assert.equal(a.shouldShow(g),wanted);if(wanted)allowed++;
 }
 assert.equal(allowed,1);
 assert.equal(a.shouldShow({variant:'B',status:'empty',workspaceVisible:'true',overview:true,resultsVisible:true,eventVisible:true}),false);
});
test('decoration contains the exact winter pixel matrix, no artwork source changes',()=>{
 const f=a.figure(),rows=Array.from({length:season.H},()=>Array(season.W).fill(null));
 for(const [,xx,yy,ww,fill] of f.matchAll(/<rect x="(\d+)" y="(\d+)" width="(\d+)" height="1" fill="(#[0-9A-F]{6})"\/>/g)){
  const x=+xx,y=+yy,w=+ww;assert.ok(x+w<=season.W&&y<season.H&&w>0);
  for(let i=x;i<x+w;i++){assert.equal(rows[y][i],null);rows[y][i]=fill;}
 }
 assert.deepEqual(rows,season.scene('winter'));
 assert.match(f,/aria-hidden="true" focusable="false"/);assert.match(f,/Illustration – inte aktuellt naturläge/);
 assert.doesNotMatch(f,/<script|<image|<a\b|\bhref=|<animate|\bonload=/i);
});
test('preview core intro/status/map/feed remains byte-identical between A and B',()=>{
 for(const w of [320,390])for(const status of ['empty','ready','unavailable']){
  const svg=a.preview(input,w,status);for(const core of ['intro','status','map','feed']){
   const parts=[...svg.matchAll(new RegExp('<g data-core="'+core+'">[\\s\\S]*?<\\/g>','g'))].map(m=>m[0]);
   assert.equal(parts.length,2);assert.equal(parts[0],parts[1]);
  }
  assert.equal((svg.match(/data-decoration="winter"/g)||[]).length,status==='empty'?1:0);
  assert.match(svg,/Syntetisk skiss – inte en webbläsarrendering/);
 }
});
test('ready/unavailable preview has equal history and navigation positions; quiet B adds illustration only below feed',()=>{
 for(const w of [320,390])for(const status of ['empty','ready','unavailable']){
  const svg=a.preview(input,w,status);
  const history=[...svg.matchAll(/<g data-core="history">\s*<rect x="12" y="(\d+)"/g)].map(m=>+m[1]);
  const nav=[...svg.matchAll(/<g data-core="nav">\s*<rect x="8" y="(\d+)"/g)].map(m=>+m[1]);
  assert.equal(history.length,2);assert.equal(nav.length,2);
  assert.equal(history[1]-history[0],status==='empty'?153:0);
  assert.equal(nav[1]-nav[0],status==='empty'?153:0);
 }
});
test('preview is bounded and checked-in quiet comparison exact',()=>{
 assert.equal(fs.readFileSync(path.join(__dirname,'pm035-v1-start-season-comparison-preview.svg'),'utf8'),a.preview(input,390,'empty'));
 for(const w of [0,319,391,720])assert.throws(()=>a.preview(input,w,'empty'));
 for(const s of ['baseline','unknown','live'])assert.throws(()=>a.preview(input,390,s));
});
