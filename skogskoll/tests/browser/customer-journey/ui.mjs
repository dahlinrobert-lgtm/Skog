import {createJourney,days} from "./model.mjs";
const model=createJourney(),el=id=>document.getElementById(id);
let current=null,busy=false;
const status={baseline:"Tyst första baslinje – inga händelser",unavailable:"Snapshot inte verifierad – inga resultat visas",denied:"Åtkomst nekad",empty:"Inga matchande syntetiska händelser",ready:"Syntetiska händelser", "choose-area":"Välj en bevakning"};
const title={map:"Karta",history:"Historik",feed:"Förändringsflöde"};
const text=(tag,value)=>{const node=document.createElement(tag);node.textContent=value;return node;};
function action(label,fn){const b=text("button",label);b.type="button";b.addEventListener("click",()=>run(fn));return b;}
function render(s){
  current=s;el("login").hidden=Boolean(s.account);el("workspace").hidden=!s.account;
  el("account").textContent=s.account?"Testkonto "+s.account:"";
  el("watch").hidden=s.view!=="watch";el("results").hidden=s.view==="watch";
  for(const b of document.querySelectorAll("[data-view]")){if(b.dataset.view===s.view)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current");}
  el("areas").replaceChildren(...s.areas.map(a=>{
    const item=document.createElement("li");const b=action(a.name+(a.enabled===false?" (inaktiv)":""),()=>model.select(a.id));
    b.setAttribute("aria-pressed",String(s.selected===a.id));item.append(b);return item;
  }));
  el("day").value=s.day;el("status").textContent=status[s.status]??"Inte inloggad";
  el("view-title").textContent=title[s.view]??"";
  el("map-panel").hidden=s.view!=="map";
  const list=s.view==="history"?s.history:s.view==="feed"?s.feed:[];
  el("events").replaceChildren(...list.map(event=>{
    const li=document.createElement("li");li.append(action(event.label+" · "+event.type,()=>model.openDetail(event.eventId)));li.dataset.eventId=event.eventId;return li;
  }));
  el("map-grid").replaceChildren(...(s.view==="map"?s.map:[]).map(event=>{
    const b=action("● "+event.label,()=>model.openDetail(event.eventId));b.dataset.eventId=event.eventId;return b;
  }));
  el("detail").hidden=!s.detail;el("detail").replaceChildren(...(s.detail?[text("strong",s.detail.label),text("p",s.detail.eventId+" · "+s.detail.day)]:[]));
  for(const id of ["rename","disable","remove"])el(id).disabled=!s.selected||busy;
}
async function run(fn){
  if(busy)return;busy=true;el("error").textContent="";
  try{render(await fn());}catch{render(await model.state());el("error").textContent="Teståtgärden kunde inte genomföras.";}
  finally{busy=false;if(current)render(current);}
}
for(const day of days){const option=text("option",day);option.value=day;el("day").append(option);}
el("login-a").onclick=()=>run(()=>model.login("A"));el("login-b").onclick=()=>run(()=>model.login("B"));
el("logout").onclick=()=>run(()=>model.logout());
for(const b of document.querySelectorAll("[data-view]"))b.onclick=()=>run(()=>model.navigate(b.dataset.view));
el("day").onchange=()=>run(()=>model.chooseDay(el("day").value));
el("add").onclick=()=>run(()=>model.addArea(el("name").value,el("kind").value));
el("rename").onclick=()=>run(()=>model.rename(current.selected,el("name").value));
el("disable").onclick=()=>run(()=>model.disable(current.selected));
el("remove").onclick=()=>run(()=>model.remove(current.selected));
el("revoke").onclick=()=>run(()=>model.revoke());
await run(()=>model.state());
