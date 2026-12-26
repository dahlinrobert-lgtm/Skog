'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const a=require('./pm035-v2-integrated-map.cjs'),v1=require('./pm035-v1-map-interaction.cjs'),v2=require('./pm035-v2-change-motifs.cjs'),contrast=require('./pm035-v2-recognition.cjs'),s=a.readSources();
const data=w=>a.makeData(s,w);
test('four pins and inherited pins checked',()=>{
 a.verify(s);for(const n of Object.keys(s))assert.throws(()=>a.verify({...s,[n]:Buffer.concat([s[n],Buffer.from('x')])}),/pin mismatch/);
 assert.throws(()=>a.verify({...s,extra:Buffer.from('x')}),/source set mismatch/);
});
test('seven synthetic identities, distinct V1/V2/neutral categories with unchanged original art',()=>{
 for(const w of [320,390]){
  const d=data(w),old=v1.makeData(v1.readSources(),w);
  assert.equal(new Set(d.rows.map(r=>r.id)).size,7);
  assert.deepEqual(d.rows.map(r=>r.kind),['V1','V1','V1','V2','V2','V2','neutral']);
  for(const id of ['planned','completed','satellite']){
   const icon=d.artwork[id].color.replace(/^<svg x="0" y="0" width="36" height="24"/,'<svg');
   assert.equal(icon,old.art[id].svg);assert.equal(d.artwork[id].color,d.artwork[id].mono);
  }
  for(const id of Object.keys(v2.motifs)){
   assert.equal(d.artwork[id].color,v2.art(id,0,0,1));
   assert.equal(d.artwork[id].mono,v2.art(id,0,0,1).replace(/fill="#[0-9a-f]{6}"/g,'fill="'+contrast.ink+'"'));
  }
  assert.equal(d.artwork.neutral.color,d.artwork.neutral.mono);
  assert.match(d.artwork.neutral.color,/\?/);
 }
});
test('neutral and V1 evidence remain separate; no assigned method from generic V1',()=>{
 const d=data(390);assert.equal(d.rows[6].motif,'neutral');assert.equal(d.rows[6].label,'Metod okänd');assert.match(d.rows[6].status,/metod ej verifierad/);
 assert.match(d.rows[1].note,/Ingen antagen avverkningsmetod/);
 assert.match(d.rows[0].note,/Inte bevis/);assert.match(d.rows[2].note,/ej verifierat/);
});
test('128 state combinations preserve IDs and no stale or substituted current details',()=>{
 let count=0;
 for(const w of [320,390]){const d=data(w),m=a.model(d);
  for(const theme of ['light','dark'])for(const mode of ['color','mono'])for(const read of ['available','partial'])for(const selected of [null,...d.rows.map(r=>r.id)]){
   const state={theme,mode,read,selected},p=m.project(state);count++;assert.equal(p.writeAllowed,false);assert.equal(p.retainsPreviousComplete,true);
   if(read==='partial'){assert.equal(p.visible.length,0);assert.equal(p.selected,null);assert.equal(p.unavailable,selected!==null);}
   else{assert.equal(p.visible.length,7);assert.equal(p.selected?.id||null,selected);assert.equal(p.unavailable,false);}
  }
 }assert.equal(count,128);
});
test('marker boxes and selected outline inside frame, no overlap',()=>{
 for(const w of [320,390]){const d=data(w);
  for(const [i,r] of d.rows.entries()){
   assert.ok(r.x-45>=12&&r.x+45<=w-12&&r.y-28>=0&&r.y+28<=269);
   for(const q of d.rows.slice(i+1))assert.ok(Math.abs(r.x-q.x)>=90||Math.abs(r.y-q.y)>=56);
  }
 }
});
test('selection survives theme/mono/partial and is restored only with complete test data',()=>{
 const d=data(320),m=a.model(d);let s=m.initial();
 for(const act of [{type:'select',id:'X07'},{type:'theme',id:'dark'},{type:'mode',id:'mono'},{type:'partial'}])s=m.transition(s,act);
 assert.equal(s.selected,'X07');assert.equal(m.project(s).selected,null);assert.throws(()=>m.transition(s,{type:'select',id:'X05'}));
 s=m.transition(s,{type:'restore'});assert.equal(m.project(s).selected.id,'X07');
 s=m.transition(s,{type:'clear'});assert.equal(m.project(s).selected,null);
});
test('invalid actions and states rejected',()=>{
 const m=a.model(data(390)),s=m.initial();
 for(const x of [{type:'select',id:'x'},{type:'theme',id:'__proto__'},{type:'mode',id:'color2'},{type:'restore'},null,{type:'write'}])assert.throws(()=>m.transition(s,x));
 for(const x of [{...s,extra:true},{...s,mode:'foo'},{...s,selected:'X00'}])assert.throws(()=>m.project(x));
});
test('no current marker or current detail on partial read; explicit caveat',()=>{
 const d=data(320),m=a.model(d),s=m.transition(m.transition(m.initial(),{type:'select',id:'X07'}),{type:'partial'}),v=a.view(d,s);
 for(const x of [v.preview,v.markup]){
  assert.doesNotMatch(x,/data-marker=|Metod okänd|data-id="X07"/);
  assert.match(x,/Inte bevis på noll förändringar/);assert.match(x,/Valt objekt otillgängligt/);
 }
});
test('native controls, exact scope and offline CSP; nested artwork not stretched',()=>{
 const h=a.html(data(320));assert.match(h,/connect-src 'none'/);assert.match(h,/\.map>svg\{/);assert.match(h,/class="marker"/);
 assert.doesNotMatch(h,/<script[^>]+src=|<link[^>]+href=|\bfetch\(|localStorage|<iframe/);
});
test('actual embedded script in fake DOM: marker, theme, mode, partial, recovery',()=>{
 let cb,focus=0;const root={innerHTML:'',addEventListener:(type,fn)=>{assert.equal(type,'click');cb=fn;},contains:()=>true,querySelectorAll:()=>[],querySelector:()=>({focus:()=>focus++})};
 const h=a.html(data(320));vm.runInNewContext(h.match(/<script>([\s\S]*?)<\/script>/)[1],{document:{getElementById:()=>root}});
 const click=(action,id)=>cb({target:{closest:()=>({dataset:{action,id}})}});
 click('select','X07');assert.match(root.innerHTML,/Ingen V2-typ tilldelad/);
 click('theme','dark');click('mode','mono');assert.match(root.innerHTML,/Ingen V2-typ tilldelad/);
 click('partial');assert.match(root.innerHTML,/Valt objekt otillgängligt/);
 click('restore');assert.match(root.innerHTML,/Ingen V2-typ tilldelad/);assert.equal(focus,5);
});
test('checked-in deterministic 390 unknown preview and distinct theme mode',()=>{
 let d=data(390),m=a.model(d),s=m.transition(m.initial(),{type:'select',id:'X07'});
 assert.equal(a.view(d,s).preview,fs.readFileSync(path.join(__dirname,'pm035-v2-integrated-map-preview.svg'),'utf8'));
 assert.notEqual(a.view(d,s).preview,a.view(d,m.transition(s,{type:'theme',id:'dark'})).preview);
});
