'use strict';
// Manual, synthetic A/B candidate; no production import or execution.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const season=require('./pm035-v1-season-board.cjs');
const dir=path.join(__dirname,'../browser/customer-journey');
const pins=Object.freeze({
 'pm035-brand-start-candidate.html':'dde451bb90b2ac85f72794afbda344b5553c55c7f58b6f374462121c77981fd6',
 'pm035-brand-start-candidate.css':'3030a6931a18a26a3f509e24b042dfd75fc34230d1238fa6d663c0ea92411a65',
 'pm035-status-ui.mjs':'58492f12f8ef13d6c974c63c9b5cbfb955feb0460fe75cc608672b0d85934821',
 'pm035-status-model.mjs':'ed96fbe2cf18a1f549c83d3acc3bb8edc2acd7731a39565b51fd8305256bafeb',
 'pm035-status-workspace.mjs':'1479c6ad84280f480825588855987a29e58a7d49e5a4f5a34b888da44d4f0ad9',
 'pm035-shell-candidate.css':'bf6ee2d5db3298b3e9c1a679fb6d2e23495bc269709141faa3953bceb432f956'
});
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const seasonHash=()=>sha(fs.readFileSync(path.join(__dirname,'pm035-v1-season-board.cjs')));
const SEASON_SHA='c5353334380b149deff6a30aceabd18afb0b93ad28157e0ae73d29e91d93ed4e';
function load(){
 const base=Object.fromEntries(Object.keys(pins).map(n=>[n,fs.readFileSync(path.join(dir,n))]));
 return {base,art:season.readSources()};
}
function verify(input){
 if(!input||!input.base||Object.keys(input.base).sort().join('|')!==Object.keys(pins).sort().join('|'))throw Error('baseline source set');
 for(const [name,hash] of Object.entries(pins))if(!Buffer.isBuffer(input.base[name])||sha(input.base[name])!==hash)throw Error('baseline pin '+name);
 if(seasonHash()!==SEASON_SHA)throw Error('season generator pin');
 season.verify(input.art);
}
const scope='body.pm035-brand-start #workspace:not([hidden]):has(.pm035-primary [data-view="overview"][aria-current="page"]) #results:not([hidden]):has(> #status[data-status="empty"]) #event-panel:not([hidden]) .pm035-season-idle';
const css='/* Synthetic Start B only. Default hidden; no data or status writes. */\n.pm035-season-idle { display: none; }\n'+scope+' { display: block; margin: 12px 0 0; padding: 8px; border: 1px solid var(--skog-line); border-radius: var(--skog-radius-control); background: var(--skog-paper); }\n.pm035-season-idle svg { display: block; width: 100%; max-width: 176px; height: auto; margin: 0 auto; }\n.pm035-season-idle figcaption { color: var(--skog-muted); font-size: var(--skog-size-small); margin-top: 6px; }\n';
function shouldShow({variant,workspaceVisible,overview,resultsVisible,eventVisible,status}){
 return variant==='B'&&workspaceVisible===true&&overview===true&&resultsVisible===true&&eventVisible===true&&status==='empty';
}
function pixels(id){
 const rows=season.scene(id),out=[];
 for(let y=0;y<season.H;y++)for(let x=0;x<season.W;){
  const c=rows[y][x];let end=x+1;while(end<season.W&&rows[y][end]===c)end++;
  out.push('<rect x="'+x+'" y="'+y+'" width="'+(end-x)+'" height="1" fill="'+c+'"/>');x=end;
 }
 return out.join('');
}
// Fixed illustrative winter example, not today's season, weather or observation.
const motif='winter';
function figure(){
 return '<figure class="pm035-season-idle"><svg xmlns="http://www.w3.org/2000/svg" width="176" height="112" viewBox="0 0 44 28" aria-hidden="true" focusable="false" shape-rendering="crispEdges">'+pixels(motif)+'</svg><figcaption>Illustration – inte aktuellt naturläge.</figcaption></figure>';
}
function unique(source,anchor,replacement){
 if(source.split(anchor).length!==2)throw Error('anchor mismatch');
 return source.replace(anchor,()=>replacement);
}
function candidate(input){
 verify(input);
 let source=input.base['pm035-brand-start-candidate.html'].toString('utf8');
 source=unique(source,'<link rel="stylesheet" href="./pm035-brand-start-candidate.css">','<link rel="stylesheet" href="./pm035-brand-start-candidate.css">\n<link rel="stylesheet" href="./pm035-start-season-comparison-b.css">');
 source=unique(source,'<ul id="events"></ul>','<ul id="events"></ul>'+figure());
 return source;
}
const txt=(x,y,s,size=12,weight=400,fill='#20352a')=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" font-weight="'+weight+'" fill="'+fill+'">'+s+'</text>';
const rect=(x,y,w,h,fill='#ffffff',stroke='#d8e1d7',rx=9)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+rx+'" fill="'+fill+'" stroke="'+stroke+'"/>';
// Schematic comparison only. Not a browser screenshot or measured fold.
function preview(input,width=390,status='empty'){
 verify(input);if(![320,390].includes(width)||!['empty','ready','unavailable'].includes(status))throw Error('review scope');
 const W=2*width+24, top=67, baseHeight=570, extra=153;
 const label={empty:'Inga matchande syntetiska händelser',ready:'Syntetiska händelser',unavailable:'Snapshot inte verifierad – inga resultat visas'};
 const out=[txt(12,24,'Start · jämförande designprov',20,600),txt(12,43,'Syntetisk skiss – inte en webbläsarrendering.',12)];
 const rawLogo=input.art['pm035-pixel-tree-reference.svg'].toString().trimEnd();
 for(const [i,variant] of ['A','B'].entries()){
  const x=i*(width+12)+6,show=shouldShow({variant,workspaceVisible:true,overview:true,resultsVisible:true,eventVisible:true,status});
  const h=baseHeight+(show?extra:0);
  out.push('<g data-variant="'+variant+'" transform="translate('+x+' '+top+')">',txt(0,0,variant==='A'?'A · Utan illustration':'B · Med illustration',15,600),
   rect(0,12,width,h,'#f6f7f2','#a9b5a5',14),
   rawLogo.replace('<svg xmlns=','<svg x="12" y="24" xmlns=').replace('width="216" height="216"','width="36" height="36"').replace('id="title"','id="logo-'+variant+'"').replace('aria-labelledby="title"','aria-labelledby="logo-'+variant+'"'),
   txt(59,47,'Skogssikt',20,600),txt(12,77,'Statusprov · Syntetisk testmiljö',11,400,'#52675a'),
   '<g data-core="intro">',txt(12,106,'Skogen i förändring',22,600),txt(12,127,'Följ förändringar i skogen och upptäck',12),txt(12,143,'vad som händer nära dina områden.',12),'</g>',
   rect(12,157,width-24,38,'#e2e8de','#d8e1d7'),txt(22,180,'Naturfoto reserverat för privat bildprov',11,400,'#52675a'),
   txt(12,215,'Vald bevakning',11,600),txt(12,233,'Testområde Norr',12),txt(width/2,215,'Snapshotdag (UTC)',11,600),txt(width/2,233,'Testdag',12),
   '<g data-core="status">',txt(12,257,'Min översikt',17,600),rect(12,266,width-24,43,status==='unavailable'?'#f5e8cc':'#e1ebdf','#d8e1d7'),
   ...(status==='unavailable'?[txt(22,283,'Snapshot inte verifierad –',12,600,'#644517'),txt(22,299,'inga resultat visas',12,400,'#644517')]:status==='empty'?[txt(22,283,'Inga matchande',12,600),txt(22,299,'syntetiska händelser',12)]:[txt(22,291,label[status],12,600)]),'</g>',
   '<g data-core="map">',rect(12,320,width-24,49),txt(22,339,'Kartskiss',14,600),txt(22,355,'Syntetiska punkter, inte en geografisk karta.',10),'</g>',
   '<g data-core="feed">',rect(12,380,width-24,50),txt(22,400,'Förändringsflöde',15,600),txt(22,417,status==='ready'?'Exempelobjekt – syntetiskt':status==='empty'?'Inga matchande poster i testet.':'Inga resultat visas.',11),'</g>');
  if(show){
   out.push('<g data-decoration="winter">',rect(12,438,width-24,145,'#f6f7f2','#d8e1d7'),
    '<g transform="translate('+Math.floor((width-176)/2)+' 445) scale(4)" shape-rendering="crispEdges">'+pixels(motif)+'</g>',
    txt(22,574,'Illustration – inte aktuellt naturläge.',11,400,'#52675a'),'</g>');
  }
  const shift=show?extra:0;
  out.push('<g data-core="history">',rect(12,440+shift,width-24,39),txt(22,464+shift,'Historik',14,600),'</g>',
   '<g data-core="nav">',rect(8,494+shift,width-16,68),...['Start','Flöde','Min bevakning','Utforska'].flatMap((n,j)=>{
    const step=(width-24)/4,xx=12+j*step,ww=step-4;
    return [rect(xx,505+shift,ww,45,j===0?'#e1ebdf':'#ffffff','#748779',6),
     ...(n==='Min bevakning'?[txt(xx+7,522+shift,'Min',10,600),txt(xx+7,536+shift,'bevakning',10)]:[txt(xx+7,531+shift,n,11,600)])];
    }),'</g></g>');
 }
 const height=top+baseHeight+(status==='empty'?extra:0)+25;
 return '<svg xmlns="http://www.w3.org/2000/svg" width="'+W+'" height="'+height+'" viewBox="0 0 '+W+' '+height+'" font-family="DejaVu Sans,sans-serif" role="img" aria-labelledby="review-title"><title id="review-title">A/B Start – syntetisk designskiss, inte webbläsarprov</title><rect width="100%" height="100%" fill="#ffffff"/>'+out.join('\n')+'</svg>\n';
}
if(require.main===module){
 const input=load(),mode=process.argv[2]||'preview';
 if(mode==='html')process.stdout.write(candidate(input));
 else if(mode==='css'){verify(input);process.stdout.write(css);}
 else if(mode==='preview')process.stdout.write(preview(input,Number(process.argv[3]||390),process.argv[4]||'empty'));
 else throw Error('unknown mode');
}
module.exports={load,verify,pins,css,scope,shouldShow,figure,candidate,preview};
