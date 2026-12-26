'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const q=require('./pm035-municipality-register-candidate.cjs'),parent=require('./pm035-flow-start-filter-candidate.cjs');
const rows=q.parseRegister(fs.readFileSync(q.sourcePath));
test('exact SCB 2026 register: 290 unique codes and names, Swedish order, leading zero preserved',()=>{
 assert.equal(rows.length,290);assert.equal(new Set(rows.map(r=>r.code)).size,290);assert.equal(new Set(rows.map(r=>r.name)).size,290);
 assert.equal(rows.find(r=>r.name==='Upplands Väsby').code,'0114');
 assert.equal(rows.find(r=>r.name==='Luleå').code,'2580');
 assert.equal(rows.find(r=>r.name==='Boden').code,'2582');
 assert.equal(rows.find(r=>r.name==='Umeå').code,'2480');
 assert.equal(rows.find(r=>r.name==='Nordmaling').code,'2401');
 assert(rows.every((r,i)=>i===0||rows[i-1].name.localeCompare(r.name,'sv-SE')<=0));
 const altered=Buffer.from(fs.readFileSync(q.sourcePath));altered[10]^=1;assert.throws(()=>q.parseRegister(altered));
});
test('name, diacritic tolerant and partial code lookup; unknown query is empty',()=>{
 const d={municipalities:rows};
 for(const term of ['Luleå','lulea','2580','  LULEÅ  '])assert.deepEqual(q.queryMunicipalities(d,term),[{code:'2580',name:'Luleå'}]);
 assert(q.queryMunicipalities(d,'01').some(r=>r.code==='0114'));
 assert.equal(q.queryMunicipalities(d,'').length,290);assert.equal(q.queryMunicipalities(d,'no match !').length,0);
 assert.throws(()=>q.queryMunicipalities(d,'x'.repeat(65)));assert.throws(()=>q.queryMunicipalities(d,null));
});
test('selected code remains visible on excluding search; no implicit selection or invented code',()=>{
 const d={municipalities:rows},p=q.municipalityOptions(d,'2580','Boden');
 assert.equal(p.count,1);assert.match(p.markup,/value="2580" selected>Luleå · valt, utanför sökning/);assert.match(p.markup,/value="2582">Boden/);
 const n=q.municipalityOptions(d,'ALL','no match !');assert.equal(n.count,0);assert.equal(n.markup,'<option value="ALL" selected>Alla kommuner</option>');
 assert.throws(()=>q.municipalityOptions(d,'9999',''));assert.throws(()=>q.municipalityOptions(d,'Luleå',''));
});
function harness(html){
 let markup='',select=null,search=null,count=null,buttons=[],lastFocus=null,events={};
 const el=desc=>({focus:()=>{lastFocus=desc}});
 const app={
  get innerHTML(){return markup},
  set innerHTML(value){
   markup=value;
   const opts=value.match(/<select id="municipality">([\s\S]*?)<\/select>/);
   select=opts?{...el('#municipality'),innerHTML:opts[1]}:null;
   search=opts?{...el('#municipality-search'),value:''}:null;count=opts?{textContent:''}:null;
   buttons=[...value.matchAll(/<button\b[^>]*>/g)].map(m=>{const attr=name=>m[0].match(new RegExp('(?:^| )'+name+'="([^"]*)"'))?.[1];const dataset={action:attr('data-action'),id:attr('data-id')};return {...el(dataset.action+':'+dataset.id),dataset,tag:m[0],closest:()=>null};});
  },
  querySelector(sel){if(sel==='#municipality')return select;if(sel==='#municipality-search')return search;if(sel==='#municipality-count')return count;if(sel==='h1'||sel==='.detail'||sel==='.notice[role="status"]')return el(sel);return null;},
  querySelectorAll:()=>buttons,
  addEventListener:(type,fn)=>{assert(!events[type]);events[type]=fn;}
 };
 const script=html.split('<script>')[1].split('</script>')[0];
 const ctx=vm.createContext({document:{getElementById:id=>{assert.equal(id,'app');return app}}});
 vm.runInContext(script+'\n;globalThis.testData=data;globalThis.testModel=filterModel(data);',ctx,{timeout:2000});
 function click(action,id){const b=buttons.find(b=>b.dataset.action===action&&b.dataset.id===id);assert(b,'missing button '+action+'/'+id);events.click({target:{closest:()=>b}});}
 const serial=x=>JSON.parse(JSON.stringify(x));
 return {click,query:value=>events.input({target:{id:'municipality-search',value}}),change:value=>events.change({target:{id:'municipality',value}}),markup:()=>markup,options:()=>select?.innerHTML,count:()=>count?.textContent,search:()=>search?.value,focus:()=>lastFocus,data:serial(ctx.testData),model:ctx.testModel,serial};
}
for(const width of [320,390]){
 const html=q.candidate(width),old=parent.candidate(width);
 test(width+' original nine fictional rows and logo unchanged except verified code mapping',()=>{
  const d=q.applyRegister(parent.makeData(width),rows);assert.equal(d.logo,parent.makeData(width).logo);assert.deepEqual(d.rows.map(({municipalityCode,...r})=>r),parent.makeData(width).rows);
  assert(d.rows.every(r=>rows.some(m=>m.code===r.municipalityCode&&m.name===r.municipality)));
  assert.equal(html.match(/<meta http-equiv="Content-Security-Policy"[^>]+>/)[0],old.match(/<meta http-equiv="Content-Security-Policy"[^>]+>/)[0]);
  assert.equal(q.candidate(width),html);assert.doesNotMatch(html,/<script[^>]+src=|\bfetch\(|localStorage|sessionStorage|XMLHttpRequest/);
 });
 test(width+' every official code in all four categories: same visible IDs, no false coverage',()=>{
  const {model:m,data:d,serial}=harness(html);
  for(const code of ['ALL',...rows.map(r=>r.code)])for(const category of Object.keys(d.categories)){
   let s=m.transition(m.initial(),{type:'municipality',id:code});s=m.transition(s,{type:'category',id:category});
   const expected=d.rows.filter(r=>(code==='ALL'||r.municipalityCode===code)&&(category==='all'||r.category===category)).sort((a,b)=>b.date.localeCompare(a.date)||a.id.localeCompare(b.id)).map(r=>r.id);
   assert.deepEqual(serial(m.project(s).current.map(r=>r.id)),expected);
   assert.deepEqual(serial(m.project(m.transition(s,{type:'nav',id:'explore'})).current.map(r=>r.id)),expected);
   if(!expected.length)assert(m.project(s).completeEmpty);
  }
  for(const id of ['9999','Luleå','258','__proto__'])assert.throws(()=>m.transition(m.initial(),{type:'municipality',id}));
 });
 test(width+' actual inline DOM handlers: lookup, selected code, tab roundtrip, partial and restore',()=>{
  const h=harness(html);
  assert.equal((h.options().match(/<option /g)||[]).length,291);assert.match(h.count(),/^290 av 290/);
  h.query('lulea');assert.match(h.count(),/^1 av 290/);assert.match(h.options(),/value="2580">Luleå/);
  h.change('2580');assert.equal(h.focus(),'#municipality');assert.match(h.options(),/value="2580" selected/);
  h.query('Boden');assert.match(h.options(),/value="2580" selected>Luleå · valt, utanför sökning/);assert.match(h.options(),/value="2582">Boden/);
  h.click('nav','explore');assert.equal(h.search(),'Boden');assert.match(h.options(),/value="2580" selected/);assert.doesNotMatch(h.markup(),/data-marker="X08"/);
  h.change('2582');h.click('category','nature');assert.match(h.markup(),/data-marker="X08"/);
  h.click('partial');assert.match(h.markup(),/Antal händelser okänt/);assert.doesNotMatch(h.markup(),/data-marker=/);
  h.click('restore');assert.match(h.markup(),/data-marker="X08"/);
  h.click('nav','feed');assert.match(h.options(),/value="2582" selected/);assert.match(h.markup(),/data-action="select" data-id="X08"/);
  h.change('0114');assert.match(h.markup(),/Inga matchande fiktiva exempel/);assert.doesNotMatch(h.markup(),/data-action="select"/);
 });
}
