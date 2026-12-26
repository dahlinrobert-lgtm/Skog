'use strict';
// Source-only review of the merged four-view fixture. No browser, font acquisition, or real evidence.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),vm=require('node:vm'),assert=require('node:assert/strict');
const pins=Object.freeze({
 'pm035-integrated-journey.cjs':'b2ad138b3383b5fc11b277930a44c6f4b77965bccf2fe66608d6369a8431c8fa'
});
function verify(bytes){
 assert(Buffer.isBuffer(bytes),'exact source bytes required');
 assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),pins['pm035-integrated-journey.cjs'],'candidate hash');
}
function source(){return fs.readFileSync(path.join(__dirname,'pm035-integrated-journey.cjs'));}
const profiles=Object.freeze([{id:'320',width:320,height:640,textScale:1},{id:'390',width:390,height:844,textScale:1},{id:'390-text-stress',width:390,height:844,textScale:2}].map(Object.freeze));
const cases=Object.freeze([
 {id:'start-hierarchy',observe:'Header/logo, hierarchy, four labels, two example cards, no seasonal art in ready or partial.'},
 {id:'feed-evidence',observe:'Seven exact identities; labels and status wrap without clipping; distinguish report, observation and method.'},
 {id:'map-targets',observe:'All seven markers individually reachable; check actual touch rectangles, labels, list alternative and focus.'},
 {id:'watch-roundtrip',observe:'Add X03, move across views, reopen exact X03, remove explicitly; no sent alert.'},
 {id:'partial-recovery',observe:'No current markers or detail; retained saved IDs; no zero-change assertion; exact restore.'},
 {id:'keyboard-focus',observe:'Tab/Shift+Tab/Enter/Space; visible focus; semantic selected state; no trap, unexpected scroll or focus loss.'},
 {id:'color-and-type',observe:'Actual light/dark and V2 mono, selected/normal/focus contrast, font fallback and text stress.'},
 {id:'first-impression',observe:'Human review: calm/nature, curiosity, technical trust, information density, no game-like or alarmist impression.'}
].map(Object.freeze));
const plan=()=>profiles.flatMap(p=>cases.map(c=>({profile:p.id,id:c.id,status:'NOT_RUN',observation:c.observe})));
function contrast(fg,bg){
 const lum=h=>{assert.match(h,/^#[0-9a-f]{6}$/i);return [0,2,4].map(i=>parseInt(h.slice(i+1,i+3),16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);};
 const a=lum(fg),b=lum(bg);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
}
const pairs=Object.freeze([
 ['body','#223a2a','#f6f5ef'],['header','#223a2a','#ffffff'],['small-card','#526455','#ffffff'],['footer','#526455','#f6f5ef'],['hero','#223a2a','#e3ebdf'],['primary','#ffffff','#28573d'],['active-nav','#244c32','#e2ebdf'],['evidence','#355c6c','#ffffff'],['partial','#223a2a','#f5eddb'],['active-control','#223a2a','#e1ebdf'],['map-label','#223a2a','#f7f6f1']
].map(Object.freeze));
function staticContrast(css,mapMarkup){
 // Verify every declared color is present in the emitted source, not a new palette.
 const src=(css+mapMarkup).replace(/#fff(?![0-9a-f])/gi,'#ffffff').replace(/color:white(?=[;}])/g,'color:#ffffff');
 return pairs.map(([id,fg,bg])=>{assert(src.includes(fg)&&src.includes(bg),'unobserved color: '+id);const value=contrast(fg,bg);return {id,fg,bg,ratio:Number(value.toFixed(2)),threshold:4.5,meets:value>=4.5};});
}
function capture(html){
 const app={innerHTML:'',addEventListener(type,fn){assert.equal(type,'click');this.click=fn;},querySelectorAll:()=>[],querySelector:()=>({focus(){}})};
 const script=html.split('<script>')[1].split('</script>')[0];
 vm.runInNewContext(script,{document:{getElementById(id){assert.equal(id,'app');return app;}}},{timeout:1000});
 return {markup:()=>app.innerHTML,click:(action,id)=>app.click({target:{closest:()=>({dataset:{action,id}})}})};
}
function markerBoxes(markup,width){
 const tags=[...markup.matchAll(/<button type="button" class="marker" data-action="select" data-id="(X0[1-7])" aria-label="([^"]+)" style="left:([\d.]+)%;top:([\d.]+)%;width:([\d.]+)%;height:([\d.]+)%"/g)];
 const boxes=tags.map(([,id,label,l,t,w,h])=>({id,label,x:Number(l)*width/100,y:Number(t)*269/100,w:Number(w)*width/100,h:Number(h)*269/100}));
 assert.equal(boxes.length,7);assert.equal(new Set(boxes.map(b=>b.id)).size,7);
 const overlaps=[];for(let i=0;i<boxes.length;i++)for(let j=i+1;j<boxes.length;j++){let a=boxes[i],b=boxes[j];if(Math.min(a.x+a.w,b.x+b.w)-Math.max(a.x,b.x)>1e-6&&Math.min(a.y+a.h,b.y+b.h)-Math.max(a.y,b.y)>1e-6)overlaps.push([a.id,b.id]);}
 return {boxes:boxes.map(b=>({...b,x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.w),h:Math.round(b.h)})),allNominal44:boxes.every(b=>b.w>=44&&b.h>=44),inNominalBounds:boxes.every(b=>b.x>=0&&b.y>=0&&b.x+b.w<=width+1e-6&&b.y+b.h<=269+1e-6),overlaps};
}
function preflight(bytes){
 verify(bytes);verify(source());const journey=require('./pm035-integrated-journey.cjs');
 const widths=[320,390].map(width=>{
  const data=journey.makeData(journey.readSources(),width),html=journey.html(data),c=capture(html),start=c.markup();
  c.click('open','X03');const feed=c.markup();
  c.click('map','X03');const map=c.markup(),targets=markerBoxes(map,width);
  c.click('toggle','X03');c.click('nav','watch');const watch=c.markup();
  c.click('map','X03');c.click('partial');const partial=c.markup();
  c.click('nav','watch');const saved=c.markup();c.click('restore');const restored=c.markup();
  assert.match(start,/<h1 tabindex="-1">Start/);assert.match(feed,/Orsak eller utfall ej verifierat/);assert.match(watch,/data-action="map" data-id="X03"/);
  assert.doesNotMatch(partial,/data-marker=|class="detail"/);assert.match(saved,/Tidigare sparat provobjekt X03/);assert.match(restored,/data-action="map" data-id="X03"/);
  const css=html.split('<style>')[1].split('</style>')[0];
  const selectedMarker=map.match(/<button[^>]+class="marker"[^>]+data-id="X03"[^>]*>/)?.[0];
  assert(selectedMarker);
  return {width,targets,textContrast:staticContrast(css,map),selectedMapMarkerExposesPressedAttribute:/aria-pressed=/.test(selectedMarker),staticJourneyChecks:true};
 });
 return {candidateSha256:pins['pm035-integrated-journey.cjs'],widths,planned:plan(),actualBrowserCases:0,actualUserParticipants:0,computedLayoutVerified:false,visualAcceptance:false,release:'HOLD'};
}
module.exports={pins,verify,source,profiles,cases,plan,contrast,markerBoxes,preflight};
if(require.main===module){
 try{assert.deepEqual(process.argv.slice(2),['--preflight'],'source-only CLI');console.log(JSON.stringify(preflight(source()),null,2));}
 catch{console.error('HOLD: source-only review failed; no browser action.');process.exitCode=2;}
}
