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
function showEqualBudget(d,r,s,q,map){
 if(d.scope!=="Historical Dec31 open-development blinded equal-budget author comparison, six questions; no prospective or representative inference"||q.length!==6||d.rows.length!==6||map.R.origin!=="A"||map.S.origin!=="B")throw Error("Unexpected equal-budget scope");
 const box=$("equal-budget");box.textContent="";const cards=el("div",undefined,"cards");
 for(const [key,label,doc] of [["R","Ordinary answer",r],["S","Decision-first answer",s]]){
  const count=d.counts[key];if(doc.total_answer_words>450||Object.values(count).reduce((a,b)=>a+b,0)!==6)throw Error("Unexpected score");
  const mini=el("article",undefined,"mini");mini.append(el("p",label,"eyebrow"),el("strong",count.full+"/6"),el("p","Fully answered"),el("p",count.partial+" partial · "+count.unsupported+" unsupported"),el("p",doc.total_answer_words+"/450 words · "+d.preference_counts[key]+" usefulness choices","meta"));cards.append(mini);
 }
 box.append(cards,el("p","Decision-first earned one more full answer and one more usefulness choice; one tie. Both answers had zero unsupported claims. Word counts differ within the same ceiling; this is a small historical signal, not generalized superiority.","take"));
 for(const question of q){
  const row=d.rows.find(x=>x.id===question.id),a=r.answers.find(x=>x.id===question.id),b=s.answers.find(x=>x.id===question.id);if(!row||!a||!b)throw Error("Unmatched question");
  const detail=el("details",undefined,"question");detail.append(el("summary",question.question));
  for(const [label,n,answer] of [["Ordinary","R",a],["Decision-first","S",b]])detail.append(el("p",label+" · "+row[n].grade,"grade"),el("p",answer.answer),el("p","Judge: "+row[n].reason,"meta"));
  detail.append(el("p","Blinded preference: "+({R:"Ordinary",S:"Decision-first",tie:"tie",neither:"neither"}[row.usefulness_preference])+" · "+row.preference_reason,"meta"));box.append(detail);
 }
}
Promise.all([read("equal-budget/blind-scores.json"),read("equal-budget/R-blind.json"),read("equal-budget/S-blind.json"),read("equal-budget/questions.json"),read("equal-budget/arm-origins-after-score.json")]).then(x=>showEqualBudget(...x)).catch(()=>{$("equal-budget").textContent="Equal-budget score unavailable or unmatched.";});
