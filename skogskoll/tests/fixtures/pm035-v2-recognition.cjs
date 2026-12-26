'use strict';
// Static design review and paper-only recognition rehearsal, not production classification.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const old=require('./pm035-v2-change-motifs.cjs');
const pins=Object.freeze({
 'pm035-v2-change-motifs.cjs':'fcff25508b333372cf9dbf2a7e4ec5195821709ac7252696e3efb97cca7fd2ce',
 'pm035-v2-change-motifs.test.cjs':'62638f5151a4310ab99855b3b1c0c3fb049bc28a07493547dfa061f9931053bb',
 'pm035-v2-change-motifs-preview.svg':'4057e4153e55b7945f661470e272f11fe9b6203a89a0969c601effcc6a60a5fd'
});
const ids=Object.keys(old.motifs),themes=Object.freeze({
 light:Object.freeze({label:'Ljus karta',base:'#e1e9d8',patch:'#c0d0b4',line:'#91aeb2',road:'#faf7ed',text:'#223a2a'}),
 dark:Object.freeze({label:'Mörk karta',base:'#20362e',patch:'#3e5548',line:'#577e87',road:'#786e5c',text:'#f7f6f1'})
});
const plate='#f7f6f1',ink='#223a2a',edge='#355247';
function readSources(){return Object.fromEntries(Object.keys(pins).map(n=>[n,fs.readFileSync(path.join(__dirname,n))]));}
function verify(sources){
 if(!sources||Object.keys(sources).sort().join('|')!==Object.keys(pins).sort().join('|'))throw Error('source set mismatch');
 for(const [n,h] of Object.entries(pins))if(!Buffer.isBuffer(sources[n])||crypto.createHash('sha256').update(sources[n]).digest('hex')!==h)throw Error('source pin mismatch: '+n);
 // Ensure the inherited sources also remain pinned, before using their artwork.
 old.verify(old.readSources());
}
function lum(hex){
 if(!/^#[0-9a-f]{6}$/i.test(hex))throw Error('invalid color');
 let rgb=[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255).map(v=>v<=0.04045?v/12.92:((v+0.055)/1.055)**2.4);
 return .2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2];
}
function ratio(a,b){let x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05);}
function measures(id,theme,mode){
 if(!ids.includes(id)||!Object.hasOwn(themes,theme)||!['bare','plate','mono'].includes(mode))throw Error('invalid measurement');
 const t=themes[theme],pixels=old.grid(id).flat().filter(c=>c!==null);
 const backgrounds=mode==='bare'?[t.base,t.patch,t.line,t.road]:[plate];
 const values=pixels.map(c=>Math.min(...backgrounds.map(b=>ratio(mode==='mono'?ink:c,b))));
 return {pixels:pixels.length,below3:values.filter(v=>v<3).length,min:Math.min(...values)};
}
// Synthetic presentation only. Partial/absent read cannot become a negative event or a class.
function disposition(read,evidence,method){
 if(!['complete','partial','unavailable'].includes(read)||!['qualified_method','observation_only','none'].includes(evidence)||![...ids,'unknown'].includes(method))throw Error('invalid synthetic input');
 if(read!=='complete')return {marker:null,label:'Underlag otillgängligt',status:'Inte bevis på noll förändringar'};
 if(evidence==='none')return {marker:null,label:'Ingen kvalificerad uppgift',status:'Ingen ny slutsats'};
 if(evidence!=='qualified_method'||method==='unknown')return {marker:'neutral',label:'Metod okänd',status:'Möjlig förändring – metod ej verifierad'};
 return {marker:method,label:old.motifs[method].label,status:'Fiktivt kvalificerat exempel'};
}
const txt=(x,y,s,size=12,weight=400,color=ink)=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" font-weight="'+weight+'" fill="'+color+'">'+s+'</text>';
const rect=(x,y,w,h,fill,stroke='none',rx=0)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+rx+'" fill="'+fill+'" stroke="'+stroke+'"/>';
function map(x,y,w,h,theme){
 const t=themes[theme];if(!t)throw Error('invalid theme');
 return '<svg x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'" overflow="hidden">'+rect(0,0,w,h,t.base)+
  '<path d="M0 0 H'+Math.floor(w*.4)+' L'+Math.floor(w*.59)+' '+h+' H0 Z" fill="'+t.patch+'"/>'+
  '<path d="M0 '+Math.floor(h*.8)+' Q'+Math.floor(w*.44)+' 5 '+w+' '+Math.floor(h*.35)+'" stroke="'+t.line+'" stroke-width="5" fill="none"/>'+
  '<path d="M0 '+Math.floor(h*.33)+' L'+w+' '+Math.floor(h*.75)+'" stroke="'+t.road+'" stroke-width="3" fill="none"/></svg>';
}
function symbol(id,x,y,mode,blind=false){
 if(!ids.includes(id)||!['bare','plate','mono'].includes(mode))throw Error('invalid symbol');
 let a=old.art(id,x,y,1);
 if(mode==='mono')a=a.replace(/fill="#[0-9a-f]{6}"/g,'fill="'+ink+'"');
 if(blind)a=a.replace(/ data-motif="[^"]+" data-scale="1"/,'');
 return (mode==='bare'?'':rect(x-4,y-4,44,32,plate,edge,5))+a;
}
function neutral(x,y){
 return rect(x-4,y-4,44,32,plate,edge,5)+
 '<circle cx="'+(x+18)+'" cy="'+(y+12)+'" r="8" fill="none" stroke="'+edge+'" stroke-width="1.5"/>'+txt(x+14,y+16,'?',13,700,edge);
}
function root(w,h,title,desc,parts){
 return '<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'" font-family="DejaVu Sans,sans-serif" role="img"><title>'+title+'</title><desc>'+desc+'</desc>'+rect(0,0,w,h,'#f6f5ef')+parts.join('\n')+'</svg>\n';
}
function board(sources,w=390){
 verify(sources);if(![320,390].includes(w))throw Error('invalid width');
 const p=[txt(12,27,'Skogssikt · Kartkontrast',19,700),txt(12,46,'Fiktiva kartytor · oförändrade V2-motiv, 1×',11)];
 const cw=(w-32)/2;let y=61;
 for(const id of ids){
  p.push(txt(12,y+15,old.motifs[id].label,15,700));y+=23;
  Object.keys(themes).forEach((theme,i)=>{
   const x=12+i*(cw+8),t=themes[theme];p.push(map(x,y,cw,70,theme),txt(x+5,y+13,t.label,10,700,t.text));
   ['bare','plate','mono'].forEach((mode,j)=>{
    const cx=x+Math.floor(cw*(j+.5)/3),left=cx-18;
    p.push(symbol(id,left,y+23,mode),txt(cx-(j===0?10:12),y+64,['Utan','Platta','Mono'][j],9,600,t.text));
   });
  });y+=84;
 }
 p.push(txt(12,y+16,'Okänd metod är inte en V2-typ',15,700));y+=23;
 Object.keys(themes).forEach((theme,i)=>{const x=12+i*(cw+8);p.push(map(x,y,cw,49,theme),neutral(x+Math.floor((cw-36)/2),y+12));});y+=57;
 p.push(txt(12,y+13,'Metod okänd · möjlig förändring',13,700),txt(12,y+31,'Ofullständig läsning: ingen aktuell markör.',11),txt(12,y+47,'Inte bevis på noll förändringar.',11),txt(12,y+63,'Inga kundrättigheter eller klassbevis verifierade.',11));y+=81;
 return root(w,y,'Skogssikt – kontraststudie','Tre V2-motiv mot två uppdiktade kartytor, normal storlek. Separat neutral symbol. Illustration, inte klassificering.',p);
}
// Two fixed counterbalanced forms. No response persistence or actual scoring.
const orderA=[4,9,2,7,0,11,5,8,1,6,3,10];
function trials(form){
 if(!['A','B'].includes(form))throw Error('invalid form');
 const cases=ids.flatMap(id=>Object.keys(themes).flatMap(theme=>['plate','mono'].map(mode=>({id,theme,mode}))));
 return (form==='A'?orderA:[...orderA].reverse()).map((n,i)=>({...cases[n],number:i+1}));
}
function blind(sources,w=390,form='A'){
 verify(sources);if(![320,390].includes(w))throw Error('invalid width');
 const p=[txt(12,27,'Igenkänningsprov · '+form,19,700),txt(12,47,'Välj K = kalavverkning, G = gallring,',11),txt(12,63,'P = plockhuggning eller O = osäker.',11),txt(12,79,'Ändra inte zoom. Ingen verklig kartdata.',11)];
 const cw=(w-32)/2;const start=92;
 trials(form).forEach((r,i)=>{
  const x=12+(i%2)*(cw+8),y=start+Math.floor(i/2)*82,t=themes[r.theme];
  p.push('<g data-trial="'+r.number+'">',map(x,y,cw,54,r.theme),txt(x+7,y+15,String(r.number).padStart(2,'0'),11,700,t.text),symbol(r.id,x+Math.floor((cw-36)/2),y+17,r.mode,true),txt(x+8,y+70,'Svar: ______',11),'</g>');
 });
 return root(w,start+6*82,'Igenkänningsprov '+form,'Tolv omärkta övningsmotiv. Svar anges på separat papper. Ingen facitkod i bilden.',p);
}
if(require.main===module){
 const mode=process.argv[2]||'board',w=Number(process.argv[3]||390),form=process.argv[4]||'A',s=readSources();
 if(mode==='board')process.stdout.write(board(s,w));
 else if(mode==='blind')process.stdout.write(blind(s,w,form));
 else if(mode==='key'){verify(s);process.stdout.write(JSON.stringify(trials(form),null,2)+'\n');}
 else throw Error('invalid mode');
}
module.exports={pins,readSources,verify,themes,plate,ink,ratio,measures,disposition,symbol,neutral,board,trials,blind};
