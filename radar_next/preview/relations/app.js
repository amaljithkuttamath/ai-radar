"use strict";
const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n;};
const byId=id=>document.getElementById(id),fmt=n=>Number(n).toLocaleString("en-US");
const groups={captured_paper_github_link:["Paper → captured GitHub locator","github"],captured_paper_project_link:["Paper → captured project locator","project"],hn_submission_outbound_link:["HN submission → outbound locator","hn"]};
function draw(data){
 byId("all").textContent=fmt(data.counts.relation_occurrences);
 byId("target-status").textContent=fmt(data.target_resolution_occurrence_counts.not_observed_by_selected_snapshots_yet||0)+" of "+fmt(data.counts.relation_occurrences)+" target occurrences were not independently observed in the selected snapshots as of their edge. No conclusion about existence, access, official ownership, implementation or semantic relationship can be inferred.";
 for(const [k,[title,metric]] of Object.entries(groups)){
  byId(metric).textContent=fmt(data.relation_type_counts[k]||0);
  const list=el("section","relation-group");list.append(el("h3","",title));
  for(const example of data.examples[k]||[]){
   const e=example.occurrences[0],r=e.receipt,line=el("article","edge"),left=el("div","node",example.from_item_id),right=el("div","node target",e.target.kind==="github_repository_locator"?e.target.locator_id.replace("github_repo:",""):new URL(e.target.canonical_url).hostname);
   left.append(el("small","",r.declared_source+" · "+e.snapshot_completed_at.slice(0,10)));
   right.append(el("small","","Captured locator; not independently observed"));
   try{const u=new URL(e.target.canonical_url);if(u.protocol==="https:"&&!u.username&&!u.password){const a=el("a","","Open captured link (unverified)");a.href=u.href;a.target="_blank";a.rel="noopener noreferrer";right.append(a);}}catch{}
   const proof=el("details","receipt");proof.append(el("summary","","Trace exact metadata field"),el("p","","Field "+r.field_path+" · "+r.captured_value),el("p","","Receipt "+r.receipt_id),el("p","","Observation "+r.observation_id),el("p","","Target locator "+e.target.locator_id),el("p","","Raw record SHA-256 "+r.raw_record_sha256),el("p","","Field SHA-256 "+r.field_sha256),el("p","","Metadata origin and official status unassessed."));
   line.append(left,el("span","arrow","→"),right,proof);list.append(line);
  }
  byId("edges").append(list);
 }
}
fetch("summary.json").then(r=>{if(!r.ok)throw Error("Unavailable");return r.json();}).then(draw).catch(()=>{byId("edges").textContent="Could not load the frozen relation graph.";});
