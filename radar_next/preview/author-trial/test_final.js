"use strict";
// Offline DOM contract test, no browser, no private archive or network.
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm"),assert=require("node:assert/strict");
const read=n=>JSON.parse(fs.readFileSync(path.join(__dirname,"../../evals/author-repair-trial",n),"utf8"));
function node(){return {textContent:"",children:[],append(...x){this.children.push(...x)}}}
const ids={};const document={createElement:node,getElementById:id=>ids[id]??=(node())};
const fixture={v:read("repair2-validation.json"),l:read("loop.json"),c:read("repair2-review-check.json")};
const audit={request_sha256:fixture.v.request_sha256,cards:fixture.v.proposal.cards.map(c=>({candidate_id:c.candidate_id,item_id:c.item_id,title:c.item_id}))};
const src=fs.readFileSync(path.join(__dirname,"app.js"),"utf8").replace(/^Promise\.all\(.*$/gm,"").replace(/^read\("(?:loop\.json|journal-replay\.json|worker-replay\.json)"\).*$/gm,"");
const env=vm.createContext({document,URL,encodeURIComponent});vm.runInContext(src,env);
const show=env.showFinal;show(fixture.v,audit,fixture.l,fixture.c);
assert.equal(ids["final-cards"].children.length,4);
for(const child of ids["final-cards"].children)assert.ok(child.children.some(x=>x.textContent.includes("SOURCE REPORTED")));
assert.throws(()=>show({...fixture.v,validation_sha256:"wrong"},audit,fixture.l,fixture.c),/Missing final review receipt/);
assert.throws(()=>show(fixture.v,audit,fixture.l,{...fixture.c,publication_eligible:true}),/Unmatched final state/);
assert.throws(()=>show(fixture.v,audit,fixture.l,{...fixture.c,reported_verdict_counts:{...fixture.c.reported_verdict_counts,insufficient:1}}),/Missing final review receipt/);
console.log("Final response DOM contract passed");
const journal=JSON.parse(fs.readFileSync(path.join(__dirname,"../../evals/loop_event_candidate/dec30-replay.json"),"utf8"));
env.showJournal(journal);const chain=ids.journal.children[1];
assert.equal(chain.children.length,7);
assert.ok(chain.children.some(x=>x.children.some(y=>y.textContent==="3 reported blockers · 5 unknowns retained")));
assert.throws(()=>env.showJournal({...journal,publication_eligible:true}),/Unexpected journal state/);
console.log("Actual journal replay receipt view passed");
const worker=JSON.parse(fs.readFileSync(path.join(__dirname,"../../evals/loop_worker_candidate/dec30-replay.json"),"utf8"));
env.showWorker(worker);
assert.ok(ids["worker-replay"].children.some(x=>x.textContent.includes("0 actual provider calls")));
assert.throws(()=>env.showWorker({...worker,actual_provider_calls:1}),/Unexpected worker replay/);
console.log("Recorded worker replay receipt view passed");
