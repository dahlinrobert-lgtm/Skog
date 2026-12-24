'use strict';
const {test}=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),vm=require('node:vm'),cp=require('node:child_process');
const b=require('./pm035-integrated-private-photo.cjs'),source=fs.readFileSync(path.join(__dirname,b.SOURCE)),html=fs.readFileSync(path.join(__dirname,b.OUTPUT),'utf8');
const scripts=s=>[...s.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]),styles=s=>[...s.matchAll(/<style>([\s\S]*?)<\/style>/g)].map(m=>m[1]),hash=s=>crypto.createHash('sha256').update(s).digest('base64');
const original=scripts(source.toString('utf8')),variant=scripts(html),sandbox={ArrayBuffer,Uint8Array};
vm.runInNewContext(variant[1],sandbox,{timeout:1000});const r=sandbox.privatePhotoTest,e=r.EXPECTED;
test('exact source pin, deterministic candidate and unchanged original inline interaction script',()=>{
 a.equal(b.build(source),html);a.equal(b.build(source),b.build(source));a.equal(variant.length,2);a.equal(variant[0],original[0]);a.ok(styles(html)[0].startsWith(styles(source.toString('utf8'))[0]));const x=Buffer.from(source);x[0]^=1;a.throws(()=>b.build(x),/pin/);
});
test('four original views and logo geometry untouched, distinct private reserve and credit',()=>{
 for(const id of ['start','flow','watch','explore'])a.equal((html.match(new RegExp('<section id="'+id+'" data-view','g'))||[]).length,1);
 a.match(variant[0],/const coords=\[\[/);a.equal((html.match(/id="private-photo-image"/g)||[]).length,1);a.match(html,/<img id="private-photo-image"[^>]+ hidden>/);a.match(html,/<span id="private-photo-credit" hidden>Bottnaryds urskog/);
 a.match(html,/#photo-stage\[data-private-ready="true"\]\[data-private-ratio="wide"\] \{ aspect-ratio:2 \/ 1/);a.match(html,/aspect-ratio:712 \/ 252/);a.match(html,/aspect-ratio:3 \/ 2/);a.match(html,/object-position:center top/);a.match(html,/object-position:center bottom/);
 a.match(variant[1],/fakeMode\.disabled=true/);a.match(html,/#photo-info,#photo-profile \{ display:none!important/);
});
test('hash-pinned CSP, no active source assets, no network or persistent storage',()=>{
 for(const code of variant)a.ok(html.includes('sha256-'+hash(code)));a.ok(html.includes('sha256-'+hash(styles(html)[0])));
 for(const required of ["default-src 'none'","connect-src 'none'","img-src blob:","form-action 'none'","base-uri 'none'"])a.ok(html.includes(required));
 a.doesNotMatch(html,/<(?:img|iframe|link|script)[^>]+(?:src|href)\s*=/i);a.doesNotMatch(variant[1],/\b(?:fetch|XMLHttpRequest|sendBeacon|WebSocket|localStorage|sessionStorage|indexedDB)\b/);a.doesNotMatch(html,/data:image/);
});
const buffer=new ArrayBuffer(e.size);new Uint8Array(buffer).set([255,216,255]);
const file=(over={})=>({name:e.name,size:e.size,type:'image/jpeg',arrayBuffer:async()=>buffer,...over});
const digest=(alg)=>Uint8Array.from(Buffer.from(alg==='SHA-256'?e.sha256:e.sha1,'hex')).buffer;
const mockSubtle={digest:async alg=>digest(alg)};
test('exact metadata and bounds',()=>{
 a.equal(r.validateFile([file()]).name,e.name);a.equal(r.validateFile([file({type:''})]).name,e.name);
 for(const files of [[],[file(),file()],[file({name:'other.jpg'})],[file({size:e.size-1})],[file({size:e.size+1})],[file({type:'image/png'})],[file({arrayBuffer:null})]])a.throws(()=>r.validateFile(files));
});
test('synthetic buffer with mock hashes is valid only as mocked test; actual checksum rejects',async()=>{
 a.equal(await r.validateBytes(buffer,mockSubtle),true);await a.rejects(r.validateBytes(buffer,crypto.webcrypto.subtle));
});
test('wrong SHA256 and SHA1 rejected independently; bad length, signature, crypto rejected',async()=>{
 await a.rejects(r.validateBytes(buffer,{digest:async()=>new ArrayBuffer(32)}));
 await a.rejects(r.validateBytes(buffer,{digest:async alg=>alg==='SHA-256'?digest(alg):new ArrayBuffer(20)}));
 await a.rejects(r.validateBytes(new ArrayBuffer(4),mockSubtle));await a.rejects(r.validateBytes(new ArrayBuffer(e.size),mockSubtle));await a.rejects(r.validateBytes(buffer,null));
});
test('dimensions, ratios and focus are exact allowlists',()=>{
 a.equal(r.validateDimensions(e.width,e.height),true);a.throws(()=>r.validateDimensions(e.height,e.width));a.throws(()=>r.validateDimensions(e.width+1,e.height));
 for(const v of ['wide','banner','full'])a.equal(r.validRatio(v),true);a.equal(r.validRatio('invalid'),false);
 for(const v of ['center','top','bottom'])a.equal(r.validFocus(v),true);a.equal(r.validFocus('invalid'),false);
});
function harness(over={}){
 let count=0;const created=[],revoked=[],painted=[],read=[];
 const deps={subtle:mockSubtle,create:bytes=>{a.equal(bytes,buffer);const url='mock:'+ ++count;created.push(url);return url;},revoke:url=>revoked.push(url),decode:async()=>({width:e.width,height:e.height}),...over};
 const c=r.controller(deps,(url,msg)=>painted.push({url,msg}));return {c,created,revoked,painted,read};
}
test('mock successful local preview uses exact checked buffer once; resets and revokes',async()=>{
 const x=harness();let reads=0;await x.c.selected([file({arrayBuffer:async()=>{reads++;return buffer;}})]);
 a.equal(reads,1);a.deepEqual(x.created,['mock:1']);a.equal(x.painted.at(-1).url,'mock:1');x.c.clear();a.equal(x.painted.at(-1).url,null);a.deepEqual(x.revoked,['mock:1']);
});
test('wrong metadata / crypto before create, no image displayed',async()=>{
 const x=harness();await x.c.selected([file({name:'wrong'})]);a.equal(x.created.length,0);a.equal(x.painted.at(-1).url,null);a.match(x.painted.at(-1).msg,/HOLD/);
 const y=harness({subtle:null});await y.c.selected([file()]);a.equal(y.created.length,0);
});
test('decode dimensions and thrown decoder revoke failed URL',async()=>{
 for(const decode of [async()=>({width:1,height:1}),async()=>{throw Error('decode');}]){
  const x=harness({decode});await x.c.selected([file()]);a.deepEqual(x.revoked,['mock:1']);a.equal(x.painted.at(-1).url,null);a.match(x.painted.at(-1).msg,/HOLD/);
 }
});
test('new selection replaces an accepted preview, revokes old image and leaves new only',async()=>{
 const x=harness();await x.c.selected([file()]);await x.c.selected([file()]);a.deepEqual(x.revoked,['mock:1']);a.equal(x.painted.at(-1).url,'mock:2');
});
const deferred=()=>{let resolve;const promise=new Promise(r=>resolve=r);return {promise,resolve};};
test('clear while file read pending prevents stale image',async()=>{
 const d=deferred(),x=harness();const p=x.c.selected([file({arrayBuffer:()=>d.promise})]);x.c.clear();d.resolve(buffer);await p;a.equal(x.created.length,0);a.equal(x.painted.at(-1).url,null);
});
test('clear while hash pending prevents stale URL',async()=>{
 const d=deferred(),x=harness({subtle:{digest:alg=>alg==='SHA-256'?d.promise:Promise.resolve(digest(alg))}});const p=x.c.selected([file()]);await Promise.resolve();x.c.clear();d.resolve(digest('SHA-256'));await p;a.equal(x.created.length,0);a.equal(x.painted.at(-1).url,null);
});
test('clear while decoder pending revokes URL and suppresses stale display',async()=>{
 const d=deferred(),started=deferred(),x=harness({decode:()=>{started.resolve();return d.promise;}});const p=x.c.selected([file()]);await started.promise;x.c.clear();d.resolve({width:e.width,height:e.height});await p;a.deepEqual(x.revoked,['mock:1']);a.equal(x.painted.at(-1).url,null);
});
test('old decoder completion cannot replace newer verified image',async()=>{
 const d=deferred(),started=deferred(),x=harness({decode:url=>{if(url==='mock:1'){started.resolve();return d.promise;}return Promise.resolve({width:e.width,height:e.height});}});
 const first=x.c.selected([file()]);await started.promise;await x.c.selected([file()]);d.resolve({width:e.width,height:e.height});await first;a.deepEqual(x.revoked,['mock:1']);a.equal(x.painted.at(-1).url,'mock:2');
});
test('CLI only exact source check; no launch/writes',()=>{
 const cli=path.join(__dirname,'pm035-integrated-private-photo.cjs');
 a.equal(cp.spawnSync(process.execPath,[cli,'--check']).status,0);for(const arg of ['--run','--build','--photo'])a.equal(cp.spawnSync(process.execPath,[cli,arg]).status,2);
});
