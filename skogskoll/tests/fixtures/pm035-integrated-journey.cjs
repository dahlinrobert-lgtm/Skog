'use strict';
// Separate synthetic design candidate; no production runtime or persistence.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const integrated=require('./pm035-v2-integrated-map.cjs');
const pins={
 'pm035-v2-integrated-map.cjs':'8047310dde2152c0c8dc44ad5d54ba9175d5d6d0e58a502387b34c48fe1cc560',
 'pm035-pixel-tree-reference.svg':'dfb315d8701e25508451ab9cb1d01500c9d8cf06bfbf532d51875c6de525b59e',
 'pm035-v1-start-season-comparison.cjs':'b8fa69f7fe5d11d49d77875ab2845023d6238b2a27661e9aa75268fa00ff2011'
};
function readSources(){return Object.fromEntries(Object.keys(pins).map(n=>[n,fs.readFileSync(path.join(__dirname,n))]));}
function makeData(sources,w){
 if(!sources||Object.keys(sources).sort().join('|')!==Object.keys(pins).sort().join('|'))throw Error('source set mismatch');
 for(const [name,hash] of Object.entries(pins))if(!Buffer.isBuffer(sources[name])||crypto.createHash('sha256').update(sources[name]).digest('hex')!==hash)throw Error('source pin mismatch: '+name);
 const data=integrated.makeData(integrated.readSources(),w);
 return {...data,logo:sources['pm035-pixel-tree-reference.svg'].toString('utf8')};
}
function journeyModel(data){
 const pages=['start','feed','watch','explore'],ids=data.rows.map(r=>r.id);
 const initial=()=>({page:'start',read:'available',selected:null,watched:['X07'],theme:'light',mode:'color'});
 function project(s){
  if(!s||Object.keys(s).sort().join('|')!=='mode|page|read|selected|theme|watched'||!pages.includes(s.page)||!['available','partial'].includes(s.read)||!['light','dark'].includes(s.theme)||!['color','mono'].includes(s.mode)||!(s.selected===null||ids.includes(s.selected))||!Array.isArray(s.watched)||s.watched.some(id=>!ids.includes(id))||ids.filter(id=>s.watched.includes(id)).join('|')!==s.watched.join('|'))throw Error('invalid state');
  const current=s.read==='available'?data.rows:[];
  return {current,selection:current.find(r=>r.id===s.selected)||null,saved:s.watched.map(id=>({id,current:current.find(r=>r.id===id)||null})),unavailable:s.selected!==null&&s.read==='partial',writeAllowed:false,alertsAllowed:false};
 }
 function transition(s,a){
  const p=project(s);if(!a||typeof a.type!=='string')throw Error('invalid action');
  if(a.type==='nav'&&pages.includes(a.id))return {...s,page:a.id};
  if(['open','map','select'].includes(a.type)&&p.current.some(r=>r.id===a.id))return {...s,selected:a.id,page:a.type==='open'?'feed':a.type==='map'?'explore':s.page};
  if(a.type==='clear')return {...s,selected:null};
  if(a.type==='toggle'&&p.selection&&a.id===p.selection.id&&['feed','explore'].includes(s.page))return {...s,watched:ids.filter(id=>id===a.id?!s.watched.includes(id):s.watched.includes(id))};
  if(a.type==='partial'&&s.read==='available')return {...s,read:'partial'};
  if(a.type==='restore'&&s.read==='partial')return {...s,read:'available'};
  if(a.type==='theme'&&['light','dark'].includes(a.id))return {...s,theme:a.id};
  if(a.type==='mode'&&['color','mono'].includes(a.id))return {...s,mode:a.id};
  throw Error('invalid action');
 }
 return {initial,project,transition};
}
function render(data,s){
 const p=journeyModel(data).project(s),pages={start:'Start',feed:'Flöde',watch:'Min bevakning',explore:'Utforska'};
 const btn=(action,id,label,extra='')=>'<button type="button" data-action="'+action+'"'+(id===null?'':' data-id="'+id+'"')+' '+extra+'>'+label+'</button>';
 const art=r=>'<svg width="40" height="32" viewBox="0 0 42 32" aria-hidden="true"><g transform="translate(2 2)">'+data.artwork[r.motif][s.mode]+'</g></svg>';
 const card=(r,action)=>btn(action,r.id,'<span class="art">'+art(r)+'</span><span class="cardtext"><strong>'+r.label+'</strong><small>'+r.status+'</small></span><span aria-hidden="true">›</span>','class="event"'+(s.selected===r.id?' aria-pressed="true"':''));
 const status=s.read==='partial'?'<p class="notice" role="status">Ofullständig läsning. Inga aktuella objekt visas. Det betyder inte noll förändringar.</p>':'';
 let content='';
 if(s.page==='start'){
  content='<section class="hero"><h2>Se skogen med nya ögon</h2><p>'+(p.current.length?'Utforska sju fiktiva skogliga exempel och deras underlag.':'Aktuellt underlag är otillgängligt.')+'</p>'+btn('nav',p.current.length?'feed':'explore',p.current.length?'Öppna flödet':'Till kartan','class="primary"')+'</section><h2>Min bevakning</h2>'+btn('nav','watch',s.watched.length+' sparade provobjekt','class="subtle"')+(p.current.length?'<h2>Upptäck i flödet</h2>'+[p.current[0],p.current[2]].map(r=>card(r,'open')).join(''):'');
 }else if(s.page==='feed')content='<p>Händelser, observationer och metodmotiv – fiktiva exempel.</p>'+p.current.map(r=>card(r,'select')).join('');
 else if(s.page==='watch')content='<p>Sparade exempel i denna provsession. Inga larm skickas.</p>'+(p.saved.length?p.saved.map(r=>r.current?card(r.current,'map'):'<p class="notice">Tidigare sparat provobjekt '+r.id+' · aktuellt underlag saknas.</p>').join(''):'<p>Inga provobjekt sparade.</p>')+btn('nav','explore','Utforska kartan','class="subtle"');
 else{
  const mapState={theme:s.theme,mode:s.mode,read:s.read,selected:s.selected};
  const markup=view(data,mapState).markup;
  const map=markup.split('<div class="map">')[1].split('</div>')[0];
  const control=(type,id,label)=>btn(type,id,label,'aria-pressed="'+(s[type]===id)+'"');
  content='<div class="controls">'+control('theme','light','Ljus karta')+control('theme','dark','Mörk karta')+control('mode','color','V2 färg')+control('mode','mono','V2 mono')+'</div><div class="map">'+map+'</div><p class="muted">V1 händelse/observation · V2 metodmotiv</p><details><summary>Välj även i lista</summary>'+p.current.map(r=>card(r,'select')).join('')+'</details>';
 }
 if(['feed','explore'].includes(s.page)){
  if(p.selection){const r=p.selection;content+='<section class="detail" tabindex="-1"><h2>'+r.label+'</h2><p class="evidence">'+r.status+'</p><p>'+r.note+'</p>'+btn('toggle',r.id,s.watched.includes(r.id)?'Ta bort från provbevakning':'Lägg till i provbevakning','class="primary"')+btn(s.page==='feed'?'map':'open',r.id,s.page==='feed'?'Visa på kartan':'Visa i flödet','class="subtle"')+btn('clear',null,'Stäng val','class="subtle"')+'</section>';}
  else if(p.unavailable)content+='<p role="status">Valt objekt otillgängligt. Ingen ersättning väljs.</p>';
 }
 return '<header>'+data.logo+'<div><strong>Skogssikt</strong><small>Fiktiv kundresa · offline</small></div></header><nav aria-label="Huvudvyer">'+Object.entries(pages).map(([k,label])=>btn('nav',k,label,s.page===k?'aria-current="page"':'')).join('')+'</nav><main><h1 tabindex="-1">'+pages[s.page]+'</h1>'+status+content+'<footer>'+btn(s.read==='available'?'partial':'restore',null,s.read==='available'?'Simulera ofullständig läsning':'Återställ testunderlag','class="subtle"')+'<p>Ingen kundvisningsrättighet verifierad.</p></footer></main>';
}
const css='*{box-sizing:border-box}body{margin:0;background:#f6f5ef;color:#223a2a;font:15px/1.45 "Source Sans 3",system-ui,sans-serif}#app{max-width:390px;margin:auto}header{display:flex;align-items:center;gap:12px;padding:14px 16px;background:#fff}header svg{width:44px;height:44px;flex:none}header strong{font-size:21px;letter-spacing:-.4px}small{display:block;color:#526455;font-size:12px}nav{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:2px;background:#fff;padding:6px 6px 8px;border-bottom:1px solid #d5ded2}button{font:inherit;color:inherit;cursor:pointer;min-height:44px;border:1px solid #acb9aa;background:white;border-radius:8px;padding:8px 10px}button:focus-visible,summary:focus-visible{outline:3px solid #21758b;outline-offset:2px}nav button{font-size:12px;padding:5px 2px;border:0;background:transparent;line-height:1.15}nav button[aria-current]{background:#e2ebdf;color:#244c32;font-weight:700}main{padding:10px 12px 16px}h1{font-size:25px;margin:6px 0 10px;letter-spacing:-.6px}h2{font-size:18px;margin:14px 0 6px}p{margin:6px 0 12px}.hero{background:#e3ebdf;border:1px solid #c8d6c3;border-radius:13px;padding:15px;margin-bottom:16px}.hero h2{margin:0;font-size:23px;line-height:1.2}.primary{background:#28573d;color:white;border-color:#28573d;font-weight:650;width:100%}.subtle{background:transparent;width:100%;margin-top:5px}.event{width:100%;display:flex;align-items:center;text-align:left;gap:9px;margin:5px 0;padding:9px;min-height:61px;border-color:#d0d9ce}.event[aria-pressed=true]{border:2px solid #28573d;padding:8px}.art{width:44px;height:36px;flex:none;display:grid;place-items:center;background:#f4f4ed;border-radius:6px}.cardtext{flex:1;min-width:0;overflow-wrap:anywhere}.cardtext strong{font-size:15px}.notice{border-left:3px solid #a47737;background:#f5eddb;padding:10px;border-radius:3px}.map{position:relative;margin:8px -12px 4px;line-height:0}.map svg{width:100%;height:auto}.marker{position:absolute;background:transparent;border:0;padding:0;min-height:0}.controls{display:grid;grid-template-columns:1fr 1fr;gap:5px}.controls button{font-size:13px}.controls button[aria-pressed=true]{background:#e1ebdf;font-weight:700}.detail{margin-top:12px;border:1px solid #c7d4c5;background:#fff;border-radius:10px;padding:12px}.detail h2{margin:0 0 6px}.evidence{color:#355c6c;font-weight:650}.muted,footer p{font-size:12px;color:#526455}summary{padding:7px;cursor:pointer}footer{margin-top:18px;border-top:1px solid #d5ded2;padding-top:8px}footer p{margin-top:8px}';
function html(data){
 const safe=JSON.stringify(data).replace(/</g,'\\u003c');
 return '<!doctype html><html lang="sv"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'unsafe-inline\'; style-src \'unsafe-inline\'; connect-src \'none\'; form-action \'none\'; base-uri \'none\'"><title>Skogssikt · offline kundresa</title><style>'+css+'</style><div id="app"></div><script>'+integrated.model.toString()+'\n'+integrated.view.toString()+'\n'+journeyModel.toString()+'\n'+render.toString()+'\nconst data='+safe+';const m=journeyModel(data),app=document.getElementById("app");let s=m.initial();function paint(){app.innerHTML=render(data,s)}paint();app.addEventListener("click",e=>{const b=e.target.closest("button[data-action]");if(!b)return;const type=b.dataset.action,id=b.dataset.id;s=m.transition(s,{type,id});paint();const next=[...app.querySelectorAll("button[data-action]")].find(x=>x.dataset.action===type&&x.dataset.id===id);if(["nav","open","map"].includes(type))app.querySelector("h1").focus();else if(type==="select")app.querySelector(".detail")?.focus();else if(next)next.focus();else app.querySelector("h1").focus()});</script></html>';
}
if(require.main===module)process.stdout.write(html(makeData(readSources(),Number(process.argv[2]||390))));
module.exports={pins,readSources,makeData,journeyModel,html};
