/* Optional private-corpus integration test; needs ignored graph/title files. */
const assert=require("node:assert/strict"),t=require("./themes.js"),fs=require("fs");
const load=name=>JSON.parse(fs.readFileSync(__dirname+"/"+name,"utf8"));
const i=t.prepare(load("theme_graph.json"),load("title_map.json"));
assert.equal(i.nodes.size,1937);assert.equal(Object.keys(i.t.titles).length,1979);
assert.equal(i.clusters.length,131);assert.equal(i.g.counts.isolated_nodes,1534);assert.equal(i.g.excluded.length,42);
const r=t.filter(i,"manipulation","","large");assert.equal(r.length,1);assert.equal(r[0].size,29);
const v=t.selected(i,r[0].id,.25);assert.equal(v.nodes.length,29);assert.equal(v.edges.length,38);
const lo=t.selected(i,r[0].id,.15);assert.equal(lo.nodes.length,29);assert.equal(lo.edges.length,46);
const model=t.filter(i,"GLM-5.4","HF Trending Models","");assert.equal(model.length,1);assert.equal(model[0].size,22);
assert.ok(model[0].member_ids.includes("hfmodel:zai-org/GLM-5.4"));
assert.equal(t.filter(i,"GGUF","HF Trending Models","").length,2);
for(const c of i.clusters){ const v=t.selected(i,c.id,.25);assert.equal(t.layout(v).size,c.size);assert.ok(c.size<=29);assert.ok(v.nodes.every(n=>i.t.titles[n.id].title)); }
console.log("PASS: actual 1,979 title joins; 131 groups; 29-node/38-edge largest default; lower threshold 46 edges within same 29 nodes; actual GGUF/GLM source filters; every layout bounded.");
