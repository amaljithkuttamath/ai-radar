"use strict";
const assert=require("node:assert/strict"), s=require("./ranked_search.js");
const snapshots=[
  {id:"s0",date:"2026-12-30",completed_at:"2026-12-30T18:00:00.000001Z",status:"degraded",issues:[]},
  {id:"s1",date:"2026-12-31",completed_at:"2026-12-31T18:00:00.000001Z",status:"degraded",issues:[]}
];
const v=(id,item_id,title,source,kind,captures,body,extra={})=>({id,item_id,title,source,kind,captures,
  body_sha:id,body_status:"captured",observed_at:snapshots[captures[0]].date+"T12:00:00.000001Z",
  url:"https://example.org/"+id,links:[],published_at:null,_body:body,...extra});
const a=v("a","paper:bluewidget","BlueWidget: sparse attention", "Papers","paper_metadata",[0],
  "The method reduces GPU memory for long context.");
const b=v("b","repo:bluewidget","BlueWidget repository", "Git repositories","unassessed",[0],
  "Repository release notes, source code and artifact details.");
const d=v("d","paper:other","Other sparse attention method", "Papers","paper_metadata",[0],
  "The baseline method evaluates memory and context.");
const hidden=v("hidden","paper:hidden","Withheld title","Papers","paper_metadata",[0],
  "top-secret withheld zebra phrase",{body_status:"withheld_sensitive"});
const later=v("later","paper:bluewidget","BlueWidget: multimodal future rollout","Other Papers","paper_metadata",[1],
  "Future release zygomorphy.",
  {future_metadata_unrelated:"private unseen field"});
const otherLater=v("future","paper:future","Sparse attention future context","Papers","paper_metadata",[1],
  "BlueWidget sparse attention memory context memory context memory context");
const build=(rows,snaps=snapshots)=>{
  const data={schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",
    semantic_support:"unassessed",entities:{},versions:{},bodies:{},snapshots:snaps.map(x=>({...x,count:0})),
    counts:{identities:0,unique_observations:rows.length,memberships:0}};
  for(const original of rows) {
    const {_body,...version}=original;
    data.versions[version.id]=version;
    data.bodies[version.body_sha]=_body;
    (data.entities[version.item_id]??=[]).push(version.id);
    for(const i of version.captures){data.snapshots[i].count++;data.counts.memberships++;}
  }
  data.counts.identities=Object.keys(data.entities).length;
  return data;
};
const before=build([a,b,d,hidden],snapshots.slice(0,1)), full=build([a,b,d,hidden,later,otherLater]);
const early=s.index(before), all=s.index(full);
const opts=(query,asOf=0,more={})=>({query,asOf,...more});

// Natural language routes to ranked evidence, short ID/name stays lookup.
assert.equal(s.intent("What did BlueWidget say about memory in long contexts?"),"ranked");
assert.equal(s.intent("BlueWidget"),"lookup");
assert.equal(s.intent("paper:bluewidget"),"lookup");
assert.equal(s.intent(""),"browse");
assert.equal(s.intent("long natural language query with many words","lookup"),"lookup");
const exact=s.search(all,opts("paper:bluewidget"));
assert.equal(exact.results.length,1);
assert.equal(exact.results[0].id,"paper:bluewidget");
assert.equal(exact.results[0].match,"Exact captured ID");
const alias=s.search(all,opts("BlueWidget"));
assert.ok(alias.results.some(r=>r.id==="repo:bluewidget"));
assert.ok(alias.results.some(r=>r.id==="paper:bluewidget"));
assert.ok(alias.results.every(r=>!r.match.includes("Exact captured ID")));
const natural=s.search(all,opts("How did BlueWidget reduce memory usage in sparse attention?"));
assert.equal(natural.intent,"ranked");
assert.equal(natural.results[0].id,"paper:bluewidget");
assert.ok(natural.results[0].ranking_basis.includes("not_confidence"));
assert.ok(natural.interpretation.includes("no answer"));

// Future rows with extreme lexical overlap must NOT change prior scores,
// candidate set, order, excerpts, scope stats or alias ranking.
for(const query of ["How did BlueWidget reduce memory usage in sparse attention?",
  "BlueWidget","paper:bluewidget",""]) {
  assert.deepEqual(s.search(all,opts(query)),s.search(early,opts(query)));
}
assert.deepEqual(s.history(all,"paper:bluewidget",opts("")),s.history(early,"paper:bluewidget",opts("")));
assert.equal(s.search(all,opts("What happened in the future zygomorphy rollout?")).results.length,0);
const futureScoped=s.search(all,opts("What happened in the future zygomorphy rollout?",1));
assert.ok(futureScoped.results.some(r=>r.version==="later"));
// Generic alias "future" can outrank the actual distinctive term: lexical
// candidate ranking is not entailment and must expose this distractor.
assert.equal(futureScoped.results[0].version,"future");
assert.ok(!JSON.stringify(s.history(all,"paper:bluewidget",opts("",0))).includes("future_metadata_unrelated"));

// Exact as-of, date, source and kind dropdowns apply to scores AND expanded history.
assert.equal(s.search(all,opts("",0,{date:"2026-12-31"})).results.length,0);
assert.equal(s.search(all,opts("BlueWidget",1,{date:"2026-12-31"})).results[0].version,"later");
assert.equal(s.search(all,opts("BlueWidget",1,{source:"Git repositories"})).results[0].id,"repo:bluewidget");
assert.ok(s.search(all,opts("",1,{kind:"unassessed"})).results.every(r=>r.kind==="unassessed"));
assert.equal(s.search(all,opts("",1,{source:"nonexistent"})).results.length,0);
assert.deepEqual(s.history(all,"paper:bluewidget",opts("",1,{date:"2026-12-31"})).map(v=>v.id),["later"]);
assert.deepEqual(s.history(all,"paper:bluewidget",opts("",1,{source:"Papers"})).map(v=>v.id),["a"]);
assert.deepEqual(s.history(all,"paper:bluewidget",opts("",1,{kind:"unassessed"})),[]);
assert.equal(s.search(all,opts("",1,{date:"2026-12-30"})).results.length,4);

// Withheld bodies not tokenized. No invented synonym guarantee or answer;
// irrelevant unshared terms return zero instead of forced evidence.
assert.equal(s.search(all,opts("top-secret withheld zebra phrase",1,{mode:"ranked"})).results.length,0);
assert.equal(s.search(all,opts("How does this automobile evacuation mechanism operate?",1)).results.length,0);
// Query only equivalent in meaning, not vocabulary, is not semantic retrieval.
assert.equal(s.search(all,opts("How are recollection capacities diminished?",1)).results.length,0);
assert.equal(s.search(all,opts("???",1)).results.length,0);
for(const bad of [-1,2,1.5,false,true,null,undefined,""," "]) {
  assert.throws(()=>s.search(all,{query:"BlueWidget",asOf:bad}),/Explicit valid asOf/);
}
assert.throws(()=>s.search(all,opts("BlueWidget",0,{mode:"magic"})),/Unknown search mode/);

// Microsecond cutoff, malformed capture and duplicate membership fail closed.
const lateByOneMicro=v("bad","paper:bad","Later","Papers","paper_metadata",[0],"too late",
  {observed_at:"2026-12-30T18:00:00.000002Z"});
assert.throws(()=>s.index(build([lateByOneMicro],snapshots.slice(0,1))),/Out-of-cutoff/);
const duplicated=v("dup","paper:dup","Duplicate","Papers","paper_metadata",[0,0],"duplicate");
assert.throws(()=>s.index(build([duplicated],snapshots.slice(0,1))),/Invalid observation/);
console.log("PASS: ranked routing, exact/alias identity distinction, scoped BM25/IDF future invariance, strict date/source/kind history, withheld bodies, lexical synonym limitation, microsecond cutoff and duplicate membership");

