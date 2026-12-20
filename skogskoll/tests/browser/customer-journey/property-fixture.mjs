// Synthetic catalogue only. Coordinates represent artificial fixture metres / 100000,
// not a CRS transform; no real properties, external requests or ownership inference.
const version="synthetic-catalogue-v1";
const records=[
  {id:"fixture-property-north",municipality:"TEST NORR",designation:"TEST 1:1",parts:[[500,500,2800,2800],[199000,199000,201000,201000]]},
  {id:"fixture-property-south",municipality:"TEST SÖDER",designation:"TEST 1:1",parts:[[2900,2900,3100,3100]]},
  {id:"fixture-property-far",municipality:"TEST NORR",designation:"TEST 2:1",parts:[[500000,500000,501000,501000]]}
];
const normalize=q=>typeof q==="string"&&q.length<=60?q.trim().toUpperCase().replace(/ +/g," "):"";
const exactRecord=id=>records.find(r=>r.id===id);
const candidate=r=>({id:r.id,municipality:r.municipality,designation:r.designation,partCount:r.parts.length,version});
const bufferOk=n=>Number.isInteger(n)&&n>=0&&n<=500;
const ring=([x,y,X,Y])=>[[x,y],[X,y],[X,Y],[x,Y],[x,y]].map(p=>p.map(v=>v/100000));
function geometry(r){
  const polygons=r.parts.map(p=>[ring(p)]);
  return polygons.length===1?{type:"Polygon",coordinates:polygons[0]}:{type:"MultiPolygon",coordinates:polygons};
}
export function searchSyntheticProperties(input){
  const query=normalize(input);
  if(!/^TEST(?: (?:NORR|SÖDER))?(?: [0-9]{1,2}:[0-9]{1,2})?$/.test(query))
    return {status:"invalid",query,candidates:[]};
  const rows=records.filter(r=>[r.designation,r.municipality,"TEST",r.municipality+" "+r.designation.slice(5)].includes(query));
  return {status:"ok",query,candidates:rows.map(candidate)};
}
export function previewSyntheticProperty(id,bufferM){
  const r=exactRecord(id);
  if(!r||!bufferOk(bufferM))return null;
  return {...candidate(r),bufferM,geometry:geometry(r)};
}
export function matchSyntheticPropertyPoint(point,preview){
  const r=exactRecord(preview?.id);
  if(!r||!bufferOk(preview.bufferM)||preview.version!==version||
    JSON.stringify(preview.geometry)!==JSON.stringify(geometry(r))||
    !Array.isArray(point)||point.length!==2||!point.every(Number.isFinite))
    return {status:"unavailable"};
  // Only integer fixture-metre points; tolerate binary floating representation.
  const raw=point.map(v=>v*100000),[x,y]=raw.map(Math.round);
  if(![x,y].every(Number.isSafeInteger)||raw.some((v,i)=>Math.abs(v-[x,y][i])>1e-8))return {status:"unavailable"};
  let distance=Infinity,touch=false;
  for(const [a,b,A,B] of r.parts){
    if(x>a&&x<A&&y>b&&y<B)return {status:"ok",relation:"inside",distanceM:0};
    const dx=Math.max(a-x,0,x-A),dy=Math.max(b-y,0,y-B);
    if(dx===0&&dy===0)touch=true;
    distance=Math.min(distance,Math.hypot(dx,dy));
  }
  if(touch)return {status:"ok",relation:"boundary",distanceM:0};
  return {status:"ok",relation:distance<=preview.bufferM?"nearby":"outside",distanceM:distance};
}
