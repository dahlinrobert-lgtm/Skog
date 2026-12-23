'use strict';
// Manual offline regression: actual inline script in a synthetic DOM; not browser acceptance.
const assert=require('node:assert/strict'), fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8');
const candidate=read('pm035-profile-rehearsal.html'),master=read('pm035-visual-prototype.html');
const previous=read('pm035-start-home-rehearsal.html');
const script=s=>s.match(/<script>([\s\S]*?)<\/script>/)[1];
assert.equal(script(candidate),script(previous),'No changes to navigation or photo behavior');
for(const pattern of [/const coords=.*;/,/const palettes=.*;/,/function paint\(\).*}/])assert.equal(script(candidate).match(pattern)[0],script(master).match(pattern)[0]);
assert.doesNotMatch(candidate,/<(?:img|iframe|link|object|embed)\b|\b(?:src|href|action)\s*=|@import|\bfetch\s*\(|\bXMLHttpRequest\b/i);
assert.match(candidate,/<html lang="sv">/);
const ids=[...candidate.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);assert.equal(new Set(ids).size,ids.length);
for(const [,id] of candidate.matchAll(/<label for="([^"]+)"/g))assert(ids.includes(id));
assert.match(candidate,/<button id="photo-profile" hidden>/);
assert.match(candidate,/<option value="reserve" selected>/);
class E {constructor(id=''){this.id=id;this.hidden=false;this.attributes={};this.handlers={};this.dataset={};this.textContent='';} addEventListener(k,f){this.handlers[k]=f;} emit(k,e={target:this}){this.handlers[k](e);} setAttribute(k,v){this.attributes[k]=v;} removeAttribute(k){delete this.attributes[k];} replaceChildren(...c){this.children=c;} focus(){this.focused=true;} showModal(){this.open=true;}}
const els=Object.fromEntries(ids.map(id=>[id,new E(id)])),views=['start','flow','watch','explore'].map(x=>els[x]),headings=Object.fromEntries(views.map(v=>[v.id,new E()]));
const nav=views.map(v=>Object.assign(new E(),{dataset:{go:v.id}}));
const events=['notice','sat'].map(x=>Object.assign(new E(),{dataset:{event:x}}));
const allGo=[...nav,Object.assign(new E(),{dataset:{go:'flow'}}),Object.assign(new E(),{dataset:{go:'explore'}})];
els.season.value='summer';els['photo-mode'].value='reserve';els['type-style'].value='nordic';els.filter.value='all';
const document={body:new E(),querySelector(s){if(s.endsWith(' h1'))return headings[s.slice(1,-3)];return els[s.slice(1)];},querySelectorAll(s){return {'[data-view]':views,'nav [data-go]':nav,'[data-go]':allGo,'[data-event]':events}[s];},createElementNS(){return new E();}};
vm.runInNewContext(script(candidate),{document,window:{scrollTo(){}}});
const geometry=()=>els.tree.children.map(e=>{const {x,y,width,height}=e.attributes;return [x,y,width,height];});
const base=JSON.stringify(geometry());assert.equal(els.tree.children.length,22);
for(const season of ['spring','summer','autumn','winter']){els.season.value=season;els.season.emit('change');assert.equal(JSON.stringify(geometry()),base);for(const r of els.tree.children)assert.equal(r.attributes.width,r.attributes.height);}
for(const b of nav){b.emit('click');assert.equal(views.filter(v=>!v.hidden).length,1);assert.equal(els[b.dataset.go].hidden,false);assert.equal(nav.filter(x=>x.attributes['aria-current']==='page').length,1);assert(headings[b.dataset.go].focused);}
els.home.emit('click');assert.equal(els.start.hidden,false);
els.account.emit('click');assert.equal(els.settings.open,true);
for(const [mode,profile] of [['reserve',false],['credit',false],['profile',true],['unknown',false],['reserve',false]]){els['photo-mode'].value=mode;els['photo-mode'].emit('change');assert.equal(els['photo-profile'].hidden,!profile);assert.match(els['photo-note'].textContent,/Ingen (godkänd|faktisk)/);if(mode==='reserve'||mode==='unknown')assert.doesNotMatch(els['photo-credit'].textContent,/Fotograf:/);else assert.match(els['photo-credit'].textContent,/fiktiv/);}
els['photo-profile'].emit('click');assert.equal(els['photo-dialog'].open,undefined);
els['photo-mode'].value='unknown';els['photo-mode'].emit('change');els['photo-info'].emit('click');assert.match(els['photo-dialog-text'].textContent,/visas först efter verifiering/);
els['photo-mode'].value='profile';els['photo-mode'].emit('change');els['photo-profile'].emit('click');assert.match(els['photo-dialog-text'].textContent,/Ingen extern profil/);
els['photo-info'].emit('click');assert.match(els['photo-dialog-text'].textContent,/Fiktiv kredit/);
els.filter.value='sat';els.filter.emit('change');assert.equal(events[0].hidden,true);assert.equal(events[1].hidden,false);
let prevented=false;els.search.emit('submit',{preventDefault(){prevented=true;}});assert(prevented);assert.match(els.result.textContent,/Ingen verklig sökning/);
console.log('PASS: master geometry and four seasons, four views/focus, three photo modes and invalid fallback, no external resource/link, filter and search.');

const roles=Object.fromEntries([...candidate.matchAll(/--profile-([a-z-]+):(#[0-9a-f]{6})(?=[;}])/g)].map(m=>[m[1],m[2]]));
function luminance(hex){const rgb=hex.slice(1).match(/../g).map(x=>parseInt(x,16)/255).map(v=>v<=0.04045?v/12.92:((v+0.055)/1.055)**2.4);return rgb[0]*0.2126+rgb[1]*0.7152+rgb[2]*0.0722;}
function ratio(a,b){const x=luminance(roles[a]),y=luminance(roles[b]);return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05);}
const pairs=[["ink","paper",4.5],["ink","surface",4.5],["muted","paper",4.5],["muted","surface",4.5],["surface","green",4.5],["green","surface",4.5],["forest","selected",4.5],["reserve-ink","reserve",4.5],["notice-ink","notice-bg",4.5],["uncertain-ink","uncertain-bg",4.5],["control","surface",3],["control","paper",3],["focus","surface",3],["focus","paper",3],["focus","selected",3],["forest","accent",4.5]];
for(const [a,b,min] of pairs){assert(roles[a]&&roles[b],a+'/'+b);const n=ratio(a,b);assert(n>=min,a+'/'+b+' '+n.toFixed(2));console.log(a+'/'+b+': '+n.toFixed(2)+' >= '+min);}
for(const [name,value] of Object.entries(roles))assert.match(value,/^#[0-9a-f]{6}$/);
assert.match(candidate,/--profile-target:44px/);
assert.match(candidate,/button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible\{outline:3px solid var\(--profile-focus\)/);
assert.match(candidate,/Anmälan – ej utförd avverkning/);assert.match(candidate,/Osäker observation/);
assert.match(candidate,/<details class="profile-board"><summary>/);
assert.doesNotMatch(candidate,/@font-face|url\(/i);
console.log('PASS: 16 declared color-role contrast pairs; explicit noncolor status and 44px/focus declarations. Not rendered accessibility acceptance.');
