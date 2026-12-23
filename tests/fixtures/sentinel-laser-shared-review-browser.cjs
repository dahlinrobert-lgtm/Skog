'use strict';
// Manual, inert-by-default browser acceptance candidate. No install, download,
// server, provider request, real customer data or release. A separate disposable
// offline runtime and verified executable provenance must be approved first.
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const HTML_SHA='a54aba9b2ee2a45a82d255cbc1e81ee739fc5c1b08b8833e7055d832016ef2be';
const MAX_BROWSER_BYTES=512*1024*1024;
const hash=x=>crypto.createHash('sha256').update(x).digest('hex');
const hex=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x);
function parse(args){
  if(args.length===1&&['--check','--self-test'].includes(args[0]))return {mode:args[0]};
  if(args.length!==8||args[0]!=='--run'||args[1]!=='--confirm-disposable-offline'||
      args[2]!=='--executable'||args[4]!=='--sha256'||args[6]!=='--expected-version'||
      !path.isAbsolute(args[3])||!hex(args[5])||!/^\d+\.\d+\.\d+\.\d+$/.test(args[7]))return null;
  return {mode:'--run',executable:args[3],sha256:args[5],version:args[7]};
}
function fixture(){
  const raw=fs.readFileSync(path.join(__dirname,'sentinel-laser-shared-review-presentation.html'),'utf8').replace(/\r\n/g,'\n');
  if(hash(raw)!==HTML_SHA||!raw.includes("connect-src 'none'")||
      /<(?:img|iframe|link|object|embed)\b|\b(?:src|href|action)\s*=|@import|\bfetch\s*\(|\bXMLHttpRequest\b/i.test(raw))throw Error('fixture rejected');
  const matches=[...raw.matchAll(/<script type="application\/json" id="fixture-data">([\s\S]*?)<\/script>/g)];
  if(matches.length!==1)throw Error('fixture rejected');
  const report=JSON.parse(matches[0][1]),page=report.synthetic_shared_review;
  if(report.decision!=='HOLD'||report.customer_release_authorized!==false||
     report.customer_feed_payload!==null||report.customer_map_payload!==null||page.observation_count!==3)throw Error('fixture rejected');
  return {html:raw,report,refs:page.map_review_items.map(x=>x.preview_ref)};
}
function output(reason,extras={}){
  return {decision:'HOLD',reason,fixture_sha256:HTML_SHA,actual_browser_accepted:false,
    actual_screen_reader_verified:false,actual_network_isolation_verified:false,customer_release_authorized:false,
    browser_installation_attempted:false,provider_calls:0,...extras};
}
function loadBrowser(){
  try{return require('playwright').chromium;}catch{return null;}
}
function candidateExists(chromium){
  if(!chromium)return false;
  try{return fs.statSync(chromium.executablePath()).isFile();}catch{return false;}
}
function verifyBinary(executable,expectedSha){
  // Read only a specifically approved bounded regular executable file. No
  // search, symlink following or arbitrary executable command construction.
  const info=fs.lstatSync(executable);
  if(!info.isFile()||info.isSymbolicLink()||info.size<1||info.size>MAX_BROWSER_BYTES||
     (process.platform!=="win32"&&(info.mode&0o111)===0)||
     (process.platform==="win32"&&path.extname(executable).toLowerCase()!==".exe"))return false;
  const fd=fs.openSync(executable,'r');
  try{
    const before=fs.fstatSync(fd);
    if(before.size!==info.size||before.ino!==info.ino||before.dev!==info.dev)return false;
    const digest=crypto.createHash('sha256'),buf=Buffer.alloc(1024*1024);
    let offset=0;
    while(offset<before.size){
      const n=fs.readSync(fd,buf,0,Math.min(buf.length,before.size-offset),offset);
      if(!n)return false;
      offset+=n;digest.update(buf.subarray(0,n));
    }
    const after=fs.fstatSync(fd);
    return after.size===before.size&&after.mtimeMs===before.mtimeMs&&digest.digest('hex')===expectedSha;
  }finally{fs.closeSync(fd);}
}
async function refs(page,selector){
  return page.locator(selector+' > button').evaluateAll(nodes=>nodes.map(n=>n.dataset.ref));
}
async function parity(page,expected){
  assert.deepEqual(await refs(page,'#map-items'),expected);
  assert.deepEqual(await refs(page,'#timeline-items'),expected);
  assert.match(await page.locator('#status').innerText(),new RegExp('^'+expected.length+' av 3'));
}
async function layout(page,stacked){
  const m=await page.evaluate(()=>{
    const map=document.querySelector('[aria-labelledby="map-title"]').getBoundingClientRect();
    const time=document.querySelector('[aria-labelledby="timeline-title"]').getBoundingClientRect();
    const controls=[...document.querySelectorAll('fieldset label,.items button')].map(e=>e.getBoundingClientRect().height);
    return {viewport:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,
      mapX:map.x,mapRight:map.right,mapBottom:map.bottom,timeX:time.x,timeY:time.y,
      controls};
  });
  assert(m.viewport>0&&m.scroll<=m.viewport+1);
  assert(m.controls.length>=3&&m.controls.every(n=>n>=44));
  if(stacked){assert(Math.abs(m.mapX-m.timeX)<=1);assert(m.timeY>=m.mapBottom);}
  else assert(m.timeX>=m.mapRight);
}
async function exercise(browser,data,profile){
  // Browser page-context offline controls are NOT proof of host no-egress.
  const ctx=await browser.newContext({viewport:{width:profile.width,height:profile.height},
    isMobile:profile.mobile,hasTouch:profile.mobile,deviceScaleFactor:1,offline:true,
    serviceWorkers:'block',acceptDownloads:false,permissions:[]});
  let attempts=0,errors=0;
  try{
    await ctx.route('**/*',async route=>{attempts++;await route.abort();});
    const page=await ctx.newPage();
    page.setDefaultTimeout(5000);
    page.on('pageerror',()=>errors++);
    await page.setContent(data.html,{waitUntil:'domcontentloaded',timeout:10000});
    assert.equal(await page.getByRole('heading',{name:'Skogens förändringar'}).count(),1);
    assert.equal(await page.getByRole('status').count(),1);
    const clear=page.getByRole('checkbox',{name:'Kalavverkningskandidater'});
    const thin=page.getByRole('checkbox',{name:'Gallringskandidater'});
    const unknown=page.getByRole('checkbox',{name:'Obestämda observationer'});
    assert(await clear.isChecked()&&await thin.isChecked()&&await unknown.isChecked());
    await parity(page,data.refs);await layout(page,profile.mobile);
    if(profile.mobile){await clear.tap();}
    else{
      await page.keyboard.press('Tab');assert(await clear.evaluate(e=>document.activeElement===e));
      assert(await clear.evaluate(e=>e.matches(':focus-visible')));
      await page.keyboard.press('Space');
    }
    await parity(page,data.refs.slice(1));
    if(profile.mobile){await clear.tap();}else await page.keyboard.press('Space');
    await parity(page,data.refs);
    const mapThin=page.locator('#map-items > button').nth(1),timelineThin=page.locator('#timeline-items > button').nth(1);
    if(profile.mobile)await mapThin.tap();else{await mapThin.focus();await page.keyboard.press('Enter');}
    assert.equal(await mapThin.getAttribute('aria-pressed'),'true');
    assert.equal(await timelineThin.getAttribute('aria-pressed'),'true');
    assert(await mapThin.evaluate(e=>document.activeElement===e));
    assert.match(await page.locator('#detail-text').innerText(),/Gallringskandidat.*inget åtgärdsdatum/);
    const timelineUnknown=page.locator('#timeline-items > button').nth(2);
    if(profile.mobile)await timelineUnknown.tap();else{await timelineUnknown.focus();await page.keyboard.press('Space');}
    assert.equal(await page.locator('#map-items > button').nth(2).getAttribute('aria-pressed'),'true');
    assert(await timelineUnknown.evaluate(e=>document.activeElement===e));
    assert.match(await page.locator('#detail-text').innerText(),/Orsak obestämd/);
    await unknown.uncheck();await parity(page,data.refs.slice(0,2));
    assert.match(await page.locator('#detail-text').innerText(),/Välj en observation/);
    await thin.uncheck();await parity(page,data.refs.slice(0,1));
    await clear.uncheck();await parity(page,[]);
    assert(await page.locator('#map-empty').isVisible()&&await page.locator('#timeline-empty').isVisible());
    await clear.check();await thin.check();await unknown.check();await parity(page,data.refs);
    // Root-text scaling rehearsal, not a claim about native browser zoom.
    await page.evaluate(()=>{document.documentElement.style.fontSize='200%';});
    await layout(page,profile.mobile);
    assert(await page.getByRole('heading',{name:'Skogens förändringar'}).isVisible());
    await page.evaluate(()=>{document.documentElement.style.fontSize='';});
    const bad=structuredClone(data.report);bad.customer_release_authorized=true;
    const altered=data.html.replace(/(<script type="application\/json" id="fixture-data">)[\s\S]*?(<\/script>)/,
      (_,a,b)=>a+JSON.stringify(bad)+b);
    await page.setContent(altered,{waitUntil:'domcontentloaded',timeout:10000});
    assert.equal(await page.locator('#map-items > button').count(),0);
    assert.equal(await page.locator('#timeline-items > button').count(),0);
    assert(await clear.isDisabled());
    assert.match(await page.locator('#status').innerText(),/kunde inte verifieras/);
    assert.equal(attempts,0);assert.equal(errors,0);
    return {profile:profile.name,passed:true,page_request_attempts:attempts,
      root_text_scaling_rehearsed:true,keyboard_rehearsed:!profile.mobile,accessible_role_queries:true};
  }finally{await ctx.close();}
}
function selfTest(){
  const valid=['--run','--confirm-disposable-offline','--executable',path.resolve('fixture-browser'),'--sha256','a'.repeat(64),'--expected-version','1.2.3.4'];
  assert.equal(parse(valid).mode,'--run');
  for(const a of [[],['--run'],['--check','--run'],valid.slice(0,-1),
      valid.map((x,i)=>i===1?'--confirm-online':x),valid.map((x,i)=>i===3?'relative':x),
      valid.map((x,i)=>i===5?'wrong':x),valid.map((x,i)=>i===7?'latest':x)])assert.equal(parse(a),null);
  assert.equal(parse(['--self-test']).mode,'--self-test');
  assert.equal(parse(['--check']).mode,'--check');
  assert.equal(fixture().refs.length,3);
  assert.equal(verifyBinary(__filename,'0'.repeat(64)),false);
  assert.equal(output('test').customer_release_authorized,false);
}
async function main(){
  const opts=parse(process.argv.slice(2));
  if(!opts){console.log(JSON.stringify(output('fixture_explicit_mode_required')));return 2;}
  let data;
  try{data=fixture();}catch{console.log(JSON.stringify(output('fixture_bytes_rejected')));return 2;}
  if(opts.mode==='--self-test'){selfTest();console.log(JSON.stringify(output('fixture_preflight_self_test_passed')));return 0;}
  const chromium=loadBrowser();
  if(opts.mode==='--check'){
    console.log(JSON.stringify(output('fixture_browser_execution_held',{playwright_available:!!chromium,
      default_browser_file_present:candidateExists(chromium)})));return 2;
  }
  if(!chromium){console.log(JSON.stringify(output('fixture_playwright_unavailable')));return 2;}
  try{if(!verifyBinary(opts.executable,opts.sha256)){console.log(JSON.stringify(output('fixture_browser_bytes_rejected')));return 2;}}
  catch{console.log(JSON.stringify(output('fixture_browser_bytes_rejected')));return 2;}
  let browser,version,results=[];
  try{
    // Do not disable Chromium sandbox. Approved external process/egress
    // supervision remains a prerequisite; these settings are not that proof.
    browser=await chromium.launch({executablePath:opts.executable,headless:true,chromiumSandbox:true,
      timeout:15000,args:['--disable-background-networking','--no-first-run']});
    version=browser.version();
    if(version!==opts.version)throw Error('version mismatch');
    for(const p of [{name:'desktop_1280',width:1280,height:800,mobile:false},
      {name:'mobile_390',width:390,height:844,mobile:true},{name:'mobile_360',width:360,height:800,mobile:true}]){
      results.push(await exercise(browser,data,p));
    }
    await browser.close();browser=null;
    console.log(JSON.stringify(output('fixture_browser_checks_observed',{browser_version:version,
      executable_sha256:opts.sha256,synthetic_browser_checks_passed:true,profiles:results})));
    return 0;
  }catch{
    if(browser){try{await browser.close();}catch{/* external supervisor required */}}
    console.log(JSON.stringify(output('fixture_browser_checks_held',{completed_profiles:results.length})));return 2;
  }
}
main().then(code=>{process.exitCode=code;}).catch(()=>{console.log(JSON.stringify(output('fixture_runner_rejected')));process.exitCode=2;});
