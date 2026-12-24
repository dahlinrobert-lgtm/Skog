'use strict';
// Deterministic, static entry page and desktop adaptation of the synthetic customer shell.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const pins=Object.freeze({
 'pm035-shell-candidate.html':'1e6509eec7dc29ce67db4b9822e0f4b4a2698f49c953d16562660f4661912728',
 'pm035-shell-candidate.css':'bf6ee2d5db3298b3e9c1a679fb6d2e23495bc269709141faa3953bceb432f956',
 'ui.mjs':'ee3fef9c23bd32f4262d09b87efe6be7175eb53ce75b9d2ae2690957cd876204',
 'workspace.mjs':'8b670ddc101b783d267a6d23c85d52ac8ac7b965bc1ee9eecc45f013d537b173',
 'journey.css':'3a8f2303f3352f98bb999a9e1057399f6d8e21a98b3a59f402d4329564b0ff8d'
});
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
function replaceOne(s,old,next){assert.equal(s.split(old).length,2,'exact seam');return s.replace(old,next);}
const extension=`
/* Scoped desktop adaptation and entry page; no new resources or runtime. */
.pm035-web .pm035-return{display:inline-flex;align-items:center;min-height:44px;color:var(--skog-green);font-weight:500}
.pm035-web .pm035-return:focus-visible,.pm035-entry a:focus-visible{outline:3px solid var(--skog-focus);outline-offset:3px}
@media(min-width:64rem){
 .pm035-web header{padding:16px max(24px,calc((100% - 88rem)/2))}
 .pm035-web main{max-width:92rem;padding:24px}
 .pm035-web #workspace:not([hidden]){grid-template-columns:16rem minmax(0,1fr);grid-template-rows:auto auto auto 1fr;gap:16px}
 .pm035-web .pm035-primary button{font-size:1rem}
 .pm035-web #results,.pm035-web #watch,.pm035-web #inbox-panel{padding:24px}
 .pm035-web .pm035-photo-reserve{min-height:9rem;aspect-ratio:auto}
}
@media(min-width:80rem){
 .pm035-web #workspace:has(.pm035-primary [data-view="overview"][aria-current="page"]) .result-grid{grid-template-columns:minmax(0,1.35fr) minmax(0,1fr)}
 .pm035-web #workspace:has(.pm035-primary [data-view="overview"][aria-current="page"]) #history-panel{grid-column:1/-1}
 .pm035-web #map-grid{min-height:16rem}
}
.pm035-entry{margin:0;color:var(--skog-ink);background:var(--skog-paper);font:var(--skog-weight-body) var(--skog-size-body)/var(--skog-leading-body) var(--skog-font)}
.pm035-entry *{box-sizing:border-box}
.pm035-entry main{max-width:68rem;margin:auto;padding:clamp(20px,5vw,56px)}
.pm035-entry .entry-brand{display:flex;align-items:center;gap:16px;margin-bottom:32px}
.pm035-entry .entry-brand svg{width:64px;height:64px;flex:none}
.pm035-entry h1{font-size:var(--skog-size-heading);line-height:var(--skog-leading-heading);font-weight:500;margin:0}
.pm035-entry h2{font-weight:500;font-size:1.35rem;margin:0 0 16px}
.pm035-entry h3{font-weight:500;font-size:1.2rem;margin:0}
.pm035-entry p{margin:8px 0 16px}
.pm035-entry .entry-intro{max-width:44rem;color:var(--skog-muted);margin-bottom:32px}
.pm035-entry .entry-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}
.pm035-entry .entry-group{min-width:0}
.pm035-entry .entry-card{display:flex;flex-direction:column;align-items:start;gap:4px;padding:24px;background:var(--skog-surface);border:1px solid var(--skog-line);border-radius:var(--skog-radius-card);margin-bottom:12px;min-height:12rem}
.pm035-entry .entry-card p{flex:1}
.pm035-entry .entry-card a,.pm035-entry .entry-card button{display:inline-flex;align-items:center;justify-content:center;min-height:44px;max-width:100%;padding:10px 16px;border:1px solid var(--skog-green);border-radius:var(--skog-radius-control);font:inherit;text-decoration:none;overflow-wrap:anywhere}
.pm035-entry .entry-card a{background:var(--skog-green);color:var(--skog-surface)}
.pm035-entry .entry-card button:disabled{background:var(--skog-paper);color:var(--skog-muted);border-color:var(--skog-line);cursor:default}
@media(max-width:40rem){.pm035-entry .entry-grid{grid-template-columns:minmax(0,1fr)}.pm035-entry .entry-card{min-height:0}}
`;
function build(files){
 assert.deepEqual(Object.keys(files).sort(),Object.keys(pins).sort());
 for(const [name,digest] of Object.entries(pins))assert.equal(hash(files[name]),digest,'source pin '+name);
 const app=files['pm035-shell-candidate.html'].toString('utf8');
 const style=files['pm035-shell-candidate.css'].toString('utf8');
 const tokenBlock=style.slice(0,style.indexOf('/* Separate synthetic journey only.'));
 assert.equal((tokenBlock.match(/--skog-[\w-]+:/g)||[]).length,36);
 const logo=app.match(/<svg xmlns="http:\/\/www\.w3\.org\/2000\/svg"[\s\S]*?<\/svg>/)[0];
 let web=replaceOne(app,'<title>Skogssikt – syntetisk kundresa, grafiskt prov</title>','<title>Skogssikt – webbprototyp</title>');
 web=replaceOne(web,'<link rel="stylesheet" href="./pm035-shell-candidate.css">','<link rel="stylesheet" href="./pm035-shell-candidate.css">\n<link rel="stylesheet" href="./pm035-web-entry.css">');
 web=replaceOne(web,'<body>','<body class="pm035-web">');
 web=replaceOne(web,'<p>Syntetisk testmiljö · inga riktiga konton, foton eller kartdata</p></header>','<p>Webbprototyp · Syntetisk testmiljö · inga riktiga konton, foton eller kartdata</p><a class="pm035-return" href="./pm035-entry.html">Till ingångssidan</a></header>');
 const entry=`<!doctype html>
<html lang="sv">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'none'; style-src 'self'; connect-src 'none'; img-src 'none'; font-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; worker-src 'none'">
<title>Skogssikt – välj version</title>
<link rel="stylesheet" href="./pm035-web-entry.css">
</head>
<body class="pm035-entry">
<main>
<header class="entry-brand">${logo}<h1>Skogssikt</h1></header>
<p class="entry-intro">Välj app eller webb. Prototyperna använder endast syntetiska testdata. Skarpa versioner öppnas först efter separat lanseringsbeslut.</p>
<div class="entry-grid">
<section class="entry-group" aria-labelledby="entry-app"><h2 id="entry-app">App</h2>
<article class="entry-card"><h3>App-prototyp</h3><p>Mobilanpassad kundresa med fyra huvudvyer.</p><a href="./pm035-shell-candidate.html">Öppna app-prototyp</a></article>
<article class="entry-card"><h3>Skarp app</h3><p>Inte lanserad.</p><button type="button" disabled>Skarp app – inte tillgänglig</button></article></section>
<section class="entry-group" aria-labelledby="entry-web"><h2 id="entry-web">Webb</h2>
<article class="entry-card"><h3>Webb-prototyp</h3><p>Samma kundresa, med bredare arbetsyta för karta och flöde.</p><a href="./pm035-web-candidate.html">Öppna webb-prototyp</a></article>
<article class="entry-card"><h3>Skarp webb</h3><p>Inte lanserad.</p><button type="button" disabled>Skarp webb – inte tillgänglig</button></article></section>
</div>
</main>
</body></html>
`;
 return {'pm035-entry.html':entry,'pm035-web-candidate.html':web,'pm035-web-entry.css':tokenBlock+extension};
}
function loadSources(dir=path.resolve(__dirname,'../browser/customer-journey')){
 return Object.fromEntries(Object.keys(pins).map(name=>[name,fs.readFileSync(path.join(dir,name))]));
}
module.exports={pins,build,loadSources};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--check'){console.error('HOLD: --check only. No browser, output writes or network.');process.exitCode=2;}
 else{try{const dir=path.resolve(__dirname,'../browser/customer-journey');for(const [name,body] of Object.entries(build(loadSources(dir))))assert.equal(fs.readFileSync(path.join(dir,name),'utf8'),body);console.log('PASS exact entry/web candidate; no browser.');}catch{console.error('HOLD: source or candidate mismatch.');process.exitCode=2;}}
}
