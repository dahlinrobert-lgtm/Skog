import {days} from "./pm035-status-model.mjs";
import {createStatusWorkspace} from "./pm035-status-workspace.mjs";
const model=createStatusWorkspace(),el=id=>document.getElementById(id);
let current=null,busy=false,epoch=0;
const status={baseline:"Tyst första baslinje – inga händelser",unavailable:"Snapshot inte verifierad – inga resultat visas",denied:"Åtkomst nekad",paused:"Bevakningen är pausad – inga händelser visas","status-unknown":"Bevakningsstatus okänd – uppdatera bevakningarna",empty:"Inga matchande syntetiska händelser",ready:"Syntetiska händelser",loading:"Kontrollerar kundens resultat…","choose-area":"Välj en bevakning"};
const title={overview:"Min översikt",map:"Karta",history:"Historik",feed:"Förändringsflöde"};
const areaState=a=>a.enabled===true?"Aktiv":a.enabled===false?"Pausad":"Status okänd";
const statusFeedback={changed:"Bevakningsstatus bekräftad.",refreshed:"Bevakningarna har lästs om.",unknown:"Status kunde inte bekräftas. Uppdatera bevakningarna.","action-failed":"Teståtgärden kunde inte genomföras. Uppdatera bevakningarna."};
const text=(tag,value)=>{const node=document.createElement(tag);node.textContent=value;return node;};
function action(label,fn){const b=text("button",label);b.type="button";b.addEventListener("click",()=>run(fn));return b;}
function eventList(target,items){
  target.replaceChildren(...items.map(event=>{
    const li=document.createElement("li"),b=action("",()=>model.openDetail(event.eventId));
    const label=text("span",event.label);label.setAttribute("class","pm035-event-label");
    const kind=text("span",event.type==="first_seen"?"Först registrerad i testjämförelsen":event.type==="changed"?"Ändrad i testjämförelsen":"Okänd händelsetyp i testunderlaget");kind.setAttribute("class","pm035-event-kind");
    const day=text("span","Testsnapshot (UTC): "+event.day);day.setAttribute("class","pm035-event-day");
    b.append(label,kind,day);
    li.dataset.eventId=event.eventId;b.dataset.eventId=event.eventId;li.append(b);return li;
  }));
}
function propertyRender(s){
  const search=s.propertySearch,preview=s.propertyPreview;
  el("property-status").textContent=search?.status==="ok"?(search.candidates.length?search.candidates.length+" syntetiska kandidater":"Inga träffar i den kompletta testkatalogen"):search?.status==="invalid"?"Ange en testbeteckning eller testkommun":search?.status==="denied"?"Åtkomst nekad":search?.status==="invalid_confirmation"?"Bekräftelsen stämmer inte – sök igen":"";
  el("property-candidates").replaceChildren(...(search?.candidates??[]).map(c=>{const li=document.createElement("li");const b=action(c.municipality+" · "+c.designation+" · "+c.partCount+" delområden",()=>model.previewProperty(c.id,el("property-buffer").value===""?NaN:Number(el("property-buffer").value)));b.dataset.propertyId=c.id;li.append(b);return li;}));
  el("property-preview").hidden=!preview;
  el("property-preview").replaceChildren(...(preview?[text("strong",preview.municipality+" · "+preview.designation),text("p",preview.partCount+" ursprungliga delområden · "+preview.bufferM+" m testbuffert"),text("p","Originalgeometrin bevaras. Närhet är separat från inom/gränspunkt.")]:[]));
  el("property-confirm").disabled=busy||s.statusFeedback==="unknown"||!preview||el("property-query").value.trim().toUpperCase().replace(/ +/g," ")!==search?.query||el("property-buffer").value===""||Number(el("property-buffer").value)!==preview.bufferM;
}
function inboxRender(s){
  el("inbox-panel").hidden=s.view!=="inbox";
  const state=s.inboxState,items=s.inbox??[];
  el("inbox-next").disabled=busy||["unavailable","status-unknown","denied"].includes(s.status)||!state?.nextDay;
  el("inbox-next").textContent=state?.nextDay?"Bearbeta "+state.nextDay:"Inga fler testdagar";
  const messages={idle:"Inga testdagar bearbetade",partial:"Partiell testdag – inga nya aviseringar",complete:"Komplett testdag – inga nya aviseringar",new:"Nya testaviseringar",already_processed:"Testdagen redan bearbetad",invalid:"Testdag måste bearbetas i ordning",denied:"Åtkomst nekad"};
  el("inbox-status").textContent=s.status==="loading"?"Kontrollerar testaviseringar…":["unavailable","status-unknown"].includes(s.status)?"Kunde inte verifiera testaviseringar":(messages[state?.status]??"")+(state?.status==="denied"?"":" · "+items.filter(x=>!x.read).length+" olästa");
  el("inbox-list").replaceChildren(...items.map(r=>{const li=document.createElement("li"),name=s.areas.find(x=>x.id===r.areaId)?.name??"Testbevakning";
    const open=action(r.label+" · "+name+" · "+r.day,()=>model.openNotification(r.id));open.dataset.inboxOpen="true";
    const read=action(r.read?"Läst":"Markera läst",()=>model.markNotificationRead(r.id));read.disabled=r.read||busy;read.dataset.inboxRead="true";
    li.append(open,read);return li;
  }));
}
function render(s){
  current=s;propertyRender(s);inboxRender(s);el("login").hidden=Boolean(s.account);el("workspace").hidden=!s.account;
  el("account").textContent=s.account?"Testkonto "+s.account:"";
  el("watch").hidden=s.view!=="watch";el("results").hidden=s.view==="watch"||s.view==="inbox";
  for(const b of document.querySelectorAll("[data-view]")){if(b.dataset.view===s.view)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current");}
  el("areas").replaceChildren(...s.areas.map(a=>{
    const item=document.createElement("li"),b=action(a.name+(a.property?" · "+a.property.bufferM+" m testbuffert":"")+" · "+areaState(a),()=>model.select(a.id));
    b.setAttribute("aria-pressed",String(s.selected===a.id));item.append(b);return item;
  }));
  const options=[new Option("Välj bevakning","")];options[0].disabled=true;
  for(const a of s.areas)options.push(new Option(a.name+" · "+areaState(a),a.id));
  el("active-area").replaceChildren(...options);el("active-area").value=s.selected??"";
  el("day").value=s.day;el("status").textContent=status[s.status]??"Inte inloggad";el("status").dataset.status=s.status;
  el("view-title").textContent=title[s.view]??"";
  const overview=s.view==="overview",map=overview||s.view==="map";
  el("map-panel").hidden=!map;el("event-panel").hidden=s.view==="map";el("history-panel").hidden=!overview;
  el("event-heading").textContent=s.view==="history"?"Historik":"Förändringsflöde";
  eventList(el("events"),s.view==="history"?s.history:overview||s.view==="feed"?s.feed:[]);
  eventList(el("history-list"),overview?s.history:[]);
  el("map-grid").replaceChildren(...(map?s.map:[]).map(event=>{
    const b=action("● "+event.label,()=>model.openDetail(event.eventId));b.dataset.eventId=event.eventId;return b;
  }));
  el("detail").hidden=!s.detail;el("detail").replaceChildren(...(s.detail?[text("strong",s.detail.label),text("p",s.detail.eventId+" · "+s.detail.day),text("p","Syntetisk punkt: "+s.detail.coordinates.join(", "))]:[]));
  const selected=s.areas.find(a=>a.id===s.selected);
  const known=selected&&typeof selected.enabled==="boolean";
  const paused=el("pause"),resume=el("resume");
  paused.hidden=!known||selected.enabled!==true;resume.hidden=!known||selected.enabled!==false;
  for(const [button,label] of [[paused,"Pausa bevakning"],[resume,"Återaktivera bevakning"]]){
    button.disabled=busy||button.hidden||s.status==="denied";
    button.setAttribute("aria-label",selected?label+": "+selected.name:label);
  }
  el("watch-status").textContent=selected?areaState(selected):"Välj en bevakning";
  el("watch-status").dataset.areaState=selected?(selected.enabled===true?"active":selected.enabled===false?"paused":"unknown"):"none";
  el("watch-search-route").disabled=busy||!s.account||s.status==="denied";
  el("watch-feedback").textContent=statusFeedback[s.statusFeedback]??"";
  el("refresh-areas").disabled=busy||!s.account;
  el("add").disabled=busy||s.statusFeedback==="unknown";
  for(const id of ["rename","remove"])el(id).disabled=!s.selected||busy||s.statusFeedback==="unknown";
}
async function run(fn,interrupt=false,restoreStatusFocus=false){
  if(busy&&!interrupt)return;
  const g=++epoch,focus=restoreStatusFocus?document.activeElement:null;busy=true;el("error").textContent="";
  if(current)render(interrupt?{...current,account:null,areas:[],selected:null,propertySearch:null,propertyPreview:null,inboxState:null,statusFeedback:null,sessionRevision:null,status:"loading",feed:[],history:[],map:[],detail:null,inbox:[]}
    :{...current,status:"loading",feed:[],history:[],map:[],detail:null,inbox:[]});
  try{const result=await fn();if(g===epoch&&result.status!=="superseded")render(result);}
  catch{if(g===epoch){render({...current,status:"unavailable",feed:[],history:[],map:[],detail:null,inbox:[]});el("error").textContent="Teståtgärden kunde inte genomföras.";}}
  finally{if(g===epoch){
    busy=false;if(current)render(current);
    if(focus&&current?.account&&(document.activeElement===focus||document.activeElement===document.body)){
      const target=[el("pause"),el("resume"),el("refresh-areas")].find(b=>!b.hidden&&!b.disabled);
      if(target)target.focus();
    }
  }}
}
for(const day of days){const option=text("option",day);option.value=day;el("day").append(option);}
el("login-a").onclick=()=>run(()=>model.login("A"));el("login-b").onclick=()=>run(()=>model.login("B"));el("logout").onclick=()=>run(()=>model.logout(),true);
for(const b of document.querySelectorAll("[data-view]"))b.onclick=()=>run(()=>model.navigate(b.dataset.view));
el("watch-search-route").onclick=async()=>{
  if(busy||!current?.account||current.status==="denied"||!["map","overview"].includes(current.view))return;
  const account=current.account,expected=epoch+1,trigger=el("watch-search-route");
  await run(()=>model.navigate("watch"));
  if(epoch===expected&&current?.account===account&&current.view==="watch"&&current.status!=="denied"&&!el("watch").hidden&&
    (document.activeElement===trigger||document.activeElement===document.body))el("property-query").focus();
};
el("active-area").onchange=()=>{const value=el("active-area").value;run(()=>model.select(value));};
el("day").onchange=()=>{const value=el("day").value;run(()=>model.chooseDay(value));};
el("add").onclick=()=>run(()=>model.addArea(el("name").value,el("kind").value));
el("rename").onclick=()=>run(()=>model.rename(current.selected,el("name").value));
function changeStatus(expected,next){
  const id=current?.selected,area=current?.areas.find(a=>a.id===id);
  if(!id||area?.enabled!==expected)return;
  const revision=current.sessionRevision;
  return run(()=>model.setEnabled(id,expected,next,revision),false,true);
}
el("pause").onclick=()=>changeStatus(true,false);el("resume").onclick=()=>changeStatus(false,true);
el("refresh-areas").onclick=()=>run(()=>model.refreshAreas(),false,true);
el("remove").onclick=()=>run(()=>model.remove(current.selected));
el("property-search").onclick=()=>{const q=el("property-query").value;run(()=>model.searchProperty(q));};
el("property-buffer").oninput=()=>{if(current)propertyRender(current);};
el("property-query").oninput=()=>{if(current)propertyRender(current);};
el("property-confirm").onclick=()=>{const id=current.propertyPreview?.id,b=Number(el("property-buffer").value);run(()=>model.confirmProperty(id,b));};
el("inbox-next").onclick=()=>{const next=current.inboxState?.nextDay;if(next)run(()=>model.processInboxDay(next));};
el("revoke").onclick=()=>run(()=>model.revoke());
await run(()=>model.state());
