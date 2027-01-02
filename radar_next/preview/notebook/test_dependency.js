"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs");
const {summarize}=require("./dependency.js");
const {cases}=JSON.parse(fs.readFileSync(__dirname+"/dependency_fixture.json","utf8"));
const hash=c=>c.repeat(64),id=n=>"arxiv:2612.0000"+n;
const fields=()=>Object.fromEntries(["task","actor","metric","denominator","baseline","conditions","adverse","uncertainty"].map(k=>[k,[]]));
function slot(n=1,attachment=n,label="after",obs="a",body="b"){
 return {attachment,slot:label,scope:{mode:"through_utc_date",through_utc_date:"2027-01-01",status:"selected_scope_represented"},
 receipt:{status:"matched_captured_public_metadata_only",item_id:id(n),source:"arxiv_feed",source_category:"paper_metadata",source_url:null,source_version:null,title_status:"all_free_text_omitted",source_url_status:"omitted_or_unavailable",source_version_status:"unknown_not_recorded",observation_id:"obs:"+hash(obs),observed_at_utc:"2026-12-30T01:00:00Z",captures:[{date_utc:"2026-12-30",collection_status:"ok"}],body_status:"captured",body_sha256:hash(body),body_sha256_status:"reported_capture_metadata_unverified_bytes"}};
}
function entry(s,identifier="c"){
 const r=s.receipt;const f=fields();f.metric.push({basis:"captured",text:"fabricated",refs:["alpha"]});
 return {item_id:r.item_id,observation:r.observation_id,body_sha:r.body_sha256,capture_date:"2026-12-30",packet_sha256:hash("d"),receipts:{alpha:{receipt_id:"fact:"+hash(identifier),start:0,end:8,span_sha256:hash("e")}},fields:f};
}
function catalog(slots){
 return {schema_version:1,mode:"curated_comparison_not_semantic_review",publication_eligible:false,items:Object.fromEntries(slots.map((s,i)=>[s.receipt.item_id,entry(s,i?"f":"c")]))};
}
const first=()=>slot();
function locator(r,version=null){
 r.source_url="https://arxiv.org/abs/"+r.item_id.slice(6)+(version||"");
 r.source_url_status="exact_captured_allowlisted_locator";
 r.source_version=version;
 r.source_version_status=version?"explicit_in_captured_locator":"unknown_not_recorded";
}
function input(name){
 let s=[first()],c=catalog(s),r=s[0].receipt;
 switch(name){
 case "same_item_same_observation_two_slots": s.push(slot(1,1,"before")); break;
 case "same_item_different_versions": s.push(slot(1,1,"before","f","e")); break;
 case "distinct_items_distinct_bodies": s.push(slot(2,2,"after","f","a"));c=catalog(s);break;
 case "distinct_items_exact_body_reuse": s.push(slot(2,2,"after","f","b"));c=catalog(s);break;
 case "duplicate_capture_membership":r.captures.push({...r.captures[0]});break;
 case "future_membership":r.captures[0].date_utc="2027-01-02";break;
 case "unrepresented_cutoff":s[0].scope.status="saved_cutoff_not_represented";break;
 case "unsupported_identity":r.item_id="unsupported:opaque";break;
 case "withheld_hash":r.body_status="withheld";r.body_sha256=null;r.body_sha256_status="omitted_withheld_body";break;
 case "forged_observation_reused_across_items":s.push(slot(2,2,"after","a","b"));c=catalog(s);break;
 case "catalog_span_malformed":c.items[id(1)].receipts.alpha.end=0;break;
 case "catalog_fact_id_malformed":c.items[id(1)].receipts.alpha.receipt_id="forged";break;
 case "catalog_wrong_body":c.items[id(1)].body_sha=hash("f");break;
 case "unsupported_edges_or_cycle":s[0].edges=[["slot","slot"]];break;
 case "post_replay_only":c.items[id(1)].fields.metric=[{basis:"post_replay",text:"later"}];break;
 case "unknown_receipt":s[0].receipt={status:"saved_reference_unavailable_or_mismatched"};break;
 case "fact_identifier_conflicting_roots":s.push(slot(2,2,"after","f","a"));c=catalog(s);c.items[id(2)].receipts.alpha.receipt_id=c.items[id(1)].receipts.alpha.receipt_id;break;
 case "null_catalog_item":c.items[id(1)]=null;break;
 case "contradictory_source_same_observation":s.push(slot(1,1,"before"));s[1].receipt.source="hf_daily_papers";break;
 case "contradictory_locator_same_observation":s.push(slot(1,1,"before"));locator(s[1].receipt);break;
 case "contradictory_version_same_observation":s.push(slot(1,1,"before"));locator(r,"v1");locator(s[1].receipt,"v2");break;
 case "date_scope_memberships_differ_same_observation":s.push(slot(1,1,"before"));s[1].scope.through_utc_date="2026-12-30";r.captures.push({date_utc:"2027-01-01",collection_status:"degraded"});break;
 case "invalid_title_status":r.title_status="untrusted text";break;
 case "malformed_locator":locator(r);r.source_url+="?token=secret";break;
 case "inconsistent_locator_status":locator(r);r.source_url_status="omitted_or_unavailable";break;
 case "inconsistent_version_status":locator(r,"v2");r.source_version_status="unknown_not_recorded";break;
 case "valid_explicit_version_locator":locator(r,"v2");break;
 default:throw Error("Missing fixture case");
 }
 return [s,c];
}
for(const f of cases){
 const [s,c]=input(f.name),out=summarize(s,c);
 const {name,...expected}=f;
 assert.deepEqual(out.counts,expected,name);
 assert.equal(out.decision,"HOLD");
 assert.equal(out.independent_studies,"unassessed");
 assert.equal(out.semantic_support,"unassessed");
 assert.equal(out.citation_relationships,"unassessed");
 assert.equal(out.unknown_slots.length,expected.slots-expected.matched);
 assert.equal(out.unknown_curated_fact_slots.length,expected.matched-expected.fact_slots);
 assert.deepEqual(summarize([...s].reverse(),c),out,name+" permutation");
 // No actual IDs, fact hashes, body hashes or source text in grouping output.
 assert(!JSON.stringify(out).includes("arxiv:"));
 assert(!JSON.stringify(out).includes("fabricated"));
}
assert.throws(()=>summarize([first(),first()],catalog([first()])));
assert.throws(()=>summarize([],{}));
console.log(cases.length+" predeclared fabricated cases passed, plus permutation and duplicate-slot checks.");
