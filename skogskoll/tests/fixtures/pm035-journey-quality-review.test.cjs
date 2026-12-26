'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const q=require('./pm035-journey-quality-review.cjs');
test('exact merged candidate: changed or missing bytes rejected',()=>{q.verify(q.source());assert.throws(()=>q.verify(Buffer.concat([q.source(),Buffer.from('x')])));assert.throws(()=>q.verify(null));});
test('24 planned cases uniquely identify profile and task; none executed',()=>{const p=q.plan();assert.equal(p.length,24);assert.equal(new Set(p.map(x=>x.profile+'/'+x.id)).size,24);assert(p.every(x=>x.status==='NOT_RUN'));assert.equal(q.profiles[2].textScale,2);});
test('contrast formula endpoints, symmetry, invalid color',()=>{assert.equal(q.contrast('#000000','#ffffff'),21);assert.equal(q.contrast('#ffffff','#000000'),21);assert.equal(q.contrast('#abcdef','#abcdef'),1);assert.throws(()=>q.contrast('white','#000000'));});
const result=q.preflight(q.source());
for(const w of [320,390]){
 const r=result.widths.find(x=>x.width===w);
 test(w+' nominal generated rectangles correctly mapped and distinct',()=>{assert.equal(r.targets.boxes.length,7);assert.equal(r.targets.allNominal44,true);assert.equal(r.targets.inNominalBounds,true);assert.deepEqual(r.targets.overlaps,[]);assert(r.targets.boxes.every(b=>b.w===86&&b.h===52));});
 test(w+' static text pairs individually measured',()=>{assert.equal(r.textContrast.length,11);assert(r.textContrast.every(x=>x.meets&&x.ratio>=4.5));assert(r.textContrast.find(x=>x.id==='primary'));});
 test(w+' actual embedded source replay and explicitly missing selection semantics',()=>{assert.equal(r.staticJourneyChecks,true);assert.equal(r.selectedMapMarkerExposesPressedAttribute,false);});
}
test('missing markers rejected and malformed marker IDs cannot be silently ignored',()=>assert.throws(()=>q.markerBoxes('<button class="marker">',320)));
test('source-only report cannot be accepted as browser, AT or user evidence',()=>{assert.equal(result.actualBrowserCases,0);assert.equal(result.actualUserParticipants,0);assert.equal(result.computedLayoutVerified,false);assert.equal(result.visualAcceptance,false);assert.equal(result.release,'HOLD');});
test('report deterministic',()=>assert.deepEqual(q.preflight(q.source()),result));
