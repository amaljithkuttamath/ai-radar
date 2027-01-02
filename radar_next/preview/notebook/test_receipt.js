const assert=require("node:assert/strict"),N=require("./notebook.js"),R=require("./receipt.js");
const item="arxiv:3001.56789",hf="hfmodel:apiToken/opaqueSECRET12345",han="hn:123",bad="blog:https://owner.invalid/private?token=SECRET12345",withheld="arxiv:3002.12345",unicodeId="arxiv:３０01.56789",cfId="hn:12\u200b3";
const snapshots=[{date:"2030-01-01",status:"degraded"},{date:"2030-01-02",status:"ok"}];
const catalog={schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",snapshots,entities:{},versions:{},bodies:{}};
function add(id,letter,day,url,title,source,kind="paper_metadata",body_status="captured"){
 const obs="obs:"+letter.repeat(64),body_sha=letter.repeat(64);
 (catalog.entities[id]??=[]).push(obs);
 catalog.versions[obs]={id:obs,item_id:id,title,source,kind,observed_at:snapshots[day].date+"T11:00:00Z",captures:[day],body_sha,body_status,url};
 if(body_status==="captured")catalog.bodies[body_sha]="FULL PRIVATE BODY not included";return obs;
}
add(item,"a",0,"https://arxiv.org/abs/3001.56789v1","Unicode ＴＯＫＥＮ private-title\u200b https://private.invalid","arXiv cs.CL");
add(item,"b",1,"https://arxiv.org/abs/3001.56789?token=AUTH_SECRET","Title with password: PRIVATE123","arXiv cs.CL");
add(hf,"c",0,"https://huggingface.co/apiToken/opaqueSECRET12345","apiToken/opaqueSECRET12345 (HF Model)","HF Trending Models","unassessed","withheld");
add(han,"d",0,"https://owner.invalid/private","Public story","Hacker News","community");
add(bad,"e",0,"https://owner.invalid/private?token=SECRET12345","Private title","Other","unassessed");
add(withheld,"f",0,"https://arxiv.org/abs/3002.12345","Do not export title","HF Daily Papers","paper_metadata","withheld");
add(unicodeId,"1",0,"https://arxiv.org/abs/3001.56789","Unicode ID","arXiv cs.CL");
add(cfId,"2",0,"https://owner.invalid/private","Invisible ID","Hacker News","community");
const s=N.load(null),p=N.create(s,"PERSONAL QUESTION","private-project-id");
p.notes="PERSONAL PROJECT NOTE";p.experiment.stop="PERSONAL CRITERION";
const first=N.addEvidence(p,catalog,item,"2030-01-02");first.notes="PRIVATE EVIDENCE NOTE";first.claim.predicate="PRIVATE CLAIM";first.conditions="PRIVATE CONDITION";
N.addEvidence(p,catalog,hf,"2030-01-01");N.addEvidence(p,catalog,han,"2030-01-01");N.addEvidence(p,catalog,bad,"2030-01-01");N.addEvidence(p,catalog,withheld,"2030-01-01");N.addEvidence(p,catalog,unicodeId,"2030-01-01");N.addEvidence(p,catalog,cfId,"2030-01-01");
p.decision=N.prepareDecision(p,"watch","PRIVATE RATIONALE","PRIVATE REVISIT",item,"before");
const before=JSON.stringify(p),out=R.build(p,catalog),raw=JSON.stringify(out);
assert.equal(JSON.stringify(p),before);assert.ok(!out.reader_decision_direction);
assert.equal(out.evidence.length,7);assert.equal(out.evidence[0].before.source_url,"https://arxiv.org/abs/3001.56789v1");
assert.equal(out.evidence[0].before.source_version,"v1");assert.equal(out.evidence[0].before.captures[0].collection_status,"degraded");
assert.equal(out.evidence[0].after.source_url,null);assert.ok(!Object.hasOwn(out.evidence[0].after,"title"));assert.ok(!Object.hasOwn(out.evidence[0].before,"title"));assert.equal(out.evidence[0].before.title_status,"all_free_text_omitted");
assert.equal(out.evidence[0].before.source,"arxiv_feed");assert.equal(out.evidence[0].before.body_sha256_status,"reported_capture_metadata_unverified_bytes");
assert.equal(out.evidence[0].after.source_version,null);
assert.equal(out.evidence[1].after.status,"public_identity_not_admitted");
assert.equal(out.evidence[4].after.body_sha256,null);assert.equal(out.evidence[4].after.body_status,"withheld");
assert.equal(out.evidence[5].after.status,"public_identity_not_admitted");assert.equal(out.evidence[6].after.status,"public_identity_not_admitted");
assert.equal(out.evidence[2].after.item_id,han);assert.equal(out.evidence[2].after.source_url,null);
assert.equal(out.evidence[3].after.status,"public_identity_not_admitted");
for(const secret of ["PERSONAL","PRIVATE123","PRIVATE EVIDENCE","PRIVATE CLAIM","PRIVATE CONDITION","PRIVATE RATIONALE","PRIVATE REVISIT","private-project-id","FULL PRIVATE BODY","owner.invalid","AUTH_SECRET","SECRET12345","Private title","ＴＯＫＥＮ","private-title","private.invalid","opaqueSECRET12345","３０01","12\u200b3","Unicode ID","Invisible ID","arXiv cs.CL"])assert.ok(!raw.includes(secret),secret);
const opted=R.build(p,catalog,true);assert.deepEqual(opted.reader_decision_direction,{action:"watch",status:"user_judgment_unverified"});
assert.ok(!JSON.stringify(opted).includes("PRIVATE REVISIT"));
const unloaded=R.build(p,null);assert.equal(unloaded.evidence[0].before.status,"captured_corpus_not_loaded");assert.ok(!JSON.stringify(unloaded).includes(item));
const imported=JSON.parse(before);imported.evidence[0].before.bodySha="f".repeat(64);imported.evidence[0].after.title="secret title";
assert.equal(R.build(imported,catalog).evidence[0].before.status,"saved_reference_unavailable_or_mismatched");
assert.equal(R.build(imported,catalog).evidence[0].after.status,"saved_reference_unavailable_or_mismatched");
imported.evidence[0].asOf="9999-12-31";assert.equal(R.build(imported,catalog).evidence[0].before.status,"saved_cutoff_not_represented");
const missing=structuredClone(catalog);delete missing.bodies["a".repeat(64)];assert.equal(R.build(p,missing).evidence[0].before.status,"captured_reference_data_unavailable");
// Malformed matching capture metadata must not be echoed even in all-date scope.
const malformed=structuredClone(catalog),malformedEntry=structuredClone(p);
malformed.snapshots[0].date="https://private.invalid/date?token=DATESECRET";
malformedEntry.evidence[0].asOf="";
malformedEntry.evidence[0].before.date=malformed.snapshots[0].date;
const malformedReceipt=R.build(malformedEntry,malformed);
assert.equal(malformedReceipt.evidence[0].before.status,"exact_capture_metadata_unavailable");
assert.ok(!JSON.stringify(malformedReceipt).includes("DATESECRET"));
for(const date of ["2030-02-30","2030-01-01\n","2030-０１-01","https://private.invalid/SECRETDATE"]){
 const e=structuredClone(p);e.evidence[0].asOf=date;
 const result=R.build(e,catalog);assert.equal(result.evidence[0].capture_scope.status,"invalid_saved_cutoff");assert.equal(result.evidence[0].capture_scope.through_utc_date,null);assert.ok(!JSON.stringify(result).includes(date));
}
for(const date of ["2030-02-30","2030-13-01","2030-01-01\n","2030-01-０1"]){
 const c=structuredClone(catalog),e=structuredClone(p);c.snapshots[0].date=date;e.evidence[0].asOf="";e.evidence[0].before.date=date;
 assert.equal(R.build(e,c).evidence[0].before.status,"exact_capture_metadata_unavailable");
}
for(const time of ["2030-02-30T11:00:00Z","2030-01-01T24:00:00Z","2030-01-01T11:60:00Z","2030-01-01T11:00:60Z","2030-01-01T11:00:00Z\n","2030-01-01T11:00:00+05:00"]){
 const c=structuredClone(catalog);c.versions["obs:"+"a".repeat(64)].observed_at=time;
 assert.equal(R.build(p,c).evidence[0].before.status,"exact_capture_metadata_unavailable");
}
const invalidHash=structuredClone(catalog),invalidHashProject=structuredClone(p);
invalidHash.versions["obs:"+"a".repeat(64)].body_sha="a".repeat(64)+"\n";
invalidHash.bodies["a".repeat(64)+"\n"]="x";invalidHashProject.evidence[0].before.bodySha="a".repeat(64)+"\n";
assert.equal(R.build(invalidHashProject,invalidHash).evidence[0].before.status,"exact_capture_metadata_unavailable");
// A valid-looking false body hash is only reported metadata, not rehashed proof.
const falseHash=R.build(p,catalog).evidence[0].before;
assert.equal(falseHash.body_sha256,"a".repeat(64));assert.equal(falseHash.body_sha256_status,"reported_capture_metadata_unverified_bytes");
assert.throws(()=>N.parseImport(raw));assert.ok(N.parseImport(JSON.stringify(s)).evidence.length===7);
console.log("PASS: metadata-only receipt, exact loaded matches, typed public locators, no notes/project/private URL/token/body, explicit unknowns and withheld hash, optional action only, project format unchanged.");
