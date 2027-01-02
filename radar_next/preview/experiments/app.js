"use strict";
const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
const names={original:"Original questions",descriptive:"Descriptive paraphrases",named_format:"Named formatting variants",named_formatting:"Named formatting variants"};
function show(d){
 const body=document.querySelector("tbody");
 for(const [key,records] of Object.entries(d.suites)){const row=el("tr"),head=el("th",names[key]||key.replaceAll("_"," "));head.scope="row";row.append(head);const s=records["10"],best=Math.max(...Object.values(s.policies).map(v=>v.gold_hits));for(const k of ["BM25","v1","v2"]){const v=s.policies[k];const cell=el("td",v.gold_hits+"/"+v.gold_total);cell.dataset.best=String(v.gold_hits===best);row.append(cell);}body.append(row);}
 const rules=document.getElementById("rules");
 const add=(label,explain)=>{const r=el("div");r.className="rule";r.append(el("strong",label+" "),document.createTextNode(explain));rules.append(r);};
 add("Choose on the original suite","V1 retrieves 15/15. On descriptive paraphrases it falls to 8/15 while V2 finds 11/15; a 3-evidence regret under that diagnostic.");
 add("Change the question wording","On named formatting variants, BM25 finds 14/15 while V1 finds 12/15; 2 evidence versions lost.");
 add("Choose for worst observed suite","BM25 has the best minimum (9/15 vs 8/15 and 7/15), but this is descriptive of three reused diagnostic sets, not prospective superiority.");
}
fetch("results.json").then(r=>{if(!r.ok)throw Error("Unavailable");return r.json();}).then(show).catch(()=>{document.getElementById("rules").textContent="Could not load the recorded experiment.";});
