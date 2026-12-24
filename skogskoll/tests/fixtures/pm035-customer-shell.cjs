'use strict';
// Source-only test shell. Existing synthetic UI/model and production pages are not modified.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const pins=Object.freeze({
 'index.html':'4080adefbf7a4c5c682945790259934c3f390aad61a85f460ac56e19f36539ee',
 'journey.css':'3a8f2303f3352f98bb999a9e1057399f6d8e21a98b3a59f402d4329564b0ff8d',
 'ui.mjs':'ee3fef9c23bd32f4262d09b87efe6be7175eb53ce75b9d2ae2690957cd876204',
 'workspace.mjs':'8b670ddc101b783d267a6d23c85d52ac8ac7b965bc1ee9eecc45f013d537b173',
 'pm035-design-system.css':'a8d184f3feb83a28770e4a6136b17577dd914691b40afe559bc02831611086ee',
 'pm035-pixel-tree-reference.svg':'dfb315d8701e25508451ab9cb1d01500c9d8cf06bfbf532d51875c6de525b59e'
});
const OUTPUT_HTML='pm035-shell-candidate.html',OUTPUT_CSS='pm035-shell-candidate.css';
const nav='<nav aria-label="Kundresa"><button data-view="watch">Bevakningar</button><button data-view="overview">Översikt</button><button data-view="map">Karta</button><button data-view="history">Historik</button><button data-view="feed">Flöde</button><button data-view="inbox">Aviseringar</button></nav>';
const primary='<nav class="pm035-primary" aria-label="Huvudvyer"><button data-view="overview">Start</button><button data-view="feed">Flöde</button><button data-view="watch">Min bevakning</button><button data-view="map">Utforska</button></nav>';
const secondary='<nav class="pm035-secondary" aria-label="Historik och aviseringar"><button data-view="history">Historik</button><button data-view="inbox">Aviseringar</button></nav>';
const overlay=`
/* Separate synthetic journey only. No imports, font files, external assets or production selectors. */
:root{color-scheme:light;font-family:var(--skog-font);background:var(--skog-paper);color:var(--skog-ink);scroll-padding-block:1rem 10rem}
body{margin:0;font:var(--skog-weight-body) var(--skog-size-body)/var(--skog-leading-body) var(--skog-font)}
[hidden]{display:none!important}
header{background:var(--skog-surface);color:var(--skog-ink);border-bottom:1px solid var(--skog-line);padding:12px max(16px,calc((100% - var(--skog-content-width))/2))}
.pm035-brand{display:flex;gap:12px;align-items:center}
.pm035-brand svg{width:44px;height:44px;flex:none;display:block}
header h1{font-size:1.375rem;font-weight:var(--skog-weight-heading);margin:0}
header p{font-size:var(--skog-size-small);color:var(--skog-muted);margin:8px 0 0}
main{max-width:var(--skog-content-width);padding:16px;margin:auto}
section{background:var(--skog-surface);border:1px solid var(--skog-line);border-radius:var(--skog-radius-card);padding:16px;margin-bottom:12px;min-width:0}
#workspace{padding:0;border:0;background:transparent;min-width:0}
h2,h3,strong{font-weight:var(--skog-weight-heading);line-height:var(--skog-leading-heading)}
h2{font-size:var(--skog-size-subheading);margin:0 0 12px}
h3{font-size:1rem}
button,input,select{font:inherit;min-height:var(--skog-target);min-width:0;max-width:100%;border:1px solid var(--skog-control);border-radius:var(--skog-radius-control);padding:8px 12px;overflow-wrap:anywhere}
button{color:var(--skog-green);background:var(--skog-surface);font-weight:var(--skog-weight-heading)}
button[aria-current="page"]{color:var(--skog-forest);background:var(--skog-selected);box-shadow:inset 0 -3px var(--skog-forest);font-weight:600}
button[aria-pressed="true"]{border:2px solid var(--skog-forest);background:var(--skog-selected);color:var(--skog-forest)}
button:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid var(--skog-focus);outline-offset:3px}
#add,#property-confirm,#login-a,#login-b{background:var(--skog-green);color:var(--skog-surface)}
#status{background:var(--skog-notice-bg);color:var(--skog-notice-ink);border-radius:var(--skog-radius-control)}
#status[data-status="unavailable"],#status[data-status="denied"]{background:var(--skog-uncertain-bg);color:var(--skog-uncertain-ink)}
#map-grid{background:var(--skog-reserve);border:1px dashed var(--skog-control);border-radius:var(--skog-radius-control)}
#property-preview{background:var(--skog-notice-bg);color:var(--skog-notice-ink)}
#detail,.property-search,.result-grid>div,#inbox-list li{border-color:var(--skog-line);border-radius:var(--skog-radius-card)}
.pm035-primary{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px;padding:8px;position:sticky;bottom:0;z-index:5;background:var(--skog-surface);border:1px solid var(--skog-line);border-radius:var(--skog-radius-card);margin:12px 0 0;align-items:stretch}
.pm035-primary button{width:100%;font-size:var(--skog-size-small);padding:8px 4px;line-height:1.25}
.pm035-primary button:focus-visible{outline-offset:-3px}
.pm035-secondary{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 12px}
.pm035-photo-reserve{display:none;background:var(--skog-reserve);color:var(--skog-reserve-ink);border-radius:var(--skog-radius-card);min-height:8rem;aspect-ratio:2 / 1;place-items:center;padding:16px;text-align:center;margin:0 0 16px}
#workspace:has(.pm035-primary [data-view="overview"][aria-current="page"]) .pm035-photo-reserve{display:grid}
.account{padding:8px 0;min-width:0}
#revoke{font-size:var(--skog-size-small)}
@media(min-width:64rem){
 #workspace:not([hidden]){display:grid;grid-template-columns:minmax(12rem,15rem) minmax(0,1fr);grid-template-areas:"account account" "primary content" "secondary content" "tools content";gap:12px;align-items:start}
 .account{grid-area:account;margin:0}
 .pm035-primary{grid-area:primary;position:static;grid-template-columns:1fr;margin:0}
 .pm035-primary button{text-align:left;padding:10px 12px}
 .pm035-secondary{grid-area:secondary;margin:0}
 #watch,#results,#inbox-panel{grid-area:content;margin:0}
 #revoke{grid-area:tools}
}
`;
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
function replaceOne(s,old,next){assert.equal(s.split(old).length,2,'exact seam');return s.replace(old,next);}
function build(files){
 assert.deepEqual(Object.keys(files).sort(),Object.keys(pins).sort(),'pinned sources');
 for(const [name,sha] of Object.entries(pins))assert(Buffer.isBuffer(files[name])&&hash(files[name])===sha,'source pin '+name);
 let html=files['index.html'].toString('utf8');
 const logo=files['pm035-pixel-tree-reference.svg'].toString('utf8').trim().replace('role="img" aria-labelledby="title"','aria-hidden="true"').replace(/\s*<title id="title">[^<]+<\/title>/,'');
 const tokenBlock=files['pm035-design-system.css'].toString('utf8').match(/:root\s*\{[^}]+\}/)[0];
 html=replaceOne(html,'<title>Skogssikt – syntetisk kundresa</title>','<title>Skogssikt – syntetisk kundresa, grafiskt prov</title>');
 html=replaceOne(html,'<link rel="stylesheet" href="./journey.css">','<link rel="stylesheet" href="./journey.css">\n<link rel="stylesheet" href="./'+OUTPUT_CSS+'">');
 html=replaceOne(html,'<header><h1>Skogssikt</h1><p>Syntetisk testmiljö · inga riktiga konton eller kartdata</p></header>','<header><div class="pm035-brand">'+logo+'<h1>Skogssikt</h1></div><p>Syntetisk testmiljö · inga riktiga konton, foton eller kartdata</p></header>');
 html=replaceOne(html,nav,secondary);
 html=replaceOne(html,'<section id="results" hidden><label','<section id="results" hidden><div class="pm035-photo-reserve">Naturfoto reserverat för separat privat bildprov</div><label');
 html=replaceOne(html,'Skiss av syntetiska punkter, inte en geografisk karta.','Skiss av syntetiska punkter, inte en geografisk karta. Sök testfastighet under Min bevakning.');
 html=replaceOne(html,'<button id="revoke">Simulera återkallad rättighet</button>','<button id="revoke">Simulera återkallad rättighet</button>\n'+primary);
 return {html,css:tokenBlock+overlay};
}
function loadSources(){
 const journey=path.resolve(__dirname,'../browser/customer-journey');
 return Object.fromEntries(Object.keys(pins).map(name=>[name,fs.readFileSync(path.join(name.startsWith('pm035-')?__dirname:journey,name))]));
}
module.exports={pins,build,loadSources,OUTPUT_HTML,OUTPUT_CSS};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--check'){console.error('HOLD: --check only. No browser, output writes or network.');process.exitCode=2;}
 else{try{const result=build(loadSources()),dir=path.resolve(__dirname,'../browser/customer-journey');assert.equal(fs.readFileSync(path.join(dir,OUTPUT_HTML),'utf8'),result.html);assert.equal(fs.readFileSync(path.join(dir,OUTPUT_CSS),'utf8'),result.css);console.log('PASS exact synthetic shell sources; no browser.');}catch{console.error('HOLD: source or candidate mismatch.');process.exitCode=2;}}
}
