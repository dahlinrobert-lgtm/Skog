'use strict';
// Separate static design review, no production import or source access.
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const pins=Object.freeze({
 library:'c1be18ed7674f997b65fb6cb1332cccc8ce4ffbb92c59fb2e15b3d92759ef827',
 refinement:'4ebdd86406e97bfd4618e7432c997b8b302f0942f7fa5a6b1eaa92249d00a530'
});
const groups=[
 ['Händelser och uppgifter',[
  ['planned','library','data-event-icon',['Avverknings-','anmälan'],'Preliminärt ägarval','Inte utförd åtgärd',36,24],
  ['completed','library','data-event-icon',['Utförd','avverkning'],'Preliminärt ägarval','Kräver utförandebevis',36,24],
  ['consultation','library','data-icon',['Samråd'],'Förslag','Inte tillstånd',36,24],
  ['prescribed-fire','refinement','data-refinement',['Naturvårds-','bränning'],'Nytt alternativ','Inte aktiv brand',36,24]
 ]],
 ['Observation',[
  ['satellite','refinement','data-refinement',['Satellit-','observation'],'Nytt alternativ','Möjlig förändring',36,24]
 ]],
 ['Skogens sammansättning',[
  ['birch','library','data-icon',['Björk'],'Förslag','Kvalificerat trädslag',24,28],
  ['mixed','library','data-icon',['Blandskog'],'Förslag','Ingen antagen andel',48,28]
 ]],
 ['Områden och ärenden – väntande',[
  ['protected-area',null,null,['Skyddat','naturområde'],'Väntar på #2396','Ingen faktisk gräns',0,0],
  ['authority-case',null,null,['Myndighets-','ärende'],'Väntar på #2396','Inte beslut/tillstånd',0,0]
 ]]
];
const esc=v=>v.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
const getSvg=s=>[...s.matchAll(/<svg\b[^>]*>[\s\S]*?<\/svg>/g)].map(m=>m[0]);
function build(library,refinement,size=390) {
 const buffers={library,refinement};
 for(const [key,expected] of Object.entries(pins)){
  if(!Buffer.isBuffer(buffers[key])||crypto.createHash('sha256').update(buffers[key]).digest('hex')!==expected)throw Error(key+' source pin mismatch');
 }
 if(size!==320&&size!==390)throw Error('invalid review width');
 const source=Object.fromEntries(Object.entries(buffers).map(([k,b])=>[k,getSvg(b.toString('utf8'))]));
 let y=96,parts=[];
 const txt=(x,yy,value,font=13,color='#223a2a',weight=400)=>'<text x="'+x+'" y="'+yy+'" font-size="'+font+'" fill="'+color+'" font-weight="'+weight+'">'+esc(value)+'</text>';
 for(const [group,rows] of groups){
  parts.push(txt(12,y+16,group,13,'#223a2a',700));y+=25;
  for(const [id,key,selector,label,status,note,w,h] of rows){
   const height=91;
   parts.push('<g data-row="'+id+'"><rect x="8" y="'+y+'" width="'+(size-16)+'" height="'+(height-5)+'" rx="8" fill="#ffffff" stroke="#d6ddcf"/>');
   if(key){
    const matches=source[key].filter(s=>s.split('>')[0].includes(selector+'="'+id+'"'));
    if(matches.length!==2||matches[0]!==matches[1])throw Error('artwork mismatch '+id);
    for(const [cx,scale] of [[35,1],[108,2]])parts.push(matches[0].replace(/^<svg\b/,'<svg x="'+(cx-w*scale/2)+'" y="'+(y+43-h*scale/2)+'" width="'+w*scale+'" height="'+h*scale+'"'));
   }else{
    parts.push('<rect x="19" y="'+(y+14)+'" width="116" height="55" rx="6" fill="#f6f5ef" stroke="#a9b5a5" stroke-dasharray="4 4"/>');
    parts.push(txt(32,y+36,'Reserverad',12,'#51634e',600)+txt(32,y+52,'Ingen ikon',11,'#51634e'));
   }
   label.forEach((v,i)=>parts.push(txt(166,y+22+i*16,v,14,'#223a2a',700)));
   parts.push(txt(166,y+(label.length===2?55:43),status,11,'#51634e',600));
   parts.push(txt(166,y+(label.length===2?72:62),note,11,'#223a2a'));
   parts.push('</g>');y+=height;
  }
 }
 const legendY=y+8;
 parts.push('<g data-legend="evidence"><rect x="8" y="'+legendY+'" width="'+(size-16)+'" height="173" rx="8" fill="#ffffff" stroke="#d6ddcf"/>');
 parts.push(txt(19,legendY+23,'Källstatus – separat från symbolen',14,'#223a2a',700));
 const legend=[
  ['Registrerad uppgift','Inte automatiskt utförd åtgärd'],
  ['Möjlig observation','Orsak eller utfall ej verifierat'],
  ['Komplett observation','Endast kvalificerat, jämförbart underlag'],
  ['Okänd / ofullständig','Inget påstående om noll förändringar']
 ];
 legend.forEach(([a,b],i)=>{parts.push(txt(19,legendY+45+i*32,a,12,'#223a2a',600));parts.push(txt(19,legendY+59+i*32,b,11,'#51634e'));});
 parts.push('</g>');const height=legendY+210;
 return '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="'+size+'" height="'+height+'" viewBox="0 0 '+size+' '+height+'" font-family="DejaVu Sans,sans-serif" shape-rendering="crispEdges"><title>Skogssikt – V1 symboltavla</title><desc>Offline designprov. Sju befintliga motiv, två reserverade platser, separat källstatus. Ingen faktisk observation eller produktionsacceptans.</desc><rect width="100%" height="100%" fill="#f6f5ef"/>'+txt(12,27,'Skogssikt · V1-symboltavla',size===320?18:20,'#223a2a',700)+txt(12,49,'Designprov – inga verkliga händelser',12,'#51634e')+txt(12,67,'7 motiv från main · 2 reserverade',12,'#51634e')+txt(24,87,'1×',12,'#51634e')+txt(99,87,'2×',12,'#51634e')+txt(166,87,'Motiv och villkor',12,'#51634e',600)+parts.join('\n')+txt(12,height-19,'Ingen kundvisningsrättighet verifierad.',12,'#51634e')+'</svg>\n';
}
if(require.main===module){
 const width=Number(process.argv[2]||390);
 const a=fs.readFileSync(path.join(__dirname,'pm035-symbol-library-candidate.html'));
 const b=fs.readFileSync(path.join(__dirname,'pm035-symbol-refinement-candidate.html'));
 process.stdout.write(build(a,b,width));
}
module.exports={build,pins};
