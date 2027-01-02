const assert=require("node:assert/strict"),N=require("./notebook.js"),R=require("./change_review.js");
const A="arxiv:3001.11111",B="arxiv:3001.22222",C="arxiv:3001.33333",D="arxiv:3001.44444";
const snapshots=Array.from({length:5},(_,i)=>({date:"2030-01-0"+(i+1),completed_at:"2030-01-0"+(i+1)+"T12:00:00.000001Z",status:i===4?"degraded":"ok"}));
const c={schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",semantic_support:"unassessed",snapshots,entities:{},versions:{},bodies:{}};
function add(id,letter,hash,days,title,body_status="captured",url="https://arxiv.org/abs/"+id.split(":")[1]){
 const obs="obs:"+letter.repeat(64),body_sha=hash.repeat(64);
 (c.entities[id]??=[]).push(obs);c.versions[obs]={id:obs,item_id:id,source:"arXiv cs.CL",kind:"paper_metadata",title,url,body_sha,body_status,captures:days,observed_at:snapshots[days[0]].date+"T11:00:00Z"};
 if(body_status==="captured")c.bodies[body_sha]="synthetic body "+hash;return obs;
}
const a=add(A,"a","1",[0,1],"A","captured","https://arxiv.org/abs/3001.11111v1");
const b=add(A,"b","1",[2],"A revised metadata");
const d=add(A,"d","2",[3],"A revised body");
add(B,"e","3",[0],"B");add(C,"f","4",[0],"C","withheld");add(C,"5","6",[2],"C revised");
add(D,"7","7",[0],"D");add(D,"8","8",[1],"D later");add(D,"9","9",[3],"D latest");
const state=N.load(null),p=N.create(state,"Saved question","private-id");
N.addEvidence(p,c,A,"2030-01-01");N.addEvidence(p,c,B,"2030-01-01");N.addEvidence(p,c,C,"2030-01-01");
const earlier=N.addEvidence(p,c,D,"2030-01-02");N.chooseVersion(earlier,N.history(c,D,"2030-01-02"),"after","obs:"+"7".repeat(64));
p.decision=N.prepareDecision(p,"watch","Reader note","Revisit if verified",A,"after");
const prior=JSON.stringify(state),r=R.review(p,c,"2030-01-05");
assert.equal(JSON.stringify(state),prior);
assert.deepEqual(r[0].events.map(x=>x.status),["same_observation_reobserved","same_body_hash_compared_metadata_changed","reported_body_hash_changed","not_reobserved_unknown"]);
assert.equal(r[0].baseline.source_version,"v1");assert.equal(r[0].latest_observed.observation,d);
assert.equal(r[0].target_reobserved,false);assert.equal(r[0].latest_vs_saved_after.status,"reported_body_hash_changed");
assert.equal(r[0].events[0].comparison_basis,"selected_saved_after");assert.equal(r[0].events[1].comparison_basis,"prior_observed_in_review_window");
assert.deepEqual(r[0].events[1].changed_fields,["title","url"]);
assert.equal(r[1].status,"not_reobserved_in_window_unknown");assert.equal(r[1].target_reobserved,false);
assert.equal(r[2].baseline.body_sha256,null);assert.equal(r[2].latest_vs_saved_after.status,"body_comparison_unavailable");
assert.equal(r[3].baseline_is_latest_at_saved_cutoff,false);assert.equal(r[3].events[1].comparison_basis,"selected_saved_after");
assert.ok(!JSON.stringify(r).includes("synthetic body"));assert.ok(!JSON.stringify(r).includes("Reader note"));
assert.throws(()=>R.review(p,c,"2030-01-06"));assert.throws(()=>R.review(p,c,"https://example.org"));
const mixed=structuredClone(p);mixed.evidence[0].asOf="";mixed.evidence[1].asOf="9999-12-31";mixed.evidence[2].after.bodySha="0".repeat(64);mixed.evidence[3].asOf="2030-01-05";
const unknown=R.review(mixed,c,"2030-01-05");
assert.deepEqual(unknown.map(x=>x.status),["no_fixed_saved_cutoff","saved_cutoff_unavailable","saved_after_unavailable_or_mismatched","target_not_later"]);
const malformed=structuredClone(c);malformed.versions[b].observed_at="2030-02-30T11:00:00Z";assert.equal(R.review(p,malformed,"2030-01-05")[0].status,"capture_metadata_invalid");
const duplicate=structuredClone(c);duplicate.versions[b].captures.push(1);duplicate.versions[b].observed_at="2030-01-02T11:00:00Z";assert.equal(R.review(p,duplicate,"2030-01-05")[0].status,"ambiguous_capture_membership");
function invalidRaw(mutator){
 const x=structuredClone(c);mutator(x);
 const item=R.review(p,x,"2030-01-05")[0];
 assert.equal(item.status,"capture_metadata_invalid");assert.equal(item.baseline,null);assert.deepEqual(item.events,[]);
}
// Claimed membership cannot predate an observation, or follow an exact
// microsecond cutoff on same day. Validate every declared membership.
invalidRaw(x=>{x.versions[a].observed_at="2030-01-02T11:00:00Z"});
invalidRaw(x=>{x.versions[b].observed_at="2030-01-03T12:00:00.000002Z"});
invalidRaw(x=>{x.versions[a].id="obs:"+"0".repeat(64)});
invalidRaw(x=>{x.versions[a].item_id=B});
invalidRaw(x=>{x.versions[a].captures=["0",1]});
invalidRaw(x=>{x.versions[a].captures=[0,0,1]});
invalidRaw(x=>{x.versions[a].captures=[0,99]});
invalidRaw(x=>{x.entities[A].push(a)});
invalidRaw(x=>{delete x.versions[a]});
// An unindexed same-item observation is malformed, not negative evidence.
invalidRaw(x=>{x.entities[A]=x.entities[A].filter(k=>k!==b)});
invalidRaw(x=>{delete x.entities[A]});
const orphanNoBody=structuredClone(c);orphanNoBody.entities[A]=[a];
Object.defineProperty(orphanNoBody.bodies,"1".repeat(64),{get(){throw Error("unexpected body access during orphan reconciliation")}});
assert.equal(R.review({evidence:[p.evidence[0]]},orphanNoBody,"2030-01-05")[0].status,"capture_metadata_invalid");
// Unrelated catalog omissions must not falsely invalidate the attached item.
const unrelatedOrphan=structuredClone(c);delete unrelatedOrphan.entities[B];
assert.equal(R.review(p,unrelatedOrphan,"2030-01-05")[0].status,"reviewed_observed_capture_window");
for(const [field,value] of [["title",{}],["source",12],["url",{url:"https://arxiv.org"}],["url","javascript:alert(1)"],["kind","other_source"]]){
 invalidRaw(x=>{x.versions[b][field]=value});
}
// Browser-side URL admission is conservative: no private host, IP literal,
// embedded credential, credential-like query key, email or token-like value.
for(const url of ["https://localhost/internal?token=secret","https://localhost./x","https://x.local/x","https://x.internal/x","https://x.onion/x","https://x.example/x",
 "https://127.0.0.1/x","https://0x7f000001/x","https://192.168.1.1/x","https://[::1]/x","https://8.8.8.8/x",
 "https://user:pass@arxiv.org/x","https://arxiv.org/x?%74oken=secret","https://arxiv.org/x?api-key=secret",
 "https://arxiv.org/x?credential=x","https://arxiv.org/x?signature=x","https://arxiv.org/x?auth=x",
 "https://arxiv.org/x?email=reader%40example.org","https://arxiv.org/sk-abcdefghijklmnop","https://arxiv.org\\@localhost/x"]){
 invalidRaw(x=>{x.versions[b].url=url});
}
const benignLocator=structuredClone(c);benignLocator.versions[b].url="https://arxiv.org/abs/3001.11111v2?view=abstract";
assert.equal(R.review(p,benignLocator,"2030-01-05")[0].status,"reviewed_observed_capture_window");
const nullLocator=structuredClone(c);nullLocator.versions[b].url=null;
assert.equal(R.review(p,nullLocator,"2030-01-05")[0].status,"reviewed_observed_capture_window");
// Contradictory membership at saved cutoff fails closed despite exact anchor.
const conflictingBase=structuredClone(c),newId="obs:"+"0".repeat(64);
conflictingBase.versions[newId]={...conflictingBase.versions[a],id:newId,observed_at:"2030-01-01T10:00:00Z",captures:[0],title:"contradictory"};
conflictingBase.entities[A].push(newId);
const conflict=R.review(p,conflictingBase,"2030-01-05")[0];
assert.equal(conflict.status,"ambiguous_capture_membership");assert.equal(conflict.baseline,null);assert.deepEqual(conflict.events,[]);
for(const bad of [null,"2030-02-30T12:00:00Z","2030-01-06T12:00:00Z","2030-01-05T25:00:00Z"]){
 const x=structuredClone(c);x.snapshots[4].completed_at=bad;assert.throws(()=>R.review(p,x,"2030-01-05"));
}
const equalCompletion=structuredClone(c);equalCompletion.versions[b].observed_at="2030-01-03T12:00:00.000001Z";
assert.equal(R.review(p,equalCompletion,"2030-01-05")[0].status,"reviewed_observed_capture_window");
const noBody=structuredClone(c);delete noBody.bodies["2".repeat(64)];assert.equal(R.review(p,noBody,"2030-01-05")[0].status,"capture_data_unavailable");
const badDates=structuredClone(c);badDates.snapshots[4].date="https://example.org";assert.throws(()=>R.review(p,badDates,"2030-01-05"));
console.log("PASS: read-only exact saved After, same observation and metadata/body transitions, missing target and interval unknown, withheld hash, selected older anchor, malformed/ambiguous data, explicit cutoff and no state mutation.");
