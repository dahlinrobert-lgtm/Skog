'use strict';
// Additive offline review of all nine motifs; no production import.
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const previous=require('./pm035-v1-symbol-board.cjs');
const protectionPin='714b00ddc64a7eed3e7f9f14845e17ffdf54efa35df5ef6e4dfb3e070cd09fcf';
const unique=(s,old,next)=>{
 if(s.split(old).length!==2)throw Error('previous board layout mismatch: '+old.slice(0,80));
 return s.replace(old,()=>next);
};
function build(library,refinement,protection,width=390){
 if(!Buffer.isBuffer(protection)||crypto.createHash('sha256').update(protection).digest('hex')!==protectionPin)throw Error('protection source pin mismatch');
 let board=previous.build(library,refinement,width);
 const icons=[...protection.toString('utf8').matchAll(/<svg\b[^>]*>[\s\S]*?<\/svg>/g)].map(m=>m[0]);
 if(icons.length!==4)throw Error('unexpected protection/case artwork');
 for(const id of ['protected-area','authority-case']){
  const matches=icons.filter(s=>s.split('>')[0].includes('data-candidate="'+id+'"'));
  if(matches.length!==2||matches[0]!==matches[1])throw Error('artwork mismatch '+id);
  const marker='<g data-row="'+id+'">';
  const row=board.slice(board.indexOf(marker)).split('</g>')[0]+'</g>';
  const y=Number(row.match(/^<g data-row="[^"]+"><rect x="8" y="(\d+)"/)?.[1]);
  if(!Number.isFinite(y))throw Error('missing reserved row '+id);
  const placeholder='<rect x="19" y="'+(y+14)+'" width="116" height="55" rx="6" fill="#f6f5ef" stroke="#a9b5a5" stroke-dasharray="4 4"/>\n'
   +'<text x="32" y="'+(y+36)+'" font-size="12" fill="#51634e" font-weight="600">Reserverad</text><text x="32" y="'+(y+52)+'" font-size="11" fill="#51634e" font-weight="400">Ingen ikon</text>';
  const placed=[[35,1],[108,2]].map(([cx,scale])=>matches[0].replace(/^<svg\b/,'<svg x="'+(cx-18*scale)+'" y="'+(y+43-12*scale)+'" width="'+36*scale+'" height="'+24*scale+'"')).join('\n');
  let next=unique(row,placeholder,placed);
  next=unique(next,'Väntar på #2396',id==='protected-area'?'Förslag · ej kartgräns':'Förslag');
  // No inference of restriction from the protected-area motif.
  if(id==='protected-area')next=unique(next,'Ingen faktisk gräns','Ej bevis på förbud');
  board=unique(board,row,next);
 }
 board=unique(board,'Områden och ärenden – väntande','Områden och ärenden');
 board=unique(board,'7 motiv från main · 2 reserverade','9 motiv från main · designprov');
 board=unique(board,'Sju befintliga motiv, två reserverade platser, separat källstatus.','Nio befintliga motiv, separat källstatus. Skyddssymbolen är ingen faktisk gräns eller bevis på avverkningsförbud.');
 return board;
}
if(require.main===module){
 const read=name=>fs.readFileSync(path.join(__dirname,name));
 process.stdout.write(build(read('pm035-symbol-library-candidate.html'),read('pm035-symbol-refinement-candidate.html'),read('pm035-protection-case-candidate.html'),Number(process.argv[2]||390)));
}
module.exports={build,protectionPin};
