"use strict";
/* Local metadata-only receipt. No network, note serialization or project IDs.
 * Public-locator admission is deliberately narrow; syntax and capture do not
 * establish actual access, authenticity or scientific/semantic support. */
const RadarReceipt=(()=>{
 const N=typeof RadarNotebook!=="undefined"?RadarNotebook:require("./notebook.js");
 const HASH=/^[a-f0-9]{64}$/;
 const OBS=/^obs:[a-f0-9]{64}$/;
 // All emitted source fields use fixed literals or bounded ASCII numeric
 // structures. Never export free text, even if heuristic scrub passes.
 function exact(regex,value){
   if(typeof value!=="string")return null;
   const match=regex.exec(value);
   return match&&match[0]===value?match:null;
 }
 function calendarDate(value){
   if(!exact(/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/,value)||value.startsWith("0000-"))return false;
   try{return N.cutoff(value)===value}catch{return false}
 }
 function utcTimestamp(value){
   const m=exact(/^([0-9]{4}-[0-9]{2}-[0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})(?:\.[0-9]{1,6})?(?:Z|\+00:00)$/,value);
   return Boolean(m&&calendarDate(m[1])&&Number(m[2])<=23&&Number(m[3])<=59&&Number(m[4])<=59);
 }
 function publicIdentity(row){
   const id=row.itemId,src=row.source;
   const arxiv=exact(/^arxiv:([0-9]{2}(?:0[1-9]|1[0-2])\.[0-9]{4,5})$/,id);
   const knownArxiv=typeof src==="string"&&Boolean(exact(/^arXiv [A-Za-z-]{2,12}(?:\.[A-Za-z]{2,8})?$/,src));
   if(arxiv&&row.kind==="paper_metadata"&&(src==="HF Daily Papers"||knownArxiv)){
     const match=exact(/^https:\/\/arxiv\.org\/abs\/([0-9]{2}(?:0[1-9]|1[0-2])\.[0-9]{4,5})(v[1-9][0-9]{0,5})?$/,row.url);
     const url=match&&match[1]===arxiv[1]?row.url:null;
     return {item_id:id,source:src==="HF Daily Papers"?"hf_daily_papers":"arxiv_feed",source_category:"paper_metadata",source_url:url,source_version:url&&match[2]?match[2]:null};
   }
   if(exact(/^hn:[0-9]{1,16}$/,id)&&src==="Hacker News"&&row.kind==="community"){
     return {item_id:id,source:"hacker_news",source_category:"community",source_url:null,source_version:null};
   }
   // HF slugs and generic IDs may themselves contain opaque or private
   // credentials. Do not echo them, even from a matched captured record.
   return null;
 }
 function receiptSlot(entry,slot,catalog,rows,unknown){
   const ref=entry[slot];
   if(!ref)return {status:"not_selected"};
   if(unknown)return {status:unknown};
   const row=rows.find(r=>N.matchesRef(r,ref));
   if(!row)return {status:"saved_reference_unavailable_or_mismatched"};
   const admitted=publicIdentity(row);
   if(!admitted)return {status:"public_identity_not_admitted"};
   if(!exact(OBS,row.id)||!exact(HASH,row.bodySha)||!Array.isArray(row.captureDates)||!row.captureDates.length||!row.captureDates.every(calendarDate)||
      !utcTimestamp(row.observedAt)||
      !["captured","empty","withheld"].includes(row.bodyStatus))return {status:"exact_capture_metadata_unavailable"};
   const captures=row.captureDates.map(date=>{
     const values=[...new Set(catalog.snapshots.filter(s=>s.date===date).map(s=>["ok","degraded","failed"].includes(s.status)?s.status:"unknown"))];
     return {date_utc:date,collection_status:values.length===1?values[0]:"unknown"};
   });
   return {status:"matched_captured_public_metadata_only",...admitted,
      title_status:"all_free_text_omitted",
      source_url_status:admitted.source_url?"exact_captured_allowlisted_locator":"omitted_or_unavailable",
      source_version_status:admitted.source_version?"explicit_in_captured_locator":"unknown_not_recorded",
      observation_id:row.id,observed_at_utc:row.observedAt,captures,
      body_status:row.bodyStatus,body_sha256:row.bodyStatus==="withheld"?null:row.bodySha,
      body_sha256_status:row.bodyStatus==="withheld"?"omitted_withheld_body":"reported_capture_metadata_unverified_bytes"};
 }
 function build(project,catalog,includeDecision=false){
   if(!project||!Array.isArray(project.evidence)||project.evidence.length>100)throw Error("No valid investigation.");
   const evidence=project.evidence.map((entry,index)=>{
     let scope=null,unknown=null,rows=[];
     if(entry.asOf==="")scope=null;else if(calendarDate(entry.asOf))scope=entry.asOf;else unknown="invalid_saved_cutoff";
     if(!unknown){
       if(!catalog)unknown="captured_corpus_not_loaded";
       else try{
         if(!N.scopeAvailable(catalog,scope||""))unknown="saved_cutoff_not_represented";
         else {rows=N.history(catalog,entry.itemId,scope||"");if(!rows.length)unknown="no_captured_observation_at_scope"}
       }catch{unknown="captured_reference_data_unavailable"}
     }
     return {attachment:index+1,capture_scope:{mode:unknown==="invalid_saved_cutoff"?"invalid_or_unknown":scope?"through_utc_date":"all_frozen_dates",through_utc_date:scope,status:unknown||"selected_scope_represented"},
       before:receiptSlot(entry,"before",catalog,rows,unknown),after:receiptSlot(entry,"after",catalog,rows,unknown)};
   });
   const result={schema_version:1,mode:"local_evidence_receipt_not_project_import",description:"Selected captured public-source metadata only. Local export; not actual sharing, authentication, live access or semantic proof. Missing/unavailable references remain unknown; no claim of absence. No raw body, title or other free text, notes, question, project identity, private site URL or free-text decision.",
     metadata_policy:"Only matched selected references from an already loaded frozen catalog; bounded numeric arXiv and HN identity patterns only. No free-text titles or source labels; HF slugs and arbitrary public-looking locators are omitted. Unknowns represented by attachment/slot status, never copied from untrusted imports. HN external URL omitted. Body SHA is reported metadata, not rehashed bytes; withheld fingerprints omitted. Review even this receipt before sharing.",
     evidence};
   if(includeDecision===true)result.reader_decision_direction={action:N.ACTIONS.includes(project.decision?.action)?project.decision.action:null,status:"user_judgment_unverified"};
   return result;
 }
 return {build};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=RadarReceipt;
