"use strict";
const $=id=>document.getElementById(id),el=(tag,text,cls)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x;};
async function read(n){const r=await fetch(n,{mode:"same-origin",redirect:"error"});if(!r.ok)throw Error("Missing diagnostic");return r.json();}
function show(scores,questions,mapping){
 if(scores.scope!=="blinded historical reader-proxy A/B scoring against fixed six-task gold; arm origins not opened"||questions.length!==6||scores.grades.length!==12||mapping.A.origin!=="broader_replay"||mapping.B.origin!=="historical_original")throw Error("Unmatched receipt");
 for(const [id,label] of [["B","Historical original"],["A","Broader replay"]]){
  const g=scores.grade_counts[id],m=mapping[id]; if(Object.values(g).reduce((a,b)=>a+b,0)!==6||g.unsupported!==0)throw Error("Unexpected grading state");
  const card=el("article",undefined,"mini"),bar=el("div",undefined,"bar");
  for(const k of ["full","partial","abstain"]){const n=el("span",undefined,k);n.style.width=(100*g[k]/6)+"%";bar.append(n)}
  card.append(el("p",label,"eyebrow"),el("strong",(g.full+g.partial)+"/6"),el("p","Some answer"),bar,el("p",g.full+" full · "+g.partial+" partial · "+g.abstain+" abstained"),el("p",m.words.toLocaleString("en-US")+" whitespace-separated words","meta"));$("comparison").append(card);
 }
 for(const q of questions){
  const box=el("article",undefined,"question");box.append(el("h3",q.question));
  for(const [id,label] of [["B","Original"],["A","Broader"]]){const g=scores.grades.find(r=>r.id===q.id&&r.arm===id);if(!g)throw Error("Missing grade");box.append(el("p",label+" · "+g.grade,"grade"),el("p",g.reason))}
  $("gaps").append(box);
 }
}
Promise.all([read("scores.json"),read("questions.json"),read("arm-origins.json")]).then(x=>show(...x)).catch(()=>{$("comparison").textContent="Matched historical score unavailable.";});
function showRewrite(d){
 if(d.mode!=="post_diagnostic_targeted_development_rewrite"||d.cards.length!==6)throw Error("Unexpected rewrite scope");
 const dest=$("rewrite");dest.textContent="";
 for(const c of d.cards){
  if(!Number.isInteger(c.answer_words)||c.answer_words<1||c.answer_words>100)throw Error("Unexpected length");
  const box=el("article",undefined,"question");box.append(el("h3",c.title),el("p",c.question,"meta"),el("p",c.answer));
  const u=new URL(c.source.url);if(u.protocol!=="https:"||u.hostname!=="arxiv.org"||u.username||u.password)throw Error("Unexpected source link");
  const a=el("a","Captured source identity");a.href=u.href;a.target="_blank";a.rel="noopener noreferrer";box.append(a);
  const details=el("details"),summary=el("summary","Captured evidence receipt");details.append(summary,el("p",c.source.fetched_at_utc+" · "+c.source.captured_source,"meta"),el("p","Body "+c.source.body_sha256,"meta"));
  for(const s of c.source.span_receipts)details.append(el("p","Span "+s.start+"–"+s.end+" · "+s.span_sha256,"meta"));box.append(details);dest.append(box);
 }
 dest.append(el("p",d.limitations,"take"));
}
read("rewrite.json").then(showRewrite).catch(()=>{$("rewrite").textContent="Development example is unavailable or unmatched.";});
