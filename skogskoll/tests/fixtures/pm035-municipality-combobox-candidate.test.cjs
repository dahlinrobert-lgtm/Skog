'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm');
const q=require('./pm035-municipality-combobox-candidate.cjs'),p=require('./pm035-event-row-candidate.cjs');
const data=html=>JSON.parse(html.split('\nconst data=')[1].split(';bindCombo(')[0]);
const d=data(q.candidate(390));
const resolved=code=>({status:'unique',coverage:'complete_uncertainty_area',referenceYear:2026,code});
const key='skogssikt.pm035.synthetic.filters.v2',oldKey='skogssikt.pm035.synthetic.filters.v1';
function storage(initial={}){
 const values=new Map(Object.entries(initial)),writes=[];
 return {values,writes,getItem:k=>values.get(k)??null,setItem(k,v){values.set(k,v);writes.push([k,v]);}};
}
function run(width,store=storage(),lookup){
 const html=q.candidate(width),events={},els=new Map();let markup='';
 const el=id=>{if(!els.has(id))els.set(id,{id,value:'',innerHTML:'',textContent:'',attrs:{},hidden:false,focus(){},select(){},setAttribute(k,v){this.attrs[k]=v},removeAttribute(k){delete this.attrs[k]},contains(x){return Boolean(x?.id?.startsWith('municipality'))}});return els.get(id);};
 const app={get innerHTML(){return markup},set innerHTML(x){markup=x;els.clear();},querySelector(s){return s.startsWith('#')?el(s.slice(1)):null},querySelectorAll(){return []},addEventListener(k,f){events[k]=f}};
 let inline=html.split('<script>')[1].split('</script>')[0];
 if(lookup)inline=inline.replace('bindCombo(document.getElementById("app"),data);','bindCombo(document.getElementById("app"),data,lookup);');
 vm.runInNewContext(inline,{document:{getElementById:()=>app},localStorage:store,lookup},{timeout:2000});
 const click=id=>events.click({target:{id,closest:()=>null}});
 const action=(action,id)=>events.click({target:{closest:s=>s==='button[data-action]'?{dataset:{action,id},closest:()=>null}:null}});
 const choose=code=>events.click({target:{closest:s=>s==='[data-option]'?{dataset:{option:code}}:null}});
 const type=v=>{el('municipality').value=v;events.input({target:el('municipality')});};
 const press=k=>events.keydown({target:el('municipality'),key:k,preventDefault(){}});
 return {html,events,el,click,action,choose,type,press,store,get markup(){return markup}};
}
test('exact Swedish register, code prefix and accent insensitive search, no HTML injection',()=>{
 assert.equal(q.comboMatches(d,'').length,291);
 assert.deepEqual(q.comboMatches(d,'nord').map(x=>x.name),['Nordanstig','Nordmaling']);
 assert.equal(q.comboMatches(d,'0180')[0].name,'Stockholm');
 assert(q.comboMatches(d,'umea').some(x=>x.name==='Umeå'));
 assert.equal(q.comboMatches(d,'<script>').length,0);
});
test('all 290 unique verified code results and Stockholm fallback for uncertain results',()=>{
 for(const r of d.municipalities)assert.deepEqual(q.automaticCode(d,resolved(r.code)),{code:r.code,status:'resolved'});
 for(const v of [null,undefined,{...resolved('2582'),status:'ambiguous'},{...resolved('2582'),coverage:'partial'},{...resolved('9999')},{...resolved('2582'),referenceYear:2025},{...resolved('2582'),lat:1}, {status:'abroad'},'2582'])assert.deepEqual(q.automaticCode(d,v),{code:'0180',status:'fallback'});
});
test('inert geolocation adapter one attempt with coarse setting and local transient position',()=>{
 let calls=0,passed,results=[];
 const geo={getCurrentPosition(ok,fail,options){calls++;assert.deepEqual(options,{enableHighAccuracy:false,timeout:8000,maximumAge:0});ok({coords:{latitude:60,longitude:15,accuracy:300}});ok({coords:{latitude:1,longitude:2,accuracy:9}});fail();}};
 q.locationAttempt(geo,v=>{passed=v;return resolved('2582')},r=>results.push(r));
 assert.equal(calls,1);assert.deepEqual(passed,{latitude:60,longitude:15,accuracy:300});assert.deepEqual(results,[resolved('2582')]);
});
test('location errors or invalid coordinates do not invoke resolver',()=>{
 for(const geo of [null,{getCurrentPosition(ok,fail){fail();}},{getCurrentPosition(){throw Error();}},...[[91,0,1],[0,181,1],[0,0,0],[0,0,20001],[NaN,0,1]].map(([latitude,longitude,accuracy])=>({getCurrentPosition(ok){ok({coords:{latitude,longitude,accuracy}});}}))]){
  let count=0,result='unset';q.locationAttempt(geo,()=>{count++;},r=>result=r);assert.equal(count,0);assert.equal(result,null);
 }
});
test('preference v1 retained without write; automatic code not persisted to v2',()=>{
 const s=storage({[oldKey]:JSON.stringify({version:1,referenceYear:2026,municipality:'2582',category:'forest'})});
 const pref=q.comboPrefs(d,s);assert.equal(pref.load().value.municipality,'2582');assert.equal(s.writes.length,0);
 pref.save('AUTO','animals');assert.deepEqual(JSON.parse(s.values.get(key)),{version:2,referenceYear:2026,municipality:'AUTO',category:'animals'});
 pref.reset();assert.equal(pref.load().value.municipality,'AUTO');assert.equal(s.values.has(oldKey),true);
});
test('storage unavailable or invalid fails to AUTO; no rewrite',()=>{
 for(const s of [storage({[key]:'bad'}),storage({[key]:JSON.stringify({version:2,referenceYear:2026,municipality:'2582',category:'all',latitude:9})})]){
  assert.equal(q.comboPrefs(d,s).load().value.municipality,'AUTO');assert.equal(s.writes.length,0);
 }
 assert.equal(q.comboPrefs(d,null).load().value.municipality,'AUTO');
});
for(const width of [320,390])test(width+' actual inline mock DOM single field, keyboard, mouse, no-match, filtering and navigation',()=>{
 const r=run(width);assert.equal(r.el('municipality').value,'Stockholm');
 assert.match(r.el('location-status').textContent,/offlineprovet/);
 assert.equal(r.store.writes.length,0);assert.match(r.markup,/role="combobox"/);assert.doesNotMatch(r.markup,/municipality-search|<select id="municipality"/);
 r.click('municipality-arrow');assert.equal(r.el('municipality').attrs['aria-expanded'],'true');
 r.type('nord');assert.match(r.el('municipality-options').innerHTML,/Nordmaling/);assert.doesNotMatch(r.el('municipality-options').innerHTML,/Stockholm/);assert.doesNotMatch(r.el('municipality-options').innerHTML,/>[^<]*\(\d{4}\)<|<small>/);assert.equal(r.el('municipality-count').textContent,'2 av 290 kommuner');assert.match(r.markup,/placeholder="Sök kommun"/);
 r.press('ArrowDown');assert.equal(r.el('municipality').attrs['aria-activedescendant'],'municipality-option-0');r.press('Enter');
 assert.equal(r.el('municipality').value,'Nordanstig');assert.equal(JSON.parse(r.store.values.get(key)).municipality,d.municipalities.find(x=>x.name==='Nordanstig').code);
 r.click('municipality');r.type('no such municipality');assert.match(r.el('municipality-count').textContent,/Inga kommuner/);r.press('Escape');assert.equal(r.el('municipality').value,'Nordanstig');
 r.click('municipality-arrow');r.type('2582');r.choose('2582');assert.equal(r.el('municipality').value,'Boden');assert.match(r.markup,/data-id="X08"/);
 r.action('nav','explore');assert.equal(r.el('municipality').value,'Boden');
 r.click('municipality');r.type('alla');r.choose('ALL');assert.equal(r.el('municipality').value,'Alla kommuner');
 assert.equal(q.candidate(width),r.html);assert.equal(r.html.match(/<meta http-equiv="Content-Security-Policy"[^>]+>/)[0],p.candidate(width).match(/<meta http-equiv="Content-Security-Policy"[^>]+>/)[0]);
 const parentData=JSON.parse(p.candidate(width).split('\nconst data=')[1].split(';bindFilters(')[0]);assert.deepEqual(data(r.html),parentData);
 assert.doesNotMatch(r.html,/getCurrentPosition|navigator\.geolocation|\bfetch\(|XMLHttpRequest/);
});
test('auto resolution wins only before manual selection; saved manual prevents startup lookup',()=>{
 let cb,attempts=0;const r=run(390,storage(),fn=>{attempts++;cb=fn;});
 assert.equal(attempts,1);cb(resolved('2582'));assert.equal(r.el('municipality').value,'Boden');
 assert.equal(r.store.writes.length,0);r.action('category','forest');assert.equal(JSON.parse(r.store.values.get(key)).municipality,'AUTO');
 r.action('auto-municipality');const delayed=cb;r.click('municipality');r.type('0180');r.choose('0180');delayed(resolved('2582'));assert.equal(r.el('municipality').value,'Stockholm');
 const restored=run(390,r.store,()=>{throw Error('must not request')});assert.equal(restored.el('municipality').value,'Stockholm');assert.match(restored.el('location-status').textContent,/Sparat/);
});
test('unknown position and reset fallback, no implicit auto code persistence',()=>{
 let cb;const r=run(390,storage(),fn=>{cb=fn;});
 cb({status:'abroad'});assert.equal(r.el('municipality').value,'Stockholm');assert.match(r.el('location-status').textContent,/utanför Sverige/);
 r.click('municipality');r.type('2580');r.choose('2580');
 r.action('reset-preferences');cb(null);assert.equal(r.el('municipality').value,'Stockholm');assert.equal(JSON.parse(r.store.values.get(key)).municipality,'AUTO');
});
