'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const q=require('./pm035-filter-preferences-candidate.cjs'),parent=require('./pm035-municipality-register-candidate.cjs');
const data={municipalities:parent.parseRegister(fs.readFileSync(parent.sourcePath)),categories:{all:'Allt',forest:'Skog',nature:'Naturvård',animals:'Djur'}};
const key='skogssikt.pm035.synthetic.filters.v1';
function memory(initial={}){
 const values=new Map(Object.entries(initial)),calls=[];
 return {values,calls,getItem(k){calls.push(['get',k]);return values.get(k)??null;},setItem(k,v){calls.push(['set',k]);values.set(k,v);},removeItem(k){calls.push(['remove',k]);values.delete(k);}};
}
test('default is read-only, save exact two preferences plus version, then reload, reset only own key',()=>{
 const s=memory({other:'keep'}),p=q.preferenceStore(data,s);
 assert.deepEqual(p.load(),{status:'default',value:{municipality:'ALL',category:'all'}});
 assert.deepEqual(s.calls,[['get',key]]);
 assert.equal(p.save({municipality:'0114',category:'nature',watched:['X01'],search:'private',customer:'ignored'}),'saved');
 assert.deepEqual(JSON.parse(s.values.get(key)),{version:1,referenceYear:2026,municipality:'0114',category:'nature'});
 assert.deepEqual(q.preferenceStore(data,s).load(),{status:'restored',value:{municipality:'0114',category:'nature'}});
 assert.equal(p.reset(),'reset');assert.equal(s.values.get('other'),'keep');assert(!s.values.has(key));
});
test('all official codes including ALL roundtrip in all four categories',()=>{
 const s=memory(),p=q.preferenceStore(data,s);
 for(const municipality of ['ALL',...data.municipalities.map(r=>r.code)])for(const category of Object.keys(data.categories)){
  assert.equal(p.save({municipality,category}),'saved');
  assert.deepEqual(p.load(),{status:'restored',value:{municipality,category}});
 }
});
test('invalid saved version, code, year, extra data, oversized, malformed and non-object never rewritten',()=>{
 const valid={version:1,referenceYear:2026,municipality:'2580',category:'forest'};
 for(const value of ['not json','x'.repeat(257),'null','[]',JSON.stringify({...valid,version:2}),JSON.stringify({...valid,referenceYear:2025}),JSON.stringify({...valid,municipality:'9999'}),JSON.stringify({...valid,municipality:2580}),JSON.stringify({...valid,category:'__proto__'}),JSON.stringify({...valid,token:'never store'})]){
  const s=memory({[key]:value}),p=q.preferenceStore(data,s);assert.equal(p.load().status,'invalid');assert.deepEqual(s.calls,[['get',key]]);assert.equal(s.values.get(key),value);
 }
 const s=memory(),p=q.preferenceStore(data,s);
 for(const v of [{municipality:'Luleå',category:'all'},{municipality:'ALL',category:'bad'},null])assert.throws(()=>p.save(v));
 assert.deepEqual(s.calls,[]);
});
test('unavailable storage and quota failures do not falsely claim save or reset',()=>{
 const deny={getItem(){throw Error('denied');},setItem(){throw Error('quota');},removeItem(){throw Error('denied');}};
 for(const storage of [null,undefined,deny]){
  const p=q.preferenceStore(data,storage);
  assert.equal(p.load().status,'unavailable');assert.equal(p.save({municipality:'ALL',category:'all'}),'write_failed');assert.equal(p.reset(),'reset_failed');
 }
 assert.match(q.preferenceMessage('write_failed'),/Kunde inte spara/);assert.match(q.preferenceMessage('reset_failed'),/Kunde inte ta bort/);
});
function harness(html,storage,blocked=false){
 let markup='',select=null,search=null,count=null,notice=null,buttons=[],lastFocus=null,events={};
 const el=desc=>({focus:()=>{lastFocus=desc}});
 const app={
  get innerHTML(){return markup},
  set innerHTML(value){
   markup=value;
   const opts=value.match(/<select id="municipality">([\s\S]*?)<\/select>/);
   select=opts?{...el('#municipality'),innerHTML:opts[1]}:null;
   search=opts?{...el('#municipality-search'),value:''}:null;count=opts?{textContent:''}:null;notice=opts?{textContent:''}:null;
   buttons=[...value.matchAll(/<button\b[^>]*>/g)].map(m=>{const attr=name=>m[0].match(new RegExp('(?:^| )'+name+'="([^"]*)"'))?.[1];const dataset={action:attr('data-action'),id:attr('data-id')};return {...el(dataset.action+':'+dataset.id),dataset,tag:m[0],closest:()=>null};});
  },
  querySelector(sel){if(sel==='#municipality')return select;if(sel==='#municipality-search')return search;if(sel==='#municipality-count')return count;if(sel==='#preference-status')return notice;if(sel==='h1'||sel==='.detail'||sel==='.notice[role="status"]')return el(sel);return null;},
  querySelectorAll:()=>buttons,
  addEventListener:(type,fn)=>{assert(!events[type]);events[type]=fn;}
 };
 const globals={document:{getElementById:id=>{assert.equal(id,'app');return app}}};
 if(blocked)Object.defineProperty(globals,'localStorage',{get(){throw Error('blocked');}});else globals.localStorage=storage;
 vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],globals,{timeout:2000});
 function click(action,id){const b=buttons.find(b=>b.dataset.action===action&&b.dataset.id===id);assert(b,'missing button '+action+'/'+id);events.click({target:{closest:()=>b}});}
 return {click,query:value=>events.input({target:{id:'municipality-search',value}}),change:value=>events.change({target:{id:'municipality',value}}),markup:()=>markup,options:()=>select?.innerHTML,status:()=>notice?.textContent,focus:()=>lastFocus};
}
for(const width of [320,390]){
 const html=q.candidate(width),old=parent.candidate(width);
 test(width+' actual inline reload, only choices write, reset leaves other data intact',()=>{
  const storage=memory({other:'keep'}),h=harness(html,storage);assert.match(h.status(),/Inga sparade/);
  h.query('Boden');assert.deepEqual(storage.calls,[['get',key]]);
  h.change('2582');h.click('category','nature');assert.match(h.status(),/Filter sparade/);
  h.click('nav','explore');h.click('select','X08');h.click('toggle','X08');h.click('partial');h.click('restore');
  assert.deepEqual(storage.calls,[['get',key],['set',key],['set',key]]);
  const r=harness(html,storage);assert.match(r.status(),/återställda/);assert.match(r.options(),/value="2582" selected/);
  assert.match(r.markup(),/data-action="select" data-id="X08"/);
  assert.match(r.markup(),/data-action="category" data-id="nature" aria-pressed="true"/);
  r.click('reset-preferences');assert.match(r.status(),/borttagna/);assert.match(r.options(),/value="ALL" selected/);
  assert.equal(storage.values.get('other'),'keep');assert(!storage.values.has(key));assert.match(r.focus(),/reset-preferences/);
  assert.match(harness(html,storage).status(),/Inga sparade/);
 });
 test(width+' denied browser storage keeps live filters working and status honest',()=>{
  const h=harness(html,undefined,true);assert.match(h.status(),/otillgänglig/);
  h.change('2582');h.click('category','nature');assert.match(h.status(),/Kunde inte spara/);
  assert.match(h.markup(),/data-action="select" data-id="X08"/);
  h.click('reset-preferences');assert.match(h.status(),/Kunde inte ta bort/);assert.match(h.options(),/value="ALL" selected/);
 });
 test(width+' exact previous data and CSP unchanged, deterministic HTML, no network',()=>{
  assert.equal(q.candidate(width),html);
  assert.equal(html.split('\nconst data=')[1],old.split('\nconst data=')[1]);
  assert.equal(html.match(/<meta http-equiv="Content-Security-Policy"[^>]+>/)[0],old.match(/<meta http-equiv="Content-Security-Policy"[^>]+>/)[0]);
  assert.doesNotMatch(html,/<script[^>]+src=|\bfetch\(|sessionStorage|XMLHttpRequest/);
 });
}
