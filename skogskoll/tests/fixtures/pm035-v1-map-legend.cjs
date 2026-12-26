'use strict';
// Static synthetic map only; no geographic coordinates, source requests or production import.
const fs=require('node:fs');
const path=require('node:path');
const board=require('./pm035-v1-symbol-board-nine.cjs');
const rows=[
 ['A','planned','Avverkningsanmälan','Registrerad uppgift','Inte utförd åtgärd'],
 ['B','completed','Utförd avverkning','Registrerad uppgift','Utförande kräver eget bevis'],
 ['C','consultation','Samråd','Registrerad uppgift','Inte tillstånd'],
 ['D','prescribed-fire','Naturvårdsbränning','Registrerad uppgift','Inte aktiv brand'],
 ['E','satellite','Satellitobservation','Möjlig observation','Orsak eller utfall ej verifierat'],
 ['F','birch','Björkmotiv (ej verifierat)','Okänd / ofullständig','Okänt trädslag får inte påstås'],
 ['G','mixed','Blandskog','Komplett observation','Ingen antagen andel'],
 ['H','protected-area','Skyddat naturområde','Registrerad uppgift','Ej bevis på förbud'],
 ['I','authority-case','Myndighetsärende','Registrerad uppgift','Inte beslut eller tillstånd']
];
const esc=v=>v.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
const getSvg=s=>[...s.matchAll(/<svg\b[^>]*>[\s\S]*?<\/svg>/g)].map(m=>m[0]);
const text=(x,y,s,size=12,weight=400,fill='#223a2a')=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" font-weight="'+weight+'" fill="'+fill+'">'+esc(s)+'</text>';
function build(library,refinement,protection,width=390){
 const original=board.build(library,refinement,protection,width);
 const symbols=new Map();
 for(const [,id] of rows){
  const row=original.slice(original.indexOf('<g data-row="'+id+'">')).split('\n</g>')[0];
  const icons=getSvg(row);
  if(icons.length!==2)throw Error('missing symbol '+id);
  const match=icons[0].match(/^<svg x="[^"]+" y="[^"]+" width="(\d+)" height="(\d+)"/);
  if(!match)throw Error('missing nominal symbol size '+id);
  symbols.set(id,{w:+match[1],h:+match[2],art:icons[0].replace(match[0],'<svg')});
 }
 const place=(id,cx,cy)=>{
  const {w,h,art}=symbols.get(id);
  return art.replace(/^<svg\b/,'<svg x="'+(cx-w/2)+'" y="'+(cy-h/2)+'" width="'+w+'" height="'+h+'"');
 };
 // Pixel-only diagram: no CRS, basemap, coordinates from real data or actual parcel.
 const inner=width-24,mid=width/2;
 const p=[];
 p.push(text(12,27,'Skogssikt · Kartlegend',20,700),text(12,47,'Offline designprov – påhittad karta',12,400,'#51634e'));
 p.push('<g data-panel="synthetic-map"><rect x="12" y="58" width="'+inner+'" height="290" rx="8" fill="#e1ead7" stroke="#bbc9b2"/>');
 // Inert abstract land patches and stream, deliberately schematic.
 p.push('<g data-geometry="synthetic-land" fill="#c6d9bb"><path d="M20 71 L'+(mid-15)+' 68 L'+(mid-38)+' 130 L25 158 Z"/><path d="M'+(width-90)+' 192 L'+(width-20)+' 170 L'+(width-20)+' 334 L'+(width-112)+' 331 Z"/><path d="M22 218 L'+(mid-54)+' 211 L'+(mid-35)+' 330 L22 331 Z"/></g>');
 p.push('<path data-geometry="synthetic-stream" d="M'+(mid+40)+' 62 Q'+(mid-5)+' 111 '+(mid+28)+' 152 T'+(mid-8)+' 232 T'+(mid+28)+' 340" fill="none" stroke="#a9c5cb" stroke-width="8"/>');
 p.push('<path data-geometry="synthetic-trail" d="M18 185 Q'+mid+' 155 '+(width-18)+' 201" fill="none" stroke="#f8f6e8" stroke-width="7"/>');
 // This sample geometry is NOT the protected-area icon; a separate solid outline.
 p.push('<path data-geometry="synthetic-area" d="M'+(mid-42)+' 248 L'+(mid+28)+' 237 L'+(mid+48)+' 303 L'+(mid-34)+' 324 Z" fill="#bad3c5" fill-opacity=".72" stroke="#355c6c" stroke-width="2"/>');
 for(let i=0;i<rows.length;i++){
  const [key,id]=rows[i],cx=Math.round(12+inner*(i%3+.5)/3),cy=109+Math.floor(i/3)*86;
  p.push('<g data-map-marker="'+id+'"><rect x="'+(cx-34)+'" y="'+(cy-23)+'" width="68" height="46" rx="7" fill="#ffffff" stroke="#a9b5a5"/>');
  p.push(place(id,cx,cy-4),text(cx-3,cy+18,key,10,700),'</g>');
 }
 p.push('<rect x="18" y="328" width="'+(inner-12)+'" height="17" rx="3" fill="#e1ead7"/>',text(19,340,'Påhittad yta vid H · ingen verklig gräns',11,600),'</g>');
 p.push(text(12,369,'Motiv och källstatus',15,700),text(12,388,'A–I kopplar kartan till legenden.',12,400,'#51634e'));
 let y=399;
 const groups=new Map([[0,'Händelser och uppgifter'],[4,'Observation'],[5,'Skogens sammansättning'],[7,'Områden och ärenden']]);
 for(let i=0;i<rows.length;i++){
  const [key,id,label,status,note]=rows[i];
  if(groups.has(i)){p.push(text(12,y+15,groups.get(i),13,700));y+=23;}
  p.push('<g data-legend-row="'+id+'"><rect x="12" y="'+y+'" width="'+inner+'" height="77" rx="7" fill="#fff" stroke="#d6ddcf"/>',place(id,42,y+29));
  p.push(text(72,y+18,key+' · '+label,13,700));
  p.push(text(72,y+36,'Källstatus (exempel)',11,400,'#51634e'));
  p.push(text(72,y+50,status,12,700,'#355c6c'));
  p.push(text(72,y+64,note,11));
  p.push('</g>');y+=84;
 }
 p.push('<g data-panel="source-status"><rect x="12" y="'+y+'" width="'+inner+'" height="170" rx="7" fill="#fff" stroke="#d6ddcf"/>');
 p.push(text(21,y+21,'Vad betyder källstatus?',14,700));
 const statuses=[['Registrerad uppgift','Inget automatiskt utförandebevis'],['Möjlig observation','Orsak/utfall ej verifierat'],['Komplett observation','Kvalificerat, jämförbart underlag krävs'],['Okänd / ofullständig','Inget påstående om noll förändringar']];
 for(let i=0;i<statuses.length;i++){
  const [label,note]=statuses[i];
  p.push(text(21,y+43+i*31,label,12,700),text(21,y+56+i*31,note,11,400,'#51634e'));
 }
 p.push('</g>');
 p.push(text(12,y+194,'Ingen kundvisningsrättighet verifierad.',12,600),text(12,y+212,'Inga verkliga uppgifter eller observationer.',11,400,'#51634e'));
 const height=y+228;
 return '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="'+width+'" height="'+height+'" viewBox="0 0 '+width+' '+height+'" font-family="DejaVu Sans,sans-serif"><title>Skogssikt – syntetisk kartlegend</title><desc>Enbart designprov. A–I länkar nio symboler till textlegend. Källstatus är påhittade exempel, inte faktiska observationer. H har en separat påhittad yta, inte verklig gräns. Inga kundvisningsrättigheter verifierade.</desc><rect width="100%" height="100%" fill="#f6f5ef"/>'+p.join('\n')+'</svg>\n';
}
if(require.main===module){
 const read=name=>fs.readFileSync(path.join(__dirname,name));
 process.stdout.write(build(read('pm035-symbol-library-candidate.html'),read('pm035-symbol-refinement-candidate.html'),read('pm035-protection-case-candidate.html'),Number(process.argv[2]||390)));
}
module.exports={build};
