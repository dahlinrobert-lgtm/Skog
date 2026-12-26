'use strict';
// Inert, fictional screen-space fixture only. No geographic data, provider, or production imports.
const fs=require('node:fs');
const path=require('node:path');
const previous=require('./pm035-v1-map-legend.cjs');
const rows=[
 ['A','planned','Avverkningsanmälan','Registrerad uppgift','Inte utförd åtgärd',.15,65],
 ['B','completed','Utförd avverkning (motiv)','Registrerad uppgift','Utförande kräver eget bevis',.19,69],
 ['C','consultation','Samråd','Registrerad uppgift','Inte tillstånd',.22,72],
 ['D','prescribed-fire','Naturvårdsbränning','Registrerad uppgift','Inte aktiv brand',.17,83],
 ['E','satellite','Satellitobservation','Möjlig observation','Orsak eller utfall ej verifierat',.49,65],
 ['F','birch','Björkmotiv (ej verifierat)','Okänd / ofullständig','Okänt trädslag får inte påstås',.54,73],
 ['G','mixed','Blandskog (motiv)','Komplett observation','Ingen antagen andel',.50,87],
 ['H','protected-area','Skyddat naturområde','Registrerad uppgift','Ej bevis på förbud',.16,185],
 ['I','authority-case','Myndighetsärende','Registrerad uppgift','Inte beslut eller tillstånd',.52,187],
 ['J','satellite','Satellitobservation (2)','Okänd / ofullständig','Inget påstående om noll förändringar',.83,65],
 ['K','planned','Avverkningsanmälan (2)','Registrerad uppgift','Inte utförd åtgärd',.84,86],
 ['L','consultation','Samråd (2)','Registrerad uppgift','Inte tillstånd',.84,187]
].map(([id,motif,label,status,note,x,y])=>Object.freeze({id,motif,label,status,note,x,y}));
Object.freeze(rows);
const esc=s=>s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
function groups(width){
 if(width!==320&&width!==390)throw Error('invalid review width');
 const points=rows.map(r=>({...r,cx:Math.round(12+(width-24)*r.x),cy:r.y}));
 // Bounded connected components in screen pixels. Not a real-world radius or inference.
 const seen=new Set(),out=[];
 for(const point of points){
  if(seen.has(point.id))continue;
  const members=[],queue=[point];seen.add(point.id);
  while(queue.length){
   const next=queue.shift();members.push(next);
   for(const p of points)if(!seen.has(p.id)&&Math.hypot(p.cx-next.cx,p.cy-next.cy)<=52){seen.add(p.id);queue.push(p);}
  }
  members.sort((a,b)=>a.id.localeCompare(b.id,'en'));
  out.push({id:members.map(p=>p.id).join(''),members,cx:Math.round(members.reduce((s,p)=>s+p.cx,0)/members.length),cy:Math.round(members.reduce((s,p)=>s+p.cy,0)/members.length)});
 }
 return out;
}
const initial=()=>({group:null,selected:null});
function transition(width,state,action){
 const all=groups(width),g=all.find(p=>p.id===state?.group);
 if(!state||!(state.group===null||g)||!(state.selected===null||g?.members.some(r=>r.id===state.selected)))throw Error('invalid state');
 if(action?.type==='close')return initial();
 if(action?.type==='open'){
  const group=all.find(p=>p.id===action.id);
  if(!group)throw Error('unknown group');
  return {group:group.id,selected:group.members.length===1?group.members[0].id:null};
 }
 if(action?.type==='select'&&g){
  if(!g.members.some(r=>r.id===action.id))throw Error('not in open group');
  return {group:g.id,selected:action.id};
 }
 if(action?.type==='back'&&g&&state.selected!==null)return g.members.length===1?initial():{group:g.id,selected:null};
 throw Error('invalid action');
}
const txt=(x,y,s,size=12,weight=400,fill='#223a2a')=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" font-weight="'+weight+'" fill="'+fill+'">'+esc(s)+'</text>';
function render(library,refinement,protection,width,state=initial()){
 const old=previous.build(library,refinement,protection,width),all=groups(width);
 const g=all.find(p=>p.id===state.group),selected=g?.members.find(r=>r.id===state.selected);
 if(!(state.group===null||g)||!(state.selected===null||selected))throw Error('invalid state');
 const artwork=new Map();
 for(const motif of new Set(rows.map(r=>r.motif))){
  const marker='<g data-map-marker="'+motif+'">';
  const chunk=old.slice(old.indexOf(marker)).split('\n</g>')[0];
  const m=chunk.match(/<svg x="[^"]+" y="[^"]+" width="(\d+)" height="(\d+)"[\s\S]*?<\/svg>/);
  if(!m)throw Error('missing exact input motif '+motif);
  artwork.set(motif,{w:+m[1],h:+m[2],art:m[0].replace(/^<svg x="[^"]+" y="[^"]+" width="\d+" height="\d+"/,'<svg')});
 }
 const place=(r,x,y)=>{
  const a=artwork.get(r.motif);
  return a.art.replace(/^<svg\b/,'<svg x="'+(x-a.w/2)+'" y="'+(y-a.h/2)+'" width="'+a.w+'" height="'+a.h+'"');
 };
 const rect=(x,y,w,h,fill='#fff',stroke='#d6ddcf')=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="8" fill="'+fill+'" stroke="'+stroke+'"/>';
 const p=[txt(12,27,'Skogssikt · Utforska',20,700),txt(12,47,'Påhittad karta · 12 exempelobjekt',12,400,'#51634e')];
 p.push('<g transform="translate(0 60)" data-panel="synthetic-map">',rect(12,0,width-24,235,'#e1ead7','#bbc9b2'));
 const mid=width/2;
 p.push('<path d="M22 10 L'+(mid-19)+' 7 L'+(mid-43)+' 103 L22 125 Z M'+(mid+27)+' 132 L'+(width-20)+' 105 L'+(width-20)+' 224 L'+(mid+42)+' 213 Z" fill="#c6d9bb"/>');
 p.push('<path d="M'+(mid+25)+' 4 Q'+(mid-27)+' 63 '+(mid+5)+' 112 T'+(mid-14)+' 229" fill="none" stroke="#a9c5cb" stroke-width="8"/>');
 p.push('<path d="M20 120 Q'+mid+' 102 '+(width-20)+' 122" fill="none" stroke="#f8f6e8" stroke-width="6"/>');
 const h=all.find(p=>p.id==='H');
 p.push('<path data-geometry="synthetic-area" d="M'+(h.cx-32)+' 160 L'+(h.cx+24)+' 151 L'+(h.cx+35)+' 213 L'+(h.cx-26)+' 220 Z" fill="#bad3c5" stroke="#355c6c" stroke-width="2"/>');
 for(const item of all){
  const active=item.id===state.group;
  p.push('<g data-marker="'+item.id+'" data-count="'+item.members.length+'">',rect(item.cx-30,item.cy-23,60,46,active?'#eaf0e3':'#fff',active?'#2f6141':'#a9b5a5'));
  if(item.members.length===1){
   p.push(place(item.members[0],item.cx,item.cy-4),txt(item.cx-4,item.cy+18,item.id,10,700));
  }else{
   p.push(txt(item.cx-5,item.cy-2,String(item.members.length),19,700),txt(item.cx-23,item.cy+13,'objekt',12,600,'#51634e'));
  }
  p.push('</g>');
 }
 p.push('</g>',txt(12,314,'H: påhittad yta, ingen verklig gräns.',11,400,'#51634e'));
 p.push(txt(12,335,'Grupper visar bara antal – inte källstatus.',11,600));
 let y=350;
 if(!g){
  p.push(rect(12,y,width-24,73),txt(22,y+21,'Välj via knapparna under kartan',14,700),txt(22,y+40,'12 objekt · 6 markörer i detta exempel',12),txt(22,y+58,'Öppna en grupp för att se enskilda objekt.',11));
  y+=87;
 }else if(!selected){
  p.push(txt(12,y+17,g.members.length+' objekt i vald grupp',15,700));y+=28;
  for(const r of g.members){
   p.push('<g data-list-item="'+r.id+'">',rect(12,y,width-24,66),place(r,37,y+30),txt(64,y+20,r.id+' · '+r.label,12,700),txt(64,y+38,r.status,12,600,'#355c6c'),txt(64,y+54,'Källstatus · syntetiskt exempel',10,400,'#51634e'),'</g>');y+=74;
  }
 }else{
  p.push('<g data-selected="'+selected.id+'">',rect(12,y,width-24,146),place(selected,40,y+31),txt(70,y+22,selected.id+' · '+selected.label,13,700),txt(70,y+40,'Valt objekt · syntetiskt exempel',10,400,'#51634e'));
  p.push(txt(22,y+68,'Källstatus (exempel)',11,400,'#51634e'),txt(22,y+88,selected.status,14,700,'#355c6c'),txt(22,y+108,selected.note,11),txt(22,y+130,'Ingen kundvisningsrättighet verifierad.',11,600),'</g>');
  y+=158;
 }
 p.push(txt(12,y+15,'Ingen verklig observation eller kunddata.',11,400,'#51634e'));
 if(!selected)p.push(txt(12,y+31,'Ingen kundvisningsrättighet verifierad.',11,600));
 const height=y+(selected?30:46);
 return '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="'+width+'" height="'+height+'" viewBox="0 0 '+width+' '+height+'" font-family="DejaVu Sans,sans-serif"><title>Skogssikt – syntetiskt kartprov</title><desc>Enbart designprov. Grupper visar antal exempelobjekt, inte samlad evidens. H är en separat påhittad yta. Ingen verklig observation eller kundvisningsrättighet.</desc><rect width="100%" height="100%" fill="#f6f5ef"/>'+p.join('\n')+'</svg>\n';
}
// Generate an offline HTML review with native buttons and precomputed state graph.
// No script reconstructs evidence or geography; controls only switch already rendered views.
function html(a,b,c,width){
 const all=groups(width),states=[initial()];
 for(const g of all){
  if(g.members.length>1)states.push({group:g.id,selected:null});
  for(const r of g.members)states.push({group:g.id,selected:r.id});
 }
 const key=s=>s.group===null?'overview':s.selected===null?'group-'+s.group:'object-'+s.selected;
 const controls=s=>{
  const g=all.find(p=>p.id===s.group);
  const actions=s.group===null?all.map(p=>[{type:'open',id:p.id},p.members.length===1?p.id+' · '+p.members[0].label:p.members.length+' objekt ('+p.id.split('').join(', ')+')']):s.selected===null?[...g.members.map(r=>[{type:'select',id:r.id},r.id+' · '+r.label]),[{type:'close'},'Till kartöversikt']]:[[{type:'back'},g.members.length>1?'Till gruppen':'Till kartöversikt'],[{type:'close'},'Stäng objekt']];
  return actions.map(([act,label])=>'<button type="button" data-next="'+key(transition(width,s,act))+'">'+esc(label)+'</button>').join('');
 };
 const sections=states.map(s=>'<section data-view="'+key(s)+'"'+(s.group===null?'':' hidden')+'><h1 tabindex="-1">'+(s.group===null?'Kartöversikt':s.selected===null?'Vald grupp':'Valt objekt')+'</h1>'+render(a,b,c,width,s).replace(/^<\?xml[^>]+>\n/,'')+'<nav aria-label="Välj syntetiskt objekt">'+controls(s)+'</nav></section>').join('');
 return '<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; connect-src \'none\'; base-uri \'none\'; form-action \'none\'"><title>Skogssikt – kartprov</title><style>body{margin:0 auto;max-width:'+width+'px;font:16px system-ui;color:#223a2a;background:#f6f5ef}section{padding:0 0 12px}svg{display:block;width:100%;height:auto}h1{font-size:18px;margin:12px}nav{display:grid;gap:8px;margin:8px 12px}button{font:inherit;text-align:left;background:white;color:#223a2a;border:1px solid #a9b5a5;border-radius:8px;padding:12px;min-height:44px}button:focus-visible{outline:3px solid #355c6c}</style></head><body>'+sections+'<script>document.addEventListener("click",event=>{const btn=event.target.closest("button[data-next]");if(!btn)return;const next=[...document.querySelectorAll("section[data-view]")].find(s=>s.dataset.view===btn.dataset.next);if(!next)return;for(const s of document.querySelectorAll("section[data-view]"))s.hidden=s!==next;next.querySelector("h1").focus();});</script></body></html>\n';
}
if(require.main===module){
 const read=name=>fs.readFileSync(path.join(__dirname,name)),a=read('pm035-symbol-library-candidate.html'),b=read('pm035-symbol-refinement-candidate.html'),c=read('pm035-protection-case-candidate.html');
 const width=Number(process.argv[2]||390),mode=process.argv[3]||'overview';
 if(mode==='html')process.stdout.write(html(a,b,c,width));
 else{let state=initial();if(mode==='group')state=transition(width,state,{type:'open',id:'EFG'});else if(mode==='selected')state=transition(width,transition(width,state,{type:'open',id:'EFG'}),{type:'select',id:'F'});else if(mode!=='overview')throw Error('unknown mode');process.stdout.write(render(a,b,c,width,state));}
}
module.exports={groups,initial,transition,render,html};
