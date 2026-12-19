// Test-only keyset-paged versioned release view; no HTTP/auth/token issuance.
// Server callbacks and key are trusted. Never bypass the existing per-read owner gate.
import { createHash,createHmac,timingSafeEqual } from "node:crypto";
import { createCustomerViewFixture } from "./customer-view-parity-fixture.mjs";
const exact=(v,k)=>v!==null && typeof v==="object" && Object.getPrototypeOf(v)===Object.prototype &&
  JSON.stringify(Object.keys(v).sort())===JSON.stringify([...k].sort());
const sha=v=>typeof v==="string" && /^[a-f0-9]{64}$/.test(v);
const id=v=>typeof v==="string" && /^[A-Za-z0-9:_-]{1,128}$/.test(v);
const day=v=>typeof v==="string" && /^\d{4}-\d{2}-\d{2}$/.test(v) && Number.isFinite(Date.parse(v)) &&
  new Date(v).toISOString().slice(0,10)===v;
const time=v=>typeof v==="string" && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(v) &&
  Number.isFinite(Date.parse(v)) && new Date(v).toISOString()===v.replace("Z",".000Z");
const hash=v=>createHash("sha256").update(JSON.stringify(v)).digest("hex");
const status=s=>({status:s});
const TTL=60_000;

export function createCustomerViewPageFixture({baselinePath,resolvePrincipal,clock,readPolicy,readGeometry,readRevision,key}) {
  if(!Buffer.isBuffer(key) || key.length!==32 ||
    ![resolvePrincipal,clock,readPolicy,readGeometry,readRevision].every(f=>typeof f==="function")) throw Error("invalid fixture dependencies");
  const secret=Buffer.from(key);
  const mac=(domain,data)=>createHmac("sha256",secret).update(domain+"\n"+data).digest("hex");
  function encode(c) {
    const body=Buffer.from(JSON.stringify(c)).toString("base64url");
    return body+"."+mac("view-cursor-v1",body);
  }
  function decode(token) {
    if(typeof token!=="string" || token.length>1024 || !/^[A-Za-z0-9_-]+\.[a-f0-9]{64}$/.test(token)) return null;
    const [body,signature]=token.split(".");
    if(!timingSafeEqual(Buffer.from(signature,"hex"),Buffer.from(mac("view-cursor-v1",body),"hex"))) return null;
    try {
      const c=JSON.parse(Buffer.from(body,"base64url").toString("utf8"));
      return exact(c,["v","scope","revision","after","issued","expires"]) && c.v===1 &&
        sha(c.scope) && sha(c.revision) && sha(c.after) && Number.isSafeInteger(c.issued) &&
        Number.isSafeInteger(c.expires) && c.expires-c.issued===TTL && encode(c)===token?c:null;
    } catch {return null;}
  }
  function page(request) {
    if(!exact(request,["watch_area_id","day","limit","cursor"]) || !id(request.watch_area_id) ||
      !day(request.day) || !Number.isInteger(request.limit) || request.limit<1 || request.limit>100 ||
      !(request.cursor===null || (typeof request.cursor==="string" && request.cursor.length<=1024)))
      return status("invalid_request");
    try {
      const principal=structuredClone(resolvePrincipal()),now=clock();
      if(!exact(principal,["user_id","authenticated"]) || principal.authenticated!==true || !id(principal.user_id))
        return status("unauthenticated");
      if(!time(now)) return status("unavailable");
      const before=readRevision();
      if(!sha(before)) return status("unavailable");
      const view=createCustomerViewFixture({baselinePath,resolvePrincipal:()=>principal,clock:()=>now,readPolicy,readGeometry})
        .view({watch_area_id:request.watch_area_id,day:request.day});
      if(view.status!=="ok") return view;
      if(readRevision()!==before) return status("unavailable");
      // Revision token is trusted server-side; digest also binds the actual release.
      // No raw owner ID, policy or baseline internals are embedded in the cursor.
      const revision=mac("view-revision-v1",hash([before,view]));
      const scope=mac("view-scope-v1",JSON.stringify([principal.user_id,request.watch_area_id,request.day,request.limit]));
      const current=Date.parse(now);
      let start=0, issued=current, expires=current+TTL;
      if(request.cursor!==null) {
        const c=decode(request.cursor);
        if(!c || c.scope!==scope) return status("invalid_cursor");
        if(c.revision!==revision || current<c.issued || current>=c.expires) return status("stale_cursor");
        const i=view.feed.findIndex(e=>e.event_id===c.after);
        if(i<0) return status("stale_cursor");
        start=i+1; issued=c.issued; expires=c.expires; // never extend lease on continuation
      }
      const end=Math.min(start+request.limit,view.feed.length),feed=view.feed.slice(start,end);
      return {status:"ok",day:view.day,feed,history:view.history.slice(start,end),
        map:{type:"FeatureCollection",features:view.map.features.slice(start,end)},
        next_cursor:end<view.feed.length?encode({v:1,scope,revision,after:feed.at(-1).event_id,issued,expires}):null};
    } catch {return status("unavailable");}
  }
  return Object.freeze({page});
}
