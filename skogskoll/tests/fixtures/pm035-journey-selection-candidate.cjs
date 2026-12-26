'use strict';
// Separate derivative of the exact merged journey, not a product runtime.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const parentPin='b2ad138b3383b5fc11b277930a44c6f4b77965bccf2fe66608d6369a8431c8fa';
const source=()=>fs.readFileSync(path.join(__dirname,'pm035-integrated-journey.cjs'));
function verify(bytes){
 assert(Buffer.isBuffer(bytes),'exact parent bytes required');
 assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),parentPin,'parent pin mismatch');
}
function replaceOnce(text,from,to){
 assert(from&&text.split(from).length===2,'exact derivation anchor required');
 return text.replace(from,()=>to);
}
// This function is serialized into the original sealed offline HTML script, not executed here.
function bindSelection(app,m,data,render){
 let s=m.initial(),origin='marker';
 function paint(keepList=false){
  app.innerHTML=render(data,s);
  const list=app.querySelector('details');
  if(list&&keepList)list.open=true;
 }
 function candidates(type,id){return [...app.querySelectorAll('button[data-action]')].filter(x=>x.dataset.action===type&&x.dataset.id===id);}
 function focus(target){(target||app.querySelector('h1'))?.focus();}
 paint();
 app.addEventListener('click',e=>{
  const b=e.target.closest('button[data-action]');if(!b)return;
  const type=b.dataset.action,id=b.dataset.id,previous=s,fromList=Boolean(b.closest('details'));
  const keepList=Boolean(app.querySelector('details')?.open);
  s=m.transition(s,{type,id});
  if(type==='select')origin=fromList?'list':'marker';
  else if(type==='map'||type==='open')origin='marker';
  paint(previous.page==='explore'&&s.page==='explore'&&keepList);
  if(['nav','open','map'].includes(type))return focus(app.querySelector('h1'));
  if(type==='select')return focus(app.querySelector('.detail'));
  if(type==='partial')return focus(app.querySelector('.notice[role="status"]'));
  if(type==='restore')return focus(app.querySelector('.detail')||app.querySelector('h1'));
  if(type==='clear'){
   const choices=candidates('select',previous.selected);
   if(s.page==='explore'&&origin==='list'){
    const list=app.querySelector('details');
    if(list)list.open=true;
    return focus(choices.find(x=>x.closest('details'))||choices[0]);
   }
   return focus(choices.find(x=>!x.closest('details'))||choices[0]);
  }
  focus(candidates(type,id)[0]);
 });
}
function candidate(bytes,width){
 verify(bytes);verify(source());
 const parent=require('./pm035-integrated-journey.cjs');
 const original=parent.html(parent.makeData(parent.readSources(),width));
 let changed=replaceOnce(original,`(s.selected===r.id?' aria-pressed="true"':'')`,`(action==='select'?' aria-pressed="'+(s.selected===r.id)+'"':'')`);
 changed=replaceOnce(changed,`const map=markup.split('<div class="map">')[1].split('</div>')[0];`,`const map=markup.split('<div class="map">')[1].split('</div>')[0].replace(/<button type="button" class="marker" data-action="select" data-id="(X0[1-7])"/g,(tag,id)=>tag+' aria-pressed="'+(s.selected===id)+'"');`);
 changed=replaceOnce(changed,`<p class="notice" role="status">`,`<p class="notice" role="status" tabindex="-1">`);
 changed=replaceOnce(changed,`<section class="detail" tabindex="-1"><h2>`,`<section class="detail" tabindex="-1" aria-labelledby="selected-object-heading"><h2 id="selected-object-heading">`);
 const start=';const m=journeyModel(data),app=document.getElementById("app");';
 const idx=changed.indexOf(start);
 assert(idx>=0&&changed.indexOf(start,idx+1)<0&&changed.endsWith('</script></html>'),'exact listener anchor');
 return changed.slice(0,idx)+';\n'+bindSelection.toString()+'\nbindSelection(document.getElementById("app"),journeyModel(data),data,render);</script></html>';
}
module.exports={source,verify,replaceOnce,candidate,parentPin};
if(require.main===module)process.stdout.write(candidate(source(),Number(process.argv[2]||390)));
