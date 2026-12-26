'use strict';
// Local-only synthetic preference candidate; no account, backend or production storage.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const parent=require('./pm035-municipality-register-candidate.cjs'),{replaceOnce}=require('./pm035-journey-selection-candidate.cjs');
const parentPin='0217e84935ebae1ca6b9c7df45fcfe062068cde7a35daa599337dda2ebaa2f70';
function preferenceStore(data,storage){
 const key='skogssikt.pm035.synthetic.filters.v1',defaults=()=>({municipality:'ALL',category:'all'});
 function valid(value){
  return value!==null&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).sort().join('|')==='category|municipality|referenceYear|version'&&
   value.version===1&&value.referenceYear===2026&&typeof value.municipality==='string'&&(value.municipality==='ALL'||data.municipalities.some(r=>r.code===value.municipality))&&
   typeof value.category==='string'&&Object.hasOwn(data.categories,value.category);
 }
 function load(){
  let raw;
  try{raw=storage.getItem(key);}catch{return {status:'unavailable',value:defaults()};}
  if(raw===null)return {status:'default',value:defaults()};
  if(typeof raw!=='string'||raw.length>256)return {status:'invalid',value:defaults()};
  try{
   const v=JSON.parse(raw);
   if(!valid(v))return {status:'invalid',value:defaults()};
   // Only the two allowed preferences survive the storage boundary.
   return {status:'restored',value:{municipality:v.municipality,category:v.category}};
  }catch{return {status:'invalid',value:defaults()};}
 }
 function save(value){
  const v={version:1,referenceYear:2026,municipality:value?.municipality,category:value?.category};
  if(!valid(v))throw Error('invalid preference');
  try{storage.setItem(key,JSON.stringify(v));return 'saved';}catch{return 'write_failed';}
 }
 function reset(){
  try{storage.removeItem(key);return 'reset';}catch{return 'reset_failed';}
 }
 return {load,save,reset};
}
function preferenceMessage(status){
 const messages={
  default:'Inga sparade filter ännu. Dina val sparas lokalt i denna webbläsare när det är möjligt.',
  restored:'Sparade filter återställda från denna webbläsare.',
  saved:'Filter sparade lokalt i denna webbläsare.',
  invalid:'Tidigare sparade filter kunde inte läsas. Standardval används; inget har skrivits över.',
  unavailable:'Lokal lagring är otillgänglig. Filter fungerar endast under denna session.',
  write_failed:'Kunde inte spara filter. Dina val fungerar nu, men tidigare val kan återkomma efter omladdning.',
  reset:'Sparade filter borttagna. Standardval används.',
  reset_failed:'Kunde inte ta bort sparade filter. Standardval används nu, men tidigare val kan återkomma efter omladdning.'
 };
 if(!Object.hasOwn(messages,status))throw Error('invalid preference status');
 return messages[status];
}
function browserStorage(){
 try{return globalThis.localStorage;}catch{return null;}
}
function candidate(width){
 assert.equal(crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,'pm035-municipality-register-candidate.cjs'))).digest('hex'),parentPin,'parent pin mismatch');
 const old=parent.candidate(width),first='\nconst data=';
 assert(old.split(first).length===2,'serialization drift');
 const index=old.indexOf(first);let prefix=old.slice(0,index);
 prefix=replaceOnce(prefix,'Fiktiv kundresa · offline','Fiktiv kundresa · offline · 029');
 prefix=replaceOnce(prefix,"let s=m.initial(),origin='marker',searchQuery='';","let s=m.initial(),origin='marker',searchQuery='';const prefs=preferenceStore(data,browserStorage()),loaded=prefs.load();let prefStatus=loaded.status;s=m.transition(s,{type:'municipality',id:loaded.value.municipality});s=m.transition(s,{type:'category',id:loaded.value.category});");
 prefix=replaceOnce(prefix,`result.count+' av 290 kommuner · SCB 2026</p>';`,`result.count+' av 290 kommuner · SCB 2026</p><p class="muted" id="preference-status" role="status"></p><button type="button" class="subtle" data-action="reset-preferences">Återställ sparade filter</button>';`);
 prefix=replaceOnce(prefix,`app.innerHTML=renderFiltered(data,s);updateOptions();`,`app.innerHTML=renderFiltered(data,s);updateOptions();const notice=app.querySelector('#preference-status');if(notice)notice.textContent=preferenceMessage(prefStatus);`);
 prefix=replaceOnce(prefix,`s=m.transition(s,{type:'municipality',id:e.target.value});paint(`,`s=m.transition(s,{type:'municipality',id:e.target.value});prefStatus=prefs.save(s);paint(`);
 prefix=replaceOnce(prefix,`s=m.transition(s,{type,id});`,`if(type==='reset-preferences'){s=m.transition(s,{type:'municipality',id:'ALL'});s=m.transition(s,{type:'category',id:'all'});searchQuery='';prefStatus=prefs.reset();paint(keep);return focus(buttons(type,id)[0]);}s=m.transition(s,{type,id});if(type==='category')prefStatus=prefs.save(s);`);
 return prefix+'\n'+[preferenceStore,preferenceMessage,browserStorage].map(f=>f.toString()).join('\n')+old.slice(index);
}
module.exports={preferenceStore,preferenceMessage,candidate};
if(require.main===module)process.stdout.write(candidate(Number(process.argv[2]||390)));
