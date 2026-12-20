// Offline HTTP-shaped rehearsal only. No listener, networking, Supabase or production JWT trust.
// Synthetic issuer and Ed25519 public key are injected by trusted tests; never use as a live verifier.
import { verify } from "node:crypto";
import { createCustomerViewPageFixture } from "./customer-view-page-fixture.mjs";
import { createCustomerViewFixture } from "./customer-view-parity-fixture.mjs";
const ORIGIN="https://customer.fixture.invalid", ISS="https://auth.fixture.invalid", AUD="skogssikt-fixture";
const id=v=>typeof v==="string" && /^[A-Za-z0-9:_-]{1,128}$/.test(v);
const sha=v=>typeof v==="string" && /^[a-f0-9]{64}$/.test(v);
const exact=(v,k)=>v!==null && typeof v==="object" && Object.getPrototypeOf(v)===Object.prototype &&
  JSON.stringify(Object.keys(v).sort())===JSON.stringify([...k].sort());
const time=v=>typeof v==="string" && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(v) &&
  Number.isFinite(Date.parse(v)) && new Date(v).toISOString()===v.replace("Z",".000Z");
const STATUS=Object.freeze({ok:200,invalid_request:400,unauthenticated:401,not_found:404,
  invalid_cursor:400,stale_cursor:409,unavailable:503});
const unavailable=()=>({status:"unavailable"});
function reply(body) {
  if(!Object.hasOwn(STATUS,body?.status)) body=unavailable();
  // Error responses intentionally contain no raw backend/token details.
  if(body.status!=="ok") body={status:body.status};
  const headers={"cache-control":"private, no-store","content-type":"application/json; charset=utf-8",
    "x-content-type-options":"nosniff","vary":"Authorization"};
  if(body.status==="unauthenticated") headers["www-authenticate"]="Bearer";
  return new Response(JSON.stringify(body),{status:STATUS[body.status],headers});
}
function decode(s) {
  const b=Buffer.from(s,"base64url");
  if(b.toString("base64url")!==s) throw Error("noncanonical encoding");
  const parsed=JSON.parse(b.toString("utf8"));
  // Narrow fixture wire format. Also rejects duplicate JSON keys/invalid UTF-8.
  if(Buffer.from(JSON.stringify(parsed)).toString("base64url")!==s) throw Error("noncanonical JSON");
  return parsed;
}
function claims(header,key) {
  if(typeof header!=="string" || header.length>2048 ||
    !/^Bearer [A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(header)) return null;
  try {
    const [h,p,s]=header.slice(7).split(".");
    const sig=Buffer.from(s,"base64url");
    if(sig.length!==64 || sig.toString("base64url")!==s ||
      !verify(null,Buffer.from(h+"."+p),key,sig)) return null;
    const meta=decode(h),c=decode(p);
    if(!exact(meta,["alg","typ"]) || meta.alg!=="EdDSA" || meta.typ!=="JWT" ||
      !exact(c,["iss","aud","sub","sid","iat","exp"]) || c.iss!==ISS || c.aud!==AUD ||
      !id(c.sub) || !id(c.sid) || !Number.isSafeInteger(c.iat) || !Number.isSafeInteger(c.exp) ||
      c.iat<0 || c.exp<=c.iat || c.exp-c.iat>300) return null;
    return c;
  } catch {return null;}
}
function route(req) {
  if(!(req instanceof Request) || req.method!=="GET" || req.body!==null ||
    req.url.length>4096 || req.headers.has("cookie")) return null;
  // No caller-supplied identity, internal API credentials, or cross-origin forwarding.
  if([...req.headers.keys()].some(k=>!["authorization","accept"].includes(k))) return null;
  const u=new URL(req.url);
  if(u.origin!==ORIGIN || u.username || u.password || u.hash) return null;
  const detail=/^\/v1\/feed\/events\/([a-f0-9]{64})$/.exec(u.pathname);
  if(u.pathname!=="/v1/feed" && !detail) return null;
  const allowed=detail?["watch_area_id","day"]:["watch_area_id","day","limit","cursor"];
  const values=Object.create(null);
  for(const [k,v] of u.searchParams) {
    if(!allowed.includes(k) || Object.hasOwn(values,k)) return null;
    values[k]=v;
  }
  if(!id(values.watch_area_id) || !Object.hasOwn(values,"day")) return null;
  const q={watch_area_id:values.watch_area_id,day:values.day};
  if(detail) return {detail:true,q:{...q,event_id:detail[1]}};
  if(!/^(?:[1-9]|[1-9][0-9]|100)$/.test(values.limit??"")) return null;
  if(Object.hasOwn(values,"cursor") && !values.cursor.length) return null;
  return {detail:false,q:{...q,limit:Number(values.limit),cursor:values.cursor??null}};
}
export function createCustomerFeedHttpFixture({baselinePath,clock,readPolicy,readGeometry,readRevision,key,publicKey,sessionActive}) {
  if(publicKey?.type!=="public" || publicKey.asymmetricKeyType!=="ed25519" ||
    !Buffer.isBuffer(key) || key.length!==32 ||
    ![clock,readPolicy,readGeometry,readRevision,sessionActive].every(f=>typeof f==="function"))
    throw Error("invalid synthetic HTTP dependencies");
  const cursorKey=Buffer.from(key);
  function checked(c,now) {
    if(!time(now)) return "unavailable";
    const seconds=Date.parse(now)/1000;
    if(seconds<c.iat || seconds>=c.exp) return "unauthenticated";
    const active=sessionActive(c.sub,c.sid);
    return active===true?"ok":active===false?"unauthenticated":"unavailable";
  }
  function handle(req) {
    try {
      const parsed=route(req);
      if(!parsed) return reply({status:"invalid_request"});
      const c=claims(req.headers.get("authorization"),publicKey);
      if(!c) return reply({status:"unauthenticated"});
      const now=clock(),beforeAuth=checked(c,now);
      if(beforeAuth!=="ok") return reply({status:beforeAuth});
      const rev=readRevision();
      if(!sha(rev)) return reply(unavailable());
      const deps={baselinePath,resolvePrincipal:()=>({user_id:c.sub,authenticated:true}),
        clock:()=>now,readPolicy,readGeometry,readRevision,key:cursorKey};
      const result=parsed.detail?createCustomerViewFixture(deps).detail(parsed.q):
        createCustomerViewPageFixture(deps).page(parsed.q);
      // Observe session/revision again before constructing a response. Not a real
      // distributed revocation or network-send barrier; trusted callbacks are synchronous.
      const end=clock();
      if(!time(end) || end<now) return reply(unavailable());
      const afterAuth=checked(c,end);
      if(afterAuth!=="ok") return reply({status:afterAuth});
      if(readRevision()!==rev) return reply(unavailable());
      return reply(result);
    } catch {return reply(unavailable());}
  }
  return Object.freeze({handle});
}
