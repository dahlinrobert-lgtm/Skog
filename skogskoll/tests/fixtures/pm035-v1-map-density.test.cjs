'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const {groups,initial,transition,render,html}=require('./pm035-v1-map-density.cjs');
const previous=require('./pm035-v1-map-legend.cjs');
const read=f=>fs.readFileSync(path.join(__dirname,f));
const a=read('pm035-symbol-library-candidate.html'),b=read('pm035-symbol-refinement-candidate.html'),c=read('pm035-protection-case-candidate.html');
const icons=s=>[...s.matchAll(/<svg x="[^"]+" y="[^"]+" width="[^"]+" height="[^"]+"[^>]*>[\s\S]*?<\/svg>/g)].map(m=>m[0]);
const art=s=>s.replace(/^<svg x="[^"]+" y="[^"]+"/,'<svg');
const key=s=>s.group===null?'overview':s.selected===null?'group-'+s.group:'object-'+s.selected;
test('input pins fail closed and only approved review widths',()=>{
 for(let i=0;i<3;i++){const args=[a,b,c];args[i]=Buffer.concat([args[i],Buffer.from('x')]);assert.throws(()=>render(...args,320),/source pin mismatch/);}
 assert.throws(()=>groups(321),/invalid review width/);
});
for(const w of [320,390]){
 test(w+' 12 unique fictional objects, 6 non-overlapping markers, count conservation',()=>{
  const all=groups(w);
  assert.deepEqual(all.map(g=>g.id).sort(),['ABCD','EFG','H','I','JK','L']);
  assert.deepEqual(all.flatMap(g=>g.members.map(r=>r.id)).sort(),'ABCDEFGHIJKL'.split(''));
  for(const g of all){
   assert.ok(g.cx-30>=12&&g.cx+30<=w-12&&g.cy-23>=0&&g.cy+23<=235);
   for(const h of all.filter(x=>x.id!==g.id))assert.ok(Math.abs(g.cx-h.cx)>=60||Math.abs(g.cy-h.cy)>=46);
  }
  assert.deepEqual(groups(w),all);
 });
 test(w+' every state reachable, invalid and stale selection rejected, back and close deterministic',()=>{
  for(const g of groups(w)){
   const open=transition(w,initial(),{type:'open',id:g.id});
   if(g.members.length===1){assert.equal(open.selected,g.members[0].id);assert.deepEqual(transition(w,open,{type:'back'}),initial());}
   else{
    assert.equal(open.selected,null);
    for(const r of g.members){
     const selected=transition(w,open,{type:'select',id:r.id});
     assert.equal(selected.selected,r.id);
     assert.deepEqual(transition(w,selected,{type:'back'}),open);
     assert.deepEqual(transition(w,selected,{type:'close'}),initial());
    }
   }
  }
  const open=transition(w,initial(),{type:'open',id:'EFG'});
  assert.throws(()=>transition(w,open,{type:'select',id:'A'}),/not in open group/);
  assert.throws(()=>transition(w,{group:'EFG',selected:'A'},{type:'close'}),/invalid state/);
  assert.throws(()=>transition(w,initial(),{type:'open',id:'garbage'}),/unknown group/);
  assert.throws(()=>transition(w,initial(),{type:'select',id:'F'}),/invalid action/);
 });
 test(w+' selected and grouped views keep each individual source status, exact source artwork',()=>{
  const old=previous.build(a,b,c,w);
  const oldArt=icons(old).map(art);
  const group=transition(w,initial(),{type:'open',id:'EFG'});
  const list=render(a,b,c,w,group);
  for(const [id,status] of [['E','Möjlig observation'],['F','Okänd / ofullständig'],['G','Komplett observation']]){
   const segment=list.slice(list.indexOf('data-list-item="'+id+'"')).split('\n</g>')[0];
   assert.ok(segment.includes(status),id);
  }
  for(const g of groups(w)){
   const open=transition(w,initial(),{type:'open',id:g.id});
   for(const r of g.members){
    const state=g.members.length===1?open:transition(w,open,{type:'select',id:r.id});
    const svg=render(a,b,c,w,state);
    const detail=svg.slice(svg.indexOf('data-selected="'+r.id+'"'));
    assert.equal((svg.match(/data-selected=/g)||[]).length,1);
    assert.ok(detail.includes(r.status)&&detail.includes(r.note)&&detail.includes('Ingen kundvisningsrättighet verifierad.'));
    for(const icon of icons(svg))assert.ok(oldArt.includes(art(icon)),'symbol artwork/size drift');
   }
  }
  const svg=render(a,b,c,w);
  assert.equal(svg,render(a,b,c,w));
  assert.equal((svg.match(/data-marker=/g)||[]).length,6);
  assert.doesNotMatch(svg,/Registrerad uppgift|Möjlig observation|Komplett observation|Okänd \/ ofullständig/);
  assert.match(svg,/Grupper visar bara antal – inte källstatus/);
  assert.match(svg,/data-geometry="synthetic-area"/);
  assert.match(svg,/H: påhittad yta, ingen verklig gräns/);
 });
 test(w+' all HTML navigation targets are unique, reachable, offline and use native controls',()=>{
  const page=html(a,b,c,w);
  assert.equal(page,html(a,b,c,w));
  const sections=[...page.matchAll(/<section data-view="([^"]+)"([^>]*)>([\s\S]*?)<\/section>/g)];
  const names=new Set(sections.map(m=>m[1]));
  assert.equal(names.size,16);
  assert.equal(sections.length,names.size);
  assert.equal(sections.filter(m=>!m[2].includes('hidden')).length,1);
  const reachable=new Set(['overview']);
  for(let i=0;i<sections.length;i++)for(const [_,name,__,body] of sections)if(reachable.has(name))for(const m of body.matchAll(/<button type="button" data-next="([^"]+)"/g)){assert.ok(names.has(m[1]));reachable.add(m[1]);}
  assert.deepEqual(reachable,names);
  for(const [,name,,body] of sections){
   const all=groups(w),g=all.find(p=>name==='group-'+p.id||p.members.some(r=>name==='object-'+r.id));
   const state=name==='overview'?initial():{group:g.id,selected:name.startsWith('object-')?name.slice(7):null};
   const allowed=state.group===null?all.map(p=>key(transition(w,state,{type:'open',id:p.id}))):state.selected===null?[...g.members.map(r=>key(transition(w,state,{type:'select',id:r.id}))),'overview']:[key(transition(w,state,{type:'back'})),'overview'];
   assert.deepEqual([...body.matchAll(/data-next="([^"]+)"/g)].map(m=>m[1]),allowed);
  }
  assert.match(page,/connect-src 'none'/);
  assert.doesNotMatch(page,/<(?:iframe|image|link|form)\b|\b(?:src|href)\s*=|url\(/i);
  const script=page.match(/<script>([\s\S]*?)<\/script>/)[1];
  assert.doesNotThrow(()=>new vm.Script(script));
 });
}
test('actual embedded click listener with minimal fake DOM toggles only known views and focuses heading',()=>{
 const script=html(a,b,c,320).match(/<script>([\s\S]*?)<\/script>/)[1];
 let listener,focused;
 const views=['overview','group-EFG','object-F'].map(name=>({dataset:{view:name},hidden:name!=='overview',querySelector:()=>({focus:()=>{focused=name;}})}));
 const document={addEventListener:(type,fn)=>{assert.equal(type,'click');listener=fn;},querySelectorAll:()=>views};
 vm.runInNewContext(script,{document});
 const click=next=>listener({target:{closest:()=>({dataset:{next}})}});
 click('group-EFG');assert.deepEqual(views.map(v=>v.hidden),[true,false,true]);assert.equal(focused,'group-EFG');
 click('object-F');assert.deepEqual(views.map(v=>v.hidden),[true,true,false]);assert.equal(focused,'object-F');
 click('unknown');assert.deepEqual(views.map(v=>v.hidden),[true,true,false]);assert.equal(focused,'object-F');
 click('overview');assert.deepEqual(views.map(v=>v.hidden),[false,true,true]);assert.equal(focused,'overview');
});
