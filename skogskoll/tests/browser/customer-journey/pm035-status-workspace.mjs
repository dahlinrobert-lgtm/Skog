// Browser-only synthetic transport adapter. Not JWT signing, real Auth or server security.
// The model is the in-process fixture authority; the release client exercises its wire contract.
import {createStatusJourney} from "./pm035-status-model.mjs";
import {createReleaseClient} from "./release-client.mjs";

const origin="https://customer.fixture.invalid";
const marker=a=>"fixture."+a+".local";
const headers={"cache-control":"private, no-store","content-type":"application/json; charset=utf-8","vary":"Authorization"};
const response=(status,body)=>new Response(JSON.stringify(body),{status,headers});
const error=(status,code)=>response(status,{status:code});
const empty=s=>({...s,feed:[],history:[],map:[],detail:null,inbox:[]});
const digest=async v=>Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",
  new TextEncoder().encode(JSON.stringify(v))))).map(b=>b.toString(16).padStart(2,"0")).join("");
const row=async(e,s)=>{
  const event_id=await digest(["browser-fixture-v1",e.eventId,s.selected]),time=s.day+"T10:00:00Z";
  const event={event_id,watch_area_id:s.selected,event_type:e.type,detected_at:time,
    source_event_at:null,source_published_at:null,snapshot_captured_at:time,
    source:"synthetic:customer-journey",product:"synthetic",layer:"synthetic"};
  const feature={type:"Feature",id:event_id,geometry:{type:"Point",coordinates:e.coordinates},
    properties:{event_id,watch_area_id:s.selected,event_type:e.type}};
  return {event,feature,label:e.label};
};
const ordered=rows=>rows.sort((a,b)=>a.event.event_id.localeCompare(b.event.event_id));

export function createStatusWorkspace({model=createStatusJourney(),wrapTransport=fn=>fn}={}) {
  let mark=0,display={status:"signed-out",account:null,view:"watch",areas:[],selected:null,day:"2026-01-03",
    feed:[],history:[],map:[],detail:null}, labels=new Map();
  async function transport(req) {
    try {
      const u=new URL(req.url);
      if(req.method!=="GET"||u.origin!==origin)return error(400,"invalid_request");
      const s=await model.state();
      if(!s.account||req.headers.get("authorization")!=="Bearer "+marker(s.account))return error(401,"unauthenticated");
      const q=u.searchParams;
      if(q.get("watch_area_id")!==s.selected||q.get("day")!==s.day||s.status==="denied")return error(404,"not_found");
      if(s.status==="unavailable")return error(503,"unavailable");
      if(!["ready","empty","baseline"].includes(s.status))return error(404,"not_found");
      const rows=ordered(await Promise.all(s.feed.map(e=>row(e,s))));
      const match=/^\/v1\/feed\/events\/([a-f0-9]{64})$/.exec(u.pathname);
      if(match){
        const selected=rows.find(x=>x.event.event_id===match[1]);
        return selected?response(200,{status:"ok",event:selected.event,feature:selected.feature}):error(404,"not_found");
      }
      const limit=Number(q.get("limit"));
      if(u.pathname!=="/v1/feed"||!Number.isInteger(limit)||limit<1||limit>100)return error(400,"invalid_request");
      // Opaque local cursor is bound to this exact synthetic release and selection.
      // No cryptographic authentication or production cursor issuance here.
      const revision=await digest([s.account,s.selected,s.day,limit,rows]);
      const cursor=q.get("cursor");let start=0;
      if(cursor!==null){
        const m=/^([a-f0-9]{64}):([1-9][0-9]*)$/.exec(cursor);
        if(!m)return error(400,"invalid_cursor");
        if(m[1]!==revision)return error(409,"stale_cursor");
        start=Number(m[2]);if(!Number.isSafeInteger(start)||start>=rows.length||start%limit!==0)return error(400,"invalid_cursor");
      }
      const page=rows.slice(start,start+limit),feed=page.map(x=>x.event),end=start+page.length;
      return response(200,{status:"ok",day:s.day,feed,history:feed,
        map:{type:"FeatureCollection",features:page.map(x=>x.feature)},
        next_cursor:end<rows.length?revision+":"+end:null});
    } catch {return error(503,"unavailable");}
  }
  const client=createReleaseClient({transport:wrapTransport(transport)});
  const copy=()=>structuredClone(display);
  const local=(event,feature)=>({eventId:event.event_id,type:event.event_type,day:event.detected_at.slice(0,10),
    label:labels.get(event.event_id)??"Syntetisk händelse",coordinates:feature.geometry.coordinates});
  function project(s,r) {
    if(r.status!=="ok")return {...empty(s),status:r.status==="not_found"||r.status==="unauthenticated"?"denied":"unavailable"};
    if(r.feed.some(e=>!labels.has(e.event_id)))return {...empty(s),status:"unavailable"};
    const items=r.feed.map((e,i)=>local(e,r.map.features[i]));
    return {...empty(s),inbox:s.inbox??[],status:s.status==="baseline"?"baseline":items.length?"ready":"empty",feed:items,
      history:items.map(x=>({...x})),map:items.map(x=>({...x})),
      detail:r.detail?local(r.detail.event,r.detail.feature):null};
  }
  async function refresh(fn,reset=false){
    const epoch=++mark;client.logout();labels=new Map();display=reset?
      {status:"loading",account:null,view:"watch",day:"2026-01-03",areas:[],selected:null,feed:[],history:[],map:[],detail:null,inbox:[],propertySearch:null,propertyPreview:null,inboxState:null,statusFeedback:null,sessionRevision:null}:
      {...empty(display),status:"loading",statusFeedback:null};
    try{
      const s=await fn();if(epoch!==mark)return {status:"superseded"};
      display=empty(s);
      if(s.view==="inbox"){display={...display,inbox:s.inbox??[]};return copy();}
      if(!s.account||!s.selected||!["ready","empty","baseline","denied","unavailable"].includes(s.status))return copy();
      const names=await Promise.all(s.feed.map(e=>row(e,s)));
      if(epoch!==mark)return {status:"superseded"};
      labels=new Map(names.map(x=>[x.event.event_id,x.label]));
      client.session(marker(s.account));
      const r=await client.open({watch_area_id:s.selected,day:s.day,limit:1});
      if(epoch!==mark)return {status:"superseded"};
      display=project(s,r);return copy();
    }catch{if(epoch!==mark)return {status:"superseded"};display={...empty(display),status:"unavailable",statusFeedback:"action-failed"};return copy();}
  }
  async function detail(event){
    const epoch=++mark,s=display;display={...empty(s),status:"loading"};
    if(s.status!=="ready"){client.logout();display=empty(s);return copy();}
    const r=await client.detail(event);
    if(epoch!==mark)return {status:"superseded"};
    display=project(s,r);return copy();
  }
  async function openNotification(id){
    const pending=refresh(()=>model.selectNotification(id)),epoch=mark;
    const s=await pending;if(epoch!==mark||s.status==="superseded")return {status:"superseded"};
    if(s.status!=="ready"||!s.notificationTarget)return s;
    const event=await digest(["browser-fixture-v1",s.notificationTarget,s.selected]);
    if(epoch!==mark)return {status:"superseded"};
    return detail(event);
  }
  const scope={state:()=>refresh(()=>model.state()),snapshot:copy,openDetail:detail,openNotification,
    login:(key)=>refresh(()=>model.login(key),true),logout:()=>refresh(()=>model.logout(),true),
    setEnabled:(id,expected,next,revision=display.sessionRevision)=>refresh(()=>model.setEnabled(id,expected,next,revision))};
  for(const name of ["navigate","chooseDay","addArea","select","rename","refreshAreas","remove","revoke","searchProperty","previewProperty","confirmProperty","processInboxDay","markNotificationRead"])
    scope[name]=(...args)=>refresh(()=>model[name](...args));
  return Object.freeze(scope);
}
