'use strict';
// Inert, V3-only qualification index. No browser, runtime acquisition, provider,
// server, evidence attestation, workflow, hosting, publication or release action.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const BASE='1589fc42cc493d5559c8e899f2f1d09918d9abee';
const SCHEMA='pm035-status-qualification-index-v3';
const PIN=Object.freeze({
 'pm035-status-portal.cjs':'bfff140fd0b3cdd2c2bd135b905be4989ddb76a6357122c97c434208f2c7e8ac',
 'pm035-status-measurement.cjs':'3bcd7c340d6514356dabfdd85b3d8102359f26dd8ffeeef4e23f94b87350c4be',
 'pm035-status-portal-dom.cjs':'1fa22dce3abd52d6ff521d9bac0ae835289158a82be75c96cdcc458f9b2980ed',
 'pm035-status-layout-dom.cjs':'d71ac55e5b334c4036a5cfcf6591f14e7ecda98c3dfdfdb9170a1104dd29d0b6',
 'pm035-status-journey-dom.cjs':'202eb40ef2cdbacaaf4401e9d221ca460e1d9cc51846c53e03ec94e400683d2e',
 'pm035-status-transition-dom.cjs':'580e08e70553bfad8af29d10bf5cc6d622cbf191bf2712fb0de19633b60d535d',
 'pm035-status-portal-dom.test.cjs':'ca80fdab1de8119c15339dbf0eebfbe229794c4708fcce395eb553ab87adc5d1',
 'pm035-status-layout-dom.test.cjs':'cea009618df8950e6b7162608b3e1f6b77c4e1ebac7e1bae4742d59164511fbd',
 'pm035-status-journey-dom.test.cjs':'30e370ba99907849836228b7cb535215c17ea41bf1bba2a5ba09dd432c2f14c5',
 'pm035-status-transition-dom.test.cjs':'c0a9da88224c8c35ace162ef27cbd708cfa07d2f61a4dbb91ac380c444c70124',
 'pm035-status-portal-assets.json':'db324509c87bdb96d185f9f4c4f357b74826e3ed7d4bb6278d0a8999f600d9e7',
 'pm035-entry-acceptance.cjs':'06dec00dde69363b6ffd63f62b9a248a05bfd9efc82bd77f46dd603c49a96dcc',
 'pm035-entry-acceptance-assets.json':'2d1c98521ad94fbfc16514a3808a86dca3af02ac8d3358156c79ce599fa6faa5',
 'pm035-entry-requalification.cjs':'872ec4e2297b0828a8c081c0f43a33d484104d05a3697395230be38234452821',
 'pm035-entry-requalification-assets.json':'ee226b1ed582e8cf6d9a35ce5d196a62767c8cd7d7b42f02a9ff398648e7c65a',
 'pm035-status-preview-bundle.py':'fe716fe68c7a63b8101b5cb5b38723923d131155356b6645dd0147bdd03d9526',
 'pm035-status-preview-bundle.test.py':'1d6c3504ef49eb9c3339c01058a888813edd90e42627ce5c6dd051cf5fe83fea'
});
const PREVIEW=Object.freeze({schema:'pm035-status-preview-bundle-v3',sourceRevision:'8a6e4c619f306e84e114d91b699f080d8a2bdb5d',
 manifestSha256:PIN['pm035-status-portal-assets.json'],archiveBytes:106816,
 archiveSha256:'fded1a848740a49e279cffa38e21a86cf3b9e3cc27d3c328ab475abad9c7c6d4',
 infoSha256:'300253afe4de12510980440c0936156f5759b80efea17c806c0eb2dc9e724904',members:21,assets:18,assetBytes:96950});
const GATES=Object.freeze(['runtime_origin_and_support','dependency_and_engine_byte_lock','private_disposable_host',
 'nonroot_sandbox_and_os_no_egress','external_supervisor_deadline_and_cleanup','blank_context_route_ownership',
 'capture_free_private_report_custody','separate_owner_execution_decision']);
const G=Object.freeze([
 {name:'portal',file:'pm035-status-portal-dom.cjs',count:7,contexts:7,documents:35},
 {name:'layout',file:'pm035-status-layout-dom.cjs',count:14,contexts:14,documents:14},
 {name:'journey',file:'pm035-status-journey-dom.cjs',count:12,contexts:16,documents:16},
 {name:'status',file:'pm035-status-transition-dom.cjs',count:12,contexts:16,documents:64}
].map(Object.freeze));
const hold=()=>({actualBrowserRuns:0,actualStatusFaultBrowserRuns:0,visualAcceptance:false,
 collectorParityVerified:false,runtimeQualified:false,qualificationRebound:false,statusFaultBrowserSeamQualified:false,
 browserAuthorized:false,acquisitionAuthorized:false,hostingAuthorized:false,publicationAuthorized:false,release:'HOLD'});
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const hashJSON=o=>sha(Buffer.from(JSON.stringify(o),'utf8'));
// Hash the complete reviewed set before loading any collector. No caller path or dynamic code.
function pinnedInputs(){
 for(const [name,digest] of Object.entries(PIN))assert.equal(sha(fs.readFileSync(path.join(__dirname,name))),digest,'pinned input drift: '+name);
 return {P:require('./pm035-status-portal.cjs'),A:require('./pm035-status-measurement.cjs'),
  collectors:[require('./pm035-status-portal-dom.cjs'),require('./pm035-status-layout-dom.cjs'),
   require('./pm035-status-journey-dom.cjs'),require('./pm035-status-transition-dom.cjs')]};
}
function plan(files){
 const {P,A,collectors}=pinnedInputs(),matrix=P.plan(),pre=A.preflight(files),binding=A.binding(),byId=new Map(),groups=[];
 assert.equal(matrix.length,45);assert.equal(pre.planned,45);assert.equal(P.SOURCE_REVISION,PREVIEW.sourceRevision);
 assert.equal(P.MANIFEST_SHA,PREVIEW.manifestSha256);assert.equal(P.assets.length,PREVIEW.assets);
 assert.equal(P.assets.reduce((n,a)=>n+a.bytes,0),PREVIEW.assetBytes);
 const routes=P.graph(files),template=Object.fromEntries(['portal','app','web'].map(v=>[v,P.contextSpec(files,v)]));
 for(const [i,g] of G.entries()){
  const C=collectors[i],p=C.preflight(files),partial=g.name==='status';
  for(const [k,v] of Object.entries(binding))assert.equal(p[k],v);
  assert.equal(p.collectorSha256,PIN[g.file]);assert.equal(p.collectorSourceRevision,C.SOURCE_REVISION);
  assert.equal(p.bridgeSha256,PIN['pm035-status-measurement.cjs']);assert.equal(p.planned,g.count);assert.equal(p.fullMatrixPlanned,45);
  assert.equal(p.actualBrowserRuns,0);assert.equal(p.browserAuthorized,false);assert.equal(p.release,'HOLD');
  assert.deepEqual(p.cases.map(({profile,test})=>({profile,test})),C.CASES());
  assert.equal(p.cases.length,g.count);
  if(partial){assert.equal(p.statusFaultBrowserSeamQualified,false);assert.equal(p.plannedContexts,g.contexts);assert.equal(p.plannedDocuments,g.documents);
   assert.equal(C.NOT_RUN.length,3);assert.equal(new Set(C.NOT_RUN).size,3);}
  let contexts=0,documents=0;
  for(const r of p.cases){
   const spec=A.caseSpec(r);assert(!byId.has(spec.id),'duplicate case');
   assert.equal(r.status,'NOT_RUN');assert.equal(spec.controlledFaultSeam,partial);
   const omitted=partial?C.NOT_RUN.map(id=>({id,status:'NOT_RUN'})):[];
   if(partial){assert.equal(r.ordinaryCollector,'PARTIAL_CANDIDATE');assert.deepEqual(r.notRun,omitted);}
   const surfaces=spec.variants.map(v=>({...A.surfaceBinding(spec,v),allowedMediaCount:template[v].allowed.length}));
   contexts+=surfaces.length;documents+=surfaces.reduce((n,s)=>n+s.observedNavigation.length,0);
   byId.set(spec.id,{caseId:spec.id,profile:spec.profile,test:spec.test,collector:g.name,collectorSha256:PIN[g.file],
    collectorSourceRevision:C.SOURCE_REVISION,candidateShape:partial?'PARTIAL_CANDIDATE':'FULL_CANDIDATE',status:'NOT_RUN',
    controlledFaultSeamRequired:spec.controlledFaultSeam,notRun:omitted,surfaces});
  }
  assert.equal(contexts,g.contexts);assert.equal(documents,g.documents);
  groups.push({...g,collectorSha256:PIN[g.file],sourceRevision:C.SOURCE_REVISION,candidateShape:partial?'PARTIAL_CANDIDATE':'FULL_CANDIDATE'});
 }
 const cases=matrix.map(r=>{const s=A.caseSpec(r),c=byId.get(s.id);assert(c,'missing case');assert.equal(r.status,'NOT_RUN');return c;});
 assert.equal(byId.size,45);assert.equal(new Set(cases.map(c=>c.caseId)).size,45);
 const firstSeven=cases.filter(c=>c.collector==='portal').map(c=>c.caseId);
 assert.equal(firstSeven.length,7);
 const counts={planned:45,fullCandidates:33,partialCandidates:12,notRun:45,openStatusSubtests:36,contexts:53,documents:129};
 assert.equal(cases.filter(c=>c.candidateShape==='FULL_CANDIDATE').length,counts.fullCandidates);
 assert.equal(cases.filter(c=>c.candidateShape==='PARTIAL_CANDIDATE').length,counts.partialCandidates);
 assert.equal(cases.reduce((n,c)=>n+c.notRun.length,0),counts.openStatusSubtests);
 assert.equal(cases.reduce((n,c)=>n+c.surfaces.length,0),counts.contexts);
 assert.equal(cases.flatMap(c=>c.surfaces).reduce((n,s)=>n+s.observedNavigation.length,0),counts.documents);
 const body={schema:SCHEMA,reviewedMain:BASE,measurement:binding,pins:{...PIN},assetManifest:P.assets.map(a=>({...a})),
  routes:routes.routes,mediaContexts:Object.fromEntries(Object.entries(template).map(([v,s])=>[v,s.allowed.map(a=>({...a}))])),
  preview:{...PREVIEW,entry:P.DOC.portal,app:P.DOC.app,web:P.DOC.web,syntheticOnly:true},
  groups,cases,counts,firstSeven:{scope:'PORTAL_ONLY',caseIds:firstSeven,contexts:7,documents:35,
   proposedCeilings:{...pre.proposedCeilings,maxContexts:7,maxExternalRequests:0},gates:GATES.map(kind=>({kind,status:'MISSING'}))},...hold()};
 return {...body,planSha256:hashJSON(body)};
}
// Exact candidate index equality; no result/receipt may be promoted via this schema.
// Preview bytes are optional for static inspection. If provided, they must be the exact
// reviewed deterministic archive; no untrusted ZIP extraction, generation or hosting here.
function inspectIndex(files,index,previewBytes){
 const expected=plan(files);assert.deepEqual(index,expected,'exact V3 planned index required');
 let previewStatus='MISSING_BYTES';
 if(previewBytes!==undefined){
  assert(Buffer.isBuffer(previewBytes),'preview bytes required');
  assert.equal(previewBytes.length,PREVIEW.archiveBytes,'preview byte count');
  assert.equal(sha(previewBytes),PREVIEW.archiveSha256,'preview byte digest');
  previewStatus='EXACT_ARCHIVE_BYTES_MATCH';
 }
 return {schema:SCHEMA,planSha256:expected.planSha256,status:'STATIC_INDEX_MATCH',previewStatus,
  counts:{...expected.counts},firstSevenCaseIds:[...expected.firstSeven.caseIds],gates:expected.firstSeven.gates.map(g=>({...g})),
  externalControlsVerified:false,ownerDecisionVerified:false,...hold()};
}
module.exports={BASE,SCHEMA,PIN,PREVIEW,GATES,plan,inspectIndex};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: --preflight only. No browser or deployment.');process.exitCode=2;}
 else{try{const {P}=pinnedInputs(),f=P.loadAssets(),index=plan(f);console.log(JSON.stringify({index,result:inspectIndex(f,index)},null,2));}catch{console.error('HOLD: exact reviewed inputs unavailable.');process.exitCode=2;}}
}
