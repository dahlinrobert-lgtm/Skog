'use strict';
// Offline review only. Pin the exact merged source; no new artwork or browser.
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const SOURCE_SHA256 = 'c1be18ed7674f997b65fb6cb1332cccc8ce4ffbb92c59fb2e15b3d92759ef827';
const rows = Object.freeze([
  ['planned','Avverkningsanmälan','Tidigare kandidat',36,24],
  ['completed','Utförd avverkning','Tidigare kandidat',36,24],
  ['satellite','Satellitobservation','Möjlig förändring',36,24],
  ['birch','Björk','Trädslag',24,28],
  ['mixed','Blandskog','Barr- och lövträd',48,28],
  ['consultation','Samråd','Ärende, inte tillstånd',36,24],
  ['prescribed-fire','Naturvårdsbränning','Inte aktiv skogsbrand',36,24],
]);
const escape = s => s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
function build(source, size=390) {
  if (!Buffer.isBuffer(source) || crypto.createHash('sha256').update(source).digest('hex')!==SOURCE_SHA256) throw Error('source pin mismatch');
  if (size!==320 && size!==390) throw Error('invalid review width');
  const html = source.toString('utf8');
  const svgs = [...html.matchAll(/<svg\b[^>]*>[\s\S]*?<\/svg>/g)].map(m=>m[0]);
  const height = 94+rows.length*82+38;
  const col1=40, col2=109, labelX=165;
  const body=rows.map(([id,label,note,w,h],i)=>{
    const selector=id==='planned'||id==='completed'?'data-event-icon':'data-icon';
    const matches=svgs.filter(s=>s.includes(selector+'="'+id+'"'));
    if(matches.length!==2 || matches[0]!==matches[1])throw Error('artwork mismatch');
    const y=95+i*82;
    const artwork=(cx,cy,scale)=>matches[0].replace(/^<svg\b/,'<svg x="'+(cx-w*scale/2)+'" y="'+(cy-h*scale/2)+'" width="'+w*scale+'" height="'+h*scale+'"');
    const narrowLabels = {planned:['Avverknings-','anmälan'],completed:['Utförd','avverkning'],satellite:['Satellit-','observation'],'prescribed-fire':['Naturvårds-','bränning']};
    const labelParts = size===320 && narrowLabels[id] ? narrowLabels[id] : [label];
    return '<g data-review-row="'+id+'"><rect x="8" y="'+y+'" width="'+(size-16)+'" height="76" rx="8" fill="#ffffff" stroke="#d6ddcf"/>'+artwork(col1,y+38,1)+artwork(col2,y+38,2)+labelParts.map((line,n)=>'<text x="'+labelX+'" y="'+(y+28+17*n)+'" font-size="15" font-weight="600">'+escape(line)+'</text>').join('')+'<text x="'+labelX+'" y="'+(y+(labelParts.length===1?49:62))+'" font-size="11" fill="#51634e">'+escape(note)+'</text></g>';
  }).join('\n');
  return '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="'+size+'" height="'+height+'" viewBox="0 0 '+size+' '+height+'" font-family="DejaVu Sans,sans-serif" fill="#223a2a" shape-rendering="crispEdges"><rect width="100%" height="100%" fill="#f6f5ef"/><text x="12" y="27" font-size="20" font-weight="700">'+(size===320?'Skogssikt · symbolprov':'Skogssikt · symbolgranskning')+'</text><text x="12" y="47" font-size="12">Exakt motiv från #2392 · offlineprov</text><text x="26" y="80" font-size="12">1×</text><text x="94" y="80" font-size="12">2×</text><text x="'+labelX+'" y="80" font-size="12">Betydelse</text>'+body+'<text x="12" y="'+(height-12)+'" font-size="11" fill="#51634e">Ingen verklig händelse eller produktionsacceptans.</text></svg>\n';
}
if(require.main===module){
  const args=process.argv.slice(2);
  if(args.length!==1||!['320','390'].includes(args[0])) {console.error('Usage: node pm035-symbol-review-sheet.cjs 320|390');process.exitCode=2;}
  else process.stdout.write(build(fs.readFileSync(path.join(__dirname,'pm035-symbol-library-candidate.html')),Number(args[0])));
}
module.exports={build,SOURCE_SHA256,rows};
