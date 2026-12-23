'use strict';
const fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process'),assert=require('node:assert/strict');
const h=require('./pm035-component-font-acceptance.cjs');
const files=h.exactSources(h.localRead),p=h.report(files);
const old=require('./pm035-browser-acceptance.cjs');
assert.deepEqual(h.profiles,old.profiles);
assert.equal(old.plan().length,25);
assert.equal(p.componentMatrix.planned.length,10);
assert.equal(p.componentMatrix.plannedPairs,5);
assert.equal(new Set(h.plan().map(x=>x.profile+'/'+x.mode)).size,10);
assert.equal(p.componentMatrix.actualBrowserRuns,0);
assert.equal(p.privateFontBytesChecked,false);assert.equal(p.release,'HOLD');
for(const k of Object.keys(h.pins)){
 assert.throws(()=>h.exactSources(id=>id===k?Buffer.concat([files[id],Buffer.from('x')]):files[id]));
 const corrupted=Buffer.from(files[k]);corrupted[0]^=1;
 assert.throws(()=>h.exactSources(id=>id===k?corrupted:files[id]));
 assert.throws(()=>h.exactSources(id=>id===k?undefined:files[id]));
}
const evidence={
 approvalReference:'synthetic test only',fixtureSha256:h.pins.html[2],
 fontSha256:h.fontPins.font[2],licenseSha256:h.fontPins.license[2],
 disposableEnvironmentReviewed:true,browserProvenanceReviewed:true,externalNoEgressReviewed:true,
 processDeadlineReviewed:true,ownerExecutionApproved:true,privateFontUseApproved:true,privateFontPreflightReviewed:true
};
h.evidenceGate(evidence);
for(const k of Object.keys(evidence)){
 const copy={...evidence};delete copy[k];assert.throws(()=>h.evidenceGate(copy));
}
const metric=(delta)=>({fontLoadMs:delta,rects:Object.fromEntries(h.targets.map(k=>[k,{x:0,y:delta,width:100,height:44+delta}]))});
async function main(){
 const all=await h.observeMatrix(async unit=>metric(unit.mode===h.modes[1]?3:0),'mock');
 assert.equal(all.passed,10);assert.equal(all.actualBrowserRuns,0);assert.equal(all.browserCandidateRows,0);
 assert.equal(all.release,'HOLD');assert.equal(all.visualAcceptance,false);assert.equal(all.fontDistributionApproved,false);
 assert.equal(all.comparisons.length,5);
 for(const pair of all.comparisons){assert.equal(pair.status,'COMPARISON_ONLY');assert.equal(pair.fontDecodeMs,3);assert.equal(pair.geometryDeltas[0].delta.height,3);}
 const partial=await h.observeMatrix(async unit=>{if(unit.profile==='mobile-320'&&unit.mode===h.modes[1])throw Error('mock failure');return metric(0);},'mock');
 assert.equal(partial.passed,9);assert.equal(partial.comparisons[0].status,'INCOMPLETE');assert.equal(partial.release,'HOLD');
 const invalid=await h.observeMatrix(async()=>metric(NaN),'mock');
 assert.equal(invalid.passed,0);assert(invalid.comparisons.every(x=>x.status==='INCOMPLETE'));
 let touched=false;const page={context(){touched=true;throw Error('do not touch');}};
 await assert.rejects(h.runWithApprovedBlankPage({page,context:{},sources:files,font:Buffer.alloc(0),license:Buffer.alloc(0),evidence:{}}),/approval/);
 await assert.rejects(h.runWithApprovedBlankPage({page,context:{},sources:files,font:Buffer.alloc(0),license:Buffer.alloc(0),evidence}),/length/);
 assert.equal(touched,false);
 const cli=cp.spawnSync(process.execPath,[path.join(__dirname,'pm035-component-font-acceptance.cjs'),'--preflight'],{encoding:'utf8'});
 assert.equal(cli.status,0);assert.equal(JSON.parse(cli.stdout).componentMatrix.actualBrowserRuns,0);
 const refused=cp.spawnSync(process.execPath,[path.join(__dirname,'pm035-component-font-acceptance.cjs'),'--run'],{encoding:'utf8'});
 assert.equal(refused.status,2);assert.match(refused.stderr,/no browser launch/);
 const args=process.argv.slice(2);
 if(args.length){
  assert(args.length===2&&args[0]==='--local-dir','optional exact private pair only');
  const read=k=>{const pin=h.fontPins[k],f=path.join(args[1],pin[0]),st=fs.lstatSync(f);assert(st.isFile()&&!st.isSymbolicLink()&&st.size===pin[1]);return fs.readFileSync(f);};
  const font=read('font'),license=read('license');
  await assert.rejects(h.runWithApprovedBlankPage({page:null,context:null,sources:files,font,license,evidence}),/fresh isolated context/);
  const a=Buffer.from(font);a[0]^=1;const l=Buffer.from(license);l[0]^=1;
  await assert.rejects(h.runWithApprovedBlankPage({page,context:{},sources:files,font:a,license,evidence}),/hash/);
  await assert.rejects(h.runWithApprovedBlankPage({page,context:{},sources:files,font,license:l,evidence}),/hash/);
  assert.equal(touched,false);console.log('PASS: exact local font/OFL pins and 2 actual byte mutations; browser not touched.');
 }
 console.log('PASS: source 5 pins/15 rejections, 10 evidence-field rejections, plan 10 units/5 pairs, mock complete/partial/invalid and launch refusal. No real browser acceptance.');
}
main().catch(e=>{console.error(e);process.exitCode=1;});
