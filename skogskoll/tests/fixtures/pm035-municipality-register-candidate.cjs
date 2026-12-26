'use strict';
// Offline derivative. Existing SCB 2026 reference register, no live acquisition or scope authority.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const parent=require('./pm035-flow-start-filter-candidate.cjs'),{replaceOnce}=require('./pm035-journey-selection-candidate.cjs');
const parentPin='e4dc54f265287c115f677d26df9df55ff0d7b4265a0acabb6bbe9d0c7ee19c9f';
const registerPin='09ebdcaafab30c125cc9f87e8f94f04ab6af45a25745fc2195c3b1d365e961b2';
const sourcePath=path.join(__dirname,'../../../data-platform/reference/municipality_codes_scb_2026.csv');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
function parseRegister(bytes){
 assert(Buffer.isBuffer(bytes)&&hash(bytes)===registerPin,'register pin mismatch');
 const lines=bytes.toString('utf8').split('\n');
 assert.equal(lines.shift(),'municipality_code,municipality_name,reference_year,source,source_url,licence');
 assert.equal(lines.pop(),'');assert.equal(lines.length,290);
 const rows=lines.map(line=>{
  const m=line.match(/^([0-9]{4}),"([\p{L} '-]+)",2026,SCB,https:\/\/www\.scb\.se\/hitta-statistik\/regional-statistik-och-kartor\/regionala-indelningar\/lan-och-kommuner\/lan-och-kommuner-i-kodnummerordning\/,CC0$/u);
  assert(m,'unexpected source row');return {code:m[1],name:m[2]};
 });
 assert.equal(new Set(rows.map(r=>r.code)).size,290);assert.equal(new Set(rows.map(r=>r.name)).size,290);
 assert(rows.every((r,i)=>i===0||rows[i-1].code<r.code),'input order changed');
 return rows.sort((a,b)=>a.name.localeCompare(b.name,'sv-SE')||a.code.localeCompare(b.code));
}
function queryMunicipalities(data,query){
 if(typeof query!=='string'||query.length>64)throw Error('invalid search');
 const fold=s=>s.normalize('NFD').replace(/\p{M}/gu,'').toLocaleLowerCase('sv-SE');
 const q=fold(query.trim());
 return data.municipalities.filter(r=>!q||fold(r.name).includes(q)||r.code.includes(q));
}
function municipalityOptions(data,selected,query){
 const matches=queryMunicipalities(data,query);
 if(selected!=='ALL'&&!data.municipalities.some(r=>r.code===selected))throw Error('unknown selected code');
 const options=['<option value="ALL"'+(selected==='ALL'?' selected':'')+'>Alla kommuner</option>'];
 const retained=selected==='ALL'?null:data.municipalities.find(r=>r.code===selected);
 // Keep current selection visible even if query excludes it; no implicit selection changes.
 if(retained&&!matches.some(r=>r.code===selected))options.push('<option value="'+retained.code+'" selected>'+retained.name+' · valt, utanför sökning</option>');
 for(const r of matches)options.push('<option value="'+r.code+'"'+(selected===r.code?' selected':'')+'>'+r.name+' ('+r.code+')</option>');
 return {markup:options.join(''),count:matches.length};
}
function municipalityControls(data,s){
 const result=municipalityOptions(data,s.municipality,'');
 return '<label for="municipality-search">Sök kommun</label><input id="municipality-search" type="search" maxlength="64" autocomplete="off" placeholder="Namn eller kommunkod"><label for="municipality">Kommun</label><select id="municipality">'+result.markup+'</select><p class="muted" id="municipality-count" role="status">'+result.count+' av 290 kommuner · SCB 2026</p>';
}
function applyRegister(data,rows){
 const map=new Map(rows.map(r=>[r.name,r.code]));
 assert.equal(rows.length,290);
 const result={...data,municipalities:rows,rows:data.rows.map(r=>{
  const code=map.get(r.municipality);assert(code,'unmapped synthetic municipality');
  return {...r,municipalityCode:code};
 })};
 return result;
}
function candidate(width){
 assert.equal(hash(fs.readFileSync(path.join(__dirname,'pm035-flow-start-filter-candidate.cjs'))),parentPin,'parent pin mismatch');
 const rows=parseRegister(fs.readFileSync(sourcePath)),old=parent.candidate(width);
 const first='\nconst data=',last=';bindFilters(document.getElementById("app"),data);</script></html>';
 assert(old.split(first).length===2&&old.endsWith(last),'parent serialization drift');
 const index=old.indexOf(first);
 const original=JSON.parse(old.slice(index+first.length,-last.length));
 const data=applyRegister(original,rows);
 let prefix=old.slice(0,index);
 prefix=replaceOnce(prefix,"municipality:'Alla kommuner'","municipality:'ALL'");
 prefix=replaceOnce(prefix,"s.municipality==='Alla kommuner'||r.municipality===s.municipality","s.municipality==='ALL'||r.municipalityCode===s.municipality");
 prefix=replaceOnce(prefix,'data.municipalities.includes(s.municipality)',"(s.municipality==='ALL'||data.municipalities.some(r=>r.code===s.municipality))");
 prefix=replaceOnce(prefix,'data.municipalities.includes(a.id)',"(a.id==='ALL'||data.municipalities.some(r=>r.code===a.id))");
 prefix=replaceOnce(prefix,`<label for="municipality">Kommun</label><select id="municipality">'+data.municipalities.map(x=>'<option'+(x===s.municipality?' selected':'')+'>'+x+'</option>').join('')+'</select>`,`'+municipalityControls(data,s)+'`);
 prefix=replaceOnce(prefix,"let s=m.initial(),origin='marker';","let s=m.initial(),origin='marker',searchQuery='';");
 prefix=replaceOnce(prefix,`function paint(keep=false){app.innerHTML=renderFiltered(data,s);const list=app.querySelector('details');if(list&&keep)list.open=true;}`,`function updateOptions(){const search=app.querySelector('#municipality-search'),select=app.querySelector('#municipality'),count=app.querySelector('#municipality-count');if(!search||!select||!count)return;const result=municipalityOptions(data,s.municipality,searchQuery);search.value=searchQuery;select.innerHTML=result.markup;count.textContent=result.count+' av 290 kommuner · SCB 2026';}function paint(keep=false){app.innerHTML=renderFiltered(data,s);updateOptions();const list=app.querySelector('details');if(list&&keep)list.open=true;}`);
 prefix=replaceOnce(prefix,`app.addEventListener('change',e=>{`,`app.addEventListener('input',e=>{if(e.target.id!=='municipality-search')return;searchQuery=e.target.value.slice(0,64);updateOptions();});\n app.addEventListener('change',e=>{`);
 prefix=replaceOnce(prefix,'</style>','.filter-panel input[type=search]{width:100%;min-height:44px;font:inherit;color:inherit;background:#fff;border:1px solid #acb9aa;border-radius:8px;padding:8px}.filter-panel input:focus-visible{outline:3px solid #21758b;outline-offset:2px}.filter-panel label:not(:first-child){margin-top:8px}</style>');
 const safe=JSON.stringify(data).replace(/</g,'\\u003c');
 return prefix+'\n'+[queryMunicipalities,municipalityOptions,municipalityControls].map(f=>f.toString()).join('\n')+first+safe+last;
}
module.exports={parseRegister,sourcePath,registerPin,queryMunicipalities,municipalityOptions,applyRegister,candidate};
if(require.main===module)process.stdout.write(candidate(Number(process.argv[2]||390)));
