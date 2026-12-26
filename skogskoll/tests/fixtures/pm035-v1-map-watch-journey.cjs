'use strict';
// Separate fictional navigation rehearsal. Never creates a watch or accesses customer data.
const fs=require('node:fs');
const path=require('node:path');
const density=require('./pm035-v1-map-density.cjs');
const ids=['E','F','G'];
const areas=Object.freeze([
 Object.freeze({name:'Testområde Norr',status:'Aktiv'}),
 Object.freeze({name:'Testområde Södra',status:'Pausad'}),
 Object.freeze({name:'Testområde Västra',status:'Status okänd'})
]);
const initial=()=>({view:'map',selected:null,read:'available'});
const key=s=>[s.view,s.selected||'none',s.read].join('-');
function validate(s){
 if(!s||!['map','detail','watch'].includes(s.view)||!['available','partial'].includes(s.read)||
 !(s.selected===null||ids.includes(s.selected))||(s.view==='map'&&s.selected!==null)||
 (s.view==='detail'&&s.selected===null))throw Error('invalid journey state');
}
function transition(s,a){
 validate(s);
 if(!a||typeof a.type!=='string')throw Error('invalid action');
 if(a.type==='map')return {...s,view:'map',selected:null};
 if(a.type==='partial'&&s.read==='available')return {...s,read:'partial'};
 if(a.type==='restore'&&s.read==='partial')return {...s,read:'available'};
 if(a.type==='select'&&s.view==='map'&&s.read==='available'&&ids.includes(a.id))return {...s,view:'detail',selected:a.id};
 if(a.type==='watch'&&(s.view==='map'||s.view==='detail')){
  if(s.view==='detail'&&s.read!=='available')throw Error('selection unavailable');
  return {...s,view:'watch'};
 }
 if(a.type==='back'&&s.view==='watch')return {...s,view:s.selected===null?'map':'detail'};
 throw Error('invalid journey action');
}
function actions(s){
 validate(s);
 const out=[];
 if(s.view==='map'){
  if(s.read==='available')for(const id of ids)out.push([{type:'select',id},'Öppna objekt '+id]);
  out.push([{type:'watch'},'Min bevakning']);
 }else if(s.view==='detail'){
  if(s.read==='available')out.push([{type:'watch'},'Gå till Min bevakning']);
  out.push([{type:'map'},'Till Utforska']);
 }else{
  out.push([{type:'back'},s.selected?'Till valt objekt':'Till Utforska']);
  if(s.selected)out.push([{type:'map'},'Till Utforska']);
 }
 out.push(s.read==='available'?[{type:'partial'},'Simulera ofullständig läsning']:[{type:'restore'},'Visa tillgängligt testunderlag igen']);
 return out;
}
function graph(){
 const states=new Map(),pending=[initial()];
 while(pending.length){
  const s=pending.shift(),k=key(s);
  if(states.has(k))continue;
  const links=actions(s).map(([action,label])=>({label,next:key(transition(s,action)),action}));
  states.set(k,{state:s,links});
  for(const l of links)pending.push(transition(s,l.action));
 }
 return states;
}
function project(width,s){
 validate(s);
 const g=density.groups(width).find(x=>x.id==='EFG');
 if(!g||ids.some(id=>!g.members.some(r=>r.id===id)))throw Error('missing input group');
 const available=s.read==='available',selected=available&&s.selected?g.members.find(r=>r.id===s.selected):null;
 return {available,selected,draft:s.view==='watch'&&selected!==null?{kind:'area-search',reference:selected.id}:null,
  areas:areas.map(a=>({...a})),writeAllowed:false,notificationsAllowed:false,retainedPreviousComplete:true};
}
const esc=s=>s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const txt=(x,y,s,size=12,weight=400,fill='#223a2a')=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" font-weight="'+weight+'" fill="'+fill+'">'+esc(s)+'</text>';
const rect=(x,y,w,h,fill='#fff',stroke='#d6ddcf')=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="8" fill="'+fill+'" stroke="'+stroke+'"/>';
function render(a,b,c,width,s=initial()){
 const p=project(width,s);
 // Reuse pinned prior map output, even in a hidden-data scenario only to validate input bytes.
 const group=density.transition(width,density.initial(),{type:'open',id:'EFG'});
 const map=density.render(a,b,c,width,group);
 const title=s.view==='map'?'Utforska':s.view==='detail'?'Händelsekort':'Min bevakning';
 const out=[txt(12,27,'Skogssikt · '+title,20,700),txt(12,47,'Offline designprov · inga verkliga uppgifter',11,400,'#51634e')];
 let y=60;
 if(!p.available){
  out.push('<g data-panel="unavailable">',rect(12,y,width-24,112,'#f2eee3','#c8bc9e'),
   txt(22,y+23,'Ofullständig läsning',15,700),txt(22,y+43,'Inga aktuella objekt visas.',12),txt(22,y+61,'Tidigare komplett underlag bevaras.',11),txt(22,y+79,'Inte bevis på borttagning',12,600),txt(22,y+95,'eller noll förändringar.',12,600),'</g>');
  y+=124;
 }
 if(s.view==='map'&&p.available){
  // Identical pinned map and group artwork; crop the lower unrelated footer.
  const start=map.indexOf('<g transform="translate(0 60)" data-panel="synthetic-map">');
  const end=map.indexOf('H: påhittad yta',start);
  const marker=map.lastIndexOf('<text ',end);
  if(start<0||marker<start)throw Error('map panel missing');
  out.push(map.slice(start,marker),txt(12,314,'H: påhittad yta, ingen verklig gräns.',11,400,'#51634e'));
  y=329;
  out.push(txt(12,y+16,'Vald grupp · 3 exempelobjekt',14,700),txt(12,y+34,'Välj med knapparna under provet.',11));y+=46;
  for(const r of density.groups(width).find(g=>g.id==='EFG').members){
   out.push('<g data-object="'+r.id+'">',rect(12,y,width-24,54),txt(22,y+20,r.id+' · '+r.label,13,700),txt(22,y+39,r.status,12,600,'#355c6c'),'</g>');y+=62;
  }
 }else if(s.view==='detail'&&p.selected){
  const r=p.selected,selected=density.transition(width,group,{type:'select',id:r.id});
  const svg=density.render(a,b,c,width,selected);
  const chunk=svg.slice(svg.indexOf('data-selected="'+r.id+'"'));
  const icon=chunk.match(/<svg x="[^"]+" y="[^"]+" width="\d+" height="\d+"[\s\S]*?<\/svg>/)?.[0];
  if(!icon)throw Error('selected motif missing');
  out.push('<g data-detail="'+r.id+'">',rect(12,y,width-24,140),
   icon.replace(/^<svg x="[^"]+" y="[^"]+"/,'<svg x="22" y="'+(y+12)+'"'),
   txt(72,y+23,r.id+' · '+r.label,13,700),txt(72,y+41,'Valt syntetiskt objekt',11,400,'#51634e'),
   txt(22,y+70,'Källstatus (exempel)',11),txt(22,y+89,r.status,14,700,'#355c6c'),txt(22,y+110,r.note,11),txt(22,y+128,'Inget automatiskt utförandebevis.',11),'</g>');y+=150;
  out.push(rect(12,y,width-24,68),txt(22,y+22,'Min bevakning',14,700),txt(22,y+41,'Fortsätt till sökning efter testområde.',11),txt(22,y+56,'Ingen bevakning skapas från objektet.',11));y+=80;
 }else if(s.view==='detail'){
  out.push(txt(12,y+17,'Valt objekt kan inte visas.',14,700),txt(12,y+35,'Ingen annan händelse väljs automatiskt.',11));y+=48;
 }else if(s.view==='watch'){
  if(p.draft){
   out.push('<g data-draft="'+p.draft.reference+'">',rect(12,y,width-24,92),txt(22,y+20,'Förbered sökning efter testområde',13,700),txt(22,y+40,'Från valt objekt '+p.draft.reference+' · endast navigering',11),txt(22,y+57,'Ingen verifierad områdesgeometri.',11),txt(22,y+74,'Skapa/aktivera är inte tillgängligt.',11,600),'</g>');y+=104;
  }else if(s.selected!==null){
   out.push(txt(12,y+17,'Tidigare val otillgängligt.',14,700),txt(12,y+34,'Inget område förbereds från det valet.',11));y+=46;
  }
  out.push(txt(12,y+16,'Befintliga testbevakningar',14,700),
   txt(12,y+34,'Separata exempelstatus, inga mutationsknappar.',11));y+=46;
  for(const area of p.areas){
   out.push('<g data-watch="'+esc(area.name)+'">',rect(12,y,width-24,58),txt(22,y+22,area.name,13,700),txt(22,y+42,'Bevakningsstatus: '+area.status,12,600,'#355c6c'),'</g>');y+=66;
  }
  out.push(txt(12,y+14,'Bevakningsstatus är inte källstatus.',11,600),txt(12,y+30,'Ingen bevakning eller avisering ändras.',11));y+=42;
 }
 out.push(txt(12,y+15,'Ingen kundvisningsrättighet verifierad.',11,600));
 const height=y+30;
 return '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="'+width+'" height="'+height+'" viewBox="0 0 '+width+' '+height+'" font-family="DejaVu Sans,sans-serif"><title>Skogssikt – syntetiskt flödesprov</title><desc>Inga verkliga uppgifter. Kartval och källstatus separeras från bevakningsstatus. Ingen bevakning skapas, ändras eller aviseras.</desc><rect width="100%" height="100%" fill="#f6f5ef"/>'+out.join('\n')+'</svg>\n';
}
function html(a,b,c,width){
 const sections=[...graph()].map(([k,{state,links}])=>'<section data-view="'+k+'"'+(k===key(initial())?'':' hidden')+'><h1 tabindex="-1">'+(state.view==='map'?'Utforska':state.view==='detail'?'Händelsekort':'Min bevakning')+'</h1>'+render(a,b,c,width,state).replace(/^<\?xml[^>]+>\n/,'')+'<nav aria-label="Navigera i offlineprovet">'+links.map(l=>'<button type="button" data-next="'+l.next+'">'+esc(l.label)+'</button>').join('')+'</nav></section>').join('');
 return '<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; connect-src \'none\'; base-uri \'none\'; form-action \'none\'"><title>Skogssikt – offlineflöde</title><style>body{margin:0 auto;max-width:'+width+'px;font:16px system-ui;color:#223a2a;background:#f6f5ef}section{padding:0 0 12px}svg{display:block;width:100%;height:auto}h1{font-size:18px;margin:12px}nav{display:grid;gap:8px;margin:8px 12px}button{font:inherit;text-align:left;background:white;color:#223a2a;border:1px solid #a9b5a5;border-radius:8px;padding:12px;min-height:44px}button:focus-visible{outline:3px solid #355c6c}</style></head><body>'+sections+'<script>document.addEventListener("click",event=>{const btn=event.target.closest("button[data-next]");if(!btn)return;const next=[...document.querySelectorAll("section[data-view]")].find(s=>s.dataset.view===btn.dataset.next);if(!next)return;for(const s of document.querySelectorAll("section[data-view]"))s.hidden=s!==next;next.querySelector("h1").focus();});</script></body></html>\n';
}
if(require.main===module){
 const read=name=>fs.readFileSync(path.join(__dirname,name)),a=read('pm035-symbol-library-candidate.html'),b=read('pm035-symbol-refinement-candidate.html'),c=read('pm035-protection-case-candidate.html');
 const width=Number(process.argv[2]||390),mode=process.argv[3]||'map';
 if(mode==='html')process.stdout.write(html(a,b,c,width));
 else{
  let s=initial();
  if(['detail','watch','partial'].includes(mode))s=transition(s,{type:'select',id:'E'});
  if(mode==='watch')s=transition(s,{type:'watch'});
  if(mode==='partial')s=transition(s,{type:'partial'});
  if(!['map','detail','watch','partial'].includes(mode))throw Error('invalid mode');
  process.stdout.write(render(a,b,c,width,s));
 }
}
module.exports={initial,key,transition,actions,graph,project,render,html};
