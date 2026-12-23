'use strict';
// Manual offline regression: actual inline script in a synthetic DOM; not browser acceptance.
const assert=require('node:assert/strict'), fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8');
const candidate=read('pm035-journey-rehearsal.html'),master=read('pm035-visual-prototype.html');
const previous=read('pm035-profile-rehearsal.html');
const script=s=>s.match(/<script>([\s\S]*?)<\/script>/)[1];
assert(script(candidate).startsWith(script(previous).split("document.querySelector('#search').addEventListener")[0]),'Prior logo, navigation, photo, season and filter code unchanged');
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
const buttonsFor=(attr,key)=>[...candidate.matchAll(new RegExp('<button[^>]* '+attr+'="([^"]+)"','g'))].map(m=>Object.assign(new E(),{dataset:{[key]:m[1]}}));
const openAreas=buttonsFor('data-open-area','openArea'),mapAreas=buttonsFor('data-map-area','mapArea'),removeAreas=buttonsFor('data-remove-area','removeArea');
assert.equal(openAreas.length,6);assert.equal(mapAreas.length,2);assert.equal(removeAreas.length,2);
const document={body:new E(),querySelector(s){if(s.endsWith(' h1'))return headings[s.slice(1,-3)];return els[s.slice(1)];},querySelectorAll(s){return {'[data-view]':views,'nav [data-go]':nav,'[data-go]':allGo,'[data-event]':events,'[data-open-area]':openAreas,'[data-map-area]':mapAreas,'[data-remove-area]':removeAreas}[s];},createElementNS(){return new E();}};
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
assert.equal(els['watch-empty'].hidden,false);assert.equal(els['watch-list'].hidden,true);assert.equal(els['area-detail'].hidden,true);assert.equal(els['add-watch'].disabled,true);
const assertSelected=(id)=>{assert.equal(els['area-title'].textContent,'Exempelområde '+id.toUpperCase());assert.equal(els['area-detail'].hidden,false);assert.equal(els['map-'+id].attributes['aria-pressed'],'true');assert.equal(els['map-selected-'+id].hidden,false);const other=id==='a'?'b':'a';assert.equal(els['map-'+other].attributes['aria-pressed'],'false');assert.equal(els['map-selected-'+other].hidden,true);};
const search=q=>{let prevented=false;els.query.value=q;els.search.emit('submit',{preventDefault(){prevented=true;}});assert(prevented);};
els['add-watch'].emit('click');assert(els['watch-a'].hidden&&els['watch-b'].hidden);
openAreas[0].emit('click');assertSelected('a');assert.equal(els.explore.hidden,false);assert(els['area-title'].focused);assert.match(els['area-description'].textContent,/visar inte om/);
els['add-watch'].emit('click');assert.equal(els['watch-a'].hidden,false);assert.equal(els['add-watch'].disabled,true);assert.match(els['area-status'].textContent,/Ingen faktisk avisering/);els['add-watch'].emit('click');assert.equal(els['watch-b'].hidden,true);
nav[2].emit('click');assert.equal(els.watch.hidden,false);assert.equal(els['watch-empty'].hidden,true);
openAreas[4].emit('click');assertSelected('a');assert.equal(els['add-watch'].disabled,true);
mapAreas[1].emit('click');assertSelected('b');assert.match(els['area-kind'].textContent,/Osäker observation/);els['add-watch'].emit('click');assert(!els['watch-a'].hidden&&!els['watch-b'].hidden);
search('  Exempelområde A  ');assertSelected('a');assert.equal(els['add-watch'].disabled,true);
search('okänd fastighet');assert.equal(els['area-detail'].hidden,true);assert.equal(els['area-title'].textContent,'');assert.equal(els['add-watch'].disabled,true);assert.match(els.result.textContent,/Inget exempel hittades/);
els['add-watch'].emit('click');assert(!els['watch-a'].hidden&&!els['watch-b'].hidden);
search('B');assertSelected('b');nav[2].emit('click');removeAreas[1].emit('click');assert(els['watch-b'].hidden);assert.equal(els['add-watch'].disabled,false);assert.match(els['watch-status'].textContent,/B borttaget/);removeAreas[0].emit('click');assert.equal(els['watch-empty'].hidden,false);assert.equal(els['watch-list'].hidden,true);
openAreas[3].emit('click');assertSelected('b');assert.equal(els['add-watch'].disabled,false);
const bad=openAreas[0];bad.dataset.openArea='__proto__';bad.emit('click');assert(els['area-detail'].hidden&&els['add-watch'].disabled);
search('');assert(els['area-detail'].hidden&&els['add-watch'].disabled);search(' a ');els['add-watch'].emit('click');assert(!els['watch-a'].hidden);vm.runInNewContext(script(candidate),{document,window:{scrollTo(){}}});assert(els['watch-a'].hidden&&els['watch-b'].hidden&&els['watch-list'].hidden&&!els['watch-empty'].hidden&&els['area-detail'].hidden);
assert.doesNotMatch(script(candidate),/localStorage|sessionStorage|indexedDB|navigator\.|sendBeacon|WebSocket|fetch\(/);
console.log('PASS: start and feed to selected map, map/search to detail, two independent watch entries, duplicate/unknown/rejected selection, remove and empty state, no persistence.');
console.log('PASS: master geometry and four seasons, four views/focus, three photo modes and invalid fallback, no external resource/link, filter and search.');

const roles=Object.fromEntries([...candidate.matchAll(/--profile-([a-z-]+):(#[0-9a-f]{6})(?=[;}])/g)].map(m=>[m[1],m[2]]));
function luminance(hex){const rgb=hex.slice(1).match(/../g).map(x=>parseInt(x,16)/255).map(v=>v<=0.04045?v/12.92:((v+0.055)/1.055)**2.4);return rgb[0]*0.2126+rgb[1]*0.7152+rgb[2]*0.0722;}
function ratio(a,b){const x=luminance(roles[a]),y=luminance(roles[b]);return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05);}
const pairs=[["ink","paper",4.5],["ink","surface",4.5],["muted","paper",4.5],["muted","surface",4.5],["surface","green",4.5],["green","surface",4.5],["forest","selected",4.5],["reserve-ink","reserve",4.5],["notice-ink","notice-bg",4.5],["uncertain-ink","uncertain-bg",4.5],["control","surface",3],["control","paper",3],["focus","surface",3],["focus","paper",3],["focus","selected",3],["forest","accent",4.5]];
for(const [a,b,min] of pairs){assert(roles[a]&&roles[b],a+'/'+b);const n=ratio(a,b);assert(n>=min,a+'/'+b+' '+n.toFixed(2));console.log(a+'/'+b+': '+n.toFixed(2)+' >= '+min);}
for(const [name,value] of Object.entries(roles))assert.match(value,/^#[0-9a-f]{6}$/);
assert.match(candidate,/--profile-target:44px/);
assert.match(candidate,/button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible\{outline:3px solid var\(--profile-focus\)/);
assert.match(candidate,/Anmälan – utförande ej verifierat/);assert.match(candidate,/Osäker observation/);
assert.match(candidate,/<details class="profile-board"><summary>/);
assert.doesNotMatch(candidate,/@font-face|url\(/i);
console.log('PASS: 16 declared color-role contrast pairs; explicit noncolor status and 44px/focus declarations. Not rendered accessibility acceptance.');
