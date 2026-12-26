'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const density=require('./pm035-v1-map-density.cjs');
const {initial,key,transition,actions,graph,project,render,html}=require('./pm035-v1-map-watch-journey.cjs');
const read=f=>fs.readFileSync(path.join(__dirname,f));
const a=read('pm035-symbol-library-candidate.html'),b=read('pm035-symbol-refinement-candidate.html'),c=read('pm035-protection-case-candidate.html');
const pick=id=>transition(initial(),{type:'select',id});
const watch=s=>transition(s,{type:'watch'});
const partial=s=>transition(s,{type:'partial'});
const icons=s=>[...s.matchAll(/<svg x="[^"]+" y="[^"]+" width="[^"]+" height="[^"]+"[^>]*>[\s\S]*?<\/svg>/g)].map(m=>m[0].replace(/^<svg x="[^"]+" y="[^"]+"/,'<svg'));
test('input pins fail closed even when latest selection unavailable; only approved widths',()=>{
 for(let i=0;i<3;i++){const args=[a,b,c];args[i]=Buffer.concat([args[i],Buffer.from('x')]);assert.throws(()=>render(...args,320,partial(pick('E'))),/source pin mismatch/);}
 assert.throws(()=>render(a,b,c,321),/invalid review width/);
});
test('all 16 precomputed states reachable with correct explicit navigation',()=>{
 const g=graph();assert.equal(g.size,16);
 const reachable=new Set([key(initial())]);
 for(let i=0;i<g.size;i++)for(const [k,{state,links}] of g)if(reachable.has(k)){
  assert.deepEqual(links.map(l=>[l.action,l.label]),actions(state));
  for(const l of links){assert.equal(l.next,key(transition(state,l.action)));assert.ok(g.has(l.next));reachable.add(l.next);}
 }
 assert.deepEqual(reachable,new Set(g.keys()));
});
test('unknown, stale, premature and mutation actions denied',()=>{
 for(const bad of [{type:'select',id:'A'},{type:'select',id:'bad'},{type:'create'},{type:'activate'},{type:'pause'},{type:'notify'},{type:'back'}])assert.throws(()=>transition(initial(),bad),/invalid journey action/);
 assert.throws(()=>transition(partial(initial()),{type:'select',id:'E'}),/invalid journey action/);
 assert.throws(()=>watch(partial(pick('E'))),/selection unavailable/);
 assert.throws(()=>transition(pick('E'),{type:'select',id:'F'}),/invalid journey action/);
 assert.throws(()=>transition({view:'detail',selected:null,read:'available'},{type:'map'}),/invalid journey state/);
});
for(const w of [320,390]){
 test(w+' complete route preserves original selected identity and independent evidence/area status',()=>{
  const baseline=project(w,initial()).areas;
  assert.deepEqual(baseline.map(a=>a.status),['Aktiv','Pausad','Status okänd']);
  for(const id of ['E','F','G']){
   const s=pick(id),p=project(w,s),src=density.groups(w).find(g=>g.id==='EFG').members.find(r=>r.id===id);
   assert.deepEqual(p.selected,src);
   const ws=watch(s),wp=project(w,ws);
   assert.deepEqual(wp.draft,{kind:'area-search',reference:id});
   assert.deepEqual(wp.areas,baseline);
   assert.equal(wp.writeAllowed,false);assert.equal(wp.notificationsAllowed,false);
   assert.deepEqual(transition(ws,{type:'back'}),s);
   assert.deepEqual(transition(ws,{type:'map'}),initial());
  }
 });
 test(w+' partial clears projection/draft, preserves prior complete flag and existing test watch rows, no stale selection',()=>{
  const baseline=project(w,initial()).areas;
  for(const id of ['E','F','G'])for(const s of [pick(id),watch(pick(id))]){
   const ps=partial(s),p=project(w,ps);
   assert.equal(p.available,false);assert.equal(p.selected,null);assert.equal(p.draft,null);
   assert.equal(p.retainedPreviousComplete,true);assert.equal(p.writeAllowed,false);
   assert.equal(p.notificationsAllowed,false);assert.deepEqual(p.areas,baseline);
   const svg=render(a,b,c,w,ps);
   assert.doesNotMatch(svg,/data-detail=|data-draft=|data-marker=|data-object=|Satellitobservation|Björkmotiv|Blandskog|Möjlig observation|Komplett observation/);
   assert.match(svg,/Tidigare komplett underlag bevaras/);
   assert.match(svg,/Inte bevis på borttagning/);
   assert.match(svg,/eller noll förändringar/);
   assert.deepEqual(transition(ps,{type:'restore'}),s);
  }
  const back=transition(partial(watch(pick('E'))),{type:'back'});
  assert.equal(back.selected,'E');assert.equal(project(w,back).selected,null);
 });
 test(w+' exact pinned map and selected artwork, visible status and no write claim',()=>{
  const group=density.transition(w,density.initial(),{type:'open',id:'EFG'});
  const old=density.render(a,b,c,w,group),map=render(a,b,c,w);
  assert.deepEqual(icons(map),icons(old).slice(0,3));
  assert.equal((map.match(/data-marker=/g)||[]).length,6);
  for(const id of ['E','F','G']){
   const s=pick(id),p=project(w,s),svg=render(a,b,c,w,s);
   const source=density.render(a,b,c,w,density.transition(w,group,{type:'select',id}));
   assert.equal(icons(svg).length,1);assert.equal(icons(svg)[0],icons(source).at(-1));
   assert.ok(svg.includes(p.selected.status));assert.ok(svg.includes(p.selected.note));
   assert.match(svg,/Ingen bevakning skapas från objektet/);
   const watchSvg=render(a,b,c,w,watch(s));
   assert.match(watchSvg,/Ingen verifierad områdesgeometri/);
   assert.match(watchSvg,/Skapa\/aktivera är inte tillgängligt/);
   assert.match(watchSvg,/Bevakningsstatus är inte källstatus/);
   assert.doesNotMatch(watchSvg,/Möjlig observation|Komplett observation|Okänd \/ ofullständig/);
  }
  for(const {state} of graph().values()){
   assert.match(render(a,b,c,w,state),/Ingen kundvisningsrättighet verifierad/);
   assert.doesNotMatch(render(a,b,c,w,state),/<script\b|\b(?:src|href)\s*=|url\(/i);
  }
 });
 test(w+' HTML navigation targets exact state graph, no mutation controls or external resources',()=>{
  const page=html(a,b,c,w),g=graph();
  assert.equal(page,html(a,b,c,w));
  const sections=[...page.matchAll(/<section data-view="([^"]+)"([^>]*)>([\s\S]*?)<\/section>/g)];
  assert.equal(sections.length,g.size);
  assert.equal(sections.filter(m=>!m[2].includes('hidden')).length,1);
  assert.equal(new Set(sections.map(m=>m[1])).size,g.size);
  for(const [,name,,body] of sections)assert.deepEqual([...body.matchAll(/<button type="button" data-next="([^"]+)"[^>]*>/g)].map(m=>m[1]),g.get(name).links.map(l=>l.next));
  assert.match(page,/connect-src 'none'/);
  assert.doesNotMatch(page,/<(?:iframe|image|link|form)\b|\b(?:src|href)\s*=|url\(|localStorage|sessionStorage|fetch\(/i);
  assert.doesNotMatch(page,/<button[^>]*>(?:Skapa|Aktivera|Pausa|Spara|Avisera)/);
 });
}
test('embedded click listener with minimal fake DOM follows map/detail/watch/partial/back and focuses heading',()=>{
 const script=html(a,b,c,320).match(/<script>([\s\S]*?)<\/script>/)[1];
 let listener,focused;
 const views=[...graph().keys()].map(name=>({dataset:{view:name},hidden:name!==key(initial()),querySelector:()=>({focus:()=>{focused=name;}})}));
 vm.runInNewContext(script,{document:{addEventListener:(type,fn)=>{assert.equal(type,'click');listener=fn;},querySelectorAll:()=>views}});
 for(const name of ['detail-E-available','watch-E-available','watch-E-partial','detail-E-partial','map-none-partial','map-none-available']){
  listener({target:{closest:()=>({dataset:{next:name}})}});
  assert.deepEqual(views.filter(v=>!v.hidden).map(v=>v.dataset.view),[name]);assert.equal(focused,name);
 }
 listener({target:{closest:()=>({dataset:{next:'unknown'}})}});
 assert.equal(focused,'map-none-available');
});
