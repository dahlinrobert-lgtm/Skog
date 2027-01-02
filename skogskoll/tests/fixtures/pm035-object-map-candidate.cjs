'use strict';
// PM-035 object map interaction rehearsal. Synthetic only, no renderer, provider or live data.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const parentName='pm035-flow-start-filter-candidate.cjs';
const parentPin='e4dc54f265287c115f677d26df9df55ff0d7b4265a0acabb6bbe9d0c7ee19c9f';
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,parentName))).digest('hex'),parentPin,'parent pin mismatch');
const parent=require('./pm035-flow-start-filter-candidate.cjs');
// Unitless artificial geometry, not derived from icons, positions or event category.
const polygons=Object.freeze({
 X01:Object.freeze([[0,0],[12,2],[9,9],[3,12]].map(Object.freeze)),
 X02:Object.freeze([[0,0],[30,4],[25,28],[3,22]].map(Object.freeze)),
 X05:Object.freeze([[0,0],[6,0],[6,10],[0,8]].map(Object.freeze)),
 X08:Object.freeze([[0,0],[4,2],[7,7],[1,8]].map(Object.freeze))
});
const shapeBox=25,proposedTouchTarget=44;
// One artificial unit = one nominal pixel. No claim about meters or actual cartography.
function preview(id){
 const poly=Object.hasOwn(polygons,id)?polygons[id]:null;
 if(!poly)return {size:shapeBox,background:'white',kind:'unavailable',points:[],clipped:false,scale:'not_applicable',canOpen:false};
 const xs=poly.map(p=>p[0]),ys=poly.map(p=>p[1]),w=Math.max(...xs)-Math.min(...xs),h=Math.max(...ys)-Math.min(...ys);
 const cx=(Math.max(...xs)+Math.min(...xs))/2,cy=(Math.max(...ys)+Math.min(...ys))/2;
 return {size:shapeBox,background:'white',kind:'synthetic_polygon',points:poly.map(([x,y])=>[x-cx+shapeBox/2,y-cy+shapeBox/2]),
  clipped:w>21||h>21,scale:'one_artificial_unit_per_nominal_pixel',canOpen:true};
}
function model(width){
 const data=parent.makeData(width),base=parent.filterModel(data);
 const initial=()=>({flow:base.initial(),stage:'feed',gesture:'browse'});
 function project(s){
  if(!s||Object.keys(s).sort().join('|')!=='flow|gesture|stage'||!['feed','half','full'].includes(s.stage)||!['browse','pan'].includes(s.gesture))throw Error('invalid map state');
  const p=base.project(s.flow),j=s.flow.journey;
  if(j.page==='explore'||(s.stage!=='feed'&&(j.page!=='feed'||!p.selection))||(s.stage==='feed'&&s.gesture!=='browse'))throw Error('invalid contextual map');
  const ids=p.current.map(r=>r.id),i=ids.indexOf(j.selected);
  return {...p,orderedIds:ids,selectedId:j.selected,stage:s.stage,gesture:s.gesture,
   preview:p.selection?preview(j.selected):null,basemap:s.stage!=='feed'&&preview(j.selected).canOpen?'synthetic_placeholder':'none',
   canPrevious:i>0,canNext:i>=0&&i<ids.length-1,returnStrip:s.stage==='full',
   actualMap:false,networkAllowed:false,releaseAllowed:false};
 }
 function transition(s,a){
  const p=project(s);if(!a||typeof a.type!=='string')throw Error('invalid action');
  const move=(delta)=>{
   const i=p.orderedIds.indexOf(p.selectedId),n=i+delta;
   if(s.flow.journey.page!=='feed'||i<0||n<0||n>=p.orderedIds.length)return s;
   return {...s,flow:base.transition(s.flow,{type:'select',id:p.orderedIds[n]})};
  };
  let n;
  switch(a.type){
   case 'openPreview':
    if(s.stage!=='feed'||s.flow.journey.page!=='feed'||!p.orderedIds.includes(a.id)||!preview(a.id).canOpen)throw Error('preview unavailable');
    n={flow:base.transition(s.flow,{type:'select',id:a.id}),stage:'half',gesture:'browse'};break;
   case 'mapTap':
    if(s.stage!=='half'||s.gesture!=='browse'||!p.preview?.canOpen)return s;
    n={...s,stage:'full'};break;
   case 'back':
    if(s.stage==='feed')return s;
    n={...s,stage:s.stage==='full'?'half':'feed',gesture:'browse'};break;
   case 'previous':n=move(-1);break;
   case 'next':n=move(1);break;
   case 'swipeUp':n=s.gesture==='browse'?move(-1):s;break;
   case 'swipeDown':n=s.gesture==='browse'?move(1):s;break;
   case 'gesture':
    if(s.stage==='feed'||!['browse','pan'].includes(a.id))throw Error('invalid gesture mode');
    n={...s,gesture:a.id};break;
   case 'map':throw Error('standalone map is not part of this candidate');
   case 'nav':
    if(a.id==='explore')throw Error('standalone map is not part of this candidate');
    n={flow:base.transition(s.flow,a),stage:'feed',gesture:'browse'};break;
   case 'select':case 'open':case 'clear':case 'municipality':case 'category':case 'toggle':case 'partial':case 'restore':
    {const flow=base.transition(s.flow,a);const selection=base.project(flow).selection;
     const close=!selection||flow.journey.page!=='feed'||['open','clear','partial','restore'].includes(a.type);
     n={flow,stage:close?'feed':s.stage,gesture:close?'browse':s.gesture};break;}
   default:throw Error('invalid action');
  }
  project(n);return n;
 }
 return {initial,project,transition};
}
module.exports={model,preview,shapeBox,proposedTouchTarget,parentPin};
