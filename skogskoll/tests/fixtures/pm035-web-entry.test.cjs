'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {pins,build,loadSources}=require('./pm035-web-entry.cjs');
const dir=path.resolve(__dirname,'../browser/customer-journey');
const sources=loadSources(dir),out=build(sources),app=sources['pm035-shell-candidate.html'].toString(),entry=out['pm035-entry.html'],web=out['pm035-web-candidate.html'],css=out['pm035-web-entry.css'];
const attrs=(s,k)=>[...s.matchAll(new RegExp(' '+k+'="([^"]*)"','g'))].map(m=>m[1]);
const csp=s=>s.match(/http-equiv="Content-Security-Policy" content="([^"]+)"/)[1];
test('all outputs match deterministic pinned build',()=>{for(const [name,body] of Object.entries(out))assert.equal(fs.readFileSync(path.join(dir,name),'utf8'),body);});
test('all source mutations fail closed',()=>{for(const name of Object.keys(pins)){const changed={...sources,[name]:Buffer.concat([sources[name],Buffer.from('x')])};assert.throws(()=>build(changed),/source pin/);}assert.throws(()=>build({...sources,extra:Buffer.from('')}));});
test('four entries, two real relative prototype links, no sharp destinations',()=>{
 assert.deepEqual(attrs(entry,'href'),['./pm035-web-entry.css','./pm035-shell-candidate.html','./pm035-web-candidate.html']);
 assert.equal((entry.match(/<article class="entry-card">/g)||[]).length,4);
 assert.deepEqual([...entry.matchAll(/<button type="button" disabled>([^<]+)<\/button>/g)].map(m=>m[1]),['Skarp app – inte tillgänglig','Skarp webb – inte tillgänglig']);
 assert.equal(attrs(entry,'src').length,0);assert.doesNotMatch(entry,/<script\b|<form\b|<iframe\b|\son\w+=/i);
 for(const name of ['pm035-shell-candidate.html','pm035-web-candidate.html'])assert.ok(fs.statSync(path.join(dir,name)).isFile());
});
test('web only alters shell title, CSS, class and header; same customer UI and IDs',()=>{
 const restored=web.replace('<title>Skogssikt – webbprototyp</title>','<title>Skogssikt – syntetisk kundresa, grafiskt prov</title>').replace('\n<link rel="stylesheet" href="./pm035-web-entry.css">','').replace('<body class="pm035-web">','<body>').replace('Webbprototyp · Syntetisk','Syntetisk').replace('<a class="pm035-return" href="./pm035-entry.html">Till ingångssidan</a>','');
 assert.equal(restored,app);assert.deepEqual(attrs(web,'id'),attrs(app,'id'));assert.deepEqual(attrs(web,'data-view'),attrs(app,'data-view'));assert.deepEqual(attrs(web,'src'),['./ui.mjs']);
});
test('CSP stays closed; no extra remote or embedded resources',()=>{
 assert.equal(csp(web),csp(app));assert.equal(csp(entry),csp(app).replace("script-src 'self'","script-src 'none'"));
 for(const html of [entry,web]) {assert.doesNotMatch(html,/<img\b|<iframe\b|<object\b|<embed\b|\shref="(?:https?:|\/\/|data:)|\ssrc="(?:https?:|\/\/|data:)/i);}
 assert.doesNotMatch(css,/@import|@font-face|url\(/i);
});
test('same approved 22-cell square logo, matching design tokens',()=>{
 const svg=s=>s.match(/<svg [\s\S]*?<\/svg>/)[0];assert.equal(svg(entry),svg(app));assert.equal(svg(web),svg(app));
 assert.equal((svg(entry).match(/width="17\.5" height="17\.5"/g)||[]).length,22);
 const tokens=s=>s.match(/--skog-[\w-]+:[^;]+;/g);assert.deepEqual(tokens(css),tokens(sources['pm035-shell-candidate.css'].toString()));assert.equal(tokens(css).length,36);
});
test('responsive desktop allocation, mobile fallback and scope are explicit',()=>{
 assert.match(css,/@media\(min-width:64rem\)[\s\S]*?\.pm035-web #workspace:not\(\[hidden\]\)\{grid-template-columns:16rem minmax\(0,1fr\)/);
 assert.match(css,/@media\(min-width:80rem\)[\s\S]*?\.pm035-web #workspace:has\(\.pm035-primary \[data-view="overview"\]\[aria-current="page"\]\) \.result-grid\{grid-template-columns:minmax\(0,1\.35fr\) minmax\(0,1fr\)/);
 assert.match(css,/@media\(max-width:40rem\)\{\.pm035-entry \.entry-grid\{grid-template-columns:minmax\(0,1fr\)/);
 assert.match(css,/\.pm035-entry a:focus-visible/);assert.match(css,/min-height:44px/);
});
