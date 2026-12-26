'use strict';
// Separate original 2D pixel studies. No source event, class inference or production import.
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const W=36,H=24;
const pins=Object.freeze({
 'pm035-pixel-tree-reference.svg':'dfb315d8701e25508451ab9cb1d01500c9d8cf06bfbf532d51875c6de525b59e',
 'pm035-symbol-library-candidate.html':'c1be18ed7674f997b65fb6cb1332cccc8ce4ffbb92c59fb2e15b3d92759ef827',
 'pm035-symbol-refinement-candidate.html':'4ebdd86406e97bfd4618e7432c997b8b302f0942f7fa5a6b1eaa92249d00a530',
 'pm035-protection-case-candidate.html':'714b00ddc64a7eed3e7f9f14845e17ffdf54efa35df5ef6e4dfb3e070cd09fcf',
 'pm035-v1-symbol-board-nine.cjs':'98acb2bb39fb2b4abadeaa92e1b1d9f118b10d270f0c37ad7a2436884ac97317'
});
const colors=Object.freeze({dark:'#28573d',pine:'#42794c',light:'#73a35c',bark:'#765b40',stump:'#b16d38',cut:'#e3a34d',grass:'#92906b',ground:'#b5c6a3'});
const motifs=Object.freeze({
 clearcut:Object.freeze({label:'Kalavverkning',note:'Öppen yta, låga stubbar'}),
 thinning:Object.freeze({label:'Gallring',note:'Glesare, kvarstående träd'}),
 selective:Object.freeze({label:'Plockhuggning',note:'Ojämn trädhöjd, lokal lucka'})
});
function verify(sources){
 if(!sources||Object.keys(sources).sort().join('|')!==Object.keys(pins).sort().join('|'))throw Error('source set mismatch');
 for(const [name,sha] of Object.entries(pins)){
  const b=sources[name];if(!Buffer.isBuffer(b)||crypto.createHash('sha256').update(b).digest('hex')!==sha)throw Error('source pin mismatch: '+name);
 }
}
function readSources(){return Object.fromEntries(Object.keys(pins).map(n=>[n,fs.readFileSync(path.join(__dirname,n))]));}
function grid(id){
 if(!Object.hasOwn(motifs,id))throw Error('unknown design motif');
 const g=Array.from({length:H},()=>Array(W).fill(null)),c=colors;
 const put=(x,y,v)=>{if(!Number.isInteger(x)||!Number.isInteger(y)||x<0||x>=W||y<0||y>=H)throw Error('pixel out of bounds');g[y][x]=v;};
 const run=(x,y,n,v)=>{for(let k=0;k<n;k++)put(x+k,y,v);};
 // Sparse ground line, not a boundary, tile, platform or land-use geometry.
 for(const [x,y,n] of [[1,21,6],[9,21,7],[18,21,5],[25,21,9],[4,22,4],[12,22,6],[23,22,5],[31,22,3]])run(x,y,n,c.ground);
 function stump(x,y){run(x-1,y,3,c.cut);run(x-1,y+1,3,c.stump);put(x,y+2,c.bark);put(x-1,y+2,c.bark);}
 function shoot(x,y){put(x,y,c.dark);put(x-1,y+1,c.light);put(x,y+1,c.pine);put(x+1,y+2,c.light);put(x,y+2,c.dark);put(x,y+3,c.bark);}
 function spruce(x,top,bottom,half){
  for(let y=top+3;y<=bottom;y++)put(x,y,c.bark);
  const canopy=bottom-top-2;
  for(let j=0;j<canopy;j++){
   const r=Math.min(half,Math.floor(j*half/(canopy-1))+(j>2&&j%4===0?1:0));
   const left=x-r,right=x+r-(j%4===2&&r>1?1:0);
   run(left,top+j,right-left+1,c.dark);
   if(r>0){run(left+1,top+j,Math.max(1,r),c.pine);if(j%3===0&&r>1)put(left+1,top+j,c.light);}
  }
 }
 if(id==='clearcut'){stump(5,18);stump(15,18);stump(26,18);stump(32,19);shoot(10,17);shoot(21,17);}
 else if(id==='thinning'){spruce(6,5,21,4);spruce(18,4,21,4);spruce(30,5,21,4);stump(12,18);stump(24,18);}
 else{spruce(7,2,21,5);spruce(12,11,21,3);spruce(29,6,21,5);stump(20,18);shoot(24,17);}
 for(const [x,y] of [[3,20],[17,20],[28,20]])if(g[y][x]===null)put(x,y,c.grass);
 return g;
}
function art(id,x,y,scale){
 if(![1,2,3].includes(scale)||!Number.isInteger(x)||!Number.isInteger(y))throw Error('invalid integer projection');
 const rows=grid(id),parts=[];
 for(let j=0;j<H;j++)for(let i=0;i<W;){
  const c=rows[j][i];let end=i+1;while(end<W&&rows[j][end]===c)end++;
  if(c!==null)parts.push('<rect x="'+i+'" y="'+j+'" width="'+(end-i)+'" height="1" fill="'+c+'"/>');i=end;
 }
 return '<g data-motif="'+id+'" data-scale="'+scale+'" transform="translate('+x+' '+y+') scale('+scale+')" shape-rendering="crispEdges">'+parts.join('')+'</g>';
}
function originalCompleted(sources){
 const icons=[...sources['pm035-symbol-library-candidate.html'].toString('utf8').matchAll(/<svg\b[^>]*>[\s\S]*?<\/svg>/g)].map(m=>m[0]).filter(s=>s.split('>')[0].includes('data-event-icon="completed"'));
 if(icons.length!==2||icons[0]!==icons[1])throw Error('V1 illustration mismatch');
 return icons[0];
}
const txt=(x,y,s,size=12,weight=400,color='#223a2a')=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" font-weight="'+weight+'" fill="'+color+'">'+s+'</text>';
const rect=(x,y,w,h,fill='#fff',stroke='#d6ddcf')=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="8" fill="'+fill+'" stroke="'+stroke+'"/>';
function build(sources,width=390){
 verify(sources);if(![320,390].includes(width))throw Error('invalid review width');
 const out=[txt(12,28,'Skogssikt · V2-motivstudie',18,700),txt(12,48,'Illustrationer – inte klassificeringar.',12,400,'#51634e')];
 let y=63;
 for(const [id,m] of Object.entries(motifs)){
  out.push('<g data-study="'+id+'">',rect(12,y,width-24,132),txt(22,y+23,m.label,16,700),txt(22,y+41,m.note,12,400,'#51634e'));
  const centers=[44,Math.round(width/2)-35,width-78];
  for(let scale=1;scale<=3;scale++){
   const x=centers[scale-1]-W*scale/2;
   out.push(art(id,x,y+116-H*scale,scale),txt(centers[scale-1]-6,y+126,scale+'×',10,600,'#51634e'));
  }
  out.push('</g>');y+=140;
 }
 out.push(rect(12,y,width-24,62,'#eef1e8'),originalCompleted(sources).replace(/^<svg\b/,'<svg x="18" y="'+(y+7)+'" width="72" height="48"'),txt(99,y+23,'V1 · Utförd avverkning',13,700),txt(99,y+40,'Oförändrat motiv',11,400,'#51634e'));y+=70;
 out.push(rect(12,y,width-24,86,'#fff'),txt(22,y+23,'Källstatus är separat',14,700),txt(22,y+42,'Okänt underlag = ingen vald V2-typ.',11,400),txt(22,y+59,'Motiv är inte bevis på orsak eller metod.',11,400),txt(22,y+75,'Ingen kundvisningsrättighet verifierad.',11,600,'#51634e'));
 return '<svg xmlns="http://www.w3.org/2000/svg" width="'+width+'" height="'+(y+98)+'" viewBox="0 0 '+width+' '+(y+98)+'" font-family="DejaVu Sans,sans-serif" role="img" aria-labelledby="board-title board-desc"><title id="board-title">Skogssikt – tre illustrativa V2-motiv</title><desc id="board-desc">Kalavverkning, gallring och plockhuggning som separata förslag i tre storlekar. Ej faktiska observationer eller klassbevis. Befintligt V1-motiv för utförd avverkning oförändrat.</desc><rect width="100%" height="100%" fill="#f6f5ef"/>'+out.join('\n')+'</svg>\n';
}
if(require.main===module)process.stdout.write(build(readSources(),Number(process.argv[2]||390)));
module.exports={W,H,pins,colors,motifs,verify,readSources,grid,art,originalCompleted,build};
