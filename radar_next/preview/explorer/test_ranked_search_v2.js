"use strict";
const assert=require("node:assert/strict"),base=require("./ranked_search.js"),v2=require("./ranked_search_v2.js");
const data={schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",
  semantic_support:"unassessed",snapshots:[{id:"s",date:"2026-12-30",completed_at:"2026-12-30T18:00:00Z",count:1}],
  entities:{"paper:example":["v"]},versions:{v:{id:"v",item_id:"paper:example",title:"Example: sparse attention",
    source:"Papers",kind:"paper_metadata",body_sha:"x",body_status:"captured",captures:[0],
    observed_at:"2026-12-30T12:00:00Z",url:"https://example.org/research",links:[]}},
  bodies:{x:"Sparse attention memory and retrieval."},counts:{identities:1,unique_observations:1,memberships:1}};
const index=v2.index(data),opts={mode:"ranked",asOf:0};
for(const query of ["","   ","2026-12-30","December 30th","as of 31 Dec 2026","January 1 to January 2",
  "earliest latest", "today", "last week", "2026-12-30T18:00:00Z","December 31 UTC","???"]) {
  const result=v2.search(index,{...opts,query});
  assert.equal(result.status,"needs_topic",query);
  assert.equal(result.results.length,0);
  assert.ok(result.guidance.includes("as-of/date"));
}
assert.throws(()=>v2.search(index,{query:"Example",asOf:0}),/Explicit ranked/);
assert.throws(()=>v2.search(index,{query:"Example",mode:"lookup",asOf:0}),/Explicit ranked/);
assert.throws(()=>v2.search(index,{query:"December",mode:"ranked"}),/Explicit valid asOf/);
const request={...opts,query:"What were the latest sparse attention results on January 1?"};
const result=v2.search(index,request), original=base.search(index,request);
assert.deepEqual(result.results,original.results); // wrapper never reorders frozen candidate
assert.equal(result.scope.asOf,0);
assert.equal(result.scope.date,"");
assert.equal(result.displayLabel,"Ranked lexical research leads");
assert.ok(result.interpretation.includes("earliest/latest"));
assert.equal(v2.search(index,{...request,date:"2027-01-01"}).results.length,0);
assert.equal(v2.search(index,{...opts,query:"paper:example"}).status,"research_leads");
const noHits=v2.search(index,{...opts,query:"Zygomorphy"});
assert.equal(noHits.status,"no_lexical_leads");
console.log("PASS: explicit opt-in wrapper rejects empty/date-only, preserves frozen ranking, enforces explicit cutoff/date, labels no temporal/semantic answer");
