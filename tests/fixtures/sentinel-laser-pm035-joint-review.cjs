'use strict';
// Inert source-only coordination. No imports of either browser adapter,
// browser execution, package acquisition, external requests or UI projection.
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const root=path.resolve(__dirname,'../..');
const files=Object.freeze({
  satelliteHtml:['tests/fixtures/sentinel-laser-shared-review-presentation.html','a54aba9b2ee2a45a82d255cbc1e81ee739fc5c1b08b8833e7055d832016ef2be'],
  satelliteRunner:['tests/fixtures/sentinel-laser-shared-review-browser.cjs','96869567c426606c103383515b087b189d9a056bf12472000fee19bdddb232c4'],
  designHtml:['skogskoll/tests/fixtures/pm035-map-layers-rehearsal.html','e2279910538b2200ad18938e989c9fe51b8aa9fd7830ba651975d5b0013d25ea'],
  designAdapter:['skogskoll/tests/fixtures/pm035-browser-acceptance.cjs','d6ecea4429e41a9ce43db0650d492aa4db975f1048d1211bfcb67a2cc14e3e7d']
});
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
function exactSources(read){
  return Object.fromEntries(Object.entries(files).map(([id,[name,sha]])=>{
    const b=read(name);
    assert(Buffer.isBuffer(b)&&b.length>0&&b.length<=65536,'bounded source bytes');
    assert.equal(hash(b),sha,'exact reviewed source '+id);
    return [id,b.toString('utf8')];
  }));
}
function localRead(name){
  const filename=path.join(root,name),info=fs.lstatSync(filename);
  assert(info.isFile()&&!info.isSymbolicLink()&&info.size>0&&info.size<=65536,'bounded regular file');
  return fs.readFileSync(filename);
}
const roles=Object.freeze([
  ['forest','forest'],['ink','ink'],['muted','muted'],['paper','paper'],
  ['line','line'],['control','control'],['selected','selected'],['reserve','reserve'],
  ['uncertain','uncertain-bg'],['uncertain-ink','uncertain-ink'],['white','surface']
]);
function color(html,name){
  const m=[...html.matchAll(new RegExp('--'+name+':(#[a-f0-9]{3}(?:[a-f0-9]{3})?)(?=[;}])','g'))];
  assert.equal(m.length,1,'unique declared color '+name);
  return m[0][1].length===4?'#'+[...m[0][1].slice(1)].map(x=>x+x).join(''):m[0][1];
}
function semanticCheck(satellite,design){
  for(const [a,b] of roles)assert.equal(color(satellite,a),color(design,'profile-'+b),'role '+a);
  assert.equal(color(design,'profile-focus'),'#91601b');
  assert.match(satellite,/outline:3px solid #91601b/);
  const matches=[...satellite.matchAll(/<script type="application\/json" id="fixture-data">([\s\S]*?)<\/script>/g)];
  assert.equal(matches.length,1);
  const r=JSON.parse(matches[0][1]);
  assert.equal(r.decision,'HOLD');
  for(const k of ['actual_geometry_verified','actual_change_verified','actual_class_verified','actual_event_date_verified','actual_quality_verified','actual_rights_verified','actual_feed_event_created','customer_release_authorized'])assert.equal(r[k],false);
  assert.equal(r.customer_feed_payload,null);assert.equal(r.customer_map_payload,null);
  const review=r.synthetic_shared_review,expected=['fixture_review_clearcut_candidate','fixture_review_thinning_candidate','fixture_review_indeterminate'];
  assert.equal(review.observation_count,3);
  assert.equal(review.timeline_day_semantics,'fixture_observation_end_not_event_or_detection');
  for(const list of [review.map_review_items,review.timeline_review_items]){
    assert.deepEqual(list.map(x=>x.category),expected);
    for(const x of list){
      assert.equal(x.synthetic_only,true);assert.equal(x.customer_visibility,'not_assessed');
      assert.equal(x.rights_evidence_ref,null);assert.equal(x.observation_period.treatment_date,null);
      assert.equal(x.quality.calibrated_confidence,null);
    }
  }
  assert.deepEqual(review.map_review_items.map(x=>x.preview_ref),review.timeline_review_items.map(x=>x.preview_ref));
  for(const x of review.map_review_items)assert.equal(x.local_extent.role,'fixture_observation_support_not_change_footprint');
  for(const x of review.timeline_review_items)for(const k of ['event_id','detected_at','source_event_at','source_published_at'])assert.equal(x[k],null);
  assert.match(satellite,/inga verkliga platser, händelser eller verifierade avverkningar/);
  const satArticle=design.match(/<article class="event" data-event="sat">([\s\S]*?)<\/article>/);
  assert(satArticle);assert.match(satArticle[1],/<span class="event-kind uncertain-kind">Osäker observation<\/span>/);
  assert.doesNotMatch(satArticle[1],/done-kind|Utförd enligt/);
  assert.match(design,/<article class="event" data-event="done"><b>Utförd avverkning – fiktivt exempel<\/b>/);
  assert.match(design,/layer:'sat',description:'En fiktiv satellitobservation av möjlig förändring\. Ingen bekräftad avverkning eller händelseklass\.'/);
  assert.match(design,/layer:'done',description:'En fiktiv uppgift om en utförd avverkning/);
  assert.doesNotMatch(design,/fixture_preview_|fixture_review_clearcut_candidate|fixture_review_thinning_candidate/);
  // A common visual vocabulary does not promote any candidate into a customer layer.
  return {shared_declared_color_roles:roles.length,common_focus_color:true,
    internal_candidate_categories:expected.length,actual_customer_projection:false};
}
function plan(s){
  const summary=semanticCheck(s.satelliteHtml,s.designHtml);
  const satProfiles=[['desktop_1280',1280,800,false],['mobile_390',390,844,true],['mobile_360',360,800,true]];
  const designProfiles=[['mobile-320',320,640,1],['mobile-390',390,844,1],['tablet-768',768,1024,1],['desktop-1440',1440,900,1],['text-stress-390',390,844,2]];
  const designCases=['start-layout','four-view-keyboard','map-watch-layer','photo-settings','focus-controls'];
  return {decision:'HOLD',authority:'source_only_plan_no_execution',...summary,
    source_pins:Object.fromEntries(Object.entries(files).map(([k,[file,sha256]])=>[k,{file,sha256}])),
    reuse_one_approved_disposable_runtime_proposed:true,
    separate_contexts_and_evidence_required:true,
    satellite:{unit:'profile',planned:satProfiles.map(([id,width,height,touch])=>({id,width,height,touch,root_text_stress:true})),observed:0},
    pm035:{unit:'profile_case',planned:designProfiles.flatMap(([profile,width,height,textScale])=>designCases.map(id=>({profile,width,height,textScale,id}))),observed:0},
    required_external_review:['exact_runtime_and_package_provenance','os_egress_denial','hard_process_deadline_and_cleanup','owner_scope_for_each_spur','private_visual_review','native_zoom_and_screen_reader'],
    actual_browser_accepted:false,actual_visual_accepted:false,actual_network_isolation_verified:false,customer_release_authorized:false};
}
function selfTest(){
  const raw=Object.fromEntries(Object.values(files).map(([name])=>[name,localRead(name)]));
  const read=n=>raw[n],s=exactSources(read),p=plan(s);
  assert.equal(p.satellite.planned.length,3);assert.equal(p.pm035.planned.length,25);
  assert.deepEqual(p.satellite.planned.map(x=>x.width),[1280,390,360]);
  assert.equal(new Set(p.pm035.planned.map(x=>x.profile+'/'+x.id)).size,25);
  assert.equal(p.satellite.observed+p.pm035.observed,0);assert.equal(p.customer_release_authorized,false);
  for(const n of Object.keys(raw)){
    assert.throws(()=>exactSources(x=>x===n?Buffer.concat([read(x),Buffer.from(' ')]):read(x)));
    assert.throws(()=>exactSources(x=>x===n?undefined:read(x)));
  }
  for(const changed of [
    s.satelliteHtml.replace('"customer_release_authorized":false','"customer_release_authorized":true'),
    s.satelliteHtml.replace('"treatment_date":null','"treatment_date":"2026-07-01"'),
    s.satelliteHtml.replace('--uncertain:#f5e8cc','--uncertain:#ffffff'),
    s.satelliteHtml.replace('"event_id":null','"event_id":"invented"'),
    s.satelliteHtml.replace('"fixture_observation_support_not_change_footprint"','"change_footprint"')
  ]){assert.notEqual(changed,s.satelliteHtml);assert.throws(()=>semanticCheck(changed,s.designHtml));}
  for(const changed of [
    s.designHtml.replace("layer:'sat',description:'En fiktiv satellitobservation","layer:'done',description:'En fiktiv satellitobservation"),
    s.designHtml.replace('--profile-uncertain-bg:#f5e8cc','--profile-uncertain-bg:#ffffff'),
    s.designHtml+'fixture_preview_invented'
  ]){assert.notEqual(changed,s.designHtml);assert.throws(()=>semanticCheck(s.satelliteHtml,changed));}
}
try{
  const args=process.argv.slice(2);
  if(args.length!==1||!['--plan','--self-test'].includes(args[0]))throw Error('closed source-only modes');
  if(args[0]==='--self-test'){selfTest();console.log('PASS: joint source-only plan and semantic separation; no browser acceptance.');}
  else{console.log(JSON.stringify(plan(exactSources(localRead)),null,2));process.exitCode=2;}
}catch{console.error('HOLD: joint source-only plan rejected; no execution.');process.exitCode=2;}
