const assert=require("node:assert/strict"),n=require("./notebook.js");
const original=n.load(null),p=n.create(original,"Does the result hold?","p1");
p.status="test";p.notes="<svg>private";
p.experiment={baseline:"A",acceptance:"B",stop:"C",budget:"one hour"};
const capture={id:"obs",date:"2030-01-01, 2030-01-02, 2030-01-03",title:"Study",source:"Papers",bodySha:"abc"};
p.evidence=[{itemId:"arxiv:synthetic",asOf:"2030-01-03",before:capture,after:null,conditions:"Setting",notes:"My note",claim:{predicate:"A",scope:"Test",unit:"%",denominator:"20",comparator:"B",negative:"C",unknown:"D"}}];
const raw=JSON.stringify(original), copy=n.parseImport(raw);
assert.deepEqual(copy,{...p,imported:true});
const existing=n.load(null);n.create(existing,"Unrelated","p2");const prior=JSON.stringify(existing);
const plan=n.prepareImport(existing,raw,"p3");assert.equal(JSON.stringify(existing),prior);
assert.equal(plan.active,"p3");assert.deepEqual(plan.projects[0],existing.projects[0]);assert.deepEqual(plan.projects[1],{...copy,id:"p3"});
assert.deepEqual(n.load(JSON.stringify(plan)),plan);
assert.throws(()=>n.prepareImport(existing,raw,"p2"));assert.throws(()=>n.prepareImport(n.load(null),raw,"p1"));
const fresh=n.prepareImport(n.load(null),raw,"new");assert.equal(fresh.projects[0].evidence[0].after,null);
assert.equal(n.matchesRef(capture,capture),true);for(const k of ["date","bodySha","source","title","id"])assert.equal(n.matchesRef({...capture,[k]:"other"},capture),false);
const bad=fn=>{const x=JSON.parse(raw);fn(x);assert.throws(()=>n.parseImport(JSON.stringify(x)))};
bad(x=>x.projects.push(x.projects[0]));bad(x=>x.projects[0].evidence.push(x.projects[0].evidence[0]));bad(x=>x.projects[0].evidence[0].asOf="2030-01-01");bad(x=>x.projects[0].evidence[0].before.body="injected raw body");bad(x=>x.projects[0].evidence[0].before.date="2030-02-30");bad(x=>x.projects[0].notes="x".repeat(8001));bad(x=>x.projects[0].evidence[0].itemId="https://example.org/explorer/?id=arxiv%3Ax");bad(x=>x.projects[0].experiment.extra="unsupported");
// Valid JSON with repeated decoded keys must not use last-wins semantics.
// The quoted-key scanner must ignore braces, quotes, colons in string values.
for(const malformed of [
 raw.replace('"status":"test"','"status":"open","status":"test"'),
 raw.replace('"notes":"<svg>private"','"n\\u006ftes":"discarded","notes":"<svg>private"'),
 raw.replace('"predicate":"A"','"predicate":"discarded","pre\\u0064icate":"A"'),
 raw.replace('"active":"p1"','"active":"p2","active":"p1"'),
 raw.replace('"id":"obs"','"id":"discarded","\\u0069d":"obs"'),
 raw.replace('"baseline":"A"','"baseline":"discarded","baseline":"A"'),
])assert.throws(()=>n.parseImport(malformed),/Duplicate JSON property/);
const escaped=JSON.parse(raw);escaped.projects[0].notes='literal } [ "notes": "fake" \\ colon: ß';assert.equal(n.parseImport(JSON.stringify(escaped)).notes,escaped.projects[0].notes);
const scopes={snapshots:[{date:"2030-01-01"}]};
assert.equal(n.scopeAvailable(scopes,"2030-01-01"),true);
assert.equal(n.scopeAvailable(scopes,""),true);
assert.equal(n.scopeAvailable(scopes,"9999-12-31"),false);
assert.equal(n.scopeAvailable(scopes,"2029-12-31"),false);
const unverified=JSON.parse(raw);unverified.projects[0].evidence[0].asOf="9999-12-31";
assert.equal(n.parseImport(JSON.stringify(unverified)).evidence[0].asOf,"9999-12-31");
assert.equal(JSON.stringify(existing),prior);
console.log("PASS: strict single-project import, metadata and notes exact, as-of and multi-date refs retained, no body fields or lossy coercion, fresh ID and no mutation of unrelated project.");
