'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {pins,readSources,makeData,journeyModel,html}=require('./pm035-integrated-journey.cjs');
const integrated=require('./pm035-v2-integrated-map.cjs');
for(const w of [320,390]){
 const d=makeData(readSources(),w),m=journeyModel(d);
 const t=(s,type,id)=>m.transition(s,{type,id});
 test(w+' exact integrated identity/artwork',()=>{const original=integrated.makeData(integrated.readSources(),w);assert.deepEqual(d.rows,original.rows);assert.deepEqual(d.artwork,original.artwork);});
 test(w+' start/feed/map/watch roundtrip',()=>{let s=t(m.initial(),'open','X03');assert.equal(s.page,'feed');s=t(s,'map','X03');assert.equal(s.page,'explore');s=t(s,'toggle','X03');s=t(s,'nav','watch');assert.deepEqual(m.project(s).saved.map(x=>x.id),['X03','X07']);s=t(s,'map','X03');s=t(s,'open','X03');assert.equal(m.project(s).selection.status,'Möjlig observation');s=t(s,'toggle','X03');assert.deepEqual(s.watched,['X07']);});
 test(w+' partial retains selection and watched without presenting stale data',()=>{let s=t(m.initial(),'map','X07');s=t(s,'partial');const p=m.project(s);assert.deepEqual(p.current,[]);assert.equal(p.selection,null);assert.equal(p.unavailable,true);assert.deepEqual(p.saved,[{id:'X07',current:null}]);assert.throws(()=>t(s,'toggle','X07'));assert.throws(()=>t(s,'open','X01'));s=t(s,'nav','watch');assert.equal(s.selected,'X07');s=t(s,'restore');assert.equal(m.project(s).selection.id,'X07');assert.equal(m.project(s).writeAllowed,false);assert.equal(m.project(s).alertsAllowed,false);});
 test(w+' invalid state and actions fail closed',()=>{assert.throws(()=>m.project({...m.initial(),watched:['X07','X07']}));assert.throws(()=>m.project({...m.initial(),selected:'bogus'}));assert.throws(()=>t(m.initial(),'toggle','X07'));assert.throws(()=>t(m.initial(),'nav','unknown'));});
 test(w+' themes and selection preserved independently',()=>{let s=t(m.initial(),'map','X05');s=t(s,'theme','dark');s=t(s,'mode','mono');s=t(s,'nav','feed');assert.equal(s.selected,'X05');assert.equal(s.theme,'dark');assert.equal(s.mode,'mono');assert.equal(d.artwork.planned.mono,d.artwork.planned.color);});
 test(w+' deterministic standalone HTML with denied network',()=>{const a=html(d);assert.equal(a,html(d));assert.match(a,/connect-src 'none'/);assert.doesNotMatch(a,/<script[^>]+src=|localStorage|sessionStorage|fetch\(/);});
}
for(const name of Object.keys(pins))test('reject altered '+name,()=>{const s=readSources();s[name]=Buffer.concat([s[name],Buffer.from('x')]);assert.throws(()=>makeData(s,390),/source pin mismatch/);});
test('reject missing source or unsupported width',()=>{assert.throws(()=>makeData({},390));assert.throws(()=>makeData(readSources(),400));});
for(const w of [320,390])test(w+' embedded script drives all four views without browser claims',()=>{
 const vm=require('node:vm'),data=makeData(readSources(),w),doc=html(data);
 const script=doc.split('<script>')[1].split('</script>')[0];
 let clickListener;const app={innerHTML:'',addEventListener:(type,fn)=>{assert.equal(type,'click');clickListener=fn;},querySelectorAll:()=>[],querySelector:()=>({focus(){}})};
 vm.runInNewContext(script,{document:{getElementById:id=>{assert.equal(id,'app');return app;}}});
 const click=(action,id)=>clickListener({target:{closest:()=>({dataset:{action,id}})}});
 assert.match(app.innerHTML,/<h1 tabindex="-1">Start/);click('open','X03');assert.match(app.innerHTML,/<h1 tabindex="-1">Flöde/);assert.match(app.innerHTML,/Orsak eller utfall ej verifierat/);
 click('map','X03');assert.match(app.innerHTML,/<h1 tabindex="-1">Utforska/);assert.match(app.innerHTML,/data-marker="X03"/);
 click('toggle','X03');click('nav','watch');assert.match(app.innerHTML,/<h1 tabindex="-1">Min bevakning/);assert.match(app.innerHTML,/data-action="map" data-id="X03"/);
 click('map','X03');click('partial');assert.doesNotMatch(app.innerHTML,/data-marker=|class="detail"/);assert.match(app.innerHTML,/Ingen ersättning väljs/);
 click('nav','watch');assert.match(app.innerHTML,/Tidigare sparat provobjekt X03/);assert.doesNotMatch(app.innerHTML,/data-action="map"/);
 click('restore');click('map','X03');click('toggle','X03');click('nav','watch');assert.doesNotMatch(app.innerHTML,/data-action="map" data-id="X03"/);
});
