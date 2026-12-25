'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm'),{EventEmitter}=require('node:events'),child=require('node:child_process'),path=require('node:path');
const M=require('./pm035-entry-acceptance.cjs'),A=require('./pm035-status-measurement.cjs'),P=require('./pm035-status-portal.cjs'),D=require('./pm035-status-transition-dom.cjs');
const files=P.loadAssets(),days=['2026-01-01','2026-01-02','2026-01-03'];
const profileFor=row=>M.profiles.find(p=>p.id===row.profile),appRow=D.CASES().find(r=>r.test==='app-status'),parityRow=D.CASES().find(r=>r.test==='status-cross-parity');
const evidence=(row=appRow)=>{const spec=A.caseSpec(row);return {...D.binding(),caseId:spec.id,contextIds:spec.variants.map(v=>A.contextId(spec,v)),
 approvalReference:'FAKE-V3-STATUS-ONLY',ownerExecutionApproved:true,exactRevisionReviewed:true,runtimeProvenanceReviewed:true,externalNoEgressReviewed:true,freshDisposableContextReviewed:true,routeOwnershipReviewed:true,externalDeadlineReviewed:true,captureCustodyReviewed:true};};
function el(tagName='DIV',text='',opts={}){
 const e={tagName,textContent:text,hidden:!!opts.hidden,disabled:!!opts.disabled,value:opts.value??'',children:opts.children??[],
  getAttribute:k=>opts.attrs?.[k]??null,getClientRects:()=>opts.hidden?[]:[{}],closest:s=>s==='[hidden]'&&opts.hidden?e:null,
  querySelectorAll:s=>s==='button'?e.children.filter(x=>x.tagName==='BUTTON'):[],computed:{display:opts.hidden?'none':'block',visibility:'visible',opacity:'1',outlineStyle:'solid',outlineWidth:'2px'},...opts};
 if(e.children.length&&text==='')e.textContent=e.children.map(x=>x.textContent).join('');return e;
}
// Explicit fictional DOM renderer built from the actual in-memory fixture model, not from matrix answers.
// This is NOT a DOM/browser runtime and does not execute pm035-status-ui.mjs; the exact reader/wait functions are executed in VM.
function fakeDom(state,opts={}){
 const s=state.modelState,account=s.account,view=s.view,status=s.status,selected=s.selected,day=s.day,phase=state.phase;
 const watchHidden=!account||view!=='watch',resultHidden=!account||['watch','inbox'].includes(view),inboxHidden=!account||view!=='inbox';
 const mapHidden=resultHidden||!['overview','map'].includes(view),flowHidden=resultHidden||view==='map',histHidden=resultHidden||view!=='overview';
 const areaState=a=>a.enabled===true?'Aktiv':a.enabled===false?'Pausad':'Status okänd';
 const areaText=a=>a.name+(a.property?' · '+a.property.bufferM+' m testbuffert':'')+' · '+(opts.staleAreaLabel&&a.enabled===false?'Aktiv':areaState(a));
 const areas=s.areas.map(a=>el('LI','',{children:[el('BUTTON',areaText(a),{hidden:watchHidden,attrs:{'aria-pressed':String(a.id===selected)}})]}));
 const options=[el('OPTION','Välj bevakning',{disabled:true}),...s.areas.map(a=>el('OPTION',a.name+' · '+(opts.staleOption&&a.enabled===false?'Aktiv':areaState(a)),{value:opts.foreignOption&&account==='B'?'A:'+a.id.slice(2):opts.changedId&&phase==='DAY'?a.id+'-changed':opts.alternateId?a.id+'-other':a.id}))];
 const search=s.propertySearch,preview=s.propertyPreview;
 let candidates=(search?.candidates??[]).map(c=>el('LI','',{children:[el('BUTTON',c.municipality+' · '+c.designation+' · '+c.partCount+' delområden',{hidden:watchHidden,attrs:{'data-property-id':c.id}})]}));
 if(opts.missingCandidate&&phase==='SEARCH')candidates=candidates.slice(0,1);
 const previewChildren=preview?[el('STRONG',preview.municipality+' · '+preview.designation),el('P',(opts.badParts?1:preview.partCount)+' ursprungliga delområden · '+preview.bufferM+' m testbuffert'),el('P','Originalgeometrin bevaras. Närhet är separat från inom/gränspunkt.')]:[];
 const confirmed=!!preview&&state.query.trim().toUpperCase().replace(/ +/g,' ')===search?.query&&state.buffer!==''&&Number(state.buffer)===preview.bufferM;
 const makeEvent=(e,hidden,map=false)=>el('BUTTON',map?'● '+e.label:e.label+' · '+e.type,{hidden,attrs:{'data-event-id':e.eventId}});
 const makeList=(items,hidden)=>items.map(e=>el('LI','',{attrs:{'data-event-id':e.eventId},children:[makeEvent(e,hidden)]}));
 let map=['overview','map'].includes(view)?s.map.map(e=>makeEvent(e,mapHidden,true)):[],feed=makeList(view==='history'?s.history:['overview','feed'].includes(view)?s.feed:[],flowHidden),history=makeList(view==='overview'?s.history:[],histHidden);
 if(opts.badMapId&&view==='overview'&&map.length)map[0].getAttribute=k=>k==='data-event-id'?'f'.repeat(64):null;
 if(opts.wrongLabel&&view==='overview'&&map.length)map[0].textContent='● fel';
 if(opts.wrongHistory&&view==='overview'&&history.length)history[0].children[0].textContent='Fel · changed';
 if(opts.partialLeak&&status==='unavailable')feed=[el('LI','',{children:[el('BUTTON','stale')]})];
 if(opts.revokeLeak&&status==='denied')map=[el('BUTTON','stale')];
 if(opts.logoutLeak&&!account&&phase==='LOGOUT')history=[el('LI','',{children:[el('BUTTON','stale')]})];
 const detail=s.detail?[el('STRONG',opts.badDetail?'Fel':s.detail.label),el('P',s.detail.eventId+' · '+s.detail.day),el('P','Syntetisk punkt: '+s.detail.coordinates.join(', '))]:[];
 const inbox=(s.inbox??[]).map(r=>el('LI','',{children:[
  el('BUTTON',r.label+' · '+(s.areas.find(x=>x.id===r.areaId)?.name??'Testbevakning')+' · '+(opts.badInboxDate?'2026-01-02':r.day),{hidden:inboxHidden,attrs:{'data-inbox-open':'true'}}),
  el('BUTTON',r.read?'Läst':'Markera läst',{hidden:inboxHidden,disabled:r.read,attrs:{'data-inbox-read':'true'}})]}));
 if(opts.bLeak&&account==='B'&&phase==='LOGIN')inbox.push(el('LI','stale'));
 const selectedArea=s.areas.find(a=>a.id===selected),known=selectedArea&&typeof selectedArea.enabled==='boolean';
 const ns=s.inboxState,msgs={idle:'Inga testdagar bearbetade',partial:'Partiell testdag – inga nya aviseringar',complete:'Komplett testdag – inga nya aviseringar',new:'Nya testaviseringar',denied:'Åtkomst nekad'};
 const texts={paused:'Bevakningen är pausad – inga händelser visas',baseline:'Tyst första baslinje – inga händelser',unavailable:'Snapshot inte verifierad – inga resultat visas',denied:'Åtkomst nekad',empty:'Inga matchande syntetiska händelser',ready:'Syntetiska händelser','choose-area':'Välj en bevakning'};
 const current=[el('BUTTON',view,{attrs:{'data-view':view}})];
 const ones={'#error':el('P',opts.error&&phase==='SEARCH'?'Fel':''),'#account':el('STRONG',account?'Testkonto '+account:''),
  '#status':el('P',texts[status]??'Inte inloggad',{attrs:{'data-status':status}}),'#day':el('SELECT','',{value:day}),
  '#login':el('SECTION','',{hidden:!!account}),'#workspace':el('SECTION','',{hidden:!account}),
  '#watch':el('SECTION','',{hidden:watchHidden}),'#results':el('SECTION','',{hidden:resultHidden}),'#inbox-panel':el('SECTION','',{hidden:inboxHidden}),
  '#map-panel':el('DIV','',{hidden:mapHidden}),'#event-panel':el('DIV','',{hidden:flowHidden}),'#history-panel':el('DIV','',{hidden:histHidden}),
  '#active-area':el('SELECT','',{value:opts.changedId&&phase==='DAY'&&selected?selected+'-changed':opts.alternateId&&selected?selected+'-other':selected??'',options}),'#areas':el('UL','',{children:areas}),
  '#property-query':el('INPUT','',{value:state.query}),'#property-buffer':el('INPUT','',{value:state.buffer}),
  '#property-status':el('P',search?.status==='ok'?search.candidates.length+' syntetiska kandidater':''),
  '#property-candidates':el('UL','',{children:candidates}),'#property-preview':el('DIV','',{hidden:!preview||watchHidden,children:previewChildren}),
  // hidden property is owned by ui.mjs, not the ancestor: wait only examines preview.hidden while in watch.
  '#property-confirm':el('BUTTON','',{disabled:!confirmed}),'#map-grid':el('DIV','',{children:map}),'#events':el('UL','',{children:feed}),
  '#history-list':el('UL','',{children:history}),'#detail':el('DIV','',{hidden:!s.detail||resultHidden,children:detail}),
  '#inbox-list':el('UL','',{children:inbox}),'#inbox-next':el('BUTTON',ns?.nextDay?'Bearbeta '+ns.nextDay:'Inga fler testdagar',{disabled:status==='unavailable'||!ns?.nextDay}),
  '#inbox-status':el('P',status==='unavailable'?'Kunde inte verifiera testaviseringar':(msgs[ns?.status]??'')+(ns?.status==='denied'?'':' · '+(s.inbox??[]).filter(x=>!x.read).length+' olästa')),
  '#watch-status':el('P',opts.badWatchStatus&&selectedArea?'Pausad':selectedArea?areaState(selectedArea):'Välj en bevakning',{hidden:watchHidden,attrs:{role:opts.badRole?'note':'status'}}),
  '#watch-feedback':el('P',s.statusFeedback==='changed'?(opts.badFeedback?'Fel':'Bevakningsstatus bekräftad.'):'',{hidden:watchHidden,attrs:{role:'status'}}),
  '#pause':el('BUTTON','Pausa bevakning',{hidden:!known||selectedArea.enabled!==true,disabled:opts.badPause&&selectedArea?true:!known||selectedArea.enabled!==true||status==='denied',attrs:{'aria-label':selectedArea?'Pausa bevakning: '+selectedArea.name:'Pausa bevakning'}}),
  '#resume':el('BUTTON','Återaktivera bevakning',{hidden:!known||selectedArea.enabled!==false,disabled:!known||selectedArea.enabled!==false||status==='denied',attrs:{'aria-label':selectedArea?'Återaktivera bevakning: '+selectedArea.name:'Återaktivera bevakning'}}),
  '#refresh-areas':el('BUTTON','Uppdatera bevakningar',{disabled:!account}),
  'header p':el('P',opts.badMarker?'Fel':'Statusprov · Syntetisk testmiljö · inga riktiga konton, foton eller kartdata'),
  'header .pm035-return':state.variant==='web'?el('A','Till ingångssidan',{attrs:{href:opts.oldReturn?'./pm035-entry.html':'./pm035-status-entry.html'}}):null};
 // Model hidden flag and ancestor visibility are independent; the exact reader checks both.
 for(const id of ['#pause','#resume','#refresh-areas']){const e=ones[id];const ownClosest=e.closest;e.closest=q=>q==='[hidden]'&&watchHidden?{}:ownClosest(q);}
 const lists={'header .pm035-return':ones['header .pm035-return']?[ones['header .pm035-return']]:[],'[data-view][aria-current="page"]':current,'#areas li':areas,'#property-candidates li':candidates,'#inbox-list li':inbox,'#inbox-list button[data-inbox-read]':inbox.map(x=>x.children[1]).filter(Boolean)};
 for(const id of ['pause','resume']){
  const e=ones['#'+id];e.id=id;e.getBoundingClientRect=()=>({left:10,top:10,right:opts.smallTarget?30:110,bottom:56});e.matches=q=>q===':focus-visible'&&!opts.noOutline;e.contains=x=>x===e;
 }
 const focused=ones['#'+state.focus]??null;
 return {document:{activeElement:focused,documentElement:{clientWidth:state.width},elementFromPoint:()=>opts.badHit?{}:focused,body:{classList:{contains:c=>c==='pm035-web'&&state.variant==='web'}},querySelector:s=>ones[s]??null,querySelectorAll:s=>lists[s]??[]},
  window:{innerWidth:state.width,innerHeight:state.height},getComputedStyle:e=>e.computed};
}
function execute(fn,arg,state,opts){
 const out=vm.runInNewContext('('+fn.toString()+')(arg)',{...fakeDom(state,opts),arg});return out===undefined?undefined:JSON.parse(JSON.stringify(out));
}
async function fakeBrowser(profile,variant,opts={}){
 const {createStatusWorkspace}=await import('../browser/customer-journey/pm035-status-workspace.mjs');let model=createStatusWorkspace();
 const state={url:'about:blank',width:profile.width,height:profile.height,variant,query:'TEST 1:1',buffer:'0',modelState:await model.state(),phase:'INITIAL'};
 const calls=[],ctx=new EventEmitter(),page=new EventEmitter();let closed=false,routeFn=null;
 const frame={url:()=>state.url};
 ctx.pages=()=>closed?[]:opts.extraPage?[page,{}]:[page];ctx.cookies=async()=>opts.cookies||opts.lateCookie&&state.phase==='RESUME'?[{}]:[];ctx.serviceWorkers=()=>opts.worker?[{}]:[];
 ctx.route=async(pattern,h)=>{assert.equal(pattern,'**/*');assert.equal(routeFn,null);calls.push('route');routeFn=h;};
 ctx.close=async()=>{calls.push('close');if(opts.disposeFailure)throw Error('fake');closed=true;page.emit('close');};
 page.context=()=>ctx;page.frames=()=>opts.frameEscape?[frame,{}]:[frame];page.mainFrame=()=>frame;page.url=()=>state.url;
 page.setDefaultTimeout=()=>{};page.setDefaultNavigationTimeout=()=>{};page.setViewportSize=async p=>{calls.push('viewport');state.width=p.width;state.height=p.height;};
 page.goto=async url=>{
  assert(routeFn);calls.push('nav');state.url=url;model=createStatusWorkspace();state.modelState=await model.state();state.query='';state.buffer='0';state.focus=null;state.name='';state.kind='radius';state.phase='INITIAL';const spec=P.contextSpec(files,variant);assert.equal(url,spec.initialURL);
  for(const a of [...spec.allowed].sort((a,b)=>Number(b.url===spec.initialURL)-Number(a.url===spec.initialURL))){
   if(opts.missingResource&&a===spec.allowed.at(-1))continue;
   const req={url:()=>opts.network&&a.url===spec.initialURL?'https://outside.invalid/secret':a.url,method:()=> 'GET',resourceType:()=>a.resourceType,frame:()=>frame,redirectedFrom:()=>null,postData:()=>null,allHeaders:async()=>({})};
   await routeFn({request:()=>req,fulfill:async x=>{assert.equal(x.status,200);assert.deepEqual(x.body,files.get(a.path));},abort:async()=>{calls.push('abort');page.emit('requestfailed');}});
  }
  if(!opts.missingNav||calls.filter(x=>x==='nav').length!==2)page.emit('framenavigated',frame);if(opts.pageError)page.emit('pageerror',Error('fake'));if(opts.transientWorker)ctx.emit('serviceworker',{});if(opts.transientFrame)page.emit('frameattached',{});if(opts.download)page.emit('download',{});
 };
 page.evaluate=async(fn,arg)=>execute(fn,arg,state,opts);
 page.waitForFunction=async(fn,arg,settings)=>{assert.equal(settings.timeout,2500);assert(execute(fn,arg,state,opts),'fictional wait not settled');return {dispose:async()=>{}};};
 const change=async(name,...args)=>{state.modelState=await model[name](...args);};
 async function click(sel,i){
  calls.push('click:'+sel+(i===undefined?'':':'+i));let s=state.modelState;
  if(sel==='#login-a'||sel==='#login-b'){state.phase='LOGIN';await change('login',opts.wrongAccount?'B':sel.at(-1).toUpperCase());}
  else if(sel==='#add'){state.phase='ADD';await change('addArea',state.name,state.kind);}
  else if(sel==='#rename'){state.phase='RENAME';if(opts.skipRename)return;await change('rename',s.selected,state.name);}
  else if(sel==='#pause'||sel==='#resume'){
   const next=sel==='#resume';state.phase=next?'RESUME':'PAUSE';if(next?opts.skipResume:opts.skipPause)return;
   await change('setEnabled',s.selected,!next,next,s.sessionRevision);state.focus=opts.badFocus?null:next?'pause':'resume';
  }
  else if(sel==='#property-search'){state.phase='SEARCH';await change('searchProperty',state.query);}
  else if(sel==='#property-candidates button'){state.phase='PREVIEW';await change('previewProperty',s.propertySearch.candidates[i].id,Number(state.buffer));}
  else if(sel==='#property-confirm'){state.phase='CONFIRM';if(opts.skipConfirm)return;await change('confirmProperty',s.propertyPreview.id,Number(state.buffer));}
  else if(sel.startsWith('button[data-view=')){state.phase='NAV';const v=/^button\[data-view="([a-z]+)"\]$/.exec(sel)[1];await change('navigate',v);}
  else if(sel==='#events button'){state.phase='DETAIL';await change('openDetail',s.feed[i].eventId);}
  else if(sel==='#inbox-next'){state.phase='INBOX_DAY';await change('processInboxDay',s.inboxState.nextDay);}
  else if(sel==='#inbox-list button[data-inbox-open]'){state.phase='NOTIFICATION_OPEN';if(opts.noNotificationOpen)return;await change('openNotification',s.inbox[i].id);}
  else if(sel==='#inbox-list button[data-inbox-read]'){state.phase='MARK_READ';if(opts.noRead)return;await change('markNotificationRead',s.inbox[i].id);}
  else if(sel==='#logout'){state.phase='LOGOUT';await change('logout');}
  else if(sel==='#revoke'){state.phase='REVOKE';if(opts.noRevoke)return;await change('revoke');}
  else throw Error('unexpected selector '+sel);
  if(opts.repeatNavigation&&state.phase==='SEARCH')page.emit('framenavigated',frame);
  if(opts.extraDocument&&state.phase==='SEARCH'){
   const req={url:()=>state.url,method:()=> 'GET',resourceType:()=> 'document',frame:()=>frame,redirectedFrom:()=>null,postData:()=>null,allHeaders:async()=>({})};
   await routeFn({request:()=>req,fulfill:async()=>{},abort:async()=>page.emit('requestfailed')});}

 }
 page.locator=sel=>({click:async()=>click(sel),nth:i=>({click:async()=>click(sel,i)}),fill:async v=>{calls.push('fill:'+sel);if(sel==='#name')state.name=v;else if(sel==='#property-query')state.query=v;else if(sel==='#property-buffer')state.buffer=v;else throw Error('unexpected fill');},selectOption:async v=>{if(sel==='#kind'){state.kind=v;return;}assert.equal(sel,'#day');calls.push('day:'+v);state.phase='DAY';await change('chooseDay',v);}});
 page.keyboard={press:async key=>{calls.push('key:'+key);if(key==='Tab'){const s=state.modelState,a=s.areas.find(x=>x.id===s.selected);state.focus=a?.enabled===true?'pause':a?.enabled===false?'resume':null;}else if(key==='Enter'){assert(state.focus);await click('#'+state.focus);}else throw Error('unexpected key');}};
 return {variant,context:ctx,page,calls,state};
}
async function run(row=appRow,opts={},e=evidence(row)){
 const variants=A.caseSpec(row).variants;const pairs=await Promise.all(variants.map(v=>fakeBrowser(profileFor(row),v,opts[v]??opts)));
 return {pairs,result:await D.collectStatusCandidate({files,row,pairs,evidence:e})};
}
test('fixed partial plan: 12 rows, 16 contexts, 64 documents and three explicit exclusions',()=>{
 const p=D.preflight(files);assert.equal(p.planned,12);assert.equal(p.plannedContexts,16);assert.equal(p.plannedDocuments,64);assert.equal(p.fullMatrixPlanned,45);assert.equal(p.actualBrowserRuns,0);
 assert.equal(p.cases.filter(r=>r.test==='status-cross-parity').length,4);assert(p.cases.every(c=>c.status==='NOT_RUN'&&c.ordinaryCollector==='PARTIAL_CANDIDATE'&&c.notRun.length===3));assert.equal(p.release,'HOLD');
});
test('all 12 fictional status rows on real in-memory workspace with exact serialized readers',async()=>{
 for(const row of D.CASES()){
  const {pairs,result}=await run(row);assert.equal(result.status,'PARTIAL_CANDIDATE_OBSERVATION_VALIDATED',JSON.stringify(result));assert.equal(result.caseStatus,'NOT_RUN');assert.equal(result.actualBrowserRuns,null);assert.equal(result.release,'HOLD');assert.equal(result.actualStatusFaultBrowserRuns,0);assert.equal(result.statusFaultBrowserSeamQualified,false);assert.equal(result.browserAuthorized,false);assert.equal(result.publicationAuthorized,false);assert.equal(result.visualAcceptance,false);assert.equal(result.observation,undefined);
  assert.deepEqual(result.notRun,D.NOT_RUN.map(id=>({id,status:'NOT_RUN'})));assert(result.media.every(m=>m.complete));assert.equal(result.surfaces.length,pairs.length);
  for(const [i,p] of pairs.entries()){assert.equal(p.calls[0],'route');assert.equal(p.calls.at(-1),'close');assert.equal(p.calls.filter(x=>x==='nav').length,4);assert.equal(p.calls.filter(x=>x==='key:Enter').length,4);
   assert.deepEqual(result.surfaces[i],A.surfaceBinding(A.caseSpec(row),p.variant));
   const o=result.ordinary[p.variant];assert.equal(o.lifecycles.length,2);
   for(const l of o.lifecycles){assert.equal(l.active.watch.watchStatus,'Aktiv');assert.equal(l.paused.watch.watchStatus,'Pausad');assert.equal(l.renamed.watch.watchStatus,'Pausad');assert.equal(l.resumed.watch.watchStatus,'Aktiv');assert.equal(l.paused.overview.projectionCount,0);assert.equal(l.resumed.overview.projectionCount,2);assert.equal(l.focus.length,4);}
   assert.equal(o.lifecycles[0].sessions.sameAccountRelogin.selected,null);assert.equal(o.lifecycles[0].sessions.otherAccount.areaIds.length,0);
   assert.deepEqual(o.receipts.initialDays,[0,0,3]);assert.equal(o.receipts.beforePause.filter(r=>r.read).length,1);assert.deepEqual(o.receipts.beforePause,o.receipts.afterResume);assert.deepEqual(o.receipts.whilePaused,[]);assert.deepEqual(o.backfill.afterReactivation,[]);assert(o.receipts.repeatButtonDisabled&&o.backfill.repeatButtonDisabled);
  }
 }
});
test('evidence rejects missing or altered exact declarations before any mutation',async()=>{
 for(const mutate of [e=>e.ownerExecutionApproved=false,e=>e.collectorSourceRevision='bad',e=>e.collectorSha256='bad',e=>e.journeyReaderSha256='bad',e=>e.bridgeSha256='bad',e=>e.matrixSha256='bad',e=>e.contextIds=[],e=>e.extra=true,e=>e.approvalReference='']){
  const e=evidence();mutate(e);const p=await fakeBrowser(profileFor(appRow),'app');await assert.rejects(D.collectStatusCandidate({files,row:appRow,pairs:[p],evidence:e}));assert.deepEqual(p.calls,[]);
 }
});
test('wrong context variant, shared pair and dirty context rejected before mutation',async()=>{
 for(const opts of [{cookies:true},{worker:true},{extraPage:true},{frameEscape:true}]){
  const a=await fakeBrowser(profileFor(parityRow),'app'),b=await fakeBrowser(profileFor(parityRow),'web',opts);
  await assert.rejects(D.collectStatusCandidate({files,row:parityRow,pairs:[a,b],evidence:evidence(parityRow)}));assert.deepEqual(a.calls,[]);assert.deepEqual(b.calls,[]);
 }
 const a=await fakeBrowser(profileFor(parityRow),'app'),b=await fakeBrowser(profileFor(parityRow),'web');
 for(const pairs of [[a,a],[b,a],[a]])await assert.rejects(D.collectStatusCandidate({files,row:parityRow,pairs,evidence:evidence(parityRow)}));
});
async function holds(opts,stage){const {result,pairs}=await run(appRow,opts);assert.equal(result.status,'HOLD',JSON.stringify(result));assert.match(result.stage,stage);assert.equal(result.caseStatus,'NOT_RUN');assert.equal(result.browserAuthorized,false);assert.equal(pairs[0].calls.at(-1),'close');}
test('missing pause, resume, rename, feedback and stale state labels fail closed',async()=>{
 for(const [opts,stage] of [[{skipPause:true},/PAUSE/],[{skipResume:true},/RESUME/],[{skipRename:true},/RENAME/],[{badFeedback:true},/PAUSE/],[{staleAreaLabel:true},/PAUSE/],[{staleOption:true},/PAUSE/]])await holds(opts,stage);
});
test('focus target, outline, hit and restored focus independently checked',async()=>{
 for(const opts of [{smallTarget:true},{badHit:true},{noOutline:true},{badFocus:true}])await holds(opts,/PAUSE/);
});
test('wrong event projection and detail are rejected',async()=>{
 for(const opts of [{badMapId:true},{wrongHistory:true},{badDetail:true}])await holds(opts,/ACTIVE/);
});
test('property search, confirmation and read receipt failures rejected',async()=>{
 for(const opts of [{missingCandidate:true},{badParts:true},{skipConfirm:true},{noRead:true},{badInboxDate:true}])await holds(opts,/PROPERTY|RECEIPTS/);
});
test('navigation and media boundaries reject network, missing asset, missing document and unexpected events',async()=>{
 for(const opts of [{network:true},{missingResource:true},{missingNav:true},{pageError:true},{transientWorker:true},{transientFrame:true},{download:true}])await holds(opts,/INITIAL|MEDIA_SEAL/);
});
test('disposal fails closed and unused parity context closed without navigating',async()=>{
 await holds({disposeFailure:true},/DISPOSAL/);
 const {result,pairs}=await run(parityRow,{app:{skipPause:true},web:{}});assert.equal(result.status,'HOLD');assert.match(result.stage,/SURFACE_app/);assert.deepEqual(pairs[1].calls,['close']);
});
