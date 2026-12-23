'use strict';
// Manual offline regression: execute actual inline script against synthetic DOM.
// This is not a live browser, accessibility audit, production map or source call.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const html=fs.readFileSync(path.join(__dirname,'sentinel-laser-shared-review-presentation.html'),'utf8');
assert.doesNotMatch(html,/<(?:img|iframe|link|object|embed)\b|\b(?:src|href|action)\s*=|@import|\bfetch\s*\(|\bXMLHttpRequest\b/i);
assert.match(html,/connect-src 'none'/);
const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(x=>x[1]);
assert.equal(new Set(ids).size,ids.length);
const payload=JSON.parse(html.match(/<script type="application\/json" id="fixture-data">([\s\S]*?)<\/script>/)[1]);
const script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
class E{
  constructor(){this.children=[];this.handlers={};this.attributes={};this.dataset={};this.textContent='';this.hidden=false;this.checked=false;}
  append(...nodes){this.children.push(...nodes);}
  replaceChildren(...nodes){this.children=nodes;}
  addEventListener(k,f){this.handlers[k]=f;}
  emit(k){this.handlers[k]();}
  setAttribute(k,v){this.attributes[k]=v;}
  focus(){this.focused=true;}
}
function launch(report=payload){
  const el=Object.fromEntries(ids.map(k=>[k,new E()]));
  for(const key of ['clear','thin','unknown'])el[key].checked=true;
  el['fixture-data'].textContent=JSON.stringify(report);
  const document={getElementById:id=>el[id],createElement:()=>new E()};
  vm.runInNewContext(script,{document});
  return el;
}
const el=launch(),maps=()=>el['map-items'].children,list=()=>el['timeline-items'].children;
const refs=x=>x.map(n=>n.dataset.ref);
const text=n=>[n.textContent,...n.children.flatMap(x=>text(x))].join(' ');
const expected=payload.synthetic_shared_review.map_review_items.map(x=>x.preview_ref);
assert.deepEqual(refs(maps()),expected);assert.deepEqual(refs(list()),expected);
assert.match(el.status.textContent,/3 av 3/);
for(const [i,label] of ['Kalavverkningskandidat','Gallringskandidat','Obestämd observation'].entries()){
  assert(text(maps()[i]).includes(label));assert(text(list()[i]).includes(label));
  assert(text(list()[i]).includes('36/36 användbara testpixlar'));
}
maps()[1].emit('click');assert.equal(maps()[1].attributes['aria-pressed'],'true');
assert.equal(list()[1].attributes['aria-pressed'],'true');assert(maps()[1].focused);
assert.match(el['detail-text'].textContent,/Gallringskandidat.*2025-06-01.*2026-06-01.*inget åtgärdsdatum/);
list()[2].emit('click');assert.equal(maps()[2].attributes['aria-pressed'],'true');assert(list()[2].focused);
assert.match(el['detail-text'].textContent,/Orsak obestämd/);
el.unknown.checked=false;el.unknown.emit('change');
assert.deepEqual(refs(maps()),expected.slice(0,2));assert.deepEqual(refs(list()),expected.slice(0,2));
assert.match(el['detail-text'].textContent,/Välj en observation/);
el.clear.checked=false;el.clear.emit('change');
assert.deepEqual(refs(maps()),[expected[1]]);assert.deepEqual(refs(list()),[expected[1]]);
el.thin.checked=false;el.thin.emit('change');
assert.equal(maps().length,0);assert.equal(list().length,0);assert.equal(el['map-empty'].hidden,false);assert.equal(el['timeline-empty'].hidden,false);
assert.match(el.status.textContent,/0 av 3/);
el.unknown.checked=true;el.unknown.emit('change');
assert.deepEqual(refs(maps()),[expected[2]]);assert.deepEqual(refs(list()),[expected[2]]);
el.clear.checked=true;el.clear.emit('change');el.thin.checked=true;el.thin.emit('change');
assert.deepEqual(refs(maps()),expected);assert.deepEqual(refs(list()),expected);
const variants=[
  r=>r.customer_release_authorized=true,
  r=>r.customer_map_payload=[],
  r=>r.synthetic_shared_review.timeline_review_items.pop(),
  r=>r.synthetic_shared_review.timeline_review_items[0].category='fixture_review_thinning_candidate',
  r=>r.synthetic_shared_review.timeline_review_items[0].event_id='pretend_event',
  r=>r.synthetic_shared_review.map_review_items[0].local_extent.bounds=[0,0,9,9],
  r=>r.synthetic_shared_review.map_review_items[0].quality.total_pixels=0,
  r=>{r.synthetic_shared_review.map_review_items.reverse();r.synthetic_shared_review.timeline_review_items.reverse();},
  r=>{r.synthetic_shared_review.map_review_items[0].observation_period.treatment_date='2026-07-01';r.synthetic_shared_review.timeline_review_items[0].observation_period.treatment_date='2026-07-01';},
  r=>{r.synthetic_shared_review.map_review_items[0].category='__proto__';r.synthetic_shared_review.timeline_review_items[0].category='__proto__';},
  r=>{r.synthetic_shared_review.map_review_items[1]=r.synthetic_shared_review.map_review_items[0];r.synthetic_shared_review.timeline_review_items[1]=r.synthetic_shared_review.timeline_review_items[0];}
];
for(const mutate of variants){
  const wrong=structuredClone(payload);mutate(wrong);const blocked=launch(wrong);
  assert.equal(blocked['map-items'].children.length,0);assert.equal(blocked['timeline-items'].children.length,0);
  assert.equal(blocked.filters.disabled,true);assert.match(blocked.status.textContent,/kunde inte verifieras/);
  assert.equal(blocked['map-empty'].hidden,true);assert.equal(blocked['timeline-empty'].hidden,true);
}
console.log('PASS: shared review parity, selection, all filters, invalid input and no customer payload.');
