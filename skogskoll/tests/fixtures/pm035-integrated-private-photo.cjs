'use strict';
// Deterministic source-only assembly. No photo read, no browser launch or external IO.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const SOURCE='pm035-integrated-layout.html',OUTPUT='pm035-integrated-private-photo.html';
const SOURCE_SHA256='dbe1926df0abc7f3a06fe119dee114b6d1dc1c8093e9b58422449b897c9fce6c';
const css=`
/* Private review only. The original, unchanged integrated fixture remains the synthetic matrix target. */
#photo-stage[data-private-ready="true"] { position:relative; min-height:0; overflow:hidden; }
#photo-stage[data-private-ready="true"][data-private-ratio="wide"] { aspect-ratio:2 / 1; }
#photo-stage[data-private-ready="true"][data-private-ratio="banner"] { aspect-ratio:712 / 252; }
#photo-stage[data-private-ready="true"][data-private-ratio="full"] { aspect-ratio:3 / 2; }
#photo-stage[data-private-ready="true"] #photo-title,
#photo-stage[data-private-ready="true"] #photo-note { display:none; }
#private-photo-image { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; object-position:center; }
#photo-stage[data-private-focus="top"] #private-photo-image { object-position:center top; }
#photo-stage[data-private-focus="bottom"] #private-photo-image { object-position:center bottom; }
#photo-info,#photo-profile { display:none!important; }
#private-photo-credit { color:var(--skog-ink); overflow-wrap:anywhere; }
#private-photo-settings { max-height:85dvh; overflow:auto; }
#private-photo-settings label { display:block; margin-top:12px; }
#private-photo-settings input,#private-photo-settings select { max-width:100%; }
#private-photo-settings .private-actions { display:flex; flex-wrap:wrap; gap:8px; margin-top:16px; }
#private-photo-settings .private-actions button { border:1px solid var(--skog-control); }
#private-photo-settings .private-source { overflow-wrap:anywhere; font-size:.875rem; }
`;
const dialog=`
<dialog id="private-photo-settings" aria-labelledby="private-photo-heading"><h2 id="private-photo-heading">Privat naturfotoprov</h2>
<p>Endast det byteverifierade originalet från Bottnaryds urskog, i en separat godkänd privat miljö. Ingen publicering eller fotografmedverkan är godkänd.</p>
<label for="private-photo-file">Välj det privata originalet</label><input id="private-photo-file" type="file" accept="image/jpeg,.jpg,.jpeg">
<label for="private-photo-ratio">Bildproportion</label><select id="private-photo-ratio"><option value="wide" selected>2:1 – föreslagen</option><option value="banner">712:252 – kompakt banner</option><option value="full">3:2 – originalets proportion</option></select>
<label for="private-photo-focus">Beskärningsfokus</label><select id="private-photo-focus"><option value="center" selected>Centrum</option><option value="top">Överkant</option><option value="bottom">Nederkant</option></select>
<p id="private-photo-status" role="status" aria-live="polite">Ingen originalbild laddad. Publicering spärrad.</p>
<p class="private-source">Källuppgift: Nasko, Bottnaryds urskog, oktober 2024, CC BY 4.0. Fil: Bottnaryds urskog 08.jpg, Wikimedia Commons, filrevision 2024-10-14 18:39. Licens- och källidentitet är tidigare granskade källuppgifter, inte ett slutligt rättighetsgodkännande. Beskärningen visas endast som CSS-förhandsvisning, inga derivat skrivs. Ingen Instagramlänk.</p>
<div class="private-actions"><button type="button" id="private-photo-clear">Rensa bild</button><button type="button" id="private-photo-close" class="action">Visa startsidan</button></div>
</dialog>`;
const extension=`
'use strict';
(() => {
 const EXPECTED=Object.freeze({name:'Bottnaryds urskog 08.jpg',size:5990130,sha1:'c545bf813077b7b6e704293be93ecc1007a08533',sha256:'eb70d38e8a0a1c780cda3261ce00cb7fa5774d2f24073efa8f4837bd40dab4b4',width:6192,height:4128});
 const reject=()=>{throw Error('private-photo-hold');};
 function validateFile(files){
  if(!files||files.length!==1)reject();
  const f=files[0];
  if(f.name!==EXPECTED.name||f.size!==EXPECTED.size||!['','image/jpeg'].includes(f.type)||typeof f.arrayBuffer!=='function')reject();
  return f;
 }
 const hex=buffer=>Array.from(new Uint8Array(buffer),b=>b.toString(16).padStart(2,'0')).join('');
 async function validateBytes(buffer,subtle){
  if(!(buffer instanceof ArrayBuffer)||buffer.byteLength!==EXPECTED.size||typeof subtle?.digest!=='function')reject();
  const u8=new Uint8Array(buffer);
  if(u8[0]!==255||u8[1]!==216||u8[2]!==255)reject();
  if(hex(await subtle.digest('SHA-256',buffer))!==EXPECTED.sha256)reject();
  if(hex(await subtle.digest('SHA-1',buffer))!==EXPECTED.sha1)reject();
  return true;
 }
 function validateDimensions(w,h){if(w!==EXPECTED.width||h!==EXPECTED.height)reject();return true;}
 function validRatio(v){return ['wide','banner','full'].includes(v);}
 function validFocus(v){return ['center','top','bottom'].includes(v);}
 // Dependency-injected only for isolated Node tests. DOM path binds actual Web Crypto and image decode.
 function controller(deps,paint){
  let generation=0,active=null,pending=null;
  const revoke=url=>{if(url)deps.revoke(url);};
  function clear(message='Ingen originalbild laddad. Publicering spärrad.'){
   generation++;paint(null,message);revoke(active);revoke(pending);active=null;pending=null;
  }
  async function selected(files){
   clear();const token=generation;let url=null;
   try{
    const f=validateFile(files);
    if(typeof deps.subtle?.digest!=='function')reject();
    paint(null,'Kontrollerar lokala originalbytes …');
    const buffer=await f.arrayBuffer();if(token!==generation)return;
    await validateBytes(buffer,deps.subtle);if(token!==generation)return;
    // Use the exact validated buffer and one object URL, never read File a second time.
    url=deps.create(buffer);pending=url;
    const size=await deps.decode(url);if(token!==generation)return;
    validateDimensions(size.width,size.height);
    active=url;pending=null;
    paint(active,'Exakta lokala bytepinnar och bildmått matchar. Privat prov; visuell acceptans och publicering återstår.');
   }catch{
    if(token===generation)clear('HOLD: originalet kunde inte verifieras. Ingen bild visas.');
   }finally{
    // Stale generations are revoked by clear(), never revoke a newer selection.
    if(token===generation&&url&&url===pending){revoke(url);pending=null;}
   }
  }
  return {clear,selected};
 }
 if(typeof document==='undefined'){globalThis.privatePhotoTest={EXPECTED,validateFile,validateBytes,validateDimensions,validRatio,validFocus,controller};return;}
 const $=id=>document.getElementById(id);
 const stage=$('photo-stage'),img=$('private-photo-image'),credit=$('private-photo-credit'),reserveCredit=$('photo-credit');
 const file=$('private-photo-file'),status=$('private-photo-status'),dialog=$('private-photo-settings');
 const ratio=$('private-photo-ratio'),focus=$('private-photo-focus');
 // Disable previous fictional credit/profile toggle inside this separate private variant.
 const fakeMode=$('photo-mode');fakeMode.value='reserve';fakeMode.disabled=true;
 function paint(url,message){
  if(url){img.src=url;img.hidden=false;credit.hidden=false;reserveCredit.hidden=true;stage.dataset.privateReady='true';}
  else{img.hidden=true;img.removeAttribute('src');credit.hidden=true;reserveCredit.hidden=false;delete stage.dataset.privateReady;}
  status.textContent=message;
 }
 const c=controller({subtle:globalThis.crypto?.subtle,create:buffer=>URL.createObjectURL(new Blob([buffer],{type:'image/jpeg'})),revoke:url=>URL.revokeObjectURL(url),decode:async url=>{const probe=new Image();probe.src=url;await probe.decode();return {width:probe.naturalWidth,height:probe.naturalHeight};}},paint);
 stage.dataset.privateRatio=ratio.value;stage.dataset.privateFocus=focus.value;
 ratio.addEventListener('change',()=>{if(validRatio(ratio.value))stage.dataset.privateRatio=ratio.value;});
 focus.addEventListener('change',()=>{if(validFocus(focus.value))stage.dataset.privateFocus=focus.value;});
 $('private-photo-open').addEventListener('click',()=>dialog.showModal());
 $('private-photo-close').addEventListener('click',()=>dialog.close());
 $('private-photo-clear').addEventListener('click',()=>{file.value='';c.clear();});
 file.addEventListener('change',()=>{const files=Array.from(file.files||[]);file.value='';void c.selected(files);});
 window.addEventListener('pagehide',()=>{file.value='';c.clear();});
})();
`;
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const cspHash=s=>crypto.createHash('sha256').update(s).digest('base64');
function replaceOne(s,old,next){assert.equal(s.split(old).length,2,'exact source seam');return s.replace(old,next);}
function build(bytes){
 assert(Buffer.isBuffer(bytes)&&digest(bytes)===SOURCE_SHA256,'source pin mismatch');
 let html=bytes.toString('utf8');
 const style=html.match(/<style>([\s\S]*?)<\/style>/)[1],script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
 assert.equal((html.match(/<script>/g)||[]).length,1);assert.equal((html.match(/<style>/g)||[]).length,1);
 const nextStyle=style+css;
 const csp="default-src 'none'; script-src 'sha256-"+cspHash(script)+"' 'sha256-"+cspHash(extension)+"'; style-src 'sha256-"+cspHash(nextStyle)+"'; img-src blob:; connect-src 'none'; base-uri 'none'; form-action 'none'; object-src 'none'";
 html=replaceOne(html,'<title>Skogssikt – PM-035 integrerat fyrvyprov</title>','<meta http-equiv="Content-Security-Policy" content="'+csp+'"><title>Skogssikt – privat foto i integrerat fyrvyprov</title>');
 html=replaceOne(html,'<style>'+style+'</style>','<style>'+nextStyle+'</style>');
 html=replaceOne(html,'Integrerat fyrvyprov · fiktiva områden · ingen verklig data eller inloggning','Privat fyrvy- och bildprov · fiktiva områden · ingen publicering eller inloggning');
 html=replaceOne(html,'<span id="photo-note">Ingen godkänd bild i detta prov.</span></div>','<span id="photo-note">Ingen godkänd bild i detta prov.</span><img id="private-photo-image" alt="Mossig urskog med barrträd och liggande stam" hidden></div>');
 html=replaceOne(html,'<span id="photo-credit">Bilden väntar på rättighetsgranskning.</span>','<span id="photo-credit">Bilden väntar på rättighetsgranskning.</span><span id="private-photo-credit" hidden>Bottnaryds urskog, oktober 2024 · Foto: Nasko · CC BY 4.0 (källuppgift) · Privat beskärningsprov</span><button type="button" id="private-photo-open">Privat bildprov</button>');
 html=replaceOne(html,'<script>'+script+'</script>',dialog+'\n<script>'+script+'</script>\n<script>'+extension+'</script>');
 return html;
}
module.exports={SOURCE,OUTPUT,SOURCE_SHA256,build};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--check'){console.error('HOLD: only --check; no browser, image file or output writes.');process.exitCode=2;}
 else{try{const expected=build(fs.readFileSync(path.join(__dirname,SOURCE)));assert.equal(fs.readFileSync(path.join(__dirname,OUTPUT),'utf8'),expected);console.log('PASS exact source-only private photo variant; no browser or image read.');}catch{console.error('HOLD: candidate/source mismatch.');process.exitCode=2;}}
}
