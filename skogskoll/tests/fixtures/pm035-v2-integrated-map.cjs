'use strict';
// Separate offline workbench, no map provider or product runtime.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const v1=require('./pm035-v1-map-interaction.cjs'),v2=require('./pm035-v2-change-motifs.cjs'),contrast=require('./pm035-v2-recognition.cjs');
const pins=Object.freeze({
 'pm035-v1-map-interaction.cjs':'d0cc49cefe37dede387e5f7ecbc82b4aaa0e18f1a56a3a6d0ff3531a7a7a6ae3',
 'pm035-v2-change-motifs.cjs':'fcff25508b333372cf9dbf2a7e4ec5195821709ac7252696e3efb97cca7fd2ce',
 'pm035-v2-recognition.cjs':'17f9e13adf5eddc306996388d18227af2128a0c10a88fa4c2adf89d0601943b0',
 'pm035-v2-recognition-preview.svg':'36978a34e67f16023a6043f51458a4852755e1841a5e2e24ed63aafdd0120dc7'
});
function readSources(){return Object.fromEntries(Object.keys(pins).map(n=>[n,fs.readFileSync(path.join(__dirname,n))]));}
function verify(sources){
 if(!sources||Object.keys(sources).sort().join('|')!==Object.keys(pins).sort().join('|'))throw Error('source set mismatch');
 for(const [n,h] of Object.entries(pins))if(!Buffer.isBuffer(sources[n])||crypto.createHash('sha256').update(sources[n]).digest('hex')!==h)throw Error('source pin mismatch: '+n);
 contrast.verify(contrast.readSources());
}
function makeData(sources,w){
 verify(sources);if(![320,390].includes(w))throw Error('invalid width');
 const art=v1.makeData(v1.readSources(),w).art;
 const a=(id,short,label,status,note,col,y,motif)=>({id,short,label,status,note,col,y,motif,kind:'V1'});
 const rows=[
  a('X01','Anmälan','Avverkningsanmälan','Registrerad uppgift','Inte bevis på utförd åtgärd.',0,37,'planned'),
  a('X02','Utförd','Utförd avverkning','Fiktivt utförandebevis','Ingen antagen avverkningsmetod.',1,65,'completed'),
  a('X03','Satellit','Satellitobservation','Möjlig observation','Orsak eller utfall ej verifierat.',2,30,'satellite')
 ];
 for(const [id,method,col,y] of [['X04','clearcut',0,127],['X05','thinning',1,149],['X06','selective',2,117],['X07','unknown',1,232]]){
  const d=contrast.disposition('complete',method==='unknown'?'observation_only':'qualified_method',method);
  rows.push({id,short:d.label,label:d.label,status:d.status,note:method==='unknown'?'Ingen V2-typ tilldelad.':'Motivet är inte ett klassbevis.',col,y,motif:d.marker,kind:method==='unknown'?'neutral':'V2'});
 }
 const artwork={};
 for(const r of rows){
  if(r.kind==='V1'){
   const a=art[r.motif];const exact=a.svg.replace(/^<svg\b/,'<svg x="0" y="0" width="'+a.w+'" height="'+a.h+'"');
   artwork[r.motif]={color:exact,mono:exact}; // mono comparator is V2-only
  }else if(r.kind==='V2'){
   let color=v2.art(r.motif,0,0,1);
   artwork[r.motif]={color,mono:color.replace(/fill="#[0-9a-f]{6}"/g,'fill="'+contrast.ink+'"')};
  }else artwork.neutral={color:'<circle cx="18" cy="12" r="8" fill="none" stroke="#355247" stroke-width="1.5"/><text x="14" y="16" font-size="13" font-weight="700" fill="#355247">?</text>',mono:'<circle cx="18" cy="12" r="8" fill="none" stroke="#355247" stroke-width="1.5"/><text x="14" y="16" font-size="13" font-weight="700" fill="#355247">?</text>'};
 }
 const cx=[59,Math.round(w/2),w-59];
 return {width:w,artwork,rows:rows.map(r=>({...r,x:cx[r.col]}))};
}
function model(data){
 const initial=()=>({theme:'light',mode:'color',read:'available',selected:null});
 function project(s){
  if(!s||Object.keys(s).sort().join('|')!=='mode|read|selected|theme'||!['light','dark'].includes(s.theme)||!['color','mono'].includes(s.mode)||!['available','partial'].includes(s.read)||!(s.selected===null||data.rows.some(r=>r.id===s.selected)))throw Error('invalid state');
  const visible=s.read==='available'?data.rows:[];
  return {visible,selected:visible.find(r=>r.id===s.selected)||null,unavailable:s.selected!==null&&s.read==='partial',retainsPreviousComplete:true,writeAllowed:false};
 }
 function transition(s,a){
  const p=project(s);if(!a||typeof a.type!=='string')throw Error('invalid action');
  if(a.type==='theme'&&['light','dark'].includes(a.id))return {...s,theme:a.id};
  if(a.type==='mode'&&['color','mono'].includes(a.id))return {...s,mode:a.id};
  if(a.type==='select'&&p.visible.some(r=>r.id===a.id))return {...s,selected:a.id};
  if(a.type==='clear')return {...s,selected:null};
  if(a.type==='partial'&&s.read==='available')return {...s,read:'partial'};
  if(a.type==='restore'&&s.read==='partial')return {...s,read:'available'};
  throw Error('invalid action');
 }
 return {initial,project,transition};
}
function view(data,s){
 const p=model(data).project(s),w=data.width,ink='#223a2a',plate='#f7f6f1',edge='#355247';
 const dark=s.theme==='dark',bg=dark?'#20362e':'#e1e9d8',patch=dark?'#3e5548':'#c0d0b4',line=dark?'#577e87':'#91aeb2',road=dark?'#786e5c':'#faf7ed';
 const t=(x,y,v,size=12,bold=400,c=ink)=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" font-weight="'+bold+'" fill="'+c+'">'+v+'</text>';
 const r=(x,y,a,b,fill,stroke='none',rad=8)=>'<rect x="'+x+'" y="'+y+'" width="'+a+'" height="'+b+'" rx="'+rad+'" fill="'+fill+'" stroke="'+stroke+'"/>';
 const map=[r(12,0,w-24,269,bg,patch)];
 if(p.visible.length){
  map.push('<defs><clipPath id="integrated-map-clip"><rect x="12" y="0" width="'+(w-24)+'" height="269" rx="8"/></clipPath></defs><g clip-path="url(#integrated-map-clip)"><svg x="12" y="0" width="'+(w-24)+'" height="269" viewBox="0 0 '+(w-24)+' 269" overflow="hidden"><path d="M0 0 H'+Math.round(w*.31)+' L'+Math.round(w*.55)+' 269 H0 Z" fill="'+patch+'"/><path d="M0 180 Q'+Math.round(w*.5)+' 10 '+(w-24)+' 180" stroke="'+line+'" stroke-width="9" fill="none"/><path d="M0 80 L'+(w-24)+' 250" stroke="'+road+'" stroke-width="6" fill="none"/></svg></g>');
  for(const a of p.visible){
   const active=p.selected?.id===a.id,icon=data.artwork[a.motif][s.mode];
   map.push('<g data-marker="'+a.id+'">'+r(a.x-43,a.y-26,86,52,plate,active?'#28573d':edge,8)+(active?r(a.x-45,a.y-28,90,56,'none','#28573d',10):'')+'<g transform="translate('+(a.x-18)+' '+(a.y-19)+')">'+icon+'</g>'+t(a.x,a.y+15,a.short,9.5,600).replace('<text ','<text text-anchor="middle" ')+'</g>');
  }
 }else{
  map.push(r(23,87,w-46,82,plate,edge),t(34,112,'Ofullständig läsning',15,700),t(34,133,'Inga aktuella objekt visas.',12),t(34,151,'Inte bevis på noll förändringar.',12));
 }
 const mapSvg='<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="269" viewBox="0 0 '+w+' 269" font-family="DejaVu Sans,sans-serif" aria-hidden="true">'+map.join('')+'</svg>';
 const btn=(type,id,label,pressed)=>'<button type="button" data-action="'+type+'"'+(id===null?'':' data-id="'+id+'"')+(pressed===undefined?'':' aria-pressed="'+pressed+'"')+'>'+label+'</button>';
 const controls=btn('theme','light','Ljus karta',!dark)+btn('theme','dark','Mörk karta',dark)+btn('mode','color','V2 färg',s.mode==='color')+btn('mode','mono','V2 mono',s.mode==='mono');
 const overlays=p.visible.map(a=>'<button type="button" class="marker" data-action="select" data-id="'+a.id+'" aria-label="'+a.label+'" style="left:'+((a.x-43)/w*100)+'%;top:'+((a.y-26)/269*100)+'%;width:'+(86/w*100)+'%;height:'+(52/269*100)+'%"></button>').join('');
 const detail=p.selected?'<div class="detail"><strong>'+p.selected.label+'</strong><p>'+p.selected.status+'</p><p>'+p.selected.note+'</p></div>':p.unavailable?'<p role="status">Valt objekt otillgängligt. Ingen ersättning väljs.</p>':'<p>Välj ett exempel på kartan eller i listan.</p>';
 const markup='<h1 tabindex="-1">Skogssikt · Utforska</h1><p>Fiktiv kartvy – offline designprov</p><div class="controls">'+controls+'</div><div class="map">'+mapSvg+overlays+'</div><p>V1 händelse/observation · V2 metodmotiv</p><p role="status">'+(p.visible.length?'7 fiktiva exempel · ej klassbevis':'Ofullständig läsning – tidigare komplett underlag bevaras.')+'</p>'+detail+(s.selected!==null?btn('clear',null,'Stäng val'):'')+'<details><summary>Välj även i lista</summary><div class="list">'+p.visible.map(a=>btn('select',a.id,a.label)).join('')+'</div></details><div class="controls">'+btn(s.read==='available'?'partial':'restore',null,s.read==='available'?'Simulera ofullständig läsning':'Återställ testunderlag')+'</div><p>Ingen kundvisningsrättighet verifierad.</p>';
 let y=112;const parts=[t(12,26,'Skogssikt · Utforska',20,700),t(12,46,'Fiktiv kartvy · offline designprov',12,400,'#51634e')];
 for(const [i,label,active] of [[0,'Ljus karta',!dark],[1,'Mörk karta',dark],[2,'V2 färg',s.mode==='color'],[3,'V2 mono',s.mode==='mono']]){
  const cw=(w-30)/2,x=12+(i%2)*(cw+6),yy=57+Math.floor(i/2)*26;
  parts.push(r(x,yy,cw,23,active?'#e1ebdf':'#fff','#a9b5a5',6),t(x+8,yy+15,label,11,active?700:400));
 }
 parts.push('<g transform="translate(0 '+y+')">'+map.join('')+'</g>');y+=284;
 parts.push(t(12,y,'V1 händelse/observation · V2 metodmotiv',11,600));y+=19;
 parts.push(t(12,y,p.visible.length?'7 fiktiva exempel – inga verkliga händelser':'Tidigare komplett underlag bevaras.',11));y+=15;
 if(p.selected){parts.push(r(12,y,w-24,78,'#fff','#d6ddcf'),t(22,y+21,p.selected.label,14,700),t(22,y+41,p.selected.status,11,600,'#355c6c'),t(22,y+60,p.selected.note,11));y+=90;}
 else if(p.unavailable){parts.push(r(12,y,w-24,54,'#fff','#d6ddcf'),t(22,y+21,'Valt objekt otillgängligt.',13,700),t(22,y+40,'Ingen ersättning väljs.',11));y+=66;}
 else {parts.push(t(12,y+15,'Välj ett exempel direkt på kartan.',12));y+=27;}
 parts.push(t(12,y+14,'Ingen kundvisningsrättighet verifierad.',11,600));
 const preview='<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+(y+28)+'" viewBox="0 0 '+w+' '+(y+28)+'" font-family="DejaVu Sans,sans-serif"><title>Skogssikt – integrerad kartkandidat</title><desc>Fiktiva exempel med V1, V2, neutral metod och separat källstatus. Ingen verklig kartdata eller klassificering.</desc>'+r(0,0,w,y+28,'#f6f5ef','none',0)+parts.join('')+'</svg>\n';
 return {markup,preview};
}
function listener(data,root){
 const m=model(data);let state=m.initial();const draw=()=>{root.innerHTML=view(data,state).markup;};draw();
 root.addEventListener('click',ev=>{const b=ev.target.closest('button[data-action]');if(!b||!root.contains(b))return;try{state=m.transition(state,{type:b.dataset.action,id:b.dataset.id});}catch{return;}draw();const next=[...root.querySelectorAll('button[data-action]')].find(x=>x.dataset.action===b.dataset.action&&x.dataset.id===b.dataset.id);(next||root.querySelector('h1')).focus();});
 return {state:()=>({...state})};
}
function html(data){
 return '<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; connect-src \'none\'; base-uri \'none\'; form-action \'none\'"><title>Skogssikt – integrerad kartkandidat</title><style>body{margin:0 auto;max-width:'+data.width+'px;font:16px system-ui;color:#223a2a;background:#f6f5ef}h1,p,details,.controls,.detail{margin:12px}h1{font-size:21px}button{font:inherit;min-height:44px;background:white;color:#223a2a;border:1px solid #a9b5a5;border-radius:8px;padding:8px;cursor:pointer}button:focus-visible{outline:3px solid #355c6c;outline-offset:2px}button[aria-pressed=true]{background:#e1ebdf;font-weight:600}.controls{display:grid;grid-template-columns:repeat(2,1fr);gap:6px}.map{position:relative;line-height:0}.map>svg{width:100%;height:auto}.map .marker{position:absolute;background:transparent;border:0;padding:0;min-height:0}.marker:hover{outline:2px solid #355c6c}.list{display:grid;gap:6px}.detail{padding:10px;border:1px solid #d6ddcf;background:white;border-radius:8px}</style></head><body><main id="root"></main><script>'+model.toString()+'\n'+view.toString()+'\n'+listener.toString()+'\nlistener('+JSON.stringify(data).replace(/</g,'\\u003c')+',document.getElementById("root"));</script></body></html>\n';
}
if(require.main===module){
 const w=Number(process.argv[2]||390),mode=process.argv[3]||'overview',data=makeData(readSources(),w),m=model(data);let s=m.initial();
 if(mode==='html')process.stdout.write(html(data));else{
  if(['unknown','partial'].includes(mode))s=m.transition(s,{type:'select',id:'X07'});
  if(mode==='mono'){s=m.transition(s,{type:'theme',id:'dark'});s=m.transition(s,{type:'mode',id:'mono'});s=m.transition(s,{type:'select',id:'X05'});}
  if(mode==='partial')s=m.transition(s,{type:'partial'});
  if(!['overview','mono','unknown','partial'].includes(mode))throw Error('invalid view');
  process.stdout.write(view(data,s).preview);
 }
}
module.exports={pins,verify,readSources,makeData,model,view,listener,html};
