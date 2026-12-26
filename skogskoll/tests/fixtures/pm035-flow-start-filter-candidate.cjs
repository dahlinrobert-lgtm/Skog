'use strict';
// Inert, synthetic derivative: no live data, storage, server or customer authority.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const parent=require('./pm035-integrated-journey.cjs'),selection=require('./pm035-journey-selection-candidate.cjs'),integrated=require('./pm035-v2-integrated-map.cjs');
const parentPin='d7c67c90c78d37b47a9dd8bd7e7c77eaebddb0c84c0c6cb516135e2adffd2861';
function makeData(width){
 const bytes=fs.readFileSync(path.join(__dirname,'pm035-journey-selection-candidate.cjs'));
 assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),parentPin,'selection pin mismatch');
 const d=parent.makeData(parent.readSources(),width);
 const places=['Luleå','Boden','Nordmaling','Umeå','Luleå','Boden','Nordmaling'];
 const rows=d.rows.map((r,i)=>({...r,municipality:places[i],category:'forest',date:'2026-01-0'+(9-i)}));
 rows.push(
  {id:'X08',short:'Naturvård',label:'Naturvårdsbränning',status:'Fiktiv naturvårdsuppgift',note:'Inte verifierat genomförande eller källa.',motif:'nature',kind:'example',x:59,y:232,municipality:'Boden',category:'nature',date:'2026-01-08'},
  {id:'X09',short:'Djur',label:'Uppdaterad älgstatistik',status:'Fiktiv statistikuppgift',note:'Illustrativ placering, inte ett djurs position eller en verklig observation.',motif:'animal',kind:'example',x:width-59,y:232,municipality:'Umeå',category:'animals',date:'2026-01-07'}
 );
 const nature='<path d="M4 20 Q5 1 31 3 Q32 25 4 20Z" fill="#70916b"/><path d="M4 23 L25 8" stroke="#355247" stroke-width="2"/>';
 const animal='<circle cx="7" cy="8" r="4" fill="#8d6948"/><circle cx="18" cy="5" r="4" fill="#8d6948"/><circle cx="29" cy="8" r="4" fill="#8d6948"/><ellipse cx="18" cy="20" rx="10" ry="7" fill="#8d6948"/>';
 return {...d,rows,artwork:{...d.artwork,nature:{color:nature,mono:nature},animal:{color:animal,mono:animal}},municipalities:['Alla kommuner','Boden','Luleå','Nordmaling','Umeå'],categories:{all:'Allt',forest:'Skog',nature:'Naturvård',animals:'Djur'}};
}
function filterModel(data){
 const base=journeyModel(data);
 const initial=()=>({journey:{...base.initial(),page:'feed'},municipality:'Alla kommuner',category:'all'});
 const matches=(s,r)=>(s.municipality==='Alla kommuner'||r.municipality===s.municipality)&&(s.category==='all'||r.category===s.category);
 function project(s){
  if(!s||Object.keys(s).sort().join('|')!=='category|journey|municipality'||!data.municipalities.includes(s.municipality)||!Object.hasOwn(data.categories,s.category)||s.journey.page==='start')throw Error('invalid filter state');
  const p=base.project(s.journey);
  const scope=data.rows.filter(r=>matches(s,r));
  if(s.journey.selected!==null&&!scope.some(r=>r.id===s.journey.selected))throw Error('selection outside filter');
  const current=p.current.filter(r=>matches(s,r)).sort((a,b)=>b.date.localeCompare(a.date)||a.id.localeCompare(b.id));
  return {...p,current,scope,selection:current.find(r=>r.id===s.journey.selected)||null,completeEmpty:s.journey.read==='available'&&current.length===0};
 }
 function transition(s,a){
  const p=project(s);if(!a||typeof a.type!=='string')throw Error('invalid action');
  if(['municipality','category'].includes(a.type)){
   if(a.type==='municipality'?!data.municipalities.includes(a.id):!Object.hasOwn(data.categories,a.id))throw Error('invalid filter');
   const next={...s,[a.type]:a.id};
   if(next.journey.selected!==null&&!data.rows.some(r=>r.id===next.journey.selected&&matches(next,r)))next.journey=base.transition(next.journey,{type:'clear'});
   project(next);return next;
  }
  if(a.type==='nav'&&a.id==='start')a={type:'nav',id:'feed'};
  if(['select','map','open','toggle'].includes(a.type)&&!p.current.some(r=>r.id===a.id))throw Error('outside visible scope');
  const next={...s,journey:base.transition(s.journey,a)};project(next);return next;
 }
 return {initial,project,transition};
}
function renderFiltered(data,s){
 const p=filterModel(data).project(s),j=s.journey;
 const pages={feed:'Start',explore:'Karta',watch:'Min bevakning'};
 const btn=(action,id,label,extra='')=>'<button type="button" data-action="'+action+'"'+(id===null?'':' data-id="'+id+'"')+' '+extra+'>'+label+'</button>';
 const art=r=>'<svg width="40" height="32" viewBox="0 0 42 32" aria-hidden="true"><g transform="translate(2 2)">'+data.artwork[r.motif][j.mode]+'</g></svg>';
 const card=(r,action)=>btn(action,r.id,'<span class="art">'+art(r)+'</span><span class="cardtext"><strong>'+r.label+'</strong><small>'+r.municipality+' · '+r.status+'</small></span><time datetime="'+r.date+'">'+r.date.slice(8)+' jan</time>','class="event"'+(action==='select'?' aria-pressed="'+(j.selected===r.id)+'"':''));
 const filters='<section class="filter-panel" aria-label="Filtrera händelser"><label for="municipality">Kommun</label><select id="municipality">'+data.municipalities.map(x=>'<option'+(x===s.municipality?' selected':'')+'>'+x+'</option>').join('')+'</select><div class="category-bar" role="group" aria-label="Intresseområde">'+Object.entries(data.categories).map(([id,label])=>btn('category',id,label,'aria-pressed="'+(s.category===id)+'"')).join('')+'</div></section>';
 const status=j.read==='partial'?'<p class="notice" role="status" tabindex="-1">Ofullständig läsning. Antal händelser okänt – det betyder inte noll förändringar.</p>':'';
 let content='';
 if(j.page==='feed')content=filters+'<h2>Senaste händelserna</h2>'+(j.read==='available'?'<p role="status">'+p.current.length+' fiktiva exempel i urvalet.</p>':'')+p.current.map(r=>card(r,'select')).join('')+(p.completeEmpty?'<p>Inga matchande fiktiva exempel. Det säger inget om verkliga händelser.</p>':'');
 else if(j.page==='watch'){
  content='<p>Sparade provobjekt i denna session. Inga larm skickas.</p>'+(p.saved.length?p.saved.map(r=>!r.current?'<p class="notice">Sparat objekt '+r.id+' · aktuellt underlag saknas.</p>':p.current.some(x=>x.id===r.id)?card(r.current,'map'):'<p class="notice">'+r.current.label+' · sparat, utanför aktuellt filter.</p>').join(''):'<p>Inga provobjekt sparade.</p>')+btn('nav','feed','Till start och filter','class="subtle"');
 }else{
  content=filters;
  const control=(type,id,label)=>btn(type,id,label,'aria-pressed="'+(j[type]===id)+'"');
  content+='<div class="controls">'+control('theme','light','Ljus karta')+control('theme','dark','Mörk karta')+control('mode','color','V2 färg')+control('mode','mono','V2 mono')+'</div>';
  if(p.completeEmpty)content+='<p>Inga matchande fiktiva kartobjekt i urvalet.</p>';
  else{
   const md={...data,rows:p.scope};
   const ms={theme:j.theme,mode:j.mode,read:j.read,selected:j.selected};
   const markup=view(md,ms).markup;
   const map=markup.split('<div class="map">')[1].split('</div>')[0].replace(/<button type="button" class="marker" data-action="select" data-id="(X0[1-9])"/g,(tag,id)=>tag+' aria-pressed="'+(j.selected===id)+'"');
   content+='<div class="map">'+map+'</div><p class="muted">Schematisk karta – inga verkliga platser.</p><details><summary>Välj även i lista</summary>'+p.current.map(r=>card(r,'select')).join('')+'</details>';
  }
 }
 if(['feed','explore'].includes(j.page)){
  if(p.selection){const r=p.selection;content+='<section class="detail" tabindex="-1" aria-labelledby="selected-object-heading"><h2 id="selected-object-heading">'+r.label+'</h2><p class="evidence">'+r.status+'</p><p>'+r.note+'</p>'+btn('toggle',r.id,j.watched.includes(r.id)?'Ta bort från provbevakning':'Lägg till i provbevakning','class="primary"')+btn(j.page==='feed'?'map':'open',r.id,j.page==='feed'?'Visa på kartan':'Visa i flödet','class="subtle"')+btn('clear',null,'Stäng val','class="subtle"')+'</section>';}
  else if(p.unavailable)content+='<p role="status">Valt objekt otillgängligt. Ingen ersättning väljs.</p>';
 }
 return '<header>'+data.logo+'<div><strong>Skogssikt</strong><small>Fiktiv kundresa · offline</small></div></header><nav aria-label="Huvudvyer">'+Object.entries(pages).map(([k,label])=>btn('nav',k,label,j.page===k?'aria-current="page"':'')).join('')+'</nav><main><h1 tabindex="-1">'+pages[j.page]+'</h1>'+status+content+'<footer>'+btn(j.read==='available'?'partial':'restore',null,j.read==='available'?'Simulera ofullständig läsning':'Återställ testunderlag','class="subtle"')+'<p>Ingen kundvisningsrättighet verifierad.</p></footer></main>';
}
function bindFilters(app,data){
 const m=filterModel(data);let s=m.initial(),origin='marker';
 function paint(keep=false){app.innerHTML=renderFiltered(data,s);const list=app.querySelector('details');if(list&&keep)list.open=true;}
 function focus(el){(el||app.querySelector('h1'))?.focus();}
 const buttons=(type,id)=>[...app.querySelectorAll('button[data-action]')].filter(x=>x.dataset.action===type&&x.dataset.id===id);
 paint();
 app.addEventListener('change',e=>{
  if(e.target.id!=='municipality')return;
  s=m.transition(s,{type:'municipality',id:e.target.value});paint(Boolean(app.querySelector('details')?.open));focus(app.querySelector('#municipality'));
 });
 app.addEventListener('click',e=>{
  const b=e.target.closest('button[data-action]');if(!b)return;
  const type=b.dataset.action,id=b.dataset.id,previous=s,fromList=Boolean(b.closest('details')),keep=Boolean(app.querySelector('details')?.open);
  s=m.transition(s,{type,id});
  if(type==='select')origin=fromList?'list':'marker';else if(type==='map'||type==='open')origin='marker';
  paint(previous.journey.page==='explore'&&s.journey.page==='explore'&&keep);
  if(['nav','open','map'].includes(type))return focus(app.querySelector('h1'));
  if(type==='select')return focus(app.querySelector('.detail'));
  if(type==='partial')return focus(app.querySelector('.notice[role="status"]'));
  if(type==='restore')return focus(app.querySelector('.detail'));
  if(type==='clear'){const choices=buttons('select',previous.journey.selected);if(s.journey.page==='explore'&&origin==='list'){const list=app.querySelector('details');if(list)list.open=true;return focus(choices.find(x=>x.closest('details'))||choices[0]);}return focus(choices.find(x=>!x.closest('details'))||choices[0]);}
  focus(buttons(type,id)[0]);
 });
}
function candidate(width){
 const data=makeData(width),old=selection.candidate(selection.source(),width),head=old.split('<script>')[0];
 const css='nav{grid-template-columns:repeat(3,minmax(0,1fr))}.filter-panel{margin-bottom:14px}.filter-panel label{display:block;font-weight:650;margin-bottom:4px}.filter-panel select{width:100%;min-height:44px;font:inherit;color:inherit;background:#fff;border:1px solid #acb9aa;border-radius:8px;padding:8px}.filter-panel select:focus-visible{outline:3px solid #21758b;outline-offset:2px}.category-bar{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px;margin-top:8px}.category-bar button{padding:4px 2px;font-size:13px;overflow-wrap:anywhere}.category-bar button[aria-pressed=true]{background:#e2ebdf;border:2px solid #28573d;font-weight:700}.event time{width:44px;flex:none;color:#526455;font-size:12px;text-align:right}';
 const prefix=selection.replaceOnce(head,'</style>',css+'</style>');
 const safe=JSON.stringify(data).replace(/</g,'\\u003c');
 return prefix+'<script>'+[integrated.model,integrated.view,parent.journeyModel,filterModel,renderFiltered,bindFilters].map(f=>f.toString()).join('\n')+'\nconst data='+safe+';bindFilters(document.getElementById("app"),data);</script></html>';
}
const journeyModel=parent.journeyModel,view=integrated.view;
module.exports={makeData,filterModel,renderFiltered,candidate};
if(require.main===module)process.stdout.write(candidate(Number(process.argv[2]||390)));
