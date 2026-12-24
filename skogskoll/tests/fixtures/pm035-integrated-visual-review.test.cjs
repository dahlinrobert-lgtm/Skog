'use strict';
const {test}=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),vm=require('node:vm');
const adapter=require('./pm035-integrated-acceptance.cjs');
const file=path.join(__dirname,'pm035-integrated-visual-review.html');
const html=fs.readFileSync(file,'utf8');
const script=html.match(/<script>([\s\S]*?)<\/script>/)[1],css=html.match(/<style>([\s\S]*?)<\/style>/)[1];
const sandbox={Uint8Array,DataView};vm.runInNewContext(script+'\n;globalThis.review={PROFILES,SLOTS,groups,validateSelection,validateHeader};',sandbox,{timeout:1000});
const r=sandbox.review,normal=x=>JSON.parse(JSON.stringify(x));
const names={'start-shell':['start'],'four-view-keyboard':['flow','watch','explore'],'map-watch-layer':['map-selected','watch-populated'],'scroll-focus-dialog':['settings']};
const hash=s=>crypto.createHash('sha256').update(s).digest('base64');
test('exact source pin and canonical 39 names from merged matrix',()=>{
 const source=fs.readFileSync(path.join(__dirname,'pm035-integrated-layout.html'));a.equal(adapter.preflight(source).plannedCaptures,39);
 a.deepEqual(normal(r.PROFILES),[...adapter.baseline,...adapter.boundaries]);
 const expected=adapter.plan().flatMap(c=>names[c.id].map(n=>c.profile+'--'+c.id+'--'+n+'.png'));
 a.deepEqual(normal(r.SLOTS.map(s=>s.filename)),expected);a.equal(new Set(expected).size,39);
 for(const slot of r.SLOTS){const p=r.PROFILES.find(p=>p.id===slot.profile);a.equal(slot.width,p.width);a.equal(slot.height,p.height);}
});
test('review groups cover all slots; first four mobile views; exact boundary pair',()=>{
 a.deepEqual(normal(r.groups.map(g=>r.SLOTS.filter(g.match).length)),[4,5,4,15,10,5]);
 const all=new Set(r.groups.flatMap(g=>r.SLOTS.filter(g.match).map(s=>s.filename)));a.equal(all.size,39);
 a.deepEqual(normal(r.SLOTS.filter(r.groups[0].match).map(s=>s.capture)),['start','flow','watch','explore']);
 a.deepEqual(normal(r.SLOTS.filter(r.groups[2].match).map(s=>s.width)),[1023,1024,1151,1152]);
});
test('hash-pinned CSP, no external resources, transport, storage or real capture',()=>{
 a.ok(html.includes("script-src 'sha256-"+hash(script)+"'"));a.ok(html.includes("style-src 'sha256-"+hash(css)+"'"));
 for(const p of ["default-src 'none'","connect-src 'none'","img-src blob:","form-action 'none'","base-uri 'none'"])a.ok(html.includes(p));
 a.doesNotMatch(html,/<(?:img|iframe|link|script)[^>]+(?:src|href)\s*=/i);
 a.doesNotMatch(script,/\b(?:fetch|XMLHttpRequest|WebSocket|sendBeacon|localStorage|sessionStorage|indexedDB|FileReaderSync)\b/);
 a.doesNotMatch(html,/data:image|https?:\/\//i);a.match(html,/0 av 39 bildplatser inlästa/);
});
const pick=(i=0,size=64,type='image/png')=>({name:r.SLOTS[i].filename,size,type});
test('selection accepts complete 39 fictional names or subset without reading',()=>{a.equal(r.validateSelection([pick()]).length,1);a.equal(r.validateSelection(r.SLOTS.map((_,i)=>pick(i))).length,39);a.equal(r.validateSelection([pick(0,64,'')]).length,1);});
for(const [title,files] of [
 ['empty',[]],['too many',Array.from({length:40},()=>pick())],['unknown',[{...pick(),name:'unplanned.png'}]],['duplicate',[pick(),pick()]],['short',[pick(0,32)]],['oversize',[pick(0,2097153)]],['non-int',[pick(0,33.5)]],['mime',[pick(0,64,'image/jpeg')]],['total',Array.from({length:17},(_,i)=>pick(i,2097152))]
])test('reject selection '+title,()=>a.throws(()=>r.validateSelection(files)));
const slot=r.SLOTS[0],make=(w=slot.width,h=slot.height)=>{const b=new Uint8Array(33);b.set([137,80,78,71,13,10,26,10]);const v=new DataView(b.buffer);v.setUint32(8,13);b.set([73,72,68,82],12);v.setUint32(16,w);v.setUint32(20,h);return b;};
test('header accepts exact fictional DPR1 dimensions (not full PNG validation)',()=>a.equal(r.validateHeader(make(),slot,33),true));
for(const [title,mutation] of [['signature',b=>b[0]=0],['length',b=>b[11]=12],['chunk type',b=>b[12]=0],['width',b=>b[19]^=1],['height',b=>b[23]^=1]])test('reject wrong PNG header '+title,()=>{const b=make();mutation(b);a.throws(()=>r.validateHeader(b,slot,33));});
test('reject wrong observed byte size, truncated header and double-DPR',()=>{a.throws(()=>r.validateHeader(make(),slot,34));a.throws(()=>r.validateHeader(make().subarray(0,32),slot,32));a.throws(()=>r.validateHeader(make(slot.width*2,slot.height*2),slot,33));});
