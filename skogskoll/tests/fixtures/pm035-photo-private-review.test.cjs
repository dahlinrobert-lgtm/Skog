'use strict';
// Static checks and synthetic DOM/crypto/image adapter only. No real browser or original.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const crypto=require('node:crypto');
const root=__dirname;
const html=fs.readFileSync(path.join(root,'pm035-photo-private-review.html'),'utf8');
const code=html.match(/<script>([\s\S]*?)<\/script>/)[1];
const style=html.match(/<style>([\s\S]*?)<\/style>/)[1];
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const csp=html.match(/http-equiv="Content-Security-Policy" content="([^"]+)"/)[1];
for(const [kind,source] of [['script',code],['style',style]])assert.ok(csp.includes(kind+"-src 'sha256-"+crypto.createHash('sha256').update(source).digest('base64')+"'"));
for(const directive of ["default-src 'none'","connect-src 'none'","img-src blob:","form-action 'none'","object-src 'none'","base-uri 'none'"])assert.ok(csp.includes(directive));
assert.doesNotMatch(html,/<(?:link|iframe|form|a)\b|\s(?:src|href)="/i);
assert.doesNotMatch(code,/\b(fetch|XMLHttpRequest|WebSocket|sendBeacon|localStorage|indexedDB)\b/);
assert.match(html,/id="photo"[^>]*hidden/);
assert.match(html,/name="ratio" value="banner" checked/);
const catalog=fs.readFileSync(path.join(root,'pm035-photo-candidates.json'));
assert.equal(sha(catalog),'b845de2e487918d630ca9175ce848738fc1702b8613f997eab0f07f1559a5fd9');
const gate=fs.readFileSync(path.join(root,'pm035-photo-original-preflight.py'),'utf8');
assert.equal(sha(gate),'4afafaa2a715728d0de922ca6866913e260eeeaf5713270c02747ef9bca488a8');
const row=JSON.parse(catalog).candidates.find(r=>r.id==='bottnaryd-autumn');
assert.equal(row.publicationAllowed,false);
assert.equal(row.photographerCredit,'Nasko');
assert.equal(row.title,'Bottnaryds urskog 08.jpg');
for(const pin of [row.title,'5990130','c545bf813077b7b6e704293be93ecc1007a08533','6192','4128'])assert.ok(code.includes(pin));
const logo=fs.readFileSync(path.join(root,'pm035-pixel-tree-reference.svg'),'utf8');
const cells=s=>[...s.matchAll(/<rect x="[^"]+" y="[^"]+" width="17\.5" height="17\.5" fill="[^"]+"\/>/g)].map(m=>m[0]);
assert.equal(cells(logo).length,22);
assert.deepEqual(cells(html),cells(logo));
const expected=Buffer.from('c545bf813077b7b6e704293be93ecc1007a08533','hex');
function node(){
  return {hidden:false,dataset:{},listeners:{},textContent:'',value:'',files:[],checked:false,
    addEventListener(name,fn){this.listeners[name]=fn;},removeAttribute(name){delete this[name];}};
}
const fakeBuffer=()=>{const b=new ArrayBuffer(5990130);new Uint8Array(b).set([255,216,255]);return b;};
function mock(opts={}){
  const n=Object.fromEntries(['original','photo','placeholder','credit','status','stage','preview','reset'].map(id=>[id,node()]));
  n.photo.hidden=true;
  const radios=Object.fromEntries(Object.entries({profile:['narrow','mobile','desktop'],ratio:['banner','wide','full'],focus:['top','center','bottom']}).map(([k,values])=>[k,values.map(value=>Object.assign(node(),{value}))]));
  const w=node(),created=[],revoked=[];let reads=0,digests=0,decodes=0;
  class MockImage{constructor(){this.naturalWidth=opts.width??6192;this.naturalHeight=4128;}async decode(){decodes++;if(opts.decode)await opts.decode();}}
  const api={document:{getElementById:id=>n[id],querySelectorAll:s=>radios[s.match(/name="(.*?)"/)[1]]},
    window:w,Image:MockImage,Blob,URL:{createObjectURL(){const url='blob:mock/'+created.length;created.push(url);return url;},revokeObjectURL(url){revoked.push(url);}},
    crypto:opts.noCrypto?undefined:{subtle:{async digest(alg,buffer){digests++;assert.equal(alg,'SHA-1');return opts.realHash?crypto.webcrypto.subtle.digest(alg,buffer):expected;}}}};
  vm.runInNewContext(code,api);
  function file(changes={}){return {name:row.title,size:5990130,type:'image/jpeg',async arrayBuffer(){reads++;return fakeBuffer();},...changes};}
  async function pick(files){n.original.files=files;await n.original.listeners.change();}
  const reset=()=>n.reset.listeners.click();
  const stats=()=>({reads,digests,decodes,created:created.length,revoked:revoked.length});
  return {n,w,radios,file,pick,reset,stats,created,revoked};
}
(async()=>{
  let cases=0;
  for(const changes of [{name:'other.jpg'},{size:5990129},{type:'image/png'}]){
    const m=mock();await m.pick([m.file(changes)]);
    assert.equal(m.stats().reads,0);assert.equal(m.n.photo.hidden,true);assert.equal(m.n.original.value,'');cases++;
  }
  for(const files of [0,2]){const m=mock();await m.pick(Array.from({length:files},()=>m.file()));assert.equal(m.stats().reads,0);assert.equal(m.n.photo.hidden,true);cases++;}
  {const m=mock({noCrypto:true});await m.pick([m.file()]);assert.equal(m.stats().reads,0);assert.equal(m.n.photo.hidden,true);cases++;}
  {const m=mock();await m.pick([m.file({arrayBuffer:async()=>new ArrayBuffer(4)})]);assert.equal(m.stats().digests,0);assert.equal(m.n.photo.hidden,true);cases++;}
  {const m=mock();await m.pick([m.file({arrayBuffer:async()=>new ArrayBuffer(5990130)})]);assert.equal(m.stats().digests,0);assert.equal(m.n.photo.hidden,true);cases++;}
  {const m=mock({realHash:true});await m.pick([m.file()]);assert.equal(m.stats().digests,1);assert.equal(m.stats().created,0);assert.equal(m.n.photo.hidden,true);cases++;}
  {const m=mock({width:17});await m.pick([m.file()]);assert.equal(m.n.photo.hidden,true);assert.deepEqual(m.revoked,m.created);cases++;}
  {const m=mock({decode:async()=>{throw Error('decode');}});await m.pick([m.file()]);assert.equal(m.n.photo.hidden,true);assert.deepEqual(m.revoked,m.created);cases++;}
  {const m=mock();await m.pick([m.file()]);assert.equal(m.n.photo.hidden,false);assert.equal(m.n.placeholder.hidden,true);assert.match(m.n.credit.textContent,/Nasko/);assert.match(m.n.status.textContent,/Publicering spärrad/);m.reset();assert.equal(m.n.photo.hidden,true);assert.equal(m.n.photo.src,undefined);assert.deepEqual(m.revoked,m.created);cases++;}
  {const m=mock();await m.pick([m.file()]);await m.pick([m.file({name:'wrong'})]);assert.equal(m.n.photo.hidden,true);assert.deepEqual(m.revoked,m.created);cases++;}
  {let release;const m=mock({decode:()=>new Promise(r=>release=r)});const pending=m.pick([m.file()]);while(!release)await new Promise(r=>setImmediate(r));m.reset();release();await pending;assert.equal(m.n.photo.hidden,true);assert.deepEqual(m.revoked,m.created);cases++;}
  {const m=mock();await m.pick([m.file()]);m.w.listeners.pagehide();assert.equal(m.n.photo.hidden,true);assert.deepEqual(m.revoked,m.created);cases++;}
  {const m=mock();for(const [group,element,key] of [['profile','preview','profile'],['ratio','stage','ratio'],['focus','stage','focus']])for(const radio of m.radios[group]){radio.checked=true;radio.listeners.change();assert.equal(m.n[element].dataset[key],radio.value);}cases++;}
  console.log('PASS '+cases+' mocked cases; CSP/hash/pin/logo/static checks; real SHA-1 rejection of synthetic bytes; no actual browser/original/publication.');
})().catch(err=>{console.error(err);process.exitCode=1;});
