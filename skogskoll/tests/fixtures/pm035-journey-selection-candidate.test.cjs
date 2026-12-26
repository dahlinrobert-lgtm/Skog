'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm');
const q=require('./pm035-journey-selection-candidate.cjs'),parent=require('./pm035-integrated-journey.cjs');
function harness(html){
 let markup='',list=null,buttons=[],lastFocus=null,listener;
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
    return {tag,dataset,desc,inside,closest:s=>s==='details'&&inside?list:null,focus:()=>{lastFocus=desc}};
   });
  },
  querySelector(sel){
   if(sel==='details')return list;
   if(sel==='h1'||(sel==='.detail'&&markup.includes('class="detail"'))||(sel==='.notice[role="status"]'&&markup.includes('class="notice" role="status"')))return {focus:()=>{lastFocus=sel}};
   return null;
  },
  querySelectorAll:()=>buttons,
  addEventListener:(type,fn)=>{assert.equal(type,'click');listener=fn;}
 };
 vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],{document:{getElementById:id=>{assert.equal(id,'app');return app}}},{timeout:1000});
 const click=(action,id,place)=>{const b=buttons.find(b=>b.dataset.action===action&&b.dataset.id===id&&(!place||b.desc.endsWith(':'+place)));assert(b,'missing button '+action+'/'+id+'/'+place);listener({target:{closest:()=>b}});};
 return {click,markup:()=>markup,focus:()=>lastFocus,buttons:()=>buttons,list:()=>list};
}
for(const width of [320,390]){
 const html=q.candidate(q.source(),width),old=parent.html(parent.makeData(parent.readSources(),width));
 test(width+' original CSS, CSP, data and map renderer unchanged',()=>{
  assert.equal(q.candidate(q.source(),width),html);
  assert.equal(html.split('<script>')[0],old.split('<script>')[0]);
  assert.equal(html.split('function render(data,s)')[0],old.split('function render(data,s)')[0]);
  assert.equal(html.split('const data=')[1].split(';\nfunction bindSelection')[0],old.split('const data=')[1].split(';const m=')[0]);
 });
 test(width+' feed and map list/markers expose explicit selected and unselected state',()=>{
  const h=harness(html);assert(h.buttons().filter(x=>x.dataset.action==='open').every(x=>!x.tag.includes('aria-pressed')));
  h.click('open','X03');assert.equal(h.focus(),'h1');
  let select=h.buttons().filter(b=>b.dataset.action==='select');assert.equal(select.length,7);
  assert(select.every(b=>b.tag.includes('aria-pressed="'+(b.dataset.id==='X03')+'"')));
  h.click('map','X03');select=h.buttons().filter(b=>b.dataset.action==='select');assert.equal(select.length,14);
  assert(select.every(b=>b.tag.includes('aria-pressed="'+(b.dataset.id==='X03')+'"')));
  assert.match(h.markup(),/aria-labelledby="selected-object-heading"/);
  h.click('select','X05','marker');assert.equal(h.focus(),'.detail');
  assert(h.buttons().filter(b=>b.dataset.action==='select').every(b=>b.tag.includes('aria-pressed="'+(b.dataset.id==='X05')+'"')));
 });
 test(width+' clearing marker selection returns to marker; list selection retains open list and returns there',()=>{
  const h=harness(html);h.click('nav','explore');h.click('select','X03','marker');h.click('clear');assert.equal(h.focus(),'select:X03:marker');
  h.list().open=true;h.click('select','X04','list');assert.equal(h.list().open,true);assert.equal(h.focus(),'.detail');
  h.click('toggle','X04');assert.equal(h.focus(),'toggle:X04:other');assert.equal(h.list().open,true);
  h.click('clear');assert.equal(h.focus(),'select:X04:list');assert.equal(h.list().open,true);
  assert(h.buttons().filter(b=>b.dataset.action==='select').every(b=>b.tag.includes('aria-pressed="false"')));
 });
 test(width+' partial focuses status, does not invent data, restores selected object',()=>{
  const h=harness(html);h.click('nav','explore');h.click('select','X03','marker');h.click('toggle','X03');h.click('partial');
  assert.equal(h.focus(),'.notice[role="status"]');assert.doesNotMatch(h.markup(),/data-marker=|class="detail"/);
  assert.match(h.markup(),/Ingen ersättning väljs/);h.click('restore');assert.equal(h.focus(),'.detail');assert.match(h.markup(),/Orsak eller utfall ej verifierat/);
  h.click('nav','watch');assert.equal(h.focus(),'h1');assert(h.buttons().filter(x=>x.dataset.action==='map').every(x=>!x.tag.includes('aria-pressed')));
  assert.match(h.markup(),/data-action="map" data-id="X03"/);
 });
 test(width+' theme control returns focus, list remains open; unrelated navigation uses heading',()=>{
  const h=harness(html);h.click('nav','explore');h.list().open=true;h.click('theme','dark');assert.equal(h.focus(),'theme:dark:other');assert(h.list().open);h.click('mode','mono');assert.equal(h.focus(),'mode:mono:other');h.click('nav','feed');assert.equal(h.focus(),'h1');assert.equal(h.list(),null);
 });
}
test('altered parent or ambiguous/missing derivation anchor rejected',()=>{assert.throws(()=>q.candidate(Buffer.from('not parent'),320));assert.throws(()=>q.replaceOnce('a a','a','b'));assert.throws(()=>q.replaceOnce('a','z','b'));assert.throws(()=>q.candidate(q.source(),321));});
