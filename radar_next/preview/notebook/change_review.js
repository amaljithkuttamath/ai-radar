"use strict";
/* Read-only comparison of saved Before/After evidence with later frozen
 * capture membership. No mutation, body export, network, or materiality. */
const RadarChangeReview=(()=>{
 const N=typeof RadarNotebook!=="undefined"?RadarNotebook:require("./notebook.js");
 const exact=(re,v)=>typeof v==="string"&&(re.exec(v)?.[0]===v);
 function date(v){if(!exact(/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/,v))return false;try{return N.cutoff(v)===v&&v.slice(0,4)!=="0000"}catch{return false}}
 const own=(o,key)=>Object.prototype.hasOwnProperty.call(o,key);
 const record=o=>o!==null&&typeof o==="object"&&!Array.isArray(o);
 function micros(v){
   if(!exact(/^[0-9]{4}-[0-9]{2}-[0-9]{2}T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\.[0-9]{1,6})?(?:Z|\+00:00)$/,v)||!date(v.slice(0,10)))return null;
   const m=/^([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(?:\.([0-9]{1,6}))?(Z|\+00:00)$/.exec(v);
   const ms=Date.parse(m[1]+m[3]);if(!Number.isFinite(ms))return null;
   return BigInt(ms)*1000n+BigInt((m[2]||"").padEnd(6,"0"));
 }
 function timestamp(v){return micros(v)!==null;}
 function dates(catalog){
   if(catalog?.schema_version!==1||catalog.mode!=="private_frozen_full_corpus_search"||catalog.external_coverage!=="unassessed"||catalog.semantic_support!=="unassessed"||!record(catalog.entities)||!record(catalog.versions)||!record(catalog.bodies)||!Array.isArray(catalog.snapshots)||!catalog.snapshots.length)throw Error("Loaded capture catalog unavailable.");
   if(catalog.snapshots.some(s=>!record(s)||!date(s.date)||!timestamp(s.completed_at)||s.completed_at.slice(0,10)!==s.date))throw Error("Missing or invalid frozen snapshot completion metadata.");
   const d=catalog.snapshots.map(s=>s.date);
   if(new Set(d).size!==d.length||d.some((x,i)=>i>0&&x<=d[i-1]))throw Error("Malformed or ambiguous frozen snapshot dates.");
   return d;
 }
 function capturedUrl(v){
   if(v===null)return true; // explicit omitted locator in private export
   // Conservative browser-side subset of export_corpus.safe_url. No DNS or
   // address resolution; reject all IP literals, even globally routed ones.
   // WHATWG URL and Python urlsplit are not identical parsers.
   const secret=/(?:\b(?:ghp_|github_pat_|sk-(?:proj-|live-)?|AKIA|ASIA|xox[baprs]-)[A-Za-z0-9_-]{16,}\b|\b(?:password|api[_ -]?key|access[_ -]?token|secret[_ -]?key)\s*[:=]\s*\S{8,}|\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b)/i;
   const credentialKey=/(?:token|secret|password|api.?key|signature|credential|auth)/i;
   if(typeof v!=="string"||!/^https:\/\//i.test(v)||/[\s\x00-\x20\x7f-\x9f\\]/u.test(v)||secret.test(v))return false;
   try{
     const u=new URL(v),host=u.hostname.toLowerCase().replace(/\.$/,""),authority=v.slice(8).split(/[/?#]/,1)[0];
     if(u.protocol!=="https:"||!host||u.username||u.password||authority.includes("@")||secret.test(decodeURIComponent(v)))return false;
     // Require a dotted DNS-style hostname; reject special-use names and all
     // numeric addresses, including alternate encodings normalized by URL.
     if(!/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(host)||
        /^\d+(?:\.\d+){3}$/.test(host)||/(?:^|\.)(?:localhost|local|internal|test|invalid|example|onion|lan|home\.arpa)$/.test(host))return false;
     return ![...u.searchParams.keys()].some(k=>credentialKey.test(k));
   }catch{return false}
 }
 // Reconcile the attached identities against the raw version map once per
 // review. An orphan observation is not evidence of *missing* reobservation.
 // This index touches only version keys/item IDs, never source body values.
 function attachedVersionKeys(project,catalog){
   const index=new Map(project.evidence.filter(record).map(e=>[e.itemId,new Set()]));
   for(const [key,v] of Object.entries(catalog.versions)){
     if(record(v)&&index.has(v.item_id))index.get(v.item_id).add(key);
   }
   return index;
 }
 // N.history is a convenient presentation adapter, not a raw integrity
 // validator. Verify the attached item's underlying membership once before
 // using it, including declarations before the saved cutoff.
 function preflight(entry,catalog,target,versionKeys){
   let id;
   try{id=N.itemId(entry.itemId);if(id!==entry.itemId)return "capture_metadata_invalid"}catch{return "capture_metadata_invalid"}
   const actual=versionKeys.get(id)||new Set();
   if(!own(catalog.entities,id))return actual.size?"capture_metadata_invalid":"saved_after_unavailable_or_mismatched";
   const keys=catalog.entities[id],seen=new Set(),membership=new Map();
   if(!Array.isArray(keys)||!keys.length||keys.length!==actual.size||keys.some(key=>!actual.has(key)))return "capture_metadata_invalid";
   for(const key of keys){
     if(!exact(/^obs:[a-f0-9]{64}$/,key)||seen.has(key)||!own(catalog.versions,key))return "capture_metadata_invalid";
     seen.add(key);
     const v=catalog.versions[key];
     if(!record(v)||v.id!==key||v.item_id!==id||!exact(/^[a-f0-9]{64}$/,v.body_sha)||
        !["captured","empty","withheld"].includes(v.body_status)||!["paper_metadata","community","unassessed"].includes(v.kind)||
        typeof v.title!=="string"||typeof v.source!=="string"||!capturedUrl(v.url)||!Array.isArray(v.captures)||!v.captures.length||
        v.captures.some(i=>!Number.isInteger(i)||i<0||i>=catalog.snapshots.length)||new Set(v.captures).size!==v.captures.length)
        return "capture_metadata_invalid";
     const observed=micros(v.observed_at);
     if(observed===null)return "capture_metadata_invalid";
     for(const i of v.captures){
       const snapshot=catalog.snapshots[i];
       if(observed>micros(snapshot.completed_at)||v.observed_at.slice(0,10)>snapshot.date)return "capture_metadata_invalid";
       // One exact identity can have only one version membership per snapshot.
       // Conflicts at the saved cutoff are also unavailable, not a reason to
       // pick whichever reference happens to match the imported After.
       if(membership.has(i))return "ambiguous_capture_membership";
       membership.set(i,key);
     }
     if(v.body_status==="captured"&&v.captures.some(i=>catalog.snapshots[i].date<=target)&&
        (!own(catalog.bodies,v.body_sha)||typeof catalog.bodies[v.body_sha]!=="string"))
        return "capture_data_unavailable";
   }
   return null;
 }
 function sourceVersion(row){
   // Only the version already present in the exact captured arXiv locator;
   // no later abstract match or guessed latest version.
   const id=typeof row.itemId==="string"?/^arxiv:([0-9]{4}\.[0-9]{4,5})$/.exec(row.itemId):null;
   const url=typeof row.url==="string"?/^https:\/\/arxiv\.org\/abs\/([0-9]{4}\.[0-9]{4,5})(v[1-9][0-9]*)$/.exec(row.url):null;
   return id&&url&&id[0]===row.itemId&&url[0]===row.url&&id[1]===url[1]?url[2]:null;
 }
 function validRow(row){
   return row&&exact(/^obs:[a-f0-9]{64}$/,row.id)&&exact(/^[a-f0-9]{64}$/,row.bodySha)&&timestamp(row.observedAt)&&
      Array.isArray(row.captureDates)&&row.captureDates.length>0&&row.captureDates.every(date)&&new Set(row.captureDates).size===row.captureDates.length&&
      ["captured","empty","withheld"].includes(row.bodyStatus);
 }
 function receipt(row,day){
   return {observation:row.id,observed_at_utc:row.observedAt,capture_date:day,body_sha256:row.bodyStatus==="withheld"?null:row.bodySha,
     body_status:row.bodyStatus,source_version:sourceVersion(row)};
 }
 function delta(oldRow,newRow){
   if(oldRow.bodyStatus==="withheld"||newRow.bodyStatus==="withheld")return {status:"body_comparison_unavailable",changed_fields:[]};
   if(oldRow.bodySha!==newRow.bodySha)return {status:"reported_body_hash_changed",changed_fields:[]};
   const fields=["title","source","kind","url","bodyStatus"].filter(k=>oldRow[k]!==newRow[k]);
   return {status:fields.length?"same_body_hash_compared_metadata_changed":
      oldRow.id===newRow.id?"same_observation_reobserved":"same_body_hash_no_compared_metadata_change",changed_fields:fields};
 }
 function one(entry,catalog,target,allDates,versionKeys){
   const result={item_id:entry.itemId,saved_cutoff:null,target_cutoff:target,status:"unknown",baseline:null,events:[],target_reobserved:null};
   const base=entry.asOf;
   if(base===""){result.status="no_fixed_saved_cutoff";return result}
   if(!date(base)||!allDates.includes(base)){result.status="saved_cutoff_unavailable";return result}
   result.saved_cutoff=base;
   if(target<=base){result.status="target_not_later";return result}
   if(!entry.after){result.status="saved_after_not_selected";return result}
   const issue=preflight(entry,catalog,target,versionKeys);if(issue){result.status=issue;return result}
   let before,later;
   try{before=N.history(catalog,entry.itemId,base);later=N.history(catalog,entry.itemId,target)}catch{result.status="capture_data_unavailable";return result}
   if(new Set(before.map(r=>r.id)).size!==before.length||new Set(later.map(r=>r.id)).size!==later.length||[...before,...later].some(r=>!validRow(r))){result.status="capture_metadata_invalid";return result}
   const anchor=before.find(r=>N.matchesRef(r,entry.after));
   if(!anchor){result.status="saved_after_unavailable_or_mismatched";return result}
   const priorDates=before.flatMap(r=>r.captureDates).sort();
   const anchorDay=anchor.captureDates.at(-1);
   result.baseline=receipt(anchor,anchorDay);
   result.baseline_is_latest_at_saved_cutoff=anchorDay===priorDates.at(-1)&&before.filter(r=>r.captureDates.includes(anchorDay)).length===1;
   let previous=anchor,prevDay=anchorDay,seenLater=false;
   const window=allDates.filter(d=>d>base&&d<=target);
   for(const day of window){
     const rows=later.filter(r=>r.captureDates.includes(day));
     const collection=catalog.snapshots.find(s=>s.date===day);
     const scope_status=["ok","complete","degraded","failed"].includes(collection.status)?collection.status:"unknown";
     if(rows.length>1){result.status="ambiguous_capture_membership";result.events=[];result.baseline=null;return result}
     if(!rows.length){result.events.push({date:day,collection_status:scope_status,status:"not_reobserved_unknown",receipt:null});continue}
     const row=rows[0],comparison=delta(previous,row);
     result.events.push({date:day,collection_status:scope_status,...comparison,compared_with_date:prevDay,comparison_basis:seenLater?"prior_observed_in_review_window":"selected_saved_after",receipt:receipt(row,day)});
     previous=row;prevDay=day;seenLater=true;
   }
   result.target_reobserved=result.events.at(-1)?.receipt!==null;
   const observed=result.events.filter(e=>e.receipt);
   result.status=observed.length?"reviewed_observed_capture_window":"not_reobserved_in_window_unknown";
   if(observed.length){
     result.latest_observed=observed.at(-1).receipt;
     result.latest_vs_saved_after=delta(anchor,previous);
   }
   return result;
 }
 function review(project,catalog,target){
   const ds=dates(catalog);
   if(!date(target)||!ds.includes(target))throw Error("Select an actual frozen cutoff date.");
   if(!project||!Array.isArray(project.evidence)||project.evidence.length>100)throw Error("Invalid investigation.");
   const versionKeys=attachedVersionKeys(project,catalog);
   return project.evidence.map(e=>one(e,catalog,target,ds,versionKeys));
 }
 return {dates,review};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=RadarChangeReview;
