const assert=require("node:assert/strict"),fs=require("node:fs"),s=require("./search.js");
const data=JSON.parse(fs.readFileSync(__dirname+"/corpus.json","utf8")), idx=s.index(data);
const options=(q,asOf=4,date="",source="",kind="")=>({query:q,asOf,date,source,kind});
const all=s.search(idx,options(""));
assert.equal(all.length,1979);
assert.equal(new Set(all.map(x=>x.id)).size,1979);
const total=s.coverage(idx,4);
assert.equal(total.memberships,2444);assert.equal(total.snapshots.length,5);assert.equal(total.issues.length,5);
const glm=s.search(idx,options("GLM-5.4"));
assert.equal(glm.length,3);assert.equal(glm[0].id,"hfmodel:zai-org/GLM-5.4");
assert.ok(glm.slice(1).every(r=>r.id.startsWith("arxiv:")));
assert.equal(glm[0].match,"Matching alias");assert.equal(glm[1].match,"Exact phrase");assert.equal(glm[2].match,"All terms · not necessarily same phrase");
const regret=s.search(idx,options("Selection Regret",2,"2026-12-30"));
assert.equal(regret.length,2);assert.equal(regret[0].id,"arxiv:2612.47170");assert.equal(regret[0].date,"2026-12-30");
assert.equal(s.history(idx,regret[0].id,2).length,1);
assert.equal(s.history(idx,regret[0].id,4).length,2);
assert.ok(s.history(idx,regret[0].id,2).every(v=>v.captures.every(i=>i<=2)));
assert.equal(s.search(idx,options("",4,"","Import AI")).length,0);
const failed=s.coverage(idx,4,"","Import AI");
assert.equal(failed.identities,0);assert.equal(failed.issues.filter(x=>x.source==="Import AI").length,5);
assert.ok(s.search(idx,options("",2,"2027-01-01")).length===0);
assert.ok(s.search(idx,options("",4,"","","community")).every(r=>r.kind==="community"));
assert.equal(s.search(idx,options("nonsensefoobarzzxx")).length,0);
const pixel=s.search(idx,options("arxiv:2612.47147"))[0];assert.equal(pixel.id,"arxiv:2612.47147");
assert.ok(data.versions[pixel.version].links.some(l=>l.kind==="github"));
console.log("PASS: 1,979 all identities, 2,444 memberships, 3 GLM disambiguated results, 2 Dec30-only Selection Regret results and historical cutoffs, Import AI missing+five failures, kind/empty/ID/link checks.");

assert.equal(s.search(idx,options("???")).length,0);
assert.equal(s.search(idx,options("hfmodel:zai-org/GLM-5.4"))[0].match,"Exact identity");
for (let asOf=0;asOf<5;asOf++) {
 const expected=new Set([...idx.searchRows.filter(r=>r.v.captures.some(i=>i<=asOf)).map(r=>r.v.source),...data.snapshots.slice(0,asOf+1).flatMap(x=>x.issues.map(i=>i.source))]);
 assert.deepEqual(new Set(s.sources(idx,asOf).map(x=>x.name)),expected);
 assert.equal(s.savedCount(idx,asOf,new Set(Object.keys(data.entities))),s.coverage(idx,asOf).identities);
}
console.log("PASS: every snapshot source list and shortlist scoped to capture cutoff");
