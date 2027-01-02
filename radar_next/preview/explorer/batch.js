"use strict";
/* Local URL handoff only: selected exact identities and a capture cutoff. */
const RadarInvestigationBatch=(()=>{
 function exactId(value){
   if(typeof value!=="string"||!/^[a-z][a-z0-9_-]*:[^\s]{1,600}$/i.test(value)||/^(?:javascript|data|file|mailto):/i.test(value)||/[\x00-\x1f]/.test(value))throw Error("Invalid exact captured item ID.");
   return value;
 }
 function date(value){
   if(typeof value!=="string"||!/^\d{4}-\d{2}-\d{2}$/.test(value))throw Error("An explicit UTC capture cutoff is required.");
   const d=new Date(value+"T00:00:00Z");if(!Number.isFinite(d.valueOf())||d.toISOString().slice(0,10)!==value)throw Error("Invalid capture cutoff.");return value;
 }
 function cutoff(snapshots,asOf,dateFilter){
   const upper=date(snapshots[Number(asOf)]?.date);
   if(!dateFilter)return upper;
   const selected=date(dateFilter);
   if(selected>upper||!snapshots.some(s=>s.date===selected))throw Error("Invalid capture-date filter.");
   return selected;
 }
 function url(items,asOf){
   const ids=[...new Set([...items].map(exactId))];if(ids.length<2||ids.length>5)throw Error("Select 2–5 captured identities.");
   const params=new URLSearchParams();ids.forEach(id=>params.append("items",id));params.set("asof",date(asOf));
   return "../notebook/?"+params.toString();
 }
 return {exactId,date,cutoff,url};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=RadarInvestigationBatch;
