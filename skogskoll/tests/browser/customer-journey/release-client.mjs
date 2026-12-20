// Synthetic in-process transport only. No fetch, storage, actual Auth or payment.
const origin="https://customer.fixture.invalid";
const sha=v=>typeof v==="string" && /^[a-f0-9]{64}$/.test(v);
const id=v=>typeof v==="string" && /^[A-Za-z0-9:_-]{1,128}$/.test(v);
const day=v=>typeof v==="string" && /^\d{4}-\d{2}-\d{2}$/.test(v) &&
  Number.isFinite(Date.parse(v)) && new Date(v).toISOString().slice(0,10)===v;
const exact=(v,keys)=>v!==null && typeof v==="object" && !Array.isArray(v) &&
  Object.getPrototypeOf(v)===Object.prototype &&
  JSON.stringify(Object.keys(v).sort())===JSON.stringify([...keys].sort());
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const need=v=>{if(!v) throw Error("unverified release");};
const time=v=>typeof v==="string" && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(v) &&
  Number.isFinite(Date.parse(v)) && new Date(v).toISOString()===v.replace("Z",".000Z");
const pos=p=>Array.isArray(p) && p.length===2 && p.every(Number.isFinite) &&
  Math.abs(p[0])<180 && Math.abs(p[1])<80;
function geometry(g) {
  if(!exact(g,["type","coordinates"])) return false;
  if(g.type==="Point") return pos(g.coordinates);
  const r=g.coordinates?.[0];
  return g.type==="Polygon" && Array.isArray(g.coordinates) && g.coordinates.length===1 &&
    Array.isArray(r) && r.length===5 && r.every(pos) && same(r[0],r[4]);
}
function row(e,f,q) {
  need(exact(e,["event_id","watch_area_id","event_type","detected_at","source_event_at",
    "source_published_at","snapshot_captured_at","source","product","layer"]) &&
    sha(e.event_id) && e.watch_area_id===q.watch_area_id && time(e.detected_at) &&
    e.detected_at.slice(0,10)===q.day &&
    ["source_event_at","source_published_at","snapshot_captured_at"].every(k=>e[k]===null || time(e[k])) &&
    ["event_type","source","product","layer"].every(k=>typeof e[k]==="string" && e[k].length>0 && e[k].length<=2048) &&
    e.source.startsWith("synthetic:"));
  need(exact(f,["type","id","geometry","properties"]) && f.type==="Feature" &&
    f.id===e.event_id && geometry(f.geometry) && exact(f.properties,["event_id","watch_area_id","event_type"]) &&
    f.properties.event_id===e.event_id && f.properties.watch_area_id===q.watch_area_id &&
    f.properties.event_type===e.event_type);
}
const errorStatus=new Map([[400,["invalid_request","invalid_cursor"]],[401,["unauthenticated"]],
  [404,["not_found"]],[409,["stale_cursor"]],[503,["unavailable"]]]);
export function createReleaseClient({transport}) {
  need(typeof transport==="function");
  let generation=0,token=null,selection=null,state={status:"signed_out"};
  const snapshot=()=>structuredClone(state);
  function reset(status){generation++;selection=null;state={status};return snapshot();}
  function session(value) {
    token=typeof value==="string" && value.length<=2048 && /^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(value)?value:null;
    return reset(token?"idle":"signed_out");
  }
  async function request(q,auth,event,cursor) {
    const params=new URLSearchParams({watch_area_id:q.watch_area_id,day:q.day});
    if(!event){params.set("limit",String(q.limit));if(cursor!==null)params.set("cursor",cursor);}
    const url=origin+"/v1/feed"+(event?"/events/"+event:"")+"?"+params;
    const r=await transport(new Request(url,{headers:{authorization:"Bearer "+auth}}));
    need(r instanceof Response && r.headers.get("cache-control")==="private, no-store" &&
      r.headers.get("vary")==="Authorization" && r.headers.get("content-type")==="application/json; charset=utf-8");
    const raw=await r.text();need(raw.length<=2_000_000);
    const body=JSON.parse(raw);
    if(r.status!==200) {
      need(exact(body,["status"]) && errorStatus.get(r.status)?.includes(body.status));
      return body;
    }
    need(body?.status==="ok");return body;
  }
  function finishError(mark,status){if(mark!==generation)return {status:"superseded"};return reset(status); }
  async function open(q) {
    const mark=++generation,auth=token;selection=null;state={status:"loading"};
    if(!auth)return finishError(mark,"signed_out");
    if(!exact(q,["watch_area_id","day","limit"]) || !id(q.watch_area_id) || !day(q.day) ||
      !Number.isInteger(q.limit) || q.limit<1 || q.limit>100)return finishError(mark,"invalid_request");
    q=structuredClone(q);
    const feed=[],history=[],features=[],ids=new Set(),cursors=new Set();let cursor=null;
    try {
      // Collect privately and publish only a complete bounded sequence. Server owns
      // cursor authentication/revision/expiry. No client-side cursor decoding.
      for(let page=0;page<20;page++){
        const b=await request(q,auth,null,cursor);
        if(mark!==generation)return {status:"superseded"};
        if(b.status!=="ok")return finishError(mark,b.status);
        need(exact(b,["status","day","feed","history","map","next_cursor"]) && b.day===q.day &&
          Array.isArray(b.feed) && b.feed.length<=q.limit && Array.isArray(b.history) &&
          same(b.feed,b.history) && exact(b.map,["type","features"]) && b.map.type==="FeatureCollection" &&
          Array.isArray(b.map.features) && b.map.features.length===b.feed.length);
        for(let i=0;i<b.feed.length;i++){
          const e=b.feed[i],f=b.map.features[i];row(e,f,q);
          need(!ids.has(e.event_id));ids.add(e.event_id);
          feed.push(e);history.push(b.history[i]);features.push(f);
        }
        cursor=b.next_cursor;
        if(cursor===null){
          selection=q;state={status:"ok",day:q.day,watch_area_id:q.watch_area_id,feed,history,
            map:{type:"FeatureCollection",features},detail:null};return snapshot();
        }
        need(typeof cursor==="string" && cursor.length>0 && cursor.length<=1024 &&
          b.feed.length===q.limit && !cursors.has(cursor));cursors.add(cursor);
      }
    } catch {return finishError(mark,"unavailable");}
    return finishError(mark,"unavailable");
  }
  async function detail(event) {
    const mark=++generation,auth=token,q=selection,old=state;
    // Do not display prior detail while a new authorization check is pending.
    state={status:"loading"};
    if(!auth)return finishError(mark,"signed_out");
    const i=old.status==="ok" && sha(event)?old.feed.findIndex(e=>e.event_id===event):-1;
    if(!q || i<0)return finishError(mark,"not_found");
    try {
      const b=await request(q,auth,event,null);
      if(mark!==generation)return {status:"superseded"};
      if(b.status!=="ok")return finishError(mark,b.status);
      need(exact(b,["status","event","feature"]));row(b.event,b.feature,q);
      need(same(b.event,old.feed[i]) && same(b.feature,old.map.features[i]));
      state={...old,detail:{event:b.event,feature:b.feature}};return snapshot();
    } catch {return finishError(mark,"unavailable");}
  }
  return Object.freeze({session,open,detail,snapshot,logout:()=>session(null)});
}
