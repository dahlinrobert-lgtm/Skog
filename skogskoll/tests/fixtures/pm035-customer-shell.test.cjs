'use strict';
const {test}=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process');
const b=require('./pm035-customer-shell.cjs'),sources=b.loadSources(),dir=path.resolve(__dirname,'../browser/customer-journey');
const html=fs.readFileSync(path.join(dir,b.OUTPUT_HTML),'utf8'),css=fs.readFileSync(path.join(dir,b.OUTPUT_CSS),'utf8');
const orig=sources['index.html'].toString('utf8');
const ids=s=>[...s.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]).sort();
const views=s=>[...s.matchAll(/data-view="([^"]+)"/g)].map(m=>m[1]);
const nav=(s,name)=>s.match(new RegExp('<nav class="'+name+'"[\\s\\S]*?<\\/nav>'))[0];
test('six exact source pins, deterministic outputs and one-byte drift refusal',()=>{
 a.deepEqual(b.build(sources),{html,css});a.deepEqual(b.build(sources),b.build(sources));
 for(const name of Object.keys(sources)){const x=Buffer.from(sources[name]);x[0]^=1;a.throws(()=>b.build({...sources,[name]:x}),/source pin/);}
 a.throws(()=>b.build({...sources,extra:Buffer.from('x')}),/pinned sources/);
});
test('all original DOM IDs unique and unchanged; original UI module and CSP unchanged',()=>{
 a.deepEqual(ids(html),ids(orig));a.equal(new Set(ids(html)).size,ids(html).length);
 const csp=s=>s.match(/<meta http-equiv="Content-Security-Policy"[^>]+>/)[0];
 a.equal(csp(html),csp(orig));a.match(csp(html),/connect-src 'none'/);a.match(csp(html),/img-src 'none'/);a.match(csp(html),/font-src 'none'/);
 a.equal((html.match(/<script type="module" src="\.\/ui\.mjs"><\/script>/g)||[]).length,1);
 a.equal((html.match(/<script/g)||[]).length,1);
});
test('exact four primary destinations and both secondary; no invented search route',()=>{
 a.deepEqual(views(nav(html,'pm035-primary')),['overview','feed','watch','map']);
 a.deepEqual(views(nav(html,'pm035-secondary')),['history','inbox']);
 a.deepEqual(views(html).sort(),views(orig).sort());a.equal(new Set(views(html)).size,6);
 a.match(html,/Sök testfastighet under Min bevakning/);
});
test('all original action control IDs and initial hidden panel states remain',()=>{
 for(const id of ['login-a','login-b','logout','property-search','property-confirm','add','rename','disable','remove','revoke','inbox-next','active-area','day'])a.ok(ids(html).includes(id));
 for(const id of ['workspace','results','map-panel','history-panel','inbox-panel','detail','property-preview'])a.match(html,new RegExp('id="'+id+'" hidden'));
 a.match(html,/id="property-confirm" disabled/);
});
test('logo exact approved 22-square geometry and proportions, decorative SVG with no new ID',()=>{
 const source=sources['pm035-pixel-tree-reference.svg'].toString('utf8');
 const rects=s=>[...s.matchAll(/<rect[^>]*\/>/g)].map(m=>m[0]);a.deepEqual(rects(html),rects(source));a.equal(rects(html).length,23);
 a.match(html,/viewBox="0 0 216 216" preserveAspectRatio="xMidYMid meet" aria-hidden="true"/);
});
test('exact 36 design tokens; responsive four columns and 64rem sidebar candidate, no hidden override',()=>{
 const tokens=s=>s.match(/:root\s*\{[^}]+\}/)[0];a.equal(tokens(css),tokens(sources['pm035-design-system.css'].toString('utf8')));a.equal((tokens(css).match(/--skog-/g)||[]).length,36);
 a.match(css,/grid-template-columns:repeat\(4,minmax\(0,1fr\)\)/);a.match(css,/@media\(min-width:64rem\)/);a.match(css,/\[hidden\]\{display:none!important\}/);
 a.match(css,/#workspace:has\(\.pm035-primary \[data-view="overview"\]\[aria-current="page"\]\) \.pm035-photo-reserve\{display:grid\}/);a.match(html,/Naturfoto reserverat för separat privat bildprov/);
});
test('no active external URL, image/font asset, form or new network script; inherited source styles only',()=>{
 a.doesNotMatch(html,/<(?:script|link|img|iframe)[^>]*(?:src|href)=["'](?:https?:|\/\/|data:)/i);a.doesNotMatch(html,/<img\b|<form\b/);a.doesNotMatch(css,/@import|@font-face|url\(/i);a.match(html,/href="\.\/journey.css"/);a.match(html,/href="\.\/pm035-shell-candidate.css"/);
});
test('CLI only exact source check; no launch/writes',()=>{
 const p=path.join(__dirname,'pm035-customer-shell.cjs');
 a.equal(cp.spawnSync(process.execPath,[p,'--check']).status,0);
 for(const arg of ['--run','--build','--publish'])a.equal(cp.spawnSync(process.execPath,[p,arg]).status,2);
});
