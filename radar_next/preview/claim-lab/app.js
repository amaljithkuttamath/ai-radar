"use strict";
const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n;};
const sources={A:{name:"NAVER",url:"https://arxiv.org/abs/2612.43893v2"},B:{name:"Selection Regret",url:"https://arxiv.org/abs/2612.47170v1"},C:{name:"PixelWorld",url:"https://arxiv.org/abs/2612.47147v1"}};
function draw(d){
 if(d.status!=="executed_in_session_open_development_diagnostic"||d.publication_eligible!==false)throw Error("unexpected review scope");
 const both=d.reviewers.map(r=>r.correct_positive_accepts+"/"+r.denominator_positive);
 const neg=d.reviewers.map(r=>r.negative_rejections+"/"+r.denominator_negative);
 document.getElementById("positive").textContent=both.every(v=>v===both[0])?both[0]:both.join(" · ");
 document.getElementById("negative").textContent=neg.every(v=>v===neg[0])?neg[0]:neg.join(" · ");
 document.getElementById("agree").textContent=d.accept_reject_agreement+"/"+Object.keys(d.claims).length;
 document.getElementById("exact").textContent=d.exact_verdict_agreement+"/"+Object.keys(d.claims).length;
 const groups=new Map();
 for(const [id,c] of Object.entries(d.claims)){if(!groups.has(c.control_id))groups.set(c.control_id,[]);groups.get(c.control_id).push({id,...c});}
 const container=document.getElementById("tests");
 for(const [,claims] of groups){
  const source=sources[d.claim_source[claims[0].id]];
  const card=el("article","pair"),h=el("h3","",source.name),link=el("a","","Source paper (version pinned)");link.href=source.url;link.target="_blank";link.rel="noopener noreferrer";card.append(h,link);
  const boxes=el("div","claims");
  for(const c of claims.sort((a,b)=>Number(b.expected_accept)-Number(a.expected_accept))){
   const box=el("div","claim "+(c.expected_accept?"supported":"rejected"));
   box.append(el("div","verdict",c.expected_accept?"SOURCE-SCOPED CLAIM":"DELIBERATELY WRONG VARIANT"),el("p","",c.claim));
   const result=el("div","judgment");
   d.reviewers.forEach((r,i)=>{const v=r.rows.find(q=>q.id===c.id);result.append(el("span","judge","Reviewer "+(i===0?"A":"B")+": "+v.verdict+" — "+v.reason));});
   box.append(result);boxes.append(box);
  }
  card.append(boxes);
  const details=el("details"),summary=el("summary","","Source context provided to both reviewers");details.append(summary,el("p","",d.source_prompt_text[d.claim_source[claims[0].id]]));card.append(details);container.append(card);
 }
}
fetch("results.json").then(r=>{if(!r.ok)throw Error("Unavailable");return r.json();}).then(draw).catch(()=>{document.getElementById("tests").textContent="Could not load the recorded diagnostic.";});
