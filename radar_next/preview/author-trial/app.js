"use strict";
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
async function read(path){const r=await fetch(path,{mode:"same-origin",redirect:"error"});if(!r.ok)throw Error("Artifact unavailable");return r.json();}
function show(v,a){
 if(v.response_sha256!==a.proposal_sha256||v.request_sha256!==a.request_sha256||v.publication_eligible!==false||a.publication_eligible!==false)throw Error("Unmatched review context");
 const counts=a.counts;
 document.getElementById("supported").textContent=counts.supported+"/"+counts.source_reported;
 document.getElementById("unknown").textContent=String(counts.unknown);
 document.getElementById("recommendation").textContent=String(counts.recommendation);
 for(const card of v.proposal.cards){
  const review=a.cards.find(x=>x.candidate_id===card.candidate_id&&x.item_id===card.item_id);if(!review)throw Error("Missing card review");
  const box=el("article",undefined,"author-card");box.append(el("p",card.decision+" · IN-SESSION AUTHOR","eyebrow"),el("h2",review.title));
  const links=el("div",undefined,"source-links"),l=el("a","Inspect captured identity");l.href="/explorer/?id="+encodeURIComponent(card.item_id);links.append(l);
  try{const u=new URL(card.captured_source_url);if(u.protocol==="https:"&&!u.username&&!u.password){const src=el("a","Captured source link (live unverified)");src.href=u.href;src.target="_blank";src.rel="noopener noreferrer";links.append(src);}}catch{}
  box.append(links);
  for(const [key,slot] of Object.entries(card.slots)){
   const r=review.slots.find(x=>x.slot===key);if(!r)throw Error("Missing slot review");
   const row=el("div",undefined,"slot");
   row.append(el("p",key+" · "+slot.status.replaceAll("_"," "),"label"),el("p",slot.text||"Unknown; no assertion."));
   row.append(el("p","Source review: "+r.verdict+" — "+r.rationale,"review"));
   if(slot.evidence_span_ids.length){const details=el("details"),summary=el("summary","Referenced span IDs");details.append(summary,el("p",slot.evidence_span_ids.join(" · "),"small"));row.append(details);}
   box.append(row);
  }
  const cv=el("div",undefined,"caveats");cv.append(el("strong","Material qualifications the reviewer still wants"));const ul=el("ul");for(const fact of review.material_omission_or_compression_caveats)ul.append(el("li",fact));cv.append(ul);box.append(cv);
  document.getElementById("cards").append(box);
 }
}
Promise.all([read("validation.json"),read("audit.json")]).then(([v,a])=>show(v,a)).catch(()=>{document.getElementById("cards").textContent="Could not load a matching, frozen proposal and audit.";});

function showLoop(d){
 if(d.publication_eligible!==false)throw Error("Unexpected publication status");
 const target=document.getElementById("repair-loop"),diff=document.getElementById("repair-diff");
 for(const stage of d.stages){
   const block=el("article",undefined,"slot");
   block.append(el("strong",stage.label),el("p",stage.reported.supported+" supported · "+stage.reported.insufficient+" insufficient · "+stage.reported.abstain+" abstained · "+stage.reported.contradicted+" contradicted ("+stage.units+" review units)"));
   block.append(el("p",stage.caveat,"review"));target.append(block);
 }
 for(const change of d.changes){const block=el("article",undefined,"slot");block.append(el("strong",change.item_id+" · "+change.slot+" · "+change.stage),el("p","Before: "+change.before),el("p","After: "+change.after));diff.append(block);}
}
read("loop.json").then(showLoop).catch(()=>{document.getElementById("repair-loop").textContent="Recorded repair receipts unavailable.";});

function showFinal(v,a,l,c){
 if(v.publication_eligible!==false||c.publication_eligible!==false||!c.structurally_complete||l.publication_eligible!==false)throw Error("Unmatched final state");
 const stage=l.stages[l.stages.length-1];
 if(c.report_sha256!==stage.review_sha256||c.check_sha256!==stage.check_sha256||c.challenge_sha256!==stage.challenge_sha256||v.request_sha256!==a.request_sha256||v.validation_sha256!==stage.author_validation_sha256||v.response_sha256!==stage.author_response_sha256||c.reported_verdict_counts.insufficient!==0||c.reported_verdict_counts.contradicted!==0)throw Error("Missing final review receipt");
 const dest=document.getElementById("final-cards");dest.textContent="";
 for(const card of v.proposal.cards){
  const orig=a.cards.find(x=>x.candidate_id===card.candidate_id&&x.item_id===card.item_id);if(!orig)throw Error("Missing captured identity");
  const box=el("article",undefined,"author-card");box.append(el("p",card.decision+" · SOURCE REPORTED","eyebrow"),el("h2",orig.title));
  for(const [key,label] of [["scope","What was evaluated"],["finding","What the authors report"],["limit","What could change your decision"],["inference","Experiment idea (not executed)"]]){
   const slot=card.slots[key]; if(!slot||!slot.text)throw Error("Missing final slot");
   const row=el("div",undefined,"slot");row.append(el("p",label,"label"),el("p",slot.text));box.append(row);
  }
  const unknown=Object.entries(card.slots).filter(([,s])=>s.status==="unknown").map(([k])=>k);
  const more=el("details"),summary=el("summary","Availability, resources and exact capture");more.append(summary);
  for(const key of ["availability","cost"]){const slot=card.slots[key];more.append(el("p",key+": "+(slot.text||"Unknown at captured scope."),"small"));}
  more.append(el("p","Frozen capture: "+v.as_of+" · observation "+card.observation_id+" · body SHA-256 "+card.body_sha256,"small"));const link=el("a","Browse captured identity and version history");link.href="/explorer/?id="+encodeURIComponent(card.item_id);more.append(link);box.append(more);
  if(unknown.length)box.append(el("p","Unknown: "+unknown.join(", ")+".","small"));
  dest.append(box);
 }
}
Promise.all([read("final-validation.json"),read("audit.json"),read("loop.json"),read("final-check.json")]).then(args=>showFinal(...args)).catch(()=>{document.getElementById("final-cards").textContent="Final response unavailable: matching frozen receipts required.";});
function showJournal(d){
 const s=d.journal_state;
 if(d.publication_eligible!==false||d.provider_calls!==0||d.reopened_state_exact!==true||s.phase!=="nonpublishable_candidate"||s.repairs!==2||s.receipts.length!==7)throw Error("Unexpected journal state");
 const dest=document.getElementById("journal");dest.textContent="";
 dest.append(el("p","7 content-addressed events · 3 proposals · 2 repairs · pinned restart exact","eyebrow"));
 const chain=el("ol",undefined,"journal-chain");s.receipts.forEach((r,i)=>{const b=el("li",undefined,"slot");b.append(el("strong",String(i+1).padStart(2,"0")+" · "+r.kind.replaceAll("_"," ").toUpperCase()));if(r.kind==="review")b.append(el("p",r.reported_blocker_count+" reported blockers · "+r.unknown_author_slots+" unknowns retained","review"));const proof=el("details"),summary=el("summary","Event receipt");proof.append(summary,el("p",r.event_id,"small"));b.append(proof);chain.append(b)});dest.append(chain)
 dest.append(el("p","Terminal state: nonpublishable candidate. No external dispatch, live provider authentication or autonomous publication.","caveats"));
}
read("journal-replay.json").then(showJournal).catch(()=>{document.getElementById("journal").textContent="Durable replay receipt unavailable or unmatched.";});
function showWorker(d){
 if(d.publication_eligible!==false||d.actual_provider_calls!==0||d.author_injected_calls!==3||d.review_injected_calls!==3||d.reopened_terminal_no_dispatch!==true||d.all_original_review_check_hashes_exact!==true||d.driver_output.journal_state.phase!=="nonpublishable_candidate")throw Error("Unexpected worker replay");
 const box=document.getElementById("worker-replay");box.textContent="";
 box.append(el("p","3 recorded author callbacks · 3 recorded reviewer callbacks · 0 actual provider calls","eyebrow"),el("p","All original review check hashes preserved. Reopened terminal journal without dispatching any more callbacks."),el("p","Terminal head "+d.driver_output.journal_state.head,"small"),el("p","Injected callback labels are not authenticated identities; external timeout cancellation and exactly-once dispatch are not established.","caveats"));
}
read("worker-replay.json").then(showWorker).catch(()=>{document.getElementById("worker-replay").textContent="Worker replay receipt unavailable or unmatched.";});
