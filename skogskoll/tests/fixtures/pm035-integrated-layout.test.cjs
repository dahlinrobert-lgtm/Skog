'use strict';
// Local manual/static regression. No browser, real geography, photo, font or network.
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),crypto=require('node:crypto'),cp=require('node:child_process');
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8');
const sha=s=>crypto.createHash('sha256').update(s,'utf8').digest('hex');
const PIN={
 'pm035-map-layers-rehearsal.html':'e2279910538b2200ad18938e989c9fe51b8aa9fd7830ba651975d5b0013d25ea',
 'pm035-map-layers-rehearsal.cjs':'64098a990c6165bcabfc55c5b0b2e74b6713a603066de66fbfc106a292211aeb',
 'pm035-design-system.css':'a8d184f3feb83a28770e4a6136b17577dd914691b40afe559bc02831611086ee',
 'pm035-visual-prototype.html':'58fdb686194f9eeb68be16642a28f9c253ea4c843fc69c43a20f2587f016f2b9',
 'pm035-journey-rehearsal.html':'f010574c8f1f2c515237c2af26a51193dc1a2c7c79cee45cb81c63702c626042',
 'pm035-integrated-layout.css':'7f9d0654e6f7cd0365e7fb06307282ce66abff7b1ec904087411cbee65fc8018'
};
const files=Object.fromEntries(Object.keys(PIN).map(n=>[n,read(n)]));
const candidate=read('pm035-integrated-layout.html');
const copyEdits=[
 ['<title>Skogssikt – PM-035 kart- och lagerprov</title>','<title>Skogssikt – PM-035 integrerat fyrvyprov</title>'],
 ['Kart- och lagerprov · fiktiva områden · ingen verklig data eller inloggning','Integrerat fyrvyprov · fiktiva områden · ingen verklig data eller inloggning'],
 ['<h1 class="hero-heading">Se skogen med nya ögon.</h1>','<h1 class="hero-heading">Skogen i förändring</h1>'],
 ['A är ägarvald riktning; exakt font och slogan återstår.','A och Source Sans 3 är ägarvalda; fonten kan ersättas lokalt av systemfont. Slogan är ännu ett förslag.'],
 ['Rekommenderad font: Source Sans 3. Här visas systemfont som lokal ersättning.','Vald font: Source Sans 3; systemfont används om den inte finns lokalt.']
];
function verify(underlay,canonical,overlay,html){
 assert.equal(sha(underlay),PIN['pm035-map-layers-rehearsal.html'],'underlay pin');
 assert.equal(sha(canonical),PIN['pm035-design-system.css'],'design-system pin');
 assert.equal(sha(overlay),PIN['pm035-integrated-layout.css'],'overlay pin');
 const root=canonical.match(/:root \{[\s\S]*?\n\}/)[0];
 const roles=[...root.matchAll(/--skog-([a-z-]+):\s*([^;]+);/g)];
 assert.equal(new Set(roles.map(r=>r[1])).size,roles.length);
 const oldRoles=[...underlay.matchAll(/--profile-([a-z-]+):(#[0-9a-f]{6})(?=[;}])/g)];
 assert.equal(oldRoles.length,22);
 for(const [,key,value] of oldRoles){
  assert(roles.some(r=>r[1]===key&&r[2]===value),'role '+key);
  assert(overlay.includes('--profile-'+key+':var(--skog-'+key+')'),'alias '+key);
 }
 for(const key of ['radius-control','radius-card','space','target','font'])
  assert(overlay.includes('--profile-'+key+':var(--skog-'+key+')'),'role '+key);
 let expected=underlay;
 for(const [from,to] of copyEdits){
  assert.equal(expected.split(from).length,2,'unique copy edit');
  expected=expected.replace(from,to);
 }
 assert.equal(expected.split('</style>').length,2);
 expected=expected.replace('</style>','\n/* PM035-INTEGRATED-TOKENS */\n'+root+'\n/* PM035-INTEGRATED-OVERLAY */\n'+overlay+'/* PM035-INTEGRATED-END */\n</style>');
 assert.equal(html,expected,'only exact approved-scoped copy edits and CSS overlay allowed');
 const inline=s=>s.match(/<script>([\s\S]*?)<\/script>/)[1];
 assert.equal(inline(html),inline(underlay),'behavior byte-for-byte unchanged');
 assert.deepEqual([...html.matchAll(/<section id="([^"]+)" data-view(?: hidden)?>/g)].map(m=>m[1]),['start','flow','watch','explore']);
 assert.equal([...html.matchAll(/<section id="[^"]+" data-view>/g)].length,1);
 assert.match(html,/<nav class="tabs" aria-label="Huvudnavigation">/);
 assert.equal([...html.matchAll(/data-go="(?:start|flow|watch|explore)" aria-current="page"/g)].length,1);
 assert.match(overlay,/grid-template-columns:repeat\(4,minmax\(0,1fr\)\)/);
 assert.match(overlay,/@media\(min-width:64rem\)[\s\S]*grid-column:1;[\s\S]*grid-row:2/);
 assert.match(overlay,/@media\(min-width:72rem\)[\s\S]*#start > \.photo-card[\s\S]*#start > \.start-event-list/);
 assert.match(overlay,/aspect-ratio:2 \/ 1/);
 assert.match(overlay,/\[hidden\] \{ display:none!important; \}/);
 assert.doesNotMatch(html,/<(?:img|iframe|link|object|embed)\b|\b(?:src|href|action)\s*=|@import|@font-face|url\(|\bfetch\s*\(|\bXMLHttpRequest\b/i);
 return {semanticColorAliases:oldRoles.length,canonicalTokens:roles.length,actualBrowserRuns:0,visualAcceptance:false};
}
for(const [n,p] of Object.entries(PIN))assert.equal(sha(files[n]),p,n+' pin');
const underlay=files['pm035-map-layers-rehearsal.html'],canonical=files['pm035-design-system.css'],overlay=files['pm035-integrated-layout.css'];
const result=verify(underlay,canonical,overlay,candidate);
const mutations=[
 [underlay+' ',canonical,overlay,candidate],
 [underlay,canonical.replace('#102f22','#000000'),overlay,candidate],
 [underlay,canonical,overlay+' ',candidate],
 [underlay,canonical,overlay,candidate.replace('Skogen i förändring','Se skogen med nya ögon.')],
 [underlay,canonical,overlay,candidate.replace('--skog-forest: #102f22','--skog-forest: #fff000')],
 [underlay,canonical,overlay,candidate.replace('aspect-ratio:2 / 1','aspect-ratio:16 / 9')],
 [underlay,canonical,overlay,candidate.replace('data-view hidden','data-view')],
 [underlay,canonical,overlay,candidate.replace('Anmälan – utförande ej verifierat','Avverkad')],
 [underlay,canonical,overlay,candidate.replace('Sök / Utforska</button>','Karta</button>')],
 [underlay,canonical,overlay,candidate.replace('</main>','<img src="https://invalid.example/photo"></main>')],
 [underlay,canonical,overlay,candidate.replace('</script>',';fetch("https://invalid.example")</script>')],
 [underlay,canonical,overlay,candidate.replace('[hidden] { display:none!important; }','[hidden] { display:block!important; }')]
];
for(const m of mutations)assert.throws(()=>verify(...m));
console.log(JSON.stringify({...result,mutationRejections:mutations.length}));
// Run the exact previous DOM-shim test without modifying its source or real fixture.
// Disposable copies only; the candidate is substituted for its normal input here.
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'pm035-layout-'));
try{
 for(const n of ['pm035-map-layers-rehearsal.cjs','pm035-visual-prototype.html','pm035-journey-rehearsal.html'])
  fs.writeFileSync(path.join(tmp,n),files[n],{mode:0o600});
 fs.writeFileSync(path.join(tmp,'pm035-map-layers-rehearsal.html'),candidate,{mode:0o600});
 const r=cp.spawnSync(process.execPath,[path.join(tmp,'pm035-map-layers-rehearsal.cjs')],{cwd:tmp,encoding:'utf8',timeout:5000,maxBuffer:256*1024});
 assert.ifError(r.error);assert.equal(r.status,0,r.stderr);
 console.log('PASS: unchanged prior synthetic map/navigation regression on new candidate.');
 console.log(r.stdout.trim());
}finally{fs.rmSync(tmp,{recursive:true,force:true});}
