'use strict';
// Synthetic planar-metre rehearsal ONLY. No actual CRS transform, real boundary
// import, network, location API, or authoritative result.
const EPS=1e-6,LIMIT=1e7;
function point(p){return Array.isArray(p)&&p.length===2&&p.every(x=>typeof x==='number'&&Number.isFinite(x)&&Math.abs(x)<=LIMIT);}
const same=(a,b)=>a[0]===b[0]&&a[1]===b[1];
function ringOK(r){
 if(!Array.isArray(r)||r.length<4||r.length>256||!Array.from(r).every(point)||!same(r[0],r[r.length-1]))return false;
 let area=0;const seen=new Set();
 for(let i=0;i<r.length-1;i++){
  const a=r[i],b=r[i+1],k=JSON.stringify(a);if(seen.has(k)||same(a,b))return false;
  seen.add(k);area+=a[0]*b[1]-b[0]*a[1];
 }
 return Math.abs(area)>EPS; // structural fixture validation, not topology QA
}
function distanceToSegment(p,a,b){
 const dx=b[0]-a[0],dy=b[1]-a[1],t=Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)));
 return Math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy);
}
function ringRelation(r,p){
 let inside=false,min=Infinity;
 for(let i=0;i<r.length-1;i++){
  const a=r[i],b=r[i+1];min=Math.min(min,distanceToSegment(p,a,b));
  if((a[1]>p[1])!==(b[1]>p[1])&&p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0])inside=!inside;
 }
 return {inside,min};
}
function polygonRelation(polygon,p,radius){
 const edges=polygon.map(r=>ringRelation(r,p)),inside=edges[0].inside&&!edges.slice(1).some(x=>x.inside);
 const min=Math.min(...edges.map(x=>x.min));
 return {contains:inside&&min>radius+EPS,intersects:inside||min<=radius+EPS};
}
function exact(x,keys){return x!==null&&typeof x==='object'&&!Array.isArray(x)&&Object.keys(x).sort().join('|')===keys;}
function resolveSynthetic(dataset,position){
 const hold=reason=>({synthetic:true,status:'HOLD',reason});
 if(!exact(dataset,'axes|features|referenceYear|scope|synthetic')||dataset.synthetic!==true||dataset.axes!=='synthetic_metres'||dataset.referenceYear!==2026||dataset.scope!=='complete_fixture_only'||
  !Array.isArray(dataset.features)||dataset.features.length<1||dataset.features.length>16)return hold('invalid_fixture');
 if(!exact(position,'point|radius')||!point(position.point)||typeof position.radius!=='number'||!Number.isFinite(position.radius)||position.radius<=0||position.radius>20000)return hold('invalid_uncertainty');
 const codes=new Set(),contained=[],intersected=[];
 for(const f of dataset.features){
  if(!exact(f,'code|polygons')||typeof f.code!=='string'||!/^\d{4}$/.test(f.code)||codes.has(f.code)||
    !Array.isArray(f.polygons)||f.polygons.length<1||f.polygons.length>16)return hold('invalid_feature');
  codes.add(f.code);
  let contains=false,intersects=false;
  for(const polygon of f.polygons){
   if(!Array.isArray(polygon)||polygon.length<1||polygon.length>16||!Array.from(polygon).every(ringOK))return hold('invalid_ring');
   const r=polygonRelation(polygon,position.point,position.radius);
   contains||=r.contains;intersects||=r.intersects;
  }
  if(contains)contained.push(f.code);
  if(intersects)intersected.push(f.code);
 }
 // Conservative: one individual polygon contains the whole uncertainty disk;
 // every other municipal polygon must be disjoint from the disk.
 if(contained.length!==1||intersected.length!==1||contained[0]!==intersected[0])return hold('not_unique_complete');
 return {synthetic:true,status:'unique',code:contained[0],coverage:'complete_uncertainty_area',referenceYear:2026};
}
module.exports={resolveSynthetic};
