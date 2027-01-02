/* Synthetic tiny fixture, no captured source text or user data. */
const assert=require("node:assert/strict"), s=require("./search.js");
const v=(id,item_id,title,source,kind,captures,body_sha,observed_at)=>({id,item_id,title,source,kind,captures,body_sha,observed_at,body_status:"captured",url:"https://example.org/source",links:[]});
const synthetic={schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",semantic_support:"unassessed",
 snapshots:[{id:"s0",date:"2026-12-30",completed_at:"2026-12-30T13:00:00Z",count:2,status:"degraded",issues:[{source:"Missing Feed",status:"failed"}]},
 {id:"s1",date:"2026-12-31",completed_at:"2026-12-31T13:00:00Z",count:2,status:"degraded",issues:[{source:"Missing Feed",status:"failed"},{source:"Future Issue",status:"failed"}]}],
 entities:{"paper:bluewidget":["a","b"],"repo:bluewidget":["c"],"paper:other":["d"]},
 versions:{a:v("a","paper:bluewidget","BlueWidget: paper","Papers","paper_metadata",[0],"x","2026-12-30T12:00:00Z"),
 b:v("b","paper:bluewidget","BlueWidget: paper","Other Papers","paper_metadata",[1],"y","2026-12-31T12:00:00Z"),
 c:v("c","repo:bluewidget","BlueWidget repository","Git repositories","unassessed",[0],"z","2026-12-30T12:00:00Z"),
 d:v("d","paper:other","Other paper","Papers","paper_metadata",[1],"w","2026-12-31T12:00:00Z")},
 bodies:{x:"Measured early version",y:"Measured later version",z:"Repository description",w:"Other finding"},
 counts:{identities:3,unique_observations:4,memberships:4}};
const idx=s.index(synthetic),opts=(query,asOf=1,date="",source="",kind="")=>({query,asOf,date,source,kind});
assert.equal(s.search(idx,opts("")).length,3);
assert.equal(s.search(idx,opts("bluewidget")).length,2);
assert.equal(s.search(idx,opts("paper:bluewidget"))[0].id,"paper:bluewidget");
assert.equal(s.search(idx,opts("bluewidget",0,"2026-12-30"))[0].date,"2026-12-30");
assert.equal(s.search(idx,opts("bluewidget",0,"2026-12-31")).length,0);
assert.equal(s.history(idx,"paper:bluewidget",0).length,1);
assert.equal(s.history(idx,"paper:bluewidget",1).length,2);
assert.equal(s.search(idx,opts("",1,"","Missing Feed")).length,0);
assert.equal(s.coverage(idx,1,"","Missing Feed").issues.filter(i=>i.source==="Missing Feed").length,2);
assert.equal(s.search(idx,opts("",1,"","","unassessed")).length,1);
assert.equal(s.search(idx,opts("impossibleword")).length,0);
console.log("PASS: synthetic lexical match, identity distinction, as-of, date, history, failed-source and source-kind filtering");

assert.ok(s.search(idx,opts("bluewidget")).every(r=>r.match==="Matching alias · ambiguous"));
assert.equal(s.search(idx,opts("paper:bluewidget"))[0].match,"Exact identity");
assert.ok(s.search(idx,opts("paper bluewidget")).every(r=>r.match!=="Exact identity"));
assert.equal(s.search(idx,opts("???")).length,0);
assert.equal(s.search(idx,opts("   ")).length,3);
assert.deepEqual(s.sources(idx,0),[
 {name:"Git repositories",identities:1,issues:0},
 {name:"Missing Feed",identities:0,issues:1},
 {name:"Papers",identities:1,issues:0}]);
assert.ok(s.sources(idx,1).some(r=>r.name==="Future Issue"&&r.issues===1));
assert.ok(s.sources(idx,1).some(r=>r.name==="Other Papers"&&r.identities===1));
assert.equal(s.savedCount(idx,0,new Set(["paper:bluewidget","paper:other"])),1);
assert.equal(s.savedCount(idx,1,new Set(["paper:bluewidget","paper:other"])),2);
console.log("PASS: alias collision, exact raw ID, invalid punctuation, scoped sources/issues, shortlist as-of");
