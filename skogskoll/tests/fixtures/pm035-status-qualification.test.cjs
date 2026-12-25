'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),os=require('node:os'),crypto=require('node:crypto'),{spawnSync}=require('node:child_process');
const Q=require('./pm035-status-qualification.cjs'),P=require('./pm035-status-portal.cjs'),A=require('./pm035-status-measurement.cjs'),V2=require('./pm035-entry-requalification.cjs');
const files=P.loadAssets(),plan=Q.plan(files),copy=o=>JSON.parse(JSON.stringify(o)),sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const denied=mutate=>{const p=copy(plan);mutate(p);assert.throws(()=>Q.inspectIndex(files,p),/exact V3 planned index/);};
const hold=r=>{assert.equal(r.release,'HOLD');assert.equal(r.actualBrowserRuns,0);assert.equal(r.actualStatusFaultBrowserRuns,0);
 for(const k of ['visualAcceptance','collectorParityVerified','runtimeQualified','qualificationRebound','statusFaultBrowserSeamQualified','browserAuthorized','acquisitionAuthorized','hostingAuthorized','publicationAuthorized'])assert.equal(r[k],false,k);};
test('deterministic index from 17 reviewed source pins and 18 exact assets',()=>{
 assert.deepEqual(Q.plan(files),plan);assert.equal(Object.keys(Q.PIN).length,17);assert.equal(plan.assetManifest.length,18);
 assert.equal(plan.reviewedMain,Q.BASE);assert.deepEqual(plan.measurement,A.binding());
 const {planSha256,...body}=plan;assert.equal(planSha256,sha(Buffer.from(JSON.stringify(body))));hold(plan);
 assert.equal(Q.inspectIndex(files,copy(plan)).previewStatus,'MISSING_BYTES');
});
test('all 45 exact ordered cases and 53 contexts/129 planned navigations',()=>{
 assert.deepEqual(plan.cases.map(c=>c.caseId),P.plan().map(r=>A.caseSpec(r).id));
 assert.deepEqual(plan.counts,{planned:45,fullCandidates:33,partialCandidates:12,notRun:45,openStatusSubtests:36,contexts:53,documents:129});
 assert.deepEqual(plan.groups.map(g=>[g.name,g.count,g.contexts,g.documents]),[['portal',7,7,35],['layout',14,14,14],['journey',12,16,16],['status',12,16,64]]);
 const ids=[];for(const c of plan.cases){const row=P.plan().find(r=>A.caseSpec(r).id===c.caseId),spec=A.caseSpec(row);assert.equal(c.status,'NOT_RUN');
  assert.equal(c.collectorSha256,plan.groups.find(g=>g.name===c.collector).collectorSha256);
  assert.deepEqual(c.surfaces.map(({allowedMediaCount,...s})=>s),spec.variants.map(v=>A.surfaceBinding(spec,v)));
  for(const s of c.surfaces){assert.equal(s.allowedMediaCount,P.contextSpec(files,s.variant).allowed.length);ids.push(s.contextId);}
 }
 assert.equal(new Set(ids).size,53);
});
test('first seven are exactly portal profiles; all eight gates missing',()=>{
 assert.deepEqual(plan.firstSeven.caseIds,['mobile-320:portal','mobile-390:portal','desktop-1024:portal','desktop-1440:portal','text-stress-390:portal','edge-640:portal','edge-641:portal']);
 assert.equal(plan.firstSeven.contexts,7);assert.equal(plan.firstSeven.documents,35);assert.equal(plan.firstSeven.proposedCeilings.maxContexts,7);
 assert.deepEqual(plan.firstSeven.gates,Q.GATES.map(kind=>({kind,status:'MISSING'})));
 const r=Q.inspectIndex(files,plan);hold(r);assert.equal(r.externalControlsVerified,false);assert.equal(r.ownerDecisionVerified,false);
});
test('status partial cases retain all three omissions independent of candidate coverage',()=>{
 const partial=plan.cases.filter(c=>c.candidateShape==='PARTIAL_CANDIDATE');
 assert.equal(partial.length,12);for(const c of partial){assert.equal(c.status,'NOT_RUN');assert.equal(c.controlledFaultSeamRequired,true);
  assert.deepEqual(c.notRun,['controlled-prewrite-and-ack-loss-browser-fault','pending-browser-observation','repeat-complete-day-action'].map(id=>({id,status:'NOT_RUN'})));}
 assert(plan.cases.filter(c=>c.candidateShape==='FULL_CANDIDATE').every(c=>!c.controlledFaultSeamRequired&&c.notRun.length===0));
 const i=plan.cases.findIndex(c=>c.collector==='status');
 for(const mutate of [p=>p.cases[i].candidateShape='FULL_CANDIDATE',p=>p.cases[i].notRun.pop(),p=>p.cases[i].notRun[0].status='PASS',p=>p.cases[i].status='PASS',p=>p.counts.notRun=44])denied(mutate);
});
test('mismatched revision, V1/V2 contract/asset manifest and old return path rejected',()=>{
 for(const mutate of [p=>p.schema='pm035-portal-pilot-qualification-v1',p=>p.schema='pm035-entry-requalification-v2',
  p=>p.measurement.assetSourceRevision=V2.SOURCE_REVISION,p=>p.measurement.manifestSha256=V2.MANIFEST_SHA,
  p=>p.reviewedMain='2dd77e91e982d467af3cc9c138f58dd3eaffabe5',p=>p.preview.schema='pm035-preview-bundle-v1',
  p=>p.preview.manifestSha256=Q.PIN['pm035-entry-acceptance-assets.json'],
  p=>p.cases.find(c=>c.test==='web-layout').surfaces[0].returnHref='./pm035-entry.html'])denied(mutate);
 assert.throws(()=>Q.plan(V2.loadAssets()));
});
test('swapped/duplicate/missing cases, context or collector drift and rehashed mutation rejected',()=>{
 for(const mutate of [p=>p.cases.reverse(),p=>p.cases.pop(),p=>p.cases[1]=p.cases[0],p=>p.cases[0].collectorSha256='0'.repeat(64),
  p=>p.cases[0].surfaces[0].contextId='other',p=>p.cases[0].surfaces[0].observedNavigation.pop(),p=>p.mediaContexts.portal.pop(),
  p=>p.pins['pm035-status-portal-dom.cjs']='0'.repeat(64),p=>p.firstSeven.caseIds[0]='mobile-320:app-layout',
  p=>{p.browserAuthorized=true;delete p.planSha256;p.planSha256=sha(Buffer.from(JSON.stringify(p)));}])denied(mutate);
});
test('manifest bytes Set mutation, extra and missing assets denied',()=>{
 const changed=new Map(files),[p,b]=changed.entries().next().value;const x=Buffer.from(b);x[0]^=1;changed.set(p,x);
 assert.throws(()=>Q.plan(changed));const missing=new Map(files);missing.delete(p);assert.throws(()=>Q.plan(missing));
 const extra=new Map(files);extra.set('unreviewed',Buffer.from('x'));assert.throws(()=>Q.plan(extra));
});
test('metadata, authority flags and fake gate evidence cannot become acceptance',()=>{
 for(const mutate of [p=>p.firstSeven.gates[0].status='VERIFIED',p=>p.firstSeven.gates.push({kind:'fake',status:'PASS'}),
  p=>p.actualBrowserRuns=7,p=>p.runtimeQualified=true,p=>p.statusFaultBrowserSeamQualified=true,p=>p.publicationAuthorized=true,
  p=>p.release='PASS',p=>p.preview.hostingAuthorized=true,p=>p.observation={status:'PASS'}])denied(mutate);
});
test('exact canonical archive from pinned offline Python builder, no output file or extraction',()=>{
 const root=path.resolve(__dirname,'../../..'),builder=path.join(__dirname,'pm035-status-preview-bundle.py');
 const result=spawnSync('python3',['-B','-c','import pathlib,runpy,sys; m=runpy.run_path(sys.argv[1]); r=pathlib.Path(sys.argv[2]); b=m["build"](r); m["verify"](r,b); sys.stdout.buffer.write(b)',builder,root],{encoding:null,maxBuffer:256*1024,timeout:10000});
 assert.equal(result.status,0,result.stderr?.toString());const bytes=result.stdout;
 assert.equal(bytes.length,Q.PREVIEW.archiveBytes);assert.equal(sha(bytes),Q.PREVIEW.archiveSha256);
 const r=Q.inspectIndex(files,plan,bytes);assert.equal(r.previewStatus,'EXACT_ARCHIVE_BYTES_MATCH');hold(r);
 assert(r.gates.every(g=>g.status==='MISSING'));
 const altered=Buffer.from(bytes);altered[50]^=1;
 for(const wrong of [altered,bytes.subarray(0,bytes.length-1),Buffer.concat([bytes,Buffer.from('x')]),bytes.toString('base64'),null])assert.throws(()=>Q.inspectIndex(files,plan,wrong));
});
test('isolated copied dependency drift denied before collector loads; no source mutation',()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'pm035-status-index-'));
 try{for(const name of [...Object.keys(Q.PIN),'pm035-status-qualification.cjs'])fs.copyFileSync(path.join(__dirname,name),path.join(dir,name));
  const changed='pm035-status-portal-dom.cjs';fs.appendFileSync(path.join(dir,changed),'\n// synthetic drift\n');
  const r=spawnSync(process.execPath,['-e','require(process.argv[1]).plan(new Map())',path.join(dir,'pm035-status-qualification.cjs')],{encoding:'utf8',timeout:5000});
  assert.notEqual(r.status,0);assert.match(r.stderr,/pinned input drift: pm035-status-portal-dom.cjs/);
 }finally{fs.rmSync(dir,{recursive:true,force:true});}
});
test('CLI preflight only; other flags do not execute or acquire anything',()=>{
 const file=path.join(__dirname,'pm035-status-qualification.cjs');
 const valid=spawnSync(process.execPath,[file,'--preflight'],{encoding:'utf8',timeout:5000,maxBuffer:1024*1024});
 assert.equal(valid.status,0,valid.stderr);const out=JSON.parse(valid.stdout);assert.deepEqual(out.index,plan);hold(out.result);
 for(const args of [[],['--run'],['--preflight','--launch']]){const r=spawnSync(process.execPath,[file,...args],{encoding:'utf8',timeout:5000});assert.equal(r.status,2);assert.match(r.stderr,/HOLD/);assert.equal(r.stdout,'');}
});
