'use strict';
// Offline 030 derivative. No actual location request or boundary data in the preview.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const parent=require('./pm035-event-row-candidate.cjs'),{replaceOnce}=require('./pm035-journey-selection-candidate.cjs');
const parentPin='e17b654bf463c6b8b475bad4ba9258ab56e273dc3c47e78f252d260581fd421e';
function municipalityLabel(data,code){
 if(code==='ALL')return 'Alla kommuner';
 return data.municipalities.find(r=>r.code===code)?.name||'Stockholm';
}
function comboMatches(data,query){
 const fold=s=>s.normalize('NFD').replace(/\p{M}/gu,'').toLocaleLowerCase('sv-SE');
 const q=fold(query.trim().slice(0,64));
 return [{code:'ALL',name:'Alla kommuner'},...data.municipalities].filter(r=>!q||fold(r.name).includes(q)||(r.code!=='ALL'&&r.code.includes(q)));
}
function comboMarkup(items,selected,active){
 return items.map((r,i)=>'<li id="municipality-option-'+i+'" role="option" aria-selected="'+(r.code===selected)+'" data-option="'+r.code+'" class="'+(i===active?'active':'')+'">'+r.name+'</li>').join('');
}
function municipalityComboControls(data,s){
 return '<label for="municipality">Kommun</label><div class="municipality-combo" id="municipality-combo"><div class="municipality-field"><input id="municipality" role="combobox" aria-autocomplete="list" aria-haspopup="listbox" aria-expanded="false" aria-controls="municipality-options" autocomplete="off" maxlength="64" inputmode="search" value="'+municipalityLabel(data,s.municipality)+'" placeholder="Sök kommun"><button type="button" class="municipality-arrow" id="municipality-arrow" aria-label="Visa kommuner" aria-expanded="false" aria-controls="municipality-options">⌄</button></div><div class="municipality-popup" id="municipality-popup" hidden><ul id="municipality-options" role="listbox" aria-label="Kommuner"></ul><p class="muted" id="municipality-count" role="status"></p></div></div><p class="muted" id="location-status" role="status"></p><button type="button" class="subtle" data-action="auto-municipality">Använd min position</button><p class="muted" id="preference-status" role="status"></p><button type="button" class="subtle" data-action="reset-preferences">Återställ sparade filter</button>';
}
function automaticCode(data,result){
 // Only the local boundary adapter may produce this normalized result.
 // Unknown, ambiguous, abroad, partial coverage and failed QA all fall back.
 const valid=result&&typeof result==='object'&&Object.keys(result).sort().join('|')==='code|coverage|referenceYear|status'&&
  result.status==='unique'&&result.coverage==='complete_uncertainty_area'&&result.referenceYear===2026&&
  typeof result.code==='string'&&data.municipalities.some(r=>r.code===result.code);
 return {code:valid?result.code:'0180',status:valid?'resolved':'fallback'};
}
function locationAttempt(geolocation,localResolver,done){
 // Inert dependency-injected adapter. No actual browser API is bound in HTML.
 // A verified, synchronous, in-process boundary resolver must be supplied.
 let finished=false;
 const finish=r=>{if(finished)return;finished=true;done(r);};
 if(!geolocation||typeof geolocation.getCurrentPosition!=='function'||typeof localResolver!=='function')return finish(null);
 try{
  geolocation.getCurrentPosition(position=>{
   if(finished)return;
   try{
    const c=position?.coords;
    if(!c||!Number.isFinite(c.latitude)||Math.abs(c.latitude)>90||!Number.isFinite(c.longitude)||Math.abs(c.longitude)>180||
      !Number.isFinite(c.accuracy)||c.accuracy<=0||c.accuracy>20000)return finish(null);
    const result=localResolver({latitude:c.latitude,longitude:c.longitude,accuracy:c.accuracy});
    finish(result);
   }catch{finish(null);}
  },()=>finish(null),{enableHighAccuracy:false,timeout:8000,maximumAge:0});
 }catch{finish(null);}
}
function comboPrefs(data,storage){
 const key='skogssikt.pm035.synthetic.filters.v2',defaults=()=>({municipality:'AUTO',category:'all'});
 function valid(v){
  return v&&typeof v==='object'&&!Array.isArray(v)&&Object.keys(v).sort().join('|')==='category|municipality|referenceYear|version'&&
   v.version===2&&v.referenceYear===2026&&(v.municipality==='AUTO'||v.municipality==='ALL'||data.municipalities.some(r=>r.code===v.municipality))&&Object.hasOwn(data.categories,v.category)&&typeof v.category==='string';
 }
 function load(){
  let raw;try{raw=storage.getItem(key);}catch{return {status:'unavailable',value:defaults()};}
  if(raw===null){
   const old=preferenceStore(data,storage).load();
   return old.status==='restored'?old:{status:old.status,value:defaults()};
  }
  try{
   if(typeof raw!=='string'||raw.length>256)throw Error();
   const v=JSON.parse(raw);if(!valid(v))throw Error();
   return {status:'restored',value:{municipality:v.municipality,category:v.category}};
  }catch{return {status:'invalid',value:defaults()};}
 }
 function save(municipality,category){
  const v={version:2,referenceYear:2026,municipality,category};if(!valid(v))throw Error('invalid preference');
  try{storage.setItem(key,JSON.stringify(v));return 'saved';}catch{return 'write_failed';}
 }
 return {load,save,reset:()=>save('AUTO','all')};
}
// Use the old preference parser only for migration. It is included by the parent.
const {preferenceStore}=require('./pm035-filter-preferences-candidate.cjs');
function bindCombo(app,data,lookup){
 const m=filterModel(data),prefs=comboPrefs(data,browserStorage()),loaded=prefs.load();
 let s=m.initial(),origin='marker',mode=loaded.value.municipality, prefStatus=loaded.status, locStatus='',generation=0;
 let opened=false,query='',active=-1;
 s=m.transition(s,{type:'municipality',id:mode==='AUTO'?'0180':mode});
 s=m.transition(s,{type:'category',id:loaded.value.category});
 const get=id=>app.querySelector('#'+id),buttons=(type,id)=>[...app.querySelectorAll('button[data-action]')].filter(x=>x.dataset.action===type&&x.dataset.id===id);
 function focus(el){(el||app.querySelector('h1'))?.focus();}
 function updateCombo(){
  const input=get('municipality'),arrow=get('municipality-arrow'),popup=get('municipality-popup'),list=get('municipality-options'),count=get('municipality-count');
  if(!input||!arrow||!popup||!list||!count)return;
  const items=comboMatches(data,query);popup.hidden=!opened;
  input.setAttribute('aria-expanded',String(opened));arrow.setAttribute('aria-expanded',String(opened));
  arrow.setAttribute('aria-label',opened?'Dölj kommuner':'Visa kommuner');
  if(!opened){input.value=municipalityLabel(data,s.municipality);input.removeAttribute('aria-activedescendant');return;}
  if(input.value!==query)input.value=query;
  list.innerHTML=comboMarkup(items,s.municipality,active);
  count.textContent=items.length?items.filter(r=>r.code!=='ALL').length+' av 290 kommuner':'Inga kommuner matchar';
  if(active>=0&&active<items.length){
   const id='municipality-option-'+active;input.setAttribute('aria-activedescendant',id);
   get(id)?.scrollIntoView?.({block:'nearest'});
  }else input.removeAttribute('aria-activedescendant');
 }
 function paint(keep=false){
  app.innerHTML=renderFiltered(data,s);updateCombo();
  const notice=get('preference-status'),loc=get('location-status');
  if(notice)notice.textContent=preferenceMessage(prefStatus);
  if(loc)loc.textContent=locStatus;
  const list=app.querySelector('details');if(list&&keep)list.open=true;
 }
 function close(){opened=false;query='';active=-1;updateCombo();}
 function open(){opened=true;query='';active=-1;updateCombo();}
 function pick(code){
  if(code!=='ALL'&&!data.municipalities.some(r=>r.code===code))return;
  generation++;mode=code;locStatus='Manuellt kommunval.';
  s=m.transition(s,{type:'municipality',id:code});prefStatus=prefs.save(mode,s.category);
  opened=false;query='';active=-1;paint(Boolean(app.querySelector('details')?.open));focus(get('municipality'));
 }
 function auto(save=false){
  const ticket=++generation;mode='AUTO';opened=false;query='';active=-1;
  s=m.transition(s,{type:'municipality',id:'0180'});
  if(save)prefStatus=prefs.save(mode,s.category);
  locStatus=typeof lookup==='function'?'Söker kommun…':'Position inte tillgänglig i offlineprovet – Stockholm används.';
  paint(Boolean(app.querySelector('details')?.open));
  if(typeof lookup!=='function')return;
  let settled=false;
  function accept(result){
   if(settled)return;settled=true;if(ticket!==generation||mode!=='AUTO')return;
   const chosen=automaticCode(data,result);s=m.transition(s,{type:'municipality',id:chosen.code});
   locStatus=chosen.status==='resolved'?'Kommun vald från din position.':'Position okänd eller utanför Sverige – Stockholm används.';
   // Do not interrupt in-progress typing or persist an automatically resolved code.
   if(opened){const loc=get('location-status');if(loc)loc.textContent=locStatus;return;}
   paint(Boolean(app.querySelector('details')?.open));
  }
  try{lookup(accept);}catch{accept(null);}
 }
 // A user interacting with the field supersedes any pending automatic callback.
 function interrupt(){if(mode==='AUTO'){generation++;if(locStatus==='Söker kommun…'){locStatus='Automatiskt val avvaktar – Stockholm används.';const loc=get('location-status');if(loc)loc.textContent=locStatus;}}}
 app.addEventListener('focusin',e=>{if(e.target.id==='municipality'&&!opened)e.target.select?.();});
 app.addEventListener('input',e=>{if(e.target.id!=='municipality')return;interrupt();opened=true;query=e.target.value.slice(0,64);active=-1;updateCombo();});
 app.addEventListener('keydown',e=>{
  if(e.target.id!=='municipality')return;
  if(e.key==='Escape'){if(opened){e.preventDefault();close();}return;}
  if(e.key==='Tab'){close();return;}
  if(e.key==='ArrowDown'||e.key==='ArrowUp'){
   e.preventDefault();interrupt();if(!opened)open();const count=comboMatches(data,query).length;
   if(count)active=active<0?(e.key==='ArrowDown'?0:count-1):Math.max(0,Math.min(count-1,active+(e.key==='ArrowDown'?1:-1)));updateCombo();
  }else if(e.key==='Enter'&&opened){e.preventDefault();const items=comboMatches(data,query);if(active>=0&&items[active])pick(items[active].code);else if(items.length===1)pick(items[0].code);}
 });
 app.addEventListener('mousedown',e=>{if(e.target.closest?.('[data-option]'))e.preventDefault();});
 app.addEventListener('focusout',e=>{if(opened&&!get('municipality-combo')?.contains(e.relatedTarget))close();});
 app.addEventListener('click',e=>{
  const option=e.target.closest?.('[data-option]');if(option&&opened){pick(option.dataset.option);return;}
  if(e.target.id==='municipality'||e.target.id==='municipality-arrow'){
   interrupt();if(e.target.id==='municipality-arrow'&&opened)close();else if(!opened)open();focus(get('municipality'));return;
  }
  if(opened)close();
  const b=e.target.closest?.('button[data-action]');if(!b)return;
  const type=b.dataset.action,id=b.dataset.id,previous=s,fromList=Boolean(b.closest('details')),keep=Boolean(app.querySelector('details')?.open);
  if(type==='reset-preferences'){s=m.transition(s,{type:'category',id:'all'});prefStatus=prefs.reset();auto();return focus(buttons(type,id)[0]);}
  if(type==='auto-municipality'){auto(true);return focus(buttons(type,id)[0]);}
  s=m.transition(s,{type,id});if(type==='category')prefStatus=prefs.save(mode,s.category);
  if(type==='select')origin=fromList?'list':'marker';else if(type==='map'||type==='open')origin='marker';
  paint(previous.journey.page==='explore'&&s.journey.page==='explore'&&keep);
  if(['nav','open','map'].includes(type))return focus(app.querySelector('h1'));
  if(type==='select')return focus(app.querySelector('.detail'));
  if(type==='partial')return focus(app.querySelector('.notice[role="status"]'));
  if(type==='restore')return focus(app.querySelector('.detail'));
  if(type==='clear'){const choices=buttons('select',previous.journey.selected);if(s.journey.page==='explore'&&origin==='list'){const list=app.querySelector('details');if(list)list.open=true;return focus(choices.find(x=>x.closest('details'))||choices[0]);}return focus(choices.find(x=>!x.closest('details'))||choices[0]);}
  focus(buttons(type,id)[0]);
 });
 if(mode==='AUTO')auto();else {locStatus='Sparat kommunval.';paint();}
}
function candidate(width){
 assert.equal(crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,'pm035-event-row-candidate.cjs'))).digest('hex'),parentPin,'parent pin mismatch');
 const old=parent.candidate(width),first='\nconst data=',index=old.indexOf(first);assert.equal(old.split(first).length,2);
 let prefix=old.slice(0,index);
 prefix=replaceOnce(prefix,'Fiktiv kundresa · offline · 030','Fiktiv kundresa · offline · 035');
 prefix=replaceOnce(prefix,'municipalityControls(data,s)+','municipalityComboControls(data,s)+');
 prefix=replaceOnce(prefix,'</style>',`.municipality-combo{position:relative}.municipality-field{display:flex;position:relative;align-items:center}.municipality-field input{width:100%;min-width:0;min-height:44px;background:white;border:1px solid #acb9aa;border-radius:8px;padding:8px 48px 8px 10px;color:inherit;font:inherit}.municipality-arrow{position:absolute;right:2px;top:2px;bottom:2px;width:42px;border:0;background:transparent;font-size:20px;padding:0}.municipality-popup{background:white;border:1px solid #acb9aa;border-radius:8px;margin-top:3px;box-shadow:0 6px 12px #20352516}.municipality-popup[hidden]{display:none}.municipality-popup ul{list-style:none;padding:0;margin:0;max-height:216px;overflow:auto}.municipality-popup li{padding:10px;min-height:42px;cursor:pointer}.municipality-popup li[aria-selected=true]{font-weight:650}.municipality-popup li.active,.municipality-popup li:hover{background:#e5eee2}.municipality-popup p{padding:4px 10px}.municipality-field input:focus-visible,.municipality-arrow:focus-visible{outline:3px solid #21758b;outline-offset:2px}</style>`);
 // Remove obsolete input/select implementation and its dead binding from generated HTML.
 const start=prefix.indexOf('function bindFilters('),end=prefix.indexOf('function queryMunicipalities(',start);
 assert(start>=0&&end>start);prefix=prefix.slice(0,start)+prefix.slice(end);
 const qStart=prefix.indexOf('function queryMunicipalities('),qEnd=prefix.indexOf('function preferenceStore(',qStart);
 assert(qStart>=0&&qEnd>qStart);prefix=prefix.slice(0,qStart)+prefix.slice(qEnd);
 const inline=[municipalityLabel,comboMatches,comboMarkup,municipalityComboControls,automaticCode,comboPrefs,bindCombo].map(f=>f.toString()).join('\n');
 return prefix+'\n'+inline+old.slice(index).replace(';bindFilters(document.getElementById("app"),data);',';bindCombo(document.getElementById("app"),data);');
}
module.exports={candidate,comboMatches,comboMarkup,automaticCode,locationAttempt,comboPrefs};
if(require.main===module)process.stdout.write(candidate(Number(process.argv[2]||390)));
