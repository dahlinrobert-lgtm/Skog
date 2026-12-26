'use strict';
// Fictional screen-space marker workbench. No geographic data, provider or product runtime.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const density=require('./pm035-v1-map-density.cjs'),legend=require('./pm035-v1-map-legend.cjs');
const pins={
 'pm035-v1-map-density.cjs':'cb282b4dd5b0c72997fd54b023c882819558d58bd163d1ea1fe76720bc0b58dd',
 'pm035-v1-map-legend.cjs':'a72770a652b89475c08df84b3739ddb356f99d7afd2281b109507af09ffe2ce4',
 'pm035-symbol-library-candidate.html':'c1be18ed7674f997b65fb6cb1332cccc8ce4ffbb92c59fb2e15b3d92759ef827',
 'pm035-symbol-refinement-candidate.html':'4ebdd86406e97bfd4618e7432c997b8b302f0942f7fa5a6b1eaa92249d00a530',
 'pm035-protection-case-candidate.html':'714b00ddc64a7eed3e7f9f14845e17ffdf54efa35df5ef6e4dfb3e070cd09fcf'
};
const readSources=()=>Object.fromEntries(Object.keys(pins).map(n=>[n,fs.readFileSync(path.join(__dirname,n))]));
function makeData(sources,width){
 if(![320,390].includes(width))throw Error('invalid review width');
 if(!sources||Object.keys(sources).sort().join('|')!==Object.keys(pins).sort().join('|'))throw Error('source set mismatch');
 for(const [name,sha] of Object.entries(pins))if(!Buffer.isBuffer(sources[name])||crypto.createHash('sha256').update(sources[name]).digest('hex')!==sha)throw Error('source pin mismatch '+name);
 const a=sources['pm035-symbol-library-candidate.html'],b=sources['pm035-symbol-refinement-candidate.html'],c=sources['pm035-protection-case-candidate.html'];
 const old=legend.build(a,b,c,width),groups=density.groups(width),art={};
 for(const motif of new Set(groups.flatMap(g=>g.members.map(r=>r.motif)))){
  const key='<g data-map-marker="'+motif+'">',chunk=old.slice(old.indexOf(key)).split('\n</g>')[0];
  const m=chunk.match(/<svg x="[^"]+" y="[^"]+" width="(\d+)" height="(\d+)"[\s\S]*?<\/svg>/);
  if(!m)throw Error('missing motif '+motif);
  art[motif]={w:+m[1],h:+m[2],svg:m[0].replace(/^<svg x="[^"]+" y="[^"]+" width="\d+" height="\d+"/,'<svg')};
 }
 const map=density.render(a,b,c,width),start=map.indexOf('<g transform="translate(0 60)" data-panel="synthetic-map">'),end=map.indexOf('<g data-marker=',start);
 if(start<0||end<0)throw Error('missing map');
 const content=map.slice(map.indexOf('>',start)+1,end),base=content.replace(/<rect[^>]+\/>/,'');
 const h=base.match(/<path data-geometry="synthetic-area"[^>]+\/>/);
 if(!h)throw Error('missing H area');
 return {width,groups,art,background:base.replace(h[0],''),area:h[0]};
}
// Same pure functions used in Node and standalone HTML; data is a pinned, fixed fixture.
function model(data){
 const filters={all:'Alla motiv',harvest:'Avverkning',satellite:'Satellit',other:'Övriga motiv'};
 const groups=data.groups,all=groups.flatMap(g=>g.members);
 const belongs=(r,f)=>f==='all'||(f==='harvest'&&['planned','completed'].includes(r.motif))||(f==='satellite'&&r.motif==='satellite')||(f==='other'&&!['planned','completed','satellite'].includes(r.motif));
 const initial=()=>({focus:null,filter:'all',selected:null,read:'available'});
 function validate(s){
  if(!s||Object.keys(s).sort().join('|')!=='filter|focus|read|selected'||!Object.hasOwn(filters,s.filter)||!['available','partial'].includes(s.read)||
   !(s.focus===null||groups.some(g=>g.id===s.focus&&g.members.length>1))||!(s.selected===null||all.some(r=>r.id===s.selected)))throw Error('invalid state');
 }
 function project(s){
  validate(s);
  const group=groups.find(g=>g.id===s.focus),scope=group?group.members:all;
  const eligible=scope.filter(r=>belongs(r,s.filter)),visible=s.read==='available'?eligible:[];
  let markers=[];
  if(s.read==='available'){
   if(group){
    const xs=group.members.map(r=>r.cx),ys=group.members.map(r=>r.cy),cx=(Math.max(...xs)+Math.min(...xs))/2,cy=(Math.max(...ys)+Math.min(...ys))/2;
    markers=visible.map(r=>({kind:'object',id:r.id,members:[r],cx:Math.round(data.width/2+6*(r.cx-cx)),cy:Math.round(117+6*(r.cy-cy)),w:48,h:48}));
   }else for(const g of groups){
    const members=g.members.filter(r=>belongs(r,s.filter));if(!members.length)continue;
    markers.push({kind:members.length>1?'group':'object',id:members.length>1?g.id:members[0].id,members,cx:g.cx,cy:g.cy,w:60,h:48});
   }
  }
  const selected=visible.find(r=>r.id===s.selected)||null;
  const unavailable=s.selected===null||selected?null:s.read==='partial'?'partial':!scope.some(r=>r.id===s.selected)?'outside':'filtered';
  return {markers,visible,selected,unavailable,focus:group||null,available:s.read==='available',retainedPreviousComplete:true,writeAllowed:false};
 }
 function transition(s,a){
  const p=project(s);if(!a||typeof a.type!=='string')throw Error('invalid action');
  if(a.type==='filter'&&Object.hasOwn(filters,a.id))return {...s,filter:a.id};
  if(a.type==='partial'&&s.read==='available')return {...s,read:'partial'};
  if(a.type==='restore'&&s.read==='partial')return {...s,read:'available'};
  if(a.type==='out'&&s.focus!==null)return {...s,focus:null};
  if(a.type==='clear')return {...s,selected:null};
  if(a.type==='marker'){
   const m=p.markers.find(m=>m.id===a.id);if(!m)throw Error('marker not visible');
   return m.kind==='group'?{...s,focus:m.id}:{...s,selected:m.id};
  }
  if(a.type==='select'&&p.visible.some(r=>r.id===a.id))return {...s,selected:a.id};
  throw Error('invalid action');
 }
 return {filters,initial,project,transition};
}
function view(data,s){
 const m=model(data),p=m.project(s),w=data.width;
 const esc=x=>String(x).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
 const text=(x,y,v,size=12,weight=400,fill='#223a2a')=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" font-weight="'+weight+'" fill="'+fill+'">'+esc(v)+'</text>';
 const rect=(x,y,ww,hh,fill='#fff',stroke='#a9b5a5')=>'<rect x="'+x+'" y="'+y+'" width="'+ww+'" height="'+hh+'" rx="8" fill="'+fill+'" stroke="'+stroke+'"/>';
 const map=[rect(12,0,w-24,235,'#e1ead7','#bbc9b2')];
 if(p.available){
  let bg=data.background;
  if(p.focus){
   const xs=p.focus.members.map(r=>r.cx),ys=p.focus.members.map(r=>r.cy),cx=(Math.max(...xs)+Math.min(...xs))/2,cy=(Math.max(...ys)+Math.min(...ys))/2;
   bg='<g transform="translate('+w/2+' 117) scale(6) translate('+(-cx)+' '+(-cy)+')">'+bg+'</g>';
  }
  map.push('<defs><clipPath id="mapclip"><rect x="12" y="0" width="'+(w-24)+'" height="235" rx="8"/></clipPath></defs><g clip-path="url(#mapclip)">'+bg+(p.visible.some(r=>r.id==='H')&&!p.focus?data.area:'')+'</g>');
  for(const marker of p.markers){
   const {cx,cy,w:mw,h:mh,members,id}=marker,active=p.selected&&members.some(r=>r.id===p.selected.id);
   map.push('<g data-marker="'+id+'">'+rect(cx-mw/2,cy-mh/2,mw,mh,active?'#eaf0e3':'#fff',active?'#2f6141':'#a9b5a5'));
   if(marker.kind==='group')map.push(text(cx-5,cy-2,members.length,19,700),text(cx-23,cy+13,'objekt',12,600,'#51634e'));
   else{
    const a=data.art[members[0].motif];map.push(a.svg.replace(/^<svg\b/,'<svg x="'+(cx-a.w/2)+'" y="'+(cy-4-a.h/2)+'" width="'+a.w+'" height="'+a.h+'"'),text(cx-4,cy+18,id,10,700));
   }
   map.push('</g>');
  }
  if(!p.markers.length)map.push(text(24,118,'Inga matchande objekt i detta utsnitt.',12,600));
 }else map.push(text(24,103,'Ofullständig läsning',15,700),text(24,125,'Inga aktuella objekt visas.',12),text(24,144,'Inte bevis på noll förändringar.',12));
 const mapSvg='<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="235" viewBox="0 0 '+w+' 235" font-family="DejaVu Sans,sans-serif" aria-hidden="true">'+map.join('')+'</svg>';
 const btn=(type,id,label,extra='')=>'<button type="button" data-action="'+type+'"'+(id===null?'':' data-id="'+esc(id)+'"')+extra+'>'+esc(label)+'</button>';
 const filter=Object.entries(m.filters).map(([id,label])=>btn('filter',id,label,' aria-pressed="'+(s.filter===id)+'"')).join('');
 const overlays=p.markers.map(r=>{
  const label=r.kind==='group'?'Zooma in på '+r.members.length+' exempelobjekt':r.id+' · '+r.members[0].label;
  return '<button class="marker" type="button" data-action="marker" data-id="'+r.id+'" aria-label="'+esc(label)+'" style="left:'+((r.cx-r.w/2)/w*100)+'%;top:'+((r.cy-r.h/2)/235*100)+'%;width:'+(r.w/w*100)+'%;height:'+(r.h/235*100)+'%"></button>';
 }).join('');
 const heading=p.focus?'Detaljvy · '+p.focus.id.split('').join(' / '):'Kartöversikt';
 const instruction=p.focus?'Förstorat fiktivt utsnitt, ingen geografisk skala.':'Välj en grupp direkt på kartan för att zooma in.';
 const message=p.unavailable==='partial'?'Valt objekt otillgängligt vid ofullständig läsning.':p.unavailable==='filtered'?'Valt objekt döljs av filtret.':p.unavailable==='outside'?'Valt objekt ligger utanför utsnittet.':null;
 const detail=p.selected?'<div class="detail"><strong>'+esc(p.selected.id+' · '+p.selected.label)+'</strong><p>Källstatus: '+esc(p.selected.status)+'</p><p>'+esc(p.selected.note)+'</p></div>':message?'<p class="notice">'+esc(message)+' Ingen annan händelse väljs.</p>':'';
 const list=p.visible.map(r=>btn('select',r.id,r.id+' · '+r.label)).join('');
 const markup='<h1 tabindex="-1">Skogssikt · Utforska</h1><p>Påhittad karta · offline designprov</p><div class="filters" aria-label="Motivfilter">'+filter+'</div><h2>'+esc(heading)+'</h2><p>'+esc(instruction)+'</p><div class="map">'+mapSvg+overlays+'</div><p role="status">'+(p.available?p.visible.length+' visade exempelobjekt · gruppantal är inte källstatus.':'Ofullständig läsning – tidigare komplett underlag ska bevaras; ingen ny borttagning.')+'</p>'+(p.focus?btn('out',null,'Zooma ut'): '')+(p.visible.some(r=>r.id==='H')&&!p.focus?'<p>H: påhittad yta, ingen verklig gräns.</p>':'')+detail+(s.selected!==null?btn('clear',null,'Stäng val'):'')+'<details><summary>Välj även i lista</summary><div class="list">'+list+'</div></details><div class="controls">'+btn(p.available?'partial':'restore',null,p.available?'Simulera ofullständig läsning':'Återställ tillgängligt testunderlag')+'</div><p>Ingen kundvisningsrättighet verifierad.</p>';
 // Static review projection, not a browser screenshot. Uses identical map marker geometry.
 let y=162;const parts=[text(12,25,'Skogssikt · Utforska',20,700),text(12,45,'Påhittad karta · offline designprov',12,400,'#51634e')];
 Object.entries(m.filters).forEach(([id,label],i)=>{const fw=(w-30)/2,x=12+(i%2)*(fw+6),fy=57+Math.floor(i/2)*33;parts.push(rect(x,fy,fw,28,s.filter===id?'#e1ebdf':'#fff','#a9b5a5'),text(x+9,fy+19,label,12,s.filter===id?700:400));});
 parts.push(text(12,148,heading,15,700),'<g transform="translate(0 '+y+')">'+map.join('')+'</g>');y+=255;
 parts.push(text(12,y,p.available?p.visible.length+' visade exempelobjekt':'Ofullständig läsning – inga aktuella objekt.',12,600));y+=19;
 parts.push(text(12,y,p.focus?'Zooma ut · fiktivt förstorat utsnitt':'Välj grupp direkt på kartan.',12));y+=19;
 if(p.visible.some(r=>r.id==='H')&&!p.focus){parts.push(text(12,y,'H: påhittad yta, ingen verklig gräns.',11));y+=20;}
 if(p.selected){parts.push(rect(12,y,w-24,87,'#fff','#d6ddcf'),text(22,y+21,p.selected.id+' · '+p.selected.label,13,700),text(22,y+43,p.selected.status,13,600,'#355c6c'),text(22,y+65,p.selected.note,11));y+=103;}
 else if(message){parts.push(text(12,y,message,11,600),text(12,y+19,'Ingen annan händelse väljs.',11));y+=39;}
 parts.push(text(12,y+12,'Ingen kundvisningsrättighet verifierad.',11,600));
 const h=y+27;
 const preview='<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'" font-family="DejaVu Sans,sans-serif"><title>Skogssikt – syntetiskt interaktionsprov</title><desc>Fiktiva objekt, filter och förstorat utsnitt, inte en geografisk karta eller kunddata.</desc><rect width="100%" height="100%" fill="#f6f5ef"/>'+parts.join('')+'</svg>\n';
 return {markup,preview};
}
function listener(data,root){
 const m=model(data);let state=m.initial();
 function draw(){root.innerHTML=view(data,state).markup;}
 draw();
 root.addEventListener('click',ev=>{
  const b=ev.target.closest('button[data-action]');if(!b||!root.contains(b))return;
  try{state=m.transition(state,{type:b.dataset.action,id:b.dataset.id});}catch{return;}
  draw();
  const next=[...root.querySelectorAll('button[data-action]')].find(x=>x.dataset.action===b.dataset.action&&x.dataset.id===b.dataset.id);
  (next||root.querySelector('h1')).focus();
 });
 return {state:()=>({...state})};
}
function html(data){
 const json=JSON.stringify(data).replace(/</g,'\\u003c');
 return '<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; connect-src \'none\'; base-uri \'none\'; form-action \'none\'"><title>Skogssikt – syntetiskt interaktionsprov</title><style>body{margin:0 auto;max-width:'+data.width+'px;font:16px system-ui;color:#223a2a;background:#f6f5ef}h1,h2,p,details,.filters,.detail,.controls{margin:12px}h1{font-size:21px}h2{font-size:16px}button{font:inherit;min-height:44px;background:white;color:#223a2a;border:1px solid #a9b5a5;border-radius:8px;padding:8px;cursor:pointer}button:focus-visible{outline:3px solid #355c6c;outline-offset:2px}button[aria-pressed=true]{background:#e1ebdf;font-weight:600}.filters{display:grid;grid-template-columns:repeat(2,1fr);gap:6px}.map{position:relative;line-height:0}.map svg{width:100%;height:auto}.marker{position:absolute;background:transparent;border:0;padding:0;min-height:0}.marker:hover{outline:2px solid #355c6c}.list{display:grid;gap:6px}.detail,.notice{padding:10px;border:1px solid #d6ddcf;background:white;border-radius:8px}</style></head><body><main id="root"></main><script>'+model.toString()+'\n'+view.toString()+'\n'+listener.toString()+'\nlistener('+json+',document.getElementById("root"));</script></body></html>\n';
}
if(require.main===module){
 const data=makeData(readSources(),Number(process.argv[2]||390)),m=model(data),mode=process.argv[3]||'overview';let s=m.initial();
 if(mode==='html')process.stdout.write(html(data));else{
  if(['detail','selected','filtered','partial'].includes(mode))s=m.transition(s,{type:'marker',id:'EFG'});
  if(['selected','filtered','partial'].includes(mode))s=m.transition(s,{type:'marker',id:'F'});
  if(mode==='filtered')s=m.transition(s,{type:'filter',id:'satellite'});
  if(mode==='partial')s=m.transition(s,{type:'partial'});
  if(!['overview','detail','selected','filtered','partial'].includes(mode))throw Error('unknown mode');
  process.stdout.write(view(data,s).preview);
 }
}
module.exports={pins,readSources,makeData,model,view,listener,html};
