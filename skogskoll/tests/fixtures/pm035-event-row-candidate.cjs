'use strict';
// Synthetic row presentation only; never a source adapter or customer authorization.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const parent=require('./pm035-filter-preferences-candidate.cjs'),{replaceOnce}=require('./pm035-journey-selection-candidate.cjs');
const parentPin='d63b3ee426f0651f392f4e52deb6d8846a1e0179e36f2fd9f23defdd69507fa7';
function rowEvidence(row){
 const examples={
  X01:[12.4,'Avverkningsanmälan (exempel)','Anmäld – inte utförd'],
  X02:[6.8,'Utförd avverkning (exempel)','Fiktivt utförandebevis'],
  X03:[null,'Satellitobservation (exempel)','Möjlig observation – inte bekräftad'],
  X04:[9.2,'Analysklass (exempel)','Fiktiv klassificering'],
  X05:[4.1,'Analysklass (exempel)','Fiktiv klassificering'],
  X06:[null,'Analysklass (exempel)','Fiktiv klassificering'],
  X07:[null,'Okänd källa','Metod okänd'],
  X08:[8.2,'Naturvårdsuppgift (exempel)','Genomförande okänt'],
  X09:[null,'Älgstatistik (exempel)','Statistik – inte djurposition']
 };
 if(!row||!Object.hasOwn(examples,row.id)||typeof row.date!=='string'||!/^2026-01-0[1-9]$/.test(row.date))throw Error('invalid fixture row');
 const [area,source,evidence]=examples[row.id];
 return {date:row.date,area:area===null?'Areal okänd':String(area).replace('.',',')+' ha',source,evidence,freshness:'Aktualitet okänd',synthetic:true};
}
function rowFacts(row){
 const e=rowEvidence(row);
 return '<small class="row-facts">'+e.area+' · '+e.source+'</small><small class="row-facts">'+e.evidence+' · '+e.freshness+'</small><small class="row-fixture">Fiktivt exempel</small>';
}
function candidate(width){
 assert.equal(crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,'pm035-filter-preferences-candidate.cjs'))).digest('hex'),parentPin,'parent pin mismatch');
 const old=parent.candidate(width),first='\nconst data=';
 assert.equal(old.split(first).length,2);
 const index=old.indexOf(first);let prefix=old.slice(0,index);
 prefix=replaceOnce(prefix,'Fiktiv kundresa · offline · 029','Fiktiv kundresa · offline · 030');
 prefix=replaceOnce(prefix,"r.municipality+' · '+r.status+'</small></span><time datetime=\"'+r.date+'\">'+r.date.slice(8)+' jan</time>", "r.municipality+' · '+r.status+'</small>'+rowFacts(r)+'</span><time datetime=\"'+r.date+'\">'+r.date+'</time>");
 prefix=replaceOnce(prefix,"<p>'+r.note+'</p>"+'\'+btn','<p>'+ "'+r.note+'</p><p>'+rowFacts(r)+'</p>"+'\'+btn');
 prefix=replaceOnce(prefix,'</style>','.event time{width:78px;font-size:11px;overflow-wrap:anywhere;align-self:start}.event .cardtext{min-width:0;overflow-wrap:anywhere}.row-facts,.row-fixture{display:block;line-height:1.35;margin-top:3px}.row-fixture{font-weight:650;color:#5a6458}</style>');
 return prefix+'\n'+[rowEvidence,rowFacts].map(f=>f.toString()).join('\n')+old.slice(index);
}
module.exports={rowEvidence,rowFacts,candidate};
if(require.main===module)process.stdout.write(candidate(Number(process.argv[2]||390)));
