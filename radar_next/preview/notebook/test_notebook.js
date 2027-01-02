const assert=require("node:assert/strict"), n=require("./notebook.js"), fs=require("node:fs");
const ref="arxiv:1234.56789", other="arxiv:9876.54321";
const base={schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",snapshots:[{date:"2030-01-01"},{date:"2030-01-02"}],entities:{[ref]:["o1","o2"],[other]:["o3"]},
 versions:{o1:{id:"o1",item_id:ref,title:"Synthetic study",source:"Papers",captures:[0],body_sha:"x",body_status:"captured",observed_at:"2030-01-01T12:00:00Z",kind:"paper_metadata",url:"https://example.org/a"},
 o2:{id:"o2",item_id:ref,title:"Synthetic study revised",source:"Papers",captures:[1],body_sha:"y",body_status:"captured",observed_at:"2030-01-02T12:00:00Z",kind:"paper_metadata",url:"https://example.org/a"},
 o3:{id:"o3",item_id:other,title:"Another study",source:"Papers",captures:[1],body_sha:"z",body_status:"withheld",observed_at:"2030-01-02T12:00:00Z",kind:"paper_metadata",url:null}},
 bodies:{x:"This synthetic result was 10%.",y:"This synthetic result was 11%. A new limitation."}};
assert.equal(n.itemId(ref),ref);
assert.equal(n.itemId("https://example.org/explorer/?id="+encodeURIComponent(ref)),ref);
assert.equal(n.itemId("../explorer/?id="+encodeURIComponent(ref)),ref);
assert.equal(n.itemId("/explorer/?q=hello&id="+encodeURIComponent(ref)),ref);
assert.throws(()=>n.itemId("https://example.org/arbitrary/?id="+encodeURIComponent(ref)));
assert.throws(()=>n.itemId("javascript:alert(1)"));
assert.throws(()=>n.itemId("arxiv:1234 bad"));
const state=n.load(null),p=n.create(state,"Does the result change?","p1");
assert.equal(state.active,"p1");assert.equal(p.status,"open");
assert.throws(()=>n.create(state," ","p2"));
const e=n.addEvidence(p,base,ref);
assert.equal(e.before.id,"o1");assert.equal(e.after.id,"o2");
assert.equal(e.before.date,"2030-01-01");assert.equal(e.after.date,"2030-01-02");
assert.equal(n.addEvidence(p,base,ref),e);assert.equal(p.evidence.length,1);
assert.throws(()=>n.addEvidence(p,base,ref,"2030-01-01"),/Change its Capture scope/);assert.equal(e.asOf,"");assert.equal(e.after.id,"o2");
assert.throws(()=>n.addEvidence(p,base,"arxiv:missing"));
const history=n.history(base,ref);
assert.equal(history.length,2);
n.chooseVersion(e,history,"after","o1");assert.equal(e.after.id,"o1");
assert.throws(()=>n.chooseVersion(e,n.history(base,other),"after","o3"));
n.chooseVersion(e,history,"after","o2");
assert.equal(n.history(base,other)[0].body,null);
assert.equal(n.cutoff("2030-01-01"),"2030-01-01");
assert.throws(()=>n.cutoff("2030-02-30"));
assert.equal(n.history(base,ref,"2030-01-01").length,1);
const historical=n.create(state,"Historical investigation","p2");
const pinned=n.addEvidence(historical,base,ref,"2030-01-01");
assert.equal(pinned.asOf,"2030-01-01");assert.equal(pinned.after.id,"o1");
assert.throws(()=>n.chooseVersion(pinned,history,"after","o2"));
n.setScope(pinned,base,"2029-12-31");assert.equal(pinned.before,null);assert.equal(pinned.after,null);
n.setScope(pinned,base,"");assert.equal(pinned.after.id,"o2");
assert.ok(n.removeEvidence(historical,ref));assert.equal(historical.evidence.length,0);
assert.ok(n.removeProject(state,historical.id));assert.equal(state.active,p.id);
e.conditions="Test setting";e.claim.predicate="My unverified guess";
e.notes="<script>alert('note')</script>";p.experiment.stop="When exact validity fails";p.status="test";
const stored=JSON.stringify(state);assert.ok(!stored.includes(base.bodies.x));assert.ok(!stored.includes(base.bodies.y));
assert.deepEqual(n.load(stored),state);
assert.equal(n.load(JSON.stringify({...state,active:"missing"})).active,p.id);
const tampered=JSON.parse(stored);tampered.projects[0].evidence[0].asOf="2030-01-01";assert.equal(n.load(tampered).projects[0].evidence[0].after,null);
const md=n.markdown(p,"https://example.org/explorer/");
assert.ok(md.includes("Your notes and hypotheses are not independently verified."));
assert.ok(md.includes("arxiv%3A1234.56789"));assert.ok(md.includes("o1"));assert.ok(md.includes("o2"));
assert.ok(!md.includes("<script>"));assert.ok(md.includes("&lt;script&gt;"));assert.ok(!md.includes(base.bodies.x));
function checkDiff(a,b,expect){
 const d=n.diff(a,b);assert.equal(d.mode,expect);
 if(expect!=="unavailable"){
  assert.equal(d.chunks.filter(c=>c.op!=="add").map(c=>c.text).join(""),a);
  assert.equal(d.chunks.filter(c=>c.op!=="remove").map(c=>c.text).join(""),b);
 }
}
checkDiff("We propose A. We therefore suggest B.","We thus propose A. We recommend B.","word");
checkDiff(base.bodies.x,base.bodies.y,"word");
checkDiff("same text","same text","identical");
checkDiff("","new","word");
checkDiff(null,"new","unavailable");
checkDiff("alpha ".repeat(900)+"old","alpha ".repeat(900)+"new","grouped");
const app=fs.readFileSync(__dirname+"/app.js","utf8");
assert.equal((app.match(/fetch\(/g)||[]).length,1);
assert.ok(app.includes('new URL("../explorer/corpus.json",location.href)'));
assert.ok(app.includes("url.origin!==location.origin"));assert.ok(app.includes('mode:"same-origin",redirect:"error",credentials:"same-origin"'));
assert.ok(!app.includes(".innerHTML"));assert.ok(!app.includes("outerHTML"));
const css=fs.readFileSync(__dirname+"/style.css","utf8");assert.ok(css.includes("@media(max-width:760px)"));assert.ok(css.includes("grid-template-columns:1fr"));
console.log("PASS: create+exact attach, URL ID parsing, selected versions, private-state roundtrip, safe Markdown/JSON notes, exact diff reconstruction including grouped/unknown, static fetch and mobile CSS constraints.");
