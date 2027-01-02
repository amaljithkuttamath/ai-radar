"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),crypto=require("node:crypto"),path=require("node:path");
const pins={
 "baseline-receipt-v2.json":"52e18d15a1fcf946504e5c9ca6fcdcf398f26a5be41d15702aba301b34ac9918",
 "candidate-receipt-v2.json":"0007572ee99cf2eef9e0e605e60e1fceada35fed88598e2b90d345469405403b",
 "first-baseline-receipt.json":"548e2700f502ba25977285c6f9198d76f68f7f5bee85e8215c2b7c18197aed8c",
 "first-candidate-receipt.json":"5aaac1a5ebee415100644f71a45757f1a4cf867903ad0375b4879055280e4dc2",
 "first-fixture.json":"1f8817fbafb2e33e53e868f91d324fbd6825dabc0d11ce11baf28b6417b97dd0",
 "fixture-order.json":"9f3e17f12256e6a4531007b5e181b78649c486cdda926eb59ba7211d5f35dbac",
 "fixture-v2.json":"eec4e0eee9df8044a1498f48d8e24f2a1c9eb75a47ac1e4d32e9446b69204023",
 "old-cases-v2-receipt.json":"7d2b02449da3276e3524ae25f850ee237dcb6fa46b19ac003721831f407c8fd0",
 "receipt-order.json":"aa66a07930601ecd9a9f091c8358f365cbba508291a0319cde3ea2c970c5cff6"
};
function frozen(name){
 const b=fs.readFileSync(path.join(__dirname,name));
 assert.equal(crypto.createHash("sha256").update(b).digest("hex"),pins[name],name);
 return JSON.parse(b);
}
const docs=Object.fromEntries(Object.keys(pins).map(k=>[k,frozen(k)]));
const simple=r=>r.cases.map(({id,gold,candidate})=>({id,gold,candidate}));
const order=r=>r.cases.map(({id,expected,candidate})=>({id,expected,candidate}));
const first=require("./replay-first.js").replay();
const second=require("./replay-v2.js").replay();
const chronology=require("./replay-order.js").replay();
assert.deepEqual(first,simple(docs["old-cases-v2-receipt.json"]));
assert.deepEqual(second,simple(docs["candidate-receipt-v2.json"]));
assert.deepEqual(chronology,order(docs["receipt-order.json"]));
for(const result of [...first,...second])for(const mode of ["lookup","ranked"])assert.equal(result.candidate[mode].status,result.gold);
for(const result of chronology){assert.equal(result.candidate.selected,result.expected);assert.equal(result.candidate.history[0],result.expected);}
assert.equal(first.length,12);assert.equal(second.length,18);assert.equal(chronology.length,2);
// Earlier frozen baseline and candidate labels/counts are historical, not run results.
assert.deepEqual(docs["first-baseline-receipt.json"].baseline_matches,{lookup:4,ranked:11});
assert.deepEqual(docs["first-candidate-receipt.json"].candidate_matches,{lookup:12,ranked:12});
assert.deepEqual(docs["baseline-receipt-v2.json"].baseline_matches,{lookup:4,ranked:4});
assert.deepEqual(docs["candidate-receipt-v2.json"].candidate_matches,{lookup:18,ranked:18});
console.log("PASS 30 synthetic structural cases in both live parent engines, 2 chronology cases, frozen candidate receipt parity and historical pins.");
