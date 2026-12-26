'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm');
const q=require('./pm035-event-row-candidate.cjs'),p=require('./pm035-filter-preferences-candidate.cjs');
function data(html){return JSON.parse(html.split('\nconst data=')[1].split(';bindFilters(')[0]);}
test('all nine rows explicitly synthetic and no freshness inferred from event date',()=>{
 const rows=data(q.candidate(390)).rows;
 assert.equal(rows.length,9);
 for(const r of rows){const e=q.rowEvidence(r);assert.equal(e.date,r.date);assert.equal(e.synthetic,true);assert.equal(e.freshness,'Aktualitet okänd');assert.match(q.rowFacts(r),/Fiktivt exempel/);}
});
test('unknown area and source survive; notification is not completed work; animal statistic not position',()=>{
 const rows=data(q.candidate(390)).rows;
 const e=id=>q.rowEvidence(rows.find(r=>r.id===id));
 assert.equal(e('X01').area,'12,4 ha');assert.match(e('X01').evidence,/inte utförd/);
 assert.equal(e('X07').source,'Okänd källa');assert.equal(e('X07').area,'Areal okänd');assert.match(e('X09').evidence,/inte djurposition/);
 assert.equal(e('X09').area,'Areal okänd');
});
test('foreign IDs or dates fail closed',()=>{
 for(const r of [null,{id:'__proto__',date:'2026-01-01'},{id:'X01',date:'2026-12-01'},{id:'X01',date:'<script>'}])assert.throws(()=>q.rowEvidence(r));
});
for(const width of [320,390]){
 test(width+' deterministic, parent data and CSP exact, actual inline rendering and filtered click',()=>{
  const html=q.candidate(width),old=p.candidate(width);
  assert.equal(q.candidate(width),html);
  assert.deepEqual(data(html),data(old));
  assert.equal(html.match(/<meta http-equiv="Content-Security-Policy"[^>]+>/)[0],old.match(/<meta http-equiv="Content-Security-Policy"[^>]+>/)[0]);
  let markup='',events={},opts={innerHTML:'',value:'',focus(){}},notice={textContent:''};
  const app={get innerHTML(){return markup},set innerHTML(x){markup=x},querySelector(s){return s==='#municipality'||s==='#municipality-search'?opts:s==='#municipality-count'||s==='#preference-status'?notice:null},querySelectorAll(){return []},addEventListener(k,f){events[k]=f}};
  vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],{document:{getElementById:()=>app}},{timeout:2000});
  assert.match(markup,/offline · 030/);assert.match(markup,/12,4 ha/);assert.match(markup,/Aktualitet okänd/);assert.match(markup,/<time datetime="2026-01-09">2026-01-09/);
  events.change({target:{id:'municipality',value:'2582'}});
  assert.doesNotMatch(markup,/data-action="select" data-id="X01"/);assert.match(markup,/data-action="select" data-id="X08"/);
  const b={dataset:{action:'select',id:'X08'},closest:()=>null};events.click({target:{closest:()=>b}});
  assert.match(markup,/class="detail"/);assert.match(markup,/Genomförande okänt/);
  assert.doesNotMatch(html,/<script[^>]+src=|\bfetch\(|XMLHttpRequest/);
 });
}
