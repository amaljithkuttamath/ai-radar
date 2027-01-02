"use strict";
/* Pure metadata grouping, not a citation/semantic graph or authentication.
 * Input: exact selection capsule from local receipt builder, fixed bundled
 * matrix catalog. No input graph edges, body bytes or source reads. */
const RadarDependency=(()=>{
 const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
 const exact=(o,keys)=>o!==null&&typeof o==="object"&&!Array.isArray(o)&&Object.keys(o).length===keys.length&&keys.every(k=>own(o,k));
 const match=(re,s)=>typeof s==="string"&&re.test(s)&&s===s.trim();
 const hex=s=>match(/^[a-f0-9]{64}$/,s)&&s!=="0".repeat(64);
 const obs=s=>match(/^obs:[a-f0-9]{64}$/,s)&&hex(s.slice(4));
 const fact=s=>match(/^fact:[a-f0-9]{64}$/,s)&&hex(s.slice(5));
 const day=s=>{
  if(!match(/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/,s)||s.startsWith("0000-"))return false;
  const d=new Date(s+"T00:00:00.000Z");return !Number.isNaN(d.getTime())&&d.toISOString().slice(0,10)===s;
 };
 const timestamp=s=>{
  if(!match(/^[0-9]{4}-[0-9]{2}-[0-9]{2}T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\.[0-9]{1,6})?(?:Z|\+00:00)$/,s))return false;
  return day(s.slice(0,10));
 };
 const scopeKeys=["mode","through_utc_date","status"];
 const receiptKeys=["status","item_id","source","source_category","source_url","source_version","title_status","source_url_status","source_version_status","observation_id","observed_at_utc","captures","body_status","body_sha256","body_sha256_status"];
 const fields=["task","actor","metric","denominator","baseline","conditions","adverse","uncertainty"];
 const publicId=r=> match(/^arxiv:[0-9]{2}(?:0[1-9]|1[0-2])\.[0-9]{4,5}$/,r.item_id)&&r.source_category==="paper_metadata"&&["arxiv_feed","hf_daily_papers"].includes(r.source)||
   match(/^hn:[0-9]{1,16}$/,r.item_id)&&r.source_category==="community"&&r.source==="hacker_news";
 function validPublicMetadata(r){
  if(!publicId(r)||r.title_status!=="all_free_text_omitted")return false;
  if(r.source_url===null)return r.source_url_status==="omitted_or_unavailable"&&r.source_version===null&&r.source_version_status==="unknown_not_recorded";
  if(!match(/^https:\/\/arxiv\.org\/abs\/[0-9]{2}(?:0[1-9]|1[0-2])\.[0-9]{4,5}(?:v[1-9][0-9]{0,5})?$/,r.source_url)||
    r.source_category!=="paper_metadata"||r.source_url_status!=="exact_captured_allowlisted_locator")return false;
  const m=/^https:\/\/arxiv\.org\/abs\/([0-9]{2}(?:0[1-9]|1[0-2])\.[0-9]{4,5})(v[1-9][0-9]{0,5})?$/.exec(r.source_url);
  if(!m||"arxiv:"+m[1]!==r.item_id)return false;
  const version=m[2]||null;
  return r.source_version===version&&r.source_version_status===(version?"explicit_in_captured_locator":"unknown_not_recorded");
 }
 function slotKey(s){
  return Number.isInteger(s?.attachment)&&s.attachment>=1&&s.attachment<=100&&["before","after"].includes(s.slot)?s.attachment+":"+s.slot:null;
 }
 function valid(s){
  if(!exact(s,["attachment","slot","scope","receipt"])||!slotKey(s))return false;
  const r=s.receipt,c=s.scope;
  if(!exact(c,scopeKeys)||c.status!=="selected_scope_represented"||
     !(c.mode==="through_utc_date"&&day(c.through_utc_date)||c.mode==="all_frozen_dates"&&c.through_utc_date===null))return false;
  if(!exact(r,receiptKeys)||r.status!=="matched_captured_public_metadata_only"||!validPublicMetadata(r)||!obs(r.observation_id)||
    !timestamp(r.observed_at_utc)||!["captured","empty","withheld"].includes(r.body_status))return false;
  if(r.body_status==="withheld"?r.body_sha256!==null||r.body_sha256_status!=="omitted_withheld_body":
     !hex(r.body_sha256)||r.body_sha256_status!=="reported_capture_metadata_unverified_bytes")return false;
  if(!Array.isArray(r.captures)||!r.captures.length||r.captures.some(x=>!exact(x,["date_utc","collection_status"])||
     !day(x.date_utc)||!["ok","degraded","failed","unknown"].includes(x.collection_status)||
     x.date_utc<r.observed_at_utc.slice(0,10)||(c.through_utc_date&&x.date_utc>c.through_utc_date)))return false;
  return new Set(r.captures.map(x=>x.date_utc)).size===r.captures.length;
 }
 function selectedFacts(s,catalog){
  const r=s.receipt,c=s.scope;
  if(r.body_status!=="captured"||catalog?.schema_version!==1||catalog.mode!=="curated_comparison_not_semantic_review"||
   catalog.publication_eligible!==false||!catalog.items||!own(catalog.items,r.item_id))return [];
  const i=catalog.items[r.item_id];
  if(!i||typeof i!=="object"||Array.isArray(i)||i.item_id!==r.item_id||i.observation!==r.observation_id||i.body_sha!==r.body_sha256||
    !day(i.capture_date)||!r.captures.some(x=>x.date_utc===i.capture_date)||
    c.through_utc_date&&i.capture_date>c.through_utc_date||!hex(i.packet_sha256))return [];
  const refs=new Map();
  for(const key of fields){
   if(!Array.isArray(i.fields?.[key]))return [];
   for(const f of i.fields[key]){
    if(f?.basis==="post_replay")continue;
    if(f?.basis!=="captured"||!Array.isArray(f.refs)||!f.refs.length||new Set(f.refs).size!==f.refs.length)return [];
    for(const k of f.refs){
     if(typeof k!=="string"||!own(i.receipts||{},k))return [];
     const v=i.receipts[k];
     if(!fact(v?.receipt_id)||!hex(v.span_sha256)||!Number.isSafeInteger(v.start)||!Number.isSafeInteger(v.end)||v.start<0||v.end<=v.start)return [];
     const signature=JSON.stringify([r.item_id,r.observation_id,r.body_sha256,v.start,v.end,v.span_sha256,i.packet_sha256]);
     if(refs.has(v.receipt_id)&&refs.get(v.receipt_id)!==signature)return [];
     refs.set(v.receipt_id,signature);
    }
   }
  }
  return [...refs].sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0);
 }
 const inc=(m,k,v)=>{if(!m.has(k))m.set(k,[]);m.get(k).push(v);};
 const groups=m=>[...m.values()].map(x=>[...x].sort()).sort((a,b)=>a.join("|")<b.join("|")?-1:a.join("|")>b.join("|")?1:0);
 function summarize(selection,catalog){
  if(!Array.isArray(selection)||selection.length<1||selection.length>5)throw Error("Select 1–5 exact receipt slots.");
  const keys=selection.map(slotKey);
  if(keys.some(x=>x===null)||new Set(keys).size!==keys.length)throw Error("Unique attachment slots required.");
  const invalid=new Set(), obsGroups=new Map(), factGroups=new Map();
  for(const s of selection){
   const k=slotKey(s);if(!valid(s)){invalid.add(k);continue;}
   const r=s.receipt;
   inc(obsGroups,r.observation_id,{key:k,signature:JSON.stringify([r.item_id,r.body_status,r.body_sha256,r.observed_at_utc,r.source,r.source_category,r.source_url,r.source_version])});
  }
  // Reused observation ID must retain identity/body/time/source/locator/version. Conflicts quarantine
  // all involved slots; signature does not assert independent retrieval.
  for(const rows of obsGroups.values())if(new Set(rows.map(x=>x.signature)).size!==1)for(const row of rows)invalid.add(row.key);
  const roots=new Map(),observations=new Map(),bodies=new Map(),curated=new Map();
  for(const s of selection){
   const k=slotKey(s);if(invalid.has(k))continue; const r=s.receipt;
   inc(roots,r.item_id,k);inc(observations,r.observation_id,k);
   if(r.body_status==="captured")inc(bodies,r.body_sha256,k);
   const facts=selectedFacts(s,catalog);curated.set(k,facts);
   for(const [id,signature] of facts)inc(factGroups,id,{key:k,signature});
  }
  const factConflict=new Set();
  for(const rows of factGroups.values())if(new Set(rows.map(x=>x.signature)).size!==1)for(const row of rows)factConflict.add(row.key);
  const factUnknown=[...curated].filter(([k,v])=>!v.length||factConflict.has(k)).map(([k])=>k).sort();
  return {schema_version:1,decision:"HOLD",basis:"matched_reported_capture_metadata_only",semantic_support:"unassessed",independent_studies:"unassessed",citation_relationships:"unassessed",
   counts:{slots:selection.length,matched:selection.length-invalid.size,roots:roots.size,observations:observations.size,
     fact_slots:curated.size-factUnknown.length,body_reuse:[...bodies.values()].filter(x=>x.length>1).length},
   same_item_slot_groups:groups(roots),same_observation_slot_groups:groups(observations),
   exact_reported_body_reuse_slot_groups:groups(new Map([...bodies].filter(([,v])=>v.length>1))),
   unknown_slots:[...invalid].sort(),unknown_curated_fact_slots:factUnknown,
   limitation:"Distinct captured item IDs are not independent studies. Exact reported hashes are not locally rehashed; shared hash is not proof of common authorship. Receipt metadata is not semantic proof."};
 }
 return {summarize};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=RadarDependency;
