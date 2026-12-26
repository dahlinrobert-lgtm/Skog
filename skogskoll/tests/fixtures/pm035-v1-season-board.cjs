'use strict';
// Standalone original pixel landscapes: no dates, signals, geographic claims or product imports.
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const W=44,H=28;
const pins=Object.freeze({
 'pm035-pixel-tree-reference.svg':'dfb315d8701e25508451ab9cb1d01500c9d8cf06bfbf532d51875c6de525b59e',
 'pm035-symbol-library-candidate.html':'c1be18ed7674f997b65fb6cb1332cccc8ce4ffbb92c59fb2e15b3d92759ef827',
 'pm035-symbol-refinement-candidate.html':'4ebdd86406e97bfd4618e7432c997b8b302f0942f7fa5a6b1eaa92249d00a530',
 'pm035-protection-case-candidate.html':'714b00ddc64a7eed3e7f9f14845e17ffdf54efa35df5ef6e4dfb3e070cd09fcf'
});
const palettes=Object.freeze({
 spring:Object.freeze({name:'Vår',mood:'Nytt liv',sky:'#DDE6D0',haze:'#EAF0DC',far:'#B5C9AE',mid:'#8BA98B',ground:'#A7B68A',bank:'#7F986E',water:'#91B8B8',glint:'#D6E4DC',spruce:'#416D59',light:'#638C63',leaf:'#A4C773',leafShade:'#7C9F61',bark:'#EEE8D6',barkShade:'#9B9D89',branch:'#777B65',detail:'#F2E6AF'}),
 summer:Object.freeze({name:'Sommar',mood:'Grönska',sky:'#D7E5D9',haze:'#E5EDE0',far:'#A1BFA2',mid:'#72977C',ground:'#82A071',bank:'#587A54',water:'#7BA6AA',glint:'#B9D6C9',spruce:'#315C48',light:'#4F805A',leaf:'#6F9A52',leafShade:'#46764A',bark:'#EEE9D9',barkShade:'#9A9C89',branch:'#686F59',detail:'#E7D7A7'}),
 autumn:Object.freeze({name:'Höst',mood:'Förändring',sky:'#E7DFCF',haze:'#F0E7D5',far:'#C2B49A',mid:'#9A9C7D',ground:'#BCAB7C',bank:'#8E7F5E',water:'#879FA1',glint:'#D1D5C6',spruce:'#45654F',light:'#617D59',leaf:'#CDA050',leafShade:'#A97746',bark:'#F0E5D3',barkShade:'#9F9382',branch:'#776953',detail:'#D6A75F'}),
 winter:Object.freeze({name:'Vinter',mood:'Stillhet',sky:'#DDE6E9',haze:'#EEF2F0',far:'#BACBCB',mid:'#9BAFB0',ground:'#F0F2EA',bank:'#BECDD0',water:'#90ADB7',glint:'#D9E5E6',spruce:'#496860',light:'#718D85',leaf:'#DFE9E8',leafShade:'#BCCED0',bark:'#F5F5EA',barkShade:'#A1AEB0',branch:'#6F8586',detail:'#E4EDEB'})
});
function verify(sources){
 if(!sources||Object.keys(sources).sort().join('|')!==Object.keys(pins).sort().join('|'))throw Error('source set mismatch');
 for(const [name,sha] of Object.entries(pins)){
  const b=sources[name];if(!Buffer.isBuffer(b)||crypto.createHash('sha256').update(b).digest('hex')!==sha)throw Error('source pin mismatch: '+name);
 }
}
function readSources(){return Object.fromEntries(Object.keys(pins).map(n=>[n,fs.readFileSync(path.join(__dirname,n))]));}
function scene(id){
 const p=palettes[id];if(!Object.hasOwn(palettes,id))throw Error('unknown illustration');
 const g=Array.from({length:H},()=>Array(W).fill(p.sky));
 const put=(x,y,c)=>{if(Number.isInteger(x)&&Number.isInteger(y)&&x>=0&&x<W&&y>=0&&y<H)g[y][x]=c;};
 const run=(x,y,w,c)=>{for(let i=0;i<w;i++)put(x+i,y,c);};
 const block=(x,y,w,h,c)=>{for(let j=0;j<h;j++)run(x,y+j,w,c);};
 const stroke=(points,c)=>{for(const [x,y] of points)put(x,y,c);};
 // Horizontal atmosphere and irregular horizon, not isometric terrain.
 run(2,4,13,p.haze);run(27,3,12,p.haze);run(4,5,8,p.haze);
 for(let x=0;x<W;x++){
  const y=12+Math.floor(2*Math.sin(x/5))+Math.floor(Math.sin(x/2.5));
  block(x,y,1,H-y,p.far);
 }
 // Distant irregular treeline.
 for(const [x,y,h] of [[1,12,6],[4,10,8],[7,13,6],[10,11,8],[25,12,7],[28,10,9],[31,12,7],[35,9,10],[39,12,7],[42,10,8]]){
  for(let n=0;n<h;n++){const r=Math.min(2,Math.floor(n/3));run(x-r,y+n,r*2+1,p.mid);}
 }
 for(let x=0;x<W;x++)block(x,18+Math.floor(Math.sin(x/4)),1,11,p.ground);
 // Same stream and shoreline across all studies; purely invented, not a map.
 const water=[[27,4],[25,6],[23,8],[21,11],[19,13],[15,17],[12,22],[8,27],[4,34],[0,44]];
 water.forEach(([x,w],i)=>{run(x-1,18+i,w+2,p.bank);run(x,18+i,w,p.water);if(i%2===1)run(x+3,18+i,Math.max(1,Math.floor(w/4)),p.glint);});
 // Foreground spruce, asymmetric layered silhouette; small square accents.
 block(9,14,2,9,p.branch);
 const branches=[[10,4,1],[9,5,2],[9,6,3],[8,7,4],[7,8,6],[8,9,5],[6,10,8],[5,11,10],[7,12,7],[5,13,10],[4,14,12],[6,15,9],[3,16,14],[4,17,13],[6,18,9]];
 for(const [x,y,w] of branches){run(x,y,w,p.spruce);run(x+1,y,Math.max(1,Math.floor(w/3)),id==='winter'?p.detail:p.light);}
 // Birch-like tree, deliberately illustrative and not a species observation.
 stroke([[33,7],[33,8],[34,9],[34,10],[34,11],[34,12],[34,13],[34,14],[34,15],[34,16],[34,17],[34,18],[34,19],[34,20],[34,21],[34,22]],p.bark);
 block(35,12,1,11,p.barkShade);stroke([[34,14],[34,17],[34,20]],p.branch);
 stroke([[34,13],[33,12],[32,11],[31,10],[30,9],[34,11],[35,10],[36,9],[37,8],[38,7],[34,9],[33,8],[32,7],[31,6],[35,15],[36,14],[37,13],[38,12]],p.branch);
 if(id!=='winter'){
  const crown=[[32,4,4],[30,5,8],[28,6,12],[27,7,13],[28,8,13],[26,9,14],[27,10,13],[28,11,12],[29,12,9],[31,13,7]];
  for(const [x,y,w] of crown)for(let k=0;k<w;k++){
   const n=x+k; if(id==='spring'&&(Math.floor(n/2)*3+Math.floor(y/2)*5)%7<2)continue;
   put(n,y,(Math.floor(n/3)*3+Math.floor(y/2)*5)%7<3?p.leafShade:p.leaf);
  }
  if(id==='autumn')stroke([[29,14],[39,14],[38,16],[28,17],[37,22],[40,23],[30,21]],p.detail);
  if(id==='spring')stroke([[2,21],[5,22],[13,21],[39,22],[41,23]],p.detail);
 }else{
  stroke([[31,6],[32,7],[37,8],[38,7],[29,8],[38,11],[33,12]],p.detail);
  run(0,22,6,p.detail);run(36,23,8,p.detail);
 }
 // Low meadow/shore texture. Never overlays any evidence marker.
 for(const [x,y] of [[1,20],[3,23],[6,21],[9,24],[14,20],[18,22],[39,21],[42,20],[40,24]])put(x,y,id==='winter'?p.bank:p.light);
 return g;
}
function art(id,x,y,scale){
 const rows=scene(id),out=[];
 // Pixel runs are integer cell multiples; equivalent to adjacent equal square pixels.
 for(let j=0;j<H;j++)for(let i=0;i<W;){
  const c=rows[j][i];let end=i+1;while(end<W&&rows[j][end]===c)end++;
  out.push('<rect x="'+i+'" y="'+j+'" width="'+(end-i)+'" height="1" fill="'+c+'"/>');i=end;
 }
 return '<g data-illustration="'+id+'" transform="translate('+x+' '+y+') scale('+scale+')" shape-rendering="crispEdges">'+out.join('')+'</g>';
}
const txt=(x,y,s,size=12,weight=400)=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" font-weight="'+weight+'" fill="#223a2a">'+s+'</text>';
function build(sources,width=390){
 verify(sources);if(![320,390,720].includes(width))throw Error('unsupported review width');
 const cols=width===720?4:2,margin=12,gap=8,cardW=Math.floor((width-2*margin-(cols-1)*gap)/cols);
 const scale=Math.floor((cardW-8)/W),cardH=H*scale+51,start=111;
 const logo=sources['pm035-pixel-tree-reference.svg'].toString('utf8').trimEnd().replace('<svg xmlns=','<svg x="12" y="12" xmlns=').replace('width="216" height="216"','width="36" height="36"');
 const out=[logo,txt(58,35,'Skogssikt',20,600),txt(12,75,'Skogen genom året',21,600),txt(12,94,'Illustrationer – inte aktuellt naturläge.',12)];
 let i=0;for(const [id,p] of Object.entries(palettes)){
  const x=margin+(i%cols)*(cardW+gap),y=start+Math.floor(i/cols)*(cardH+gap);
  out.push('<g data-season="'+id+'"><rect x="'+x+'" y="'+y+'" width="'+cardW+'" height="'+cardH+'" rx="8" fill="#ffffff" stroke="#d6ddcf"/>',
   art(id,x+Math.floor((cardW-W*scale)/2),y+5,scale),txt(x+10,y+H*scale+25,p.name,16,600),txt(x+10,y+H*scale+41,p.mood,12),'</g>');i++;
 }
 const end=start+(4/cols)*(cardH+gap);
 out.push(txt(12,end+12,'Samma skogsglänta, fyra uttryck.',12,600),txt(12,end+30,'Ingen plats, tid eller observation avses.',11));
 const h=end+46;
 return '<svg xmlns="http://www.w3.org/2000/svg" width="'+width+'" height="'+h+'" viewBox="0 0 '+width+' '+h+'" font-family="DejaVu Sans,sans-serif" role="img" aria-labelledby="board-title board-desc"><title id="board-title">Skogssikt – illustrativ årstidstavla</title><desc id="board-desc">Samma fiktiva skogsglänta under vår, sommar, höst och vinter. Illustrativt designprov, inte aktuellt naturläge eller observation. Referenslogotyp oförändrad.</desc><rect width="100%" height="100%" fill="#f6f5ef"/>'+out.join('\n')+'</svg>\n';
}
if(require.main===module)process.stdout.write(build(readSources(),Number(process.argv[2]||390)));
module.exports={W,H,pins,palettes,verify,readSources,scene,build};
