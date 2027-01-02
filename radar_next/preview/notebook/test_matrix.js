const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const context=vm.createContext({});vm.runInContext(fs.readFileSync(__dirname+"/matrix_catalog.js","utf8"),context);
const catalog=vm.runInContext("RadarMatrixCatalog",context),m=require("./matrix.js");
const ids=Object.keys(catalog.items);
assert.equal(ids.length,6);
function attach(item_id){const item=catalog.items[item_id];return {itemId:item_id,asOf:"",before:{id:item.observation,bodySha:item.body_sha,date:item.capture_date},after:{id:item.observation,bodySha:item.body_sha,date:item.capture_date}}}
const selected=["arxiv:2612.45380","arxiv:2612.47170","arxiv:2612.43893","arxiv:2612.47147"];
const p={id:"synthetic",evidence:[...selected.map(attach),{itemId:"arxiv:unknown",before:null,after:null}]};
const capture=m.columns(p,selected,false,catalog);
assert.equal(capture.length,4);assert.ok(capture.every(col=>col.matches.length===2));
assert.ok(capture.every(col=>Object.values(col.fields).flat().every(f=>f.basis==="captured")));
assert.ok(capture[0].fields.metric[0].text.includes("9.11 percentage points")&&capture[0].fields.metric[0].text.includes("10.89 points"));
assert.ok(capture[1].fields.metric[0].text.includes("12.5 success points"));
assert.ok(capture[2].fields.metric[0].text.includes("88.3%")&&capture[2].fields.metric[0].text.includes("47.2%"));
const later=m.columns(p,selected,true,catalog);
assert.ok(later[0].fields.denominator.some(f=>f.basis==="post_replay"&&f.text.includes("900 pairs")));
assert.ok(later[1].fields.uncertainty.some(f=>f.basis==="post_replay"&&f.text.includes("6.1–18.7")));
assert.ok(later[2].fields.denominator.some(f=>f.basis==="post_replay"&&f.text.includes("283 tasks")));
assert.ok(later[3].fields.metric.some(f=>f.basis==="post_replay"&&f.text.includes("3.378/5")&&f.location.includes("Table 17")));
assert.ok(later[3].fields.metric.some(f=>f.basis==="post_replay"&&f.text.includes("44 PixelWorld")&&f.location.includes("Table 18")));
const unknown=m.columns(p,[selected[0],"arxiv:unknown"],true,catalog)[1];
assert.ok(unknown.unknown.includes("unassessed"));assert.equal(unknown.item,null);assert.ok(Object.values(unknown.fields).every(fs=>!fs.length));
const changed=JSON.parse(JSON.stringify(p));changed.evidence[0].before.id="different";changed.evidence[0].after.id="different";
const unmatched=m.columns(changed,selected,false,catalog)[0];assert.equal(unmatched.matches.length,0);assert.equal(unmatched.sameBody,false);assert.equal(unmatched.item,null);assert.equal(unmatched.title,selected[0]);assert.ok(Object.values(unmatched.fields).every(fs=>!fs.length));
changed.evidence[0].before=attach(selected[0]).before;changed.evidence[0].asOf="2026-12-28";
const outOfScope=m.columns(changed,selected,false,catalog)[0];assert.equal(outOfScope.matches.length,0);assert.equal(outOfScope.item,null);assert.equal(outOfScope.sameBody,false);
changed.evidence[0].after.title="Saved historical title";const hidden=m.columns(changed,selected,false,catalog)[0];assert.equal(hidden.title,"Saved historical title");assert.equal(hidden.item,null);const explicit=m.columns(changed,selected,true,catalog)[0];assert.equal(explicit.title,"PACA");assert.ok(explicit.fields.denominator.some(f=>f.basis==="post_replay"));
assert.throws(()=>m.columns(p,[selected[0]],false,catalog));assert.throws(()=>m.columns(p,[selected[0],"unattached"],false,catalog));
assert.equal(m.columns(p,[...selected,"arxiv:unknown"],false,catalog).length,5);
for(const item of Object.values(catalog.items))for(const rows of Object.values(item.fields))for(const f of rows){
 if(f.basis==="captured")assert.ok(f.refs.every(ref=>item.receipts[ref]));
 else{assert.equal(f.observed_date,"2027-01-02");assert.ok(f.url.startsWith("https://"));assert.ok(f.location);}
}
console.log("PASS: six actual catalog items, exact captured versions only, scope cutoff, opt-in later audits, distinct metrics/locations, unknown/unattached, 2–5 selection guard.");
