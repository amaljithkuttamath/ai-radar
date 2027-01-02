const assert=require("node:assert/strict"), n=require("./notebook.js"), handoff=require("../explorer/batch.js");
const a="arxiv:1234.56789",b="arxiv:9876.54321",c="hfmodel:team/example",d="arxiv:missing";
const S=[{date:"2030-01-01"},{date:"2030-01-02"}];
const row=(id,item_id,date)=>({id,item_id,title:item_id,source:"Synthetic",kind:"paper_metadata",observed_at:S[date].date+"T11:00:00Z",captures:[date],body_status:"captured",body_sha:id,url:"https://example.org/source"});
const catalog={schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",snapshots:S,
 entities:{[a]:["a1","a2"],[b]:["b1"],[c]:["c1"]},
 versions:{a1:row("a1",a,0),a2:row("a2",a,1),b1:row("b1",b,0),c1:row("c1",c,1)},
 bodies:{a1:"old",a2:"new",b1:"historical",c1:"later"}};
assert.equal(handoff.cutoff(S,1,"2030-01-01"),"2030-01-01");assert.equal(handoff.cutoff(S,1,""),"2030-01-02");
assert.throws(()=>handoff.cutoff(S,0,"2030-01-02"));assert.throws(()=>handoff.cutoff(S,1,"2029-12-31"));
const url=handoff.url([a,b,a],"2030-01-01"), params=new URL(url,"https://private.invalid/explorer/").searchParams;
assert.deepEqual([...params.keys()],["items","items","asof"]);assert.deepEqual(n.parseBatch(params),{ids:[a,b],asOf:"2030-01-01"});
assert.throws(()=>n.parseBatch(new URLSearchParams({items:a,asof:"2030-01-01"})));
assert.throws(()=>n.parseBatch(new URLSearchParams("items="+encodeURIComponent(a)+"&items="+encodeURIComponent(b))));
assert.throws(()=>n.parseBatch(new URLSearchParams("items="+encodeURIComponent(a)+"&items="+encodeURIComponent(b)+"&asof=2030-01-01&asof=2030-01-02")));
assert.throws(()=>n.parseBatch(new URLSearchParams("items="+encodeURIComponent(a)+"&items="+encodeURIComponent(b)+"&asof=2030-01-01&id="+encodeURIComponent(a))));
assert.throws(()=>n.parseBatch(new URLSearchParams("items="+encodeURIComponent(a)+"&items="+encodeURIComponent(b)+"&asof=2030-01-01&notes=not%20allowed")));
assert.throws(()=>handoff.url([a,b,c,d,"paper:5","paper:6"],"2030-01-01"));
assert.throws(()=>handoff.url([a,"javascript:alert(1)"],"2030-01-01"));
const state=n.load(null),p=n.create(state,"Historical project","p");
let plan=n.prepareBatch(p,catalog,[a,b],"2030-01-01");
assert.ok(plan.ok);assert.equal(p.evidence.length,0);assert.deepEqual(plan.added,[a,b]);assert.ok(plan.evidence.every(e=>e.asOf==="2030-01-01"));
assert.equal(plan.evidence[0].before.id,"a1");assert.equal(plan.evidence[0].after.id,"a1");p.evidence=plan.evidence;
const before=JSON.stringify(p);
assert.throws(()=>n.prepareBatch(p,catalog,[a,b],"9999-12-31"),/actual frozen snapshot/);
assert.throws(()=>n.prepareBatch(p,catalog,[a,b],"2029-12-31"),/actual frozen snapshot/);
assert.equal(JSON.stringify(p),before);
plan=n.prepareBatch(p,catalog,[a,c],"2030-01-01");assert.equal(plan.ok,false);assert.ok(plan.issues[0].reason.includes("unknown"));assert.equal(JSON.stringify(p),before);
plan=n.prepareBatch(p,catalog,[a,b],"2030-01-02");assert.equal(plan.ok,false);assert.equal(plan.issues.length,2);assert.ok(plan.issues.every(i=>i.reason.includes("scope conflict")));assert.equal(JSON.stringify(p),before);
plan=n.prepareBatch(p,catalog,[a,b],"2030-01-01");assert.ok(plan.ok);assert.deepEqual(plan.existing,[a,b]);assert.equal(plan.added.length,0);
plan=n.prepareBatch(p,catalog,[a,d],"2030-01-01");assert.equal(plan.ok,false);assert.equal(p.evidence.length,2);
console.log("PASS: exact ID/cutoff URL-only handoff, bounds, dedup, required scope, ambiguity rejection, historical preflight/no future capture, missing unknown/duplicate conflicts atomic.");
