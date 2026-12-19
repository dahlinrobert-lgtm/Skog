// Offline synthetic view contract only. Never used by a browser or real API.
// Point/radius and axis-aligned rectangular fixtures are not a PostGIS oracle.
import { createHash } from "node:crypto";
import { readBaselineFixture } from "./durable-baseline-fixture.mjs";
import { createCustomerFeedFixture } from "./customer-feed-serving-fixture.mjs";
import { geometryMatchesWatchArea } from "../../src/geometry-match.mjs";

const MAX = 2000;
const id = v => typeof v==="string" && /^[A-Za-z0-9:_-]{1,128}$/.test(v);
const sha = v => typeof v==="string" && /^[a-f0-9]{64}$/.test(v);
const day = v => typeof v==="string" && /^\d{4}-\d{2}-\d{2}$/.test(v) &&
  Number.isFinite(Date.parse(v)) && new Date(v).toISOString().slice(0,10)===v;
const exact = (v,keys) => v!==null && typeof v==="object" && !Array.isArray(v) &&
  Object.getPrototypeOf(v)===Object.prototype &&
  JSON.stringify(Object.keys(v).sort())===JSON.stringify([...keys].sort());
const require = v => { if(!v) throw Error("unverified fixture view"); };
const hash = v => createHash("sha256").update(JSON.stringify(v)).digest("hex");
const status = s => ({status:s});
const same = (a,b) => JSON.stringify(a)===JSON.stringify(b);
const pos = p => Array.isArray(p) && p.length===2 && p.every(Number.isFinite) &&
  Math.abs(p[0])<180 && Math.abs(p[1])<80 && !p.some(v=>Object.is(v,-0));

function geometry(g) {
  require(exact(g,["type","coordinates"]));
  if(g.type==="Point") {
    require(pos(g.coordinates));
    return {type:g.type,coordinates:[...g.coordinates]};
  }
  // Narrow, bounded 2D fixture rectangle; no holes, other rings, or wraparound.
  require(g.type==="Polygon" && Array.isArray(g.coordinates) && g.coordinates.length===1);
  const r=g.coordinates[0];
  require(Array.isArray(r) && r.length===5 && r.every(pos));
  const [x,y]=r[0], [X,Y]=r[2];
  require(x<X && y<Y && X-x<=5 && Y-y<=5 &&
    same(r,[[x,y],[X,y],[X,Y],[x,Y],[x,y]]));
  return {type:"Polygon",coordinates:[r.map(p=>[...p])]};
}

function areaShape(a) {
  if(exact(a,["type","center","radiusM"]) && a.type==="radius") {
    require(pos(a.center) && Number.isInteger(a.radiusM) && a.radiusM>=100 && a.radiusM<=100000);
    return {type:"radius",center:[...a.center],radiusM:a.radiusM};
  }
  require(exact(a,["type","geometry"]) && a.type==="polygon");
  const g=geometry(a.geometry); require(g.type==="Polygon");
  return {type:"polygon",geometry:g};
}

// Synthetic record hashes actually committed into the baseline (not a sidecar-only hash).
// Fixed field order/version; real archive content hashes use a different contract.
export function fixtureViewRecordHash(payload) {
  require(exact(payload,["geometry","revision_label"]) && id(payload.revision_label));
  return hash(["synthetic-view-record-v1",geometry(payload.geometry),payload.revision_label]);
}
export function fixtureViewAreaRevision(area,shape) {
  require(id(area.id) && id(area.user_id) && typeof area.created_at==="string");
  return hash(["synthetic-view-area-v1",area.id,area.user_id,area.created_at,areaShape(shape)]);
}

function contractMatches(g,a) {
  // Radius + polygon requires a different, reviewed spatial contract.
  require(a.type!=="radius" || g.type==="Point");
  if(a.type==="polygon" && g.type==="Point") {
    const [x,y]=g.coordinates, r=a.geometry.coordinates[0], [u,v]=r[0], [U,V]=r[2];
    // Boundary semantics of the local preview are not authoritative.
    require(!(((x===u || x===U) && y>=v && y<=V) || ((y===v || y===V) && x>=u && x<=U)));
  }
  return geometryMatchesWatchArea(g,a);
}

export function createCustomerViewFixture({baselinePath,resolvePrincipal,clock,readPolicy,readGeometry}) {
  require([resolvePrincipal,clock,readPolicy,readGeometry].every(f=>typeof f==="function"));
  function read(request,detail) {
    if(!exact(request,detail?["watch_area_id","day","event_id"]:["watch_area_id","day"]) ||
      !id(request.watch_area_id) || !day(request.day) || (detail && !sha(request.event_id)))
      return status("invalid_request");
    try {
      // Capture trusted dependencies once per view operation. Never client-selected.
      const principal=structuredClone(resolvePrincipal()), now=clock();
      if(!exact(principal,["user_id","authenticated"]) || principal.authenticated!==true || !id(principal.user_id))
        return status("unauthenticated");
      const policy=structuredClone(readPolicy());
      require(exact(policy,["baseline_head","areas","rights"]));
      const q={watch_area_id:request.watch_area_id};
      const makeServing=matches=>createCustomerFeedFixture({baselinePath,resolvePrincipal:()=>principal,
        clock:()=>now,readPolicy:()=>({...policy,matches})});
      // Existing owner gate validates policy and denies foreign areas before geometry lookup.
      const gate=makeServing([]).list(q);
      if(gate.status!=="ok") return gate;
      const state=readBaselineFixture(baselinePath);
      require(state.head===policy.baseline_head && state.events.length<=MAX);
      const area=policy.areas.find(a=>a.id===q.watch_area_id);
      const shapes=structuredClone(readGeometry());
      require(exact(shapes,["baseline_head","areas","events"]) && shapes.baseline_head===state.head &&
        Array.isArray(shapes.areas) && shapes.areas.length<=MAX &&
        Array.isArray(shapes.events) && shapes.events.length===state.events.length);
      const areaRows=shapes.areas.filter(a=>a?.area_id===area.id);
      require(areaRows.length===1);
      const a=areaRows[0];
      require(exact(a,["area_id","revision","shape"]) && a.revision===area.revision &&
        fixtureViewAreaRevision(area,a.shape)===area.revision);
      const shape=areaShape(a.shape), byId=new Map(), durable=new Map(state.events.map(e=>[e.event_id,e]));
      for(const row of shapes.events) {
        require(exact(row,["event_id","snapshot_id","run_id","source_id","payload"]) && !byId.has(row.event_id));
        const e=durable.get(row.event_id);
        require(e && row.snapshot_id===e.snapshot_id && row.run_id===e.run_id && row.source_id===e.source_id &&
          fixtureViewRecordHash(row.payload)===e.content_hash);
        byId.set(e.event_id,geometry(row.payload.geometry));
      }
      // Match only the exact persisted event geometry against the exact current area revision.
      // No supplied 'matched' boolean is accepted by this view fixture.
      const matches=state.events.map(e=>({area_id:area.id,user_id:area.user_id,area_revision:area.revision,
        event_id:e.event_id,matched:contractMatches(byId.get(e.event_id),shape)}));
      const release=makeServing(matches).list(q);
      if(release.status!=="ok") return release;
      // Explicit UTC detected day for the fixture; no source-date substitution.
      const feed=release.events.filter(e=>e.detected_at.slice(0,10)===request.day);
      const makeFeature=e=>({type:"Feature",id:e.event_id,geometry:structuredClone(byId.get(e.event_id)),
        properties:{event_id:e.event_id,watch_area_id:e.watch_area_id,event_type:e.event_type}});
      if(detail) {
        const e=feed.find(e=>e.event_id===request.event_id);
        return e?{status:"ok",event:e,feature:makeFeature(e)}:status("not_found");
      }
      // All three projections originate from one authorized selected-day result.
      return {status:"ok",day:request.day,feed,history:feed.map(e=>({...e})),
        map:{type:"FeatureCollection",features:feed.map(makeFeature)}};
    } catch { return status("unavailable"); }
  }
  return Object.freeze({view:q=>read(q,false),detail:q=>read(q,true)});
}
