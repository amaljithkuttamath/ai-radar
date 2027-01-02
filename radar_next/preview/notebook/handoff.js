"use strict";
/* Local reviewed text from selected receipt slots and the fixed bundled
 * captured-fact catalog. Never serialize raw body or project free text. */
const RadarHandoff=(()=>{
 const Receipt=typeof RadarReceipt!=="undefined"?RadarReceipt:require("./receipt.js");
 const Dependency=typeof RadarDependency!=="undefined"?RadarDependency:require("./dependency.js");
 const N=typeof RadarNotebook!=="undefined"?RadarNotebook:require("./notebook.js");
 const fields=[["task","Scope / task"],["actor","Actor / harness"],["metric","Scoped finding / metric"],["denominator","Denominator"],["baseline","Comparator"],["conditions","Conditions / limits"],["adverse","Adverse / null finding"],["uncertainty","Unresolved / uncertainty"]];
 const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
 const UNKNOWN="Unknown / not included in matched captured-only catalog.";
 function facts(receipt,scope,catalog){
   if(receipt.status!=="matched_captured_public_metadata_only"||receipt.body_status!=="captured"||!receipt.body_sha256||scope.status!=="selected_scope_represented"||catalog?.schema_version!==1||catalog.mode!=="curated_comparison_not_semantic_review"||catalog.publication_eligible!==false||!catalog.items||!own(catalog.items,receipt.item_id))return null;
   const item=catalog.items[receipt.item_id];
   // The only free-text source is the fixed bundled, reviewed matrix; never
   // read imported/user claim fields, source bodies or later audit entries.
   if(!item||typeof item!=="object"||item.item_id!==receipt.item_id||item.observation!==receipt.observation_id||item.body_sha!==receipt.body_sha256||!receipt.captures.some(c=>c.date_utc===item.capture_date)||(scope.through_utc_date&&item.capture_date>scope.through_utc_date))return null;
   const out={};
   for(const [key] of fields){
     const rows=Array.isArray(item.fields?.[key])?item.fields[key]:[];
     out[key]=rows.filter(f=>f.basis==="captured"&&typeof f.text==="string"&&f.text.length>0&&f.text.length<=1200&&Array.isArray(f.refs)&&f.refs.length>0&&f.refs.every(r=>typeof r==="string"&&own(item.receipts||{},r)&&/^fact:[a-f0-9]{64}$/.test(item.receipts[r]?.receipt_id))).map(f=>({text:f.text,ids:f.refs.map(r=>item.receipts[r].receipt_id)}));
   }
   return Object.values(out).some(rows=>rows.length)?out:null;
 }
 function build(project,catalog,choices,matrixCatalog,includeDirection=false){
   if(!project||!Array.isArray(project.evidence)||!Array.isArray(choices)||choices.length<1||choices.length>5)throw Error("Choose 1–5 exact Before/After slots.");
   const keys=new Set(),lines=["Radar · Selected decision handoff", "Local preview only. Captured-source reading, not independently verified, current access or semantic proof. Reported hashes are not locally rehashed. No private notebook free text included."];
   let matched=0,curated=0;const dependencySlots=[];
   for(const choice of choices){
     const {attachment,slot}=choice||{},key=attachment+":"+slot;
     if(!Number.isInteger(attachment)||attachment<1||attachment>project.evidence.length||!["before","after"].includes(slot)||keys.has(key)||!project.evidence[attachment-1][slot])throw Error("Choose distinct attached Before/After references.");keys.add(key);
     const entry=project.evidence[attachment-1],result=Receipt.build({evidence:[entry]},catalog,false).evidence[0],r=result[slot],scope=result.capture_scope;
     dependencySlots.push({attachment,slot,scope,receipt:r});
   }
   // Resolve selected dependency metadata before rendering any curated row.
   // A malformed or conflicting receipt quarantines that slot's curated text.
   const dependency=Dependency.summarize(dependencySlots,matrixCatalog),counts=dependency.counts;
   const unknownFacts=new Set([...dependency.unknown_slots,...dependency.unknown_curated_fact_slots]);
   for(const {attachment,slot,scope,receipt:r} of dependencySlots){
     lines.push("", "Attachment "+attachment+" · "+(slot==="before"?"Before":"After"),"Capture scope: "+(scope.through_utc_date?"through "+scope.through_utc_date+" UTC":scope.mode==="all_frozen_dates"?"all frozen dates":"unknown")+" ("+scope.status+")","Receipt: "+r.status);
     if(r.status==="matched_captured_public_metadata_only"){
       matched++;lines.push("Public identity: "+r.item_id,"Source reference: "+(r.source_url||"Unavailable / omitted"),"Observed UTC: "+r.observed_at_utc,"Observation ID: "+r.observation_id,"Capture dates/status: "+r.captures.map(c=>c.date_utc+" "+c.collection_status).join(", "),"Body status: "+r.body_status,"Reported body SHA-256: "+(r.body_sha256||"Withheld / unavailable"));
     }else lines.push("Public identity/source reference: unknown or not admitted","Observed UTC / observation ID / body receipt: unknown");
     const context=unknownFacts.has(attachment+":"+slot)?null:facts(r,scope,matrixCatalog);if(context)curated++;
     lines.push("Curated captured-source fields (no later audit context):");
     for(const [k,label] of fields){const rows=context?.[k]||[];lines.push(label+": "+(rows.length?rows.map(f=>f.text+" ["+f.ids.join(", ")+"]").join(" | "):UNKNOWN));}
   }
   const sharedItems=dependency.same_item_slot_groups.filter(group=>group.length>1).length;
   const sharedBodies=dependency.exact_reported_body_reuse_slot_groups.length;
   lines.push("", "Captured dependency check (reported metadata only): "+counts.roots+" distinct captured item IDs / "+counts.matched+" admitted slots. Unknown slots: "+dependency.unknown_slots.length+"; admitted slots without matched curated fact metadata: "+dependency.unknown_curated_fact_slots.length+".");
   if(sharedItems||sharedBodies)lines.push("Warning: shared captured item groups: "+sharedItems+"; shared reported body fingerprint groups: "+sharedBodies+". Review before treating selected findings as separate evidence.");
   lines.push("Distinct captured item IDs do not establish independent scientific evidence, citation relationships or replication. Reported fingerprints are not locally rehashed.");
   const direction=includeDirection===true&&N.ACTIONS.includes(project.decision?.action)?project.decision.action:null;
   lines.push("", "Reader next action: "+(direction?direction+(project.imported===true?" (saved imported judgment; unverified, no execution)":" (saved user judgment; unverified, no execution)"):"Unknown / not included; private decision rationale and next test excluded."),"Limit: review scope and unknown fields manually before sharing. No send, monitoring or automatic action.");
   return {text:lines.join("\n"),selectedCount:choices.length,matchedCount:matched,curatedCount:curated,direction};
 }
 return {build};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=RadarHandoff;
