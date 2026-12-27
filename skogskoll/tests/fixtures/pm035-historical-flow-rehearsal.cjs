'use strict';
// Inert synthetic model for the first offline historical review.
// Deliberately rejects the actual local projection receipt. No I/O or activation.
const LIMIT=20, SNAPSHOT='synthetic-baseline-001';
function exact(x, expected){
  return x!==null && typeof x==='object' && !Array.isArray(x) &&
    Object.keys(x).length===Object.keys(expected).length &&
    Object.keys(expected).every(k=>Object.hasOwn(x,k)&&x[k]===expected[k]);
}
function fixtureRow(i){
  return {row:i,municipality_code:'2582',municipality:'Boden',
    type:'Avverkningsanmälan (fiktiv)',observed_date:'2026-01-01',
    notification_date:null,reported_area_ha:null,source:'Fiktiv källa',
    freshness:'historical_not_current',execution:'unknown'};
}
function fixture(){
  return {status:'synthetic_complete',snapshot:SNAPSHOT,projected_rows:LIMIT,
    rows:Array.from({length:LIMIT},(_,i)=>fixtureRow(i+1)),
    customer_publication:false,transfer_authorized:false,alerts:false};
}
function valid(attempt){
  if(!attempt || !Array.isArray(attempt.rows) || attempt.rows.length!==LIMIT)return false;
  const {rows,...rest}=attempt, {rows:ignored,...expected}=fixture();
  return exact(rest,expected) && Array.from({length:LIMIT},(_,i)=>
    Object.hasOwn(rows,i)&&exact(rows[i],fixtureRow(i+1))).every(Boolean);
}
function reduce(previous,attempt){
  // Only a prior synthetic view produced from this same exact fixture is meaningful.
  const prior=valid(previous?.lastComplete)?fixture():null;
  if(!valid(attempt))return {lastComplete:prior,lastAttempt:'HOLD'};
  return {lastComplete:fixture(),lastAttempt:'synthetic_complete'};
}
function view(state,municipality='2582',category='all'){
  const complete=valid(state?.lastComplete), validFilter=['2582','2580','all'].includes(municipality)
    && ['forest','nature','animals','all'].includes(category);
  const rows=complete && validFilter && ['2582','all'].includes(municipality) &&
    ['forest','all'].includes(category) ? state.lastComplete.rows.map(r=>({
      displayOrdinal:r.row,municipality:r.municipality,title:r.type,
      observed:'Fiktivt observationsdatum: '+r.observed_date,
      notification:'Anmälningsdatum okänt',area:'Areal okänd',
      evidence:'Anmälan – utförande ej verifierat',
      freshness:'Historiskt exempel – inte aktuellt',source:r.source,
      synthetic:true
    })):[];
  return {label:'Fiktiv historisk baslinje – inte nya händelser',
    lastAttempt:state?.lastAttempt==='synthetic_complete'&&complete?'synthetic_complete':'HOLD',
    rows,coverage:'unknown',newAlerts:0,deletions:0,mapMarkers:[],
    customerPublication:false,transferAuthorized:false,actualData:false};
}
module.exports={fixture,reduce,view};
