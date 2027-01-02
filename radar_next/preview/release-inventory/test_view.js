"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
const api=require("./app.js"),a=require("./aggregate.json");
require("./aggregate.js");
assert.deepEqual(globalThis.RadarReleaseAggregate,a);
assert.equal(api.validateAggregate(a),a);
function canonical(o){
 if(Array.isArray(o))return "["+o.map(canonical).join(",")+"]";
 if(o!==null&&typeof o==="object")return "{"+Object.keys(o).sort().map(k=>JSON.stringify(k)+":"+canonical(o[k])).join(",")+"}";
 return JSON.stringify(o);
}
function hash(data){return crypto.createHash("sha256").update(data).digest("hex");}
const content={...a};delete content.aggregate_sha256;
assert.equal(hash(canonical(content)),a.aggregate_sha256);
assert.equal(a.release_inventory.memberships,695);assert.equal(a.release_inventory.distinct_exact_identities,260);
assert.equal(a.release_inventory.reobserved_contiguous+a.release_inventory.reobserved_after_gap,435);
assert.equal(api.PROXIES.reduce((n,k)=>n+a.by_capture_lane[k].memberships,0),487);
assert.deepEqual(api.timeSlice(a.release_inventory,"created","within_48h_of_capture"),{memberships:5,identities:4});
assert.deepEqual(api.timeSlice(api.slice(a,{lane:"repository_activity_proxy"}),"created","within_48h_of_capture"),{memberships:3,identities:2});
assert.deepEqual(api.timeSlice(api.slice(a,{lane:"model_registry_trending_proxy"}),"created","within_48h_of_capture"),{memberships:2,identities:2});
assert.equal(api.slice(a,{date:"2027-01-01"}).memberships,135);
assert.equal(api.slice(a,{lane:"configured_vendor_page_metadata",source:"Anthropic News"}).memberships,25);
assert.equal(api.slice(a,{lane:"repository_activity_proxy",source:"Anthropic News"}).memberships,0);
assert.equal(api.slice(a,{date:"2027-01-02"}).memberships,0);
assert.deepEqual(api.timeSlice(api.slice(a,{lane:"configured_vendor_page_metadata"}),"published","explicit_null"),{memberships:75,identities:15});
const html=fs.readFileSync(path.join(__dirname,"index.html"),"utf8");
assert.match(html,/5 recent-created memberships, 4 distinct identities/);
assert.match(html,/No fresh Jan 2 collection/);
assert.match(html,/owner-private JSON file/i);
assert.match(html,/<div class="scroll synthetic-scroll" role="region" aria-label="Synthetic release test comparison table; scroll horizontally if needed" tabindex="0"><table>/);
assert.match(html,/<\/table><\/div>\n  <p>The strict gate withheld/);
assert(!/https?:\/\//.test(html)); // no external network or private locator
for(const name of ["aggregate.js","app.js","style.css","aggregate.json"]){
 assert(fs.existsSync(path.join(__dirname,name)));assert(html.includes(name));
}
assert.equal(fs.readFileSync(path.join(__dirname,"aggregate.json"),"utf8"),
 fs.readFileSync(path.join(__dirname,"../../evals/release_inventory/dec28-jan1-aggregate.json"),"utf8"));
assert(!JSON.stringify(a).includes("identity_sha256"));
const app=fs.readFileSync(path.join(__dirname,"app.js"),"utf8");
assert(!/\b(fetch|XMLHttpRequest|localStorage|sessionStorage|innerHTML)\s*\(/.test(app));
assert(!/\.innerHTML\s*=/.test(app));
// Small synthetic private fixture. No real private ID included here.
const sid="snapshot:"+"1".repeat(64),id="2".repeat(64),oid="obs:"+"3".repeat(64);
const st={memberships:1,distinct_exact_identities:1,first_seen_in_selected_window:1,
 reobserved_contiguous:0,reobserved_after_gap:0,reported_published_timestamp_states:{explicit_null:1},
 reported_created_timestamp_states:{explicit_null:1},reported_published_timestamp_distinct_identity_counts:{explicit_null:1},
 reported_created_timestamp_distinct_identity_counts:{explicit_null:1}};
const syntheticAggregate={aggregate_sha256:"4".repeat(64),release_inventory:st,
 by_capture_lane:{configured_vendor_page_metadata:st},by_source_label:{"Anthropic News":st},by_capture_date_utc:{"2027-01-01":st},
 snapshots:[{snapshot_id:sid,completed_at:"2027-01-01T18:40:00+00:00",release_inventory:st,
 by_lane:{configured_vendor_page_metadata:st},by_source:{"Anthropic News":st}}]};
const cap={identity_sha256:id,snapshot_id:sid,observation_id:oid,captured_at:"2027-01-01T18:00:00+00:00",capture_date_utc:"2027-01-01",
 category:"releases",ledger_source_kind:"unassessed",capture_lane:"configured_vendor_page_metadata",source_label:"Anthropic News",
 capture_recurrence:"first_seen_in_window",reported_published:{state:"explicit_null",timestamp:null,age_seconds:null},
 reported_created:{state:"explicit_null",timestamp:null,age_seconds:null},published_field_semantics:"page_reported_publication_unassessed",
 created_field_semantics:"unassessed_created_field"};
const synthetic={schema_version:1,scope:"owner-private metadata-only index; never publish or commit",aggregate_sha256:syntheticAggregate.aggregate_sha256,
 identities:[{identity_sha256:id,owner_private_safe_identifier:null,captures:[cap]}],exact_identity_basis:"SHA256 of exact UTF8 item ID, safe recognized structured ID only when allowlisted; opaque IDs retained hash-only",
 raw_text_or_locator_included:false,actual_launch_verified:false,publication_eligible:false,index_sha256:"5".repeat(64)};
assert.equal(api.validatePrivate(synthetic,syntheticAggregate),synthetic);
assert.equal(api.privateSlice(synthetic,syntheticAggregate,{field:"published",state:"explicit_null"}).length,1);
assert.equal(api.privateSlice(synthetic,syntheticAggregate,{field:"created",state:"within_48h_of_capture"}).length,0);
for(const mutate of [
 x=>{x.aggregate_sha256="0".repeat(64);},
 x=>{x.identities[0].owner_private_safe_identifier="blog:https://example.invalid/?secret=token";},
 x=>{x.identities[0].captures[0].raw_summary="unexpected body";},
 x=>{x.identities[0].captures[0].capture_recurrence="reobserved_contiguous";},
 x=>{x.identities[0].captures[0].reported_created={state:"within_48h_of_capture",timestamp:"2027-01-01T17:00:00+00:00",age_seconds:3600};},
 x=>{x.identities[0].captures.push(x.identities[0].captures[0]);}
]){
 const bad=structuredClone(synthetic);mutate(bad);assert.throws(()=>api.validatePrivate(bad,syntheticAggregate));
}
const controls=Object.fromEntries(["date","lane","source","time","field"].map(k=>[k,{value:"selected"}]));
api.resetControls(k=>controls[k]);
assert.equal(controls.source.value,"all");assert.equal(controls.field.value,"published");
for(const badDate of ["2027-02-29T12:00:00+00:00","2027-02-31T12:00:00+00:00",
 "2027-01-01T24:00:00+00:00","2027-01-01T18:00:00X","2027-01-01T18:00:00.1234567+00:00"]){
 assert.throws(()=>api.utcMicros(badDate));
}
assert.equal(api.utcMicros("2027-01-01T18:00:00.000001+00:00")-api.utcMicros("2027-01-01T18:00:00+00:00"),1n);
function seal(obj){
 const x=structuredClone(obj);delete x.index_sha256;x.index_sha256=hash(canonical(x));
 return Buffer.from(canonical(x)+"\n");
}
function asRepo(){
 const x=structuredClone(synthetic),ag=structuredClone(syntheticAggregate),id=hash("ghrepo:owner/repo");
 const i=x.identities[0];i.identity_sha256=id;i.owner_private_safe_identifier="ghrepo:owner/repo";
 const row=i.captures[0];row.identity_sha256=id;row.capture_lane="repository_activity_proxy";row.source_label="GitHub Search";
 row.published_field_semantics="pushed_at_activity_not_release";row.created_field_semantics="repository_created_at";
 ag.by_capture_lane={repository_activity_proxy:st};ag.by_source_label={"GitHub Search":st};
 ag.snapshots[0].by_lane={repository_activity_proxy:st};ag.snapshots[0].by_source={"GitHub Search":st};
 return [x,ag];
}
(async()=>{
 const bytes=seal(synthetic);
 await api.verifyFile(bytes,hash(bytes),crypto.webcrypto);
 assert.equal((await api.verifyPrivateBytes(bytes,hash(bytes),syntheticAggregate,crypto.webcrypto)).identities.length,1);
 const dup=Buffer.from(bytes.toString().replace('"actual_launch_verified":false','"actual_launch_verified":false,"actual_launch_verified":false'));
 await assert.rejects(()=>api.verifyPrivateBytes(dup,hash(dup),syntheticAggregate,crypto.webcrypto));
 const wrongSelf=Buffer.from(canonical({...synthetic,index_sha256:"0".repeat(64)})+"\n");
 await assert.rejects(()=>api.verifyPrivateBytes(wrongSelf,hash(wrongSelf),syntheticAggregate,crypto.webcrypto));
 const [repo,repoAggregate]=asRepo(),goodRepo=seal(repo);
 await api.verifyPrivateBytes(goodRepo,hash(goodRepo),repoAggregate,crypto.webcrypto);
 repo.identities[0].owner_private_safe_identifier="ghrepo:other/repo";
 const forgedId=seal(repo);
 await assert.rejects(()=>api.verifyPrivateBytes(forgedId,hash(forgedId),repoAggregate,crypto.webcrypto));
 for(const mutate of [
  x=>{x.identities[0].captures[0].captured_at="2027-02-31T18:00:00+00:00";x.identities[0].captures[0].capture_date_utc="2027-02-31";},
  x=>{x.identities[0].captures[0].captured_at="2027-01-01T18:40:00.000001+00:00";},
  x=>{x.identities[0].captures[0].published_field_semantics="pushed_at_activity_not_release";},
  x=>{x.identities[0].captures[0].created_field_semantics="registry_createdAt";},
  x=>{x.identities[0].captures[0].reported_created={state:"within_48h_of_capture",timestamp:"2027-01-01T17:00:00+00:00",age_seconds:1};}
 ]){
  const bad=structuredClone(synthetic);mutate(bad);const b=seal(bad);
  await assert.rejects(()=>api.verifyPrivateBytes(b,hash(b),syntheticAggregate,crypto.webcrypto));
 }
 const invalidFirst=structuredClone(synthetic),alteredAggregate=structuredClone(syntheticAggregate);
 invalidFirst.identities[0].captures[0].capture_recurrence="reobserved_contiguous";
 for(const stats of [alteredAggregate.release_inventory,...Object.values(alteredAggregate.by_source_label),
  ...Object.values(alteredAggregate.by_capture_lane),...Object.values(alteredAggregate.by_capture_date_utc),
  alteredAggregate.snapshots[0].release_inventory,...Object.values(alteredAggregate.snapshots[0].by_source),...Object.values(alteredAggregate.snapshots[0].by_lane)]){
  stats.first_seen_in_selected_window=0;stats.reobserved_contiguous=1;
 }
 const forgedRecurrence=seal(invalidFirst);
 await assert.rejects(()=>api.verifyPrivateBytes(forgedRecurrence,hash(forgedRecurrence),alteredAggregate,crypto.webcrypto));
 await assert.rejects(()=>api.verifyFile(bytes,"0".repeat(64),crypto.webcrypto));
 await assert.rejects(()=>api.verifyFile(bytes,hash(bytes),null));
 // Optional owner-authorized exact local verification. No fixture path/digest or ID committed.
 const privatePath=process.env.RADAR_TEST_PRIVATE_INDEX,privatePin=process.env.RADAR_TEST_PRIVATE_SHA;
 if(privatePath||privatePin){
  assert(privatePath&&privatePin);
  const b=fs.readFileSync(privatePath);
  const index=await api.verifyPrivateBytes(b,privatePin,a,crypto.webcrypto);
  assert.equal(index.identities.length,260);
  const recent=api.privateSlice(index,a,{field:"created",state:"within_48h_of_capture"});
  assert.equal(recent.length,4);
  assert.equal(recent.reduce((n,i)=>n+i.captures.length,0),5);
  console.log("Exact owner-private metadata index verified locally (no IDs output)");
 }
 console.log("Release inventory static data, filters, privacy guards and hashes passed.");
})().catch(err=>{console.error(err.message);process.exitCode=1;});
