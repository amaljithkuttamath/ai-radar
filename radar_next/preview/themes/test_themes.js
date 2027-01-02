const assert=require("node:assert/strict"),t=require("./themes.js");
const n=(id,community_id,source,document_kind)=>({id,community_id,source,document_kind});
const a=n("paper:a","theme:01","Paper feed","paper_abstract"),b=n("paper:b","theme:01","Paper feed","paper_abstract"),
 c=n("repo:c","theme:01","Repo feed","repository_description"),d=n("paper:d",null,"Paper feed","paper_abstract");
const edge=(source,target,cosine,default_community_edge)=>({source,target,cosine,default_community_edge,shared_terms:["test"]});
const ab=edge(a.id,b.id,.4,true),bc=edge(b.id,c.id,.29,true),ac=edge(a.id,c.id,.17,false),outside=edge(d.id,a.id,.2,false);
const graph={schema_version:1,graph_kind:"exploratory_lexical_theme_map_not_semantic_citation_or_quality",external_coverage:"unassessed",compact_sha256:"fixture",
 counts:{admitted_nodes:4,excluded_nodes:1,distinct_exact_ids:5,communities_size_ge_2:1,lexical_edges:2,exploration_edges_at_min_threshold:4},
 nodes:[a,b,c,d],excluded:[{item_id:"x"}],edges:[ab,bc],exploration_edges:[ab,bc,ac,outside],
 communities:[{id:"theme:01",size:3,member_ids:[a.id,b.id,c.id],title_terms:[{term:"learn"}],source_counts:{"Paper feed":2,"Repo feed":1},edge_count:2}]};
const titles={schema_version:1,graph_compact_sha256:"fixture",titles:Object.fromEntries([a,b,c,d,{id:"x"}].map(v=>[v.id,{title:v.id,date:"2030-01-01"}]))};
const i=t.prepare(graph,titles);
assert.equal(t.filter(i,"learn","Repo feed","small").length,1);
assert.equal(t.filter(i,"learn","other feed","small").length,0);
const v=t.selected(i,"theme:01",.25);assert.equal(v.nodes.length,3);assert.equal(v.edges.length,2);
const low=t.selected(i,"theme:01",.15);assert.equal(low.nodes.length,3);assert.equal(low.edges.length,3);
assert.ok(low.edges.every(e=>e.source!==d.id&&e.target!==d.id));
assert.deepEqual([...t.layout(v)], [...t.layout(low)]);
assert.equal(t.selected(i,"not found",.25),null);
assert.throws(()=>t.prepare({...graph,communities:[{...graph.communities[0],size:30}]},titles));
console.log("PASS: synthetic source/size/term filters; bounded selected subgraph; no outside node at lower threshold; deterministic layout; invalid graph refusal.");
