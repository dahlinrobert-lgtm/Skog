'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm');
const q=require('./pm035-flow-start-filter-candidate.cjs'),old=require('./pm035-journey-selection-candidate.cjs'),parent=require('./pm035-integrated-journey.cjs');
function harness(html){
 let markup='',list=null,buttons=[],lastFocus=null,events={};
 const el=desc=>({focus:()=>{lastFocus=desc}});
 const app={
  get innerHTML(){return markup},
  set innerHTML(value){
   markup=value;
   const start=value.indexOf('<details>'),end=value.indexOf('</details>');
   list=start>=0?{open:false}:null;
   buttons=[...value.matchAll(/<button\b[^>]*>/g)].map(m=>{
    const tag=m[0], attr=name=>tag.match(new RegExp('(?:^| )'+name+'="([^"]*)"'))?.[1];
    const dataset={action:attr('data-action'),id:attr('data-id')},inside=start>=0&&m.index>start&&m.index<end;
    const desc=dataset.action+':'+(dataset.id||'')+':'+(inside?'list':tag.includes('class="marker"')?'marker':'other');
    return {...el(desc),tag,dataset,desc,closest:s=>s==='details'&&inside?list:null};
   });
  },
  querySelector(sel){
   if(sel==='details')return list;
   if(sel==='h1'||(sel==='#municipality'&&markup.includes('id="municipality"'))||(sel==='.detail'&&markup.includes('class="detail"'))||(sel==='.notice[role="status"]'&&markup.includes('class="notice" role="status"')))return el(sel);
   return null;
  },
  querySelectorAll:()=>buttons,
  addEventListener:(type,fn)=>{assert(!events[type]);events[type]=fn;}
 };
 vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],{document:{getElementById:id=>{assert.equal(id,'app');return app}}},{timeout:1000});
 const click=(action,id,place)=>{const b=buttons.find(b=>b.dataset.action===action&&b.dataset.id===id&&(!place||b.desc.endsWith(':'+place)));assert(b,'missing button '+action+'/'+id+'/'+place);events.click({target:{closest:()=>b}});};
 return {click,change:value=>events.change({target:{id:'municipality',value}}),markup:()=>markup,focus:()=>lastFocus,buttons:()=>buttons,list:()=>list};
}
for(const width of [320,390]){
 const data=q.makeData(width),m=q.filterModel(data);
 test(width+' preserves seven parent objects and logo; adds two explicit synthetic examples',()=>{
  const original=parent.makeData(parent.readSources(),width);
  assert.equal(data.logo,original.logo);assert.deepEqual(data.rows.slice(0,7).map(({municipality,category,date,...r})=>r),original.rows);
  assert.equal(data.rows.length,9);assert(data.rows.slice(7).every(r=>/Fiktiv/.test(r.status)));
  assert.equal(new Set(data.rows.map(r=>r.id)).size,9);
 });
 test(width+' all 20 filter combinations, ordered dates, identical feed/map IDs',()=>{
  for(const municipality of data.municipalities)for(const category of Object.keys(data.categories)){
   let s=m.transition(m.initial(),{type:'municipality',id:municipality});
   s=m.transition(s,{type:'category',id:category});
   const expected=data.rows.filter(r=>(municipality==='Alla kommuner'||r.municipality===municipality)&&(category==='all'||r.category===category)).sort((a,b)=>b.date.localeCompare(a.date)||a.id.localeCompare(b.id)).map(r=>r.id);
   assert.deepEqual(m.project(s).current.map(r=>r.id),expected);
   const getIds=markup=>[...markup.matchAll(/data-action="select" data-id="(X0[1-9])"/g)].map(x=>x[1]);
   assert.deepEqual(getIds(q.renderFiltered(data,s)),expected);
   const map=q.renderFiltered(data,m.transition(s,{type:'nav',id:'explore'}));
   assert.deepEqual([...new Set(getIds(map))].sort(),[...expected].sort());
   if(!expected.length){assert.match(map,/Inga matchande fiktiva kartobjekt/);assert.doesNotMatch(map,/Ofullständig läsning/);}
  }
 });
 test(width+' hidden selection clears without deleting saved objects; partial never becomes false zero',()=>{
  let s=m.initial();s=m.transition(s,{type:'select',id:'X03'});s=m.transition(s,{type:'toggle',id:'X03'});s=m.transition(s,{type:'category',id:'nature'});
  assert.equal(s.journey.selected,null);assert(s.journey.watched.includes('X03'));
  assert.throws(()=>m.transition(s,{type:'select',id:'X03'}));assert.throws(()=>m.transition(s,{type:'map',id:'X03'}));
  s=m.transition(s,{type:'municipality',id:'Luleå'});assert(m.project(s).completeEmpty);
  s=m.transition(s,{type:'partial'});assert(!m.project(s).completeEmpty);assert.equal(m.project(s).current.length,0);
  assert.match(q.renderFiltered(data,s),/Antal händelser okänt/);assert.doesNotMatch(q.renderFiltered(data,s),/0 fiktiva exempel/);
  s=m.transition(s,{type:'restore'});assert(m.project(s).completeEmpty);assert(s.journey.watched.includes('X03'));
 });
 test(width+' actual inline filter handlers: initial feed, dropdown, pressed state, map roundtrip and focus',()=>{
  const html=q.candidate(width),h=harness(html);
  assert.match(h.markup(),/<h1 tabindex="-1">Start<\/h1>/);assert.equal(h.buttons().filter(b=>b.dataset.action==='select').length,9);
  h.change('Boden');assert.equal(h.focus(),'#municipality');
  h.click('category','nature');assert.equal(h.focus(),'category:nature:other');
  assert.equal(h.buttons().filter(x=>x.dataset.action==='select').length,1);
  assert(h.buttons().find(b=>b.dataset.action==='category'&&b.dataset.id==='nature').tag.includes('aria-pressed="true"'));
  h.click('select','X08');assert.equal(h.focus(),'.detail');h.click('toggle','X08');h.click('map','X08');
  assert.match(h.markup(),/<option selected>Boden<\/option>/);assert.equal(h.buttons().filter(b=>b.dataset.action==='select').length,2);
  h.list().open=true;h.click('select','X08','list');h.click('clear');assert.equal(h.focus(),'select:X08:list');
  h.click('select','X08','marker');h.click('partial');assert.equal(h.focus(),'.notice[role="status"]');assert.doesNotMatch(h.markup(),/data-marker=|class="detail"/);
  h.click('restore');assert.equal(h.focus(),'.detail');h.click('open','X08');assert.equal(h.focus(),'h1');
  h.click('nav','watch');assert.match(h.markup(),/data-action="map" data-id="X08"/);assert.match(h.markup(),/sparat, utanför aktuellt filter/);
 });
 test(width+' deterministic output, original CSP and no external fetch or persistence',()=>{
  const html=q.candidate(width),earlier=old.candidate(old.source(),width);
  assert.equal(q.candidate(width),html);
  assert.equal(html.match(/<meta http-equiv="Content-Security-Policy"[^>]+>/)[0],earlier.match(/<meta http-equiv="Content-Security-Policy"[^>]+>/)[0]);
  assert.doesNotMatch(html,/<script[^>]+src=|<link\b|\bfetch\(|localStorage|sessionStorage|XMLHttpRequest/);
  const s=m.initial();for(const a of [{type:'category',id:'__proto__'},{type:'municipality',id:'unknown'},{type:'select',id:'X99'}])assert.throws(()=>m.transition(s,a));
 });
}
