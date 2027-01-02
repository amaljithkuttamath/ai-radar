"use strict";
const $=id=>document.getElementById(id),el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
function safeLink(url,label){try{const u=new URL(url);if(u.protocol!=="https:"||u.username||u.password)return null;const a=el("a",label);a.href=u.href;a.target="_blank";a.rel="noopener noreferrer";return a;}catch{return null;}}
function section(parent,label,text,cls){parent.append(el("p",label,"label"),el("p",text,cls));}
function show(d){
 $("method-note").textContent=d.corpus+" "+d.screening+" "+d.post_capture_scope;
 for(const r of d.evidence_rows){
  const paper=el("article",undefined,"paper");paper.append(el("h3",r.benchmark),el("p",r.title,"meta"));
  const links=el("div",undefined,"source-links"),pin=el("a","Inspect captured identity");pin.href="/explorer/?id="+encodeURIComponent(r.item_id);links.append(pin);
  const note=el("a","Pin to Notebook");note.href="/notebook/?id="+encodeURIComponent(r.item_id);links.append(note);
  const src=safeLink(r.post_capture.url,"Versioned full paper checked Jan 2");if(src)links.append(src);paper.append(links);
  section(paper,"Method and population",r.method);
  section(paper,"Source-reported evidence",r.reported_result);
  section(paper,"Comparability, scope and limitations",r.scope_limits_access_metric_compatibility,"limit");
  section(paper,"Proposed transfer to document agents (untested)",r.proposed_adaptation);
  const details=el("details",undefined,"proof");details.append(el("summary","Source provenance"),el("p","Capture "+r.capture.observed_at+" · "+r.capture.source),el("p","Observation "+r.capture.observation_id),el("p","Body "+r.capture.body_sha256),el("p","Captured span "+r.capture.span.start_char+"–"+r.capture.span.end_char_exclusive+" · "+r.capture.span.sha256),el("p","Later full-text check "+r.post_capture.checked+" · "+r.post_capture.version+" · "+r.post_capture.location),el("p",r.post_capture.status));paper.append(details);$("evidence").append(paper);
 }
 const fields={purpose:"Purpose",design:"Sample design",run_matrix:"Experimental budget and matched arms",families:"Paired case families",example:"Fictional example",logging:"Logging and trace",arms:"Comparison arms",metrics:"Measure separately",audit:"Independent evaluation",proposed_gate:"Proposed pilot gate, not a deployment approval"};
 for(const [key,label] of Object.entries(fields)){
  const value=d.experimental_plan[key],g=el("section",undefined,"group");g.append(el("h3",label));
  if(Array.isArray(value)){const ul=el("ul");for(const text of value)ul.append(el("li",text));g.append(ul);}else g.append(el("p",value));$("plan").append(g);
 }
}
fetch("evidence.json",{mode:"same-origin",redirect:"error"}).then(r=>{if(!r.ok)throw Error("Unavailable");return r.json();}).then(show).catch(()=>{$("method-note").textContent="Research evidence artifact unavailable.";});

function showTrial(d){
 if(d.scope!=="open_development_synthetic_literal_recovery"||d.case_variants!==8||d.unique_base_clusters!==4||d.total_episodes!==24)throw Error("Unexpected fixture scope");
 const a=d.arms.pass_through,b=d.arms.verifier,c=d.arms.verify_then_recover,box=$("trial-results");box.textContent="";
 const grid=el("div",undefined,"trial-grid");
 grid.append(el("span","Outcome","head"),el("span","Baseline","head"),el("span","Reject","head"),el("span","Recover","head"));
 const rows=[["Strict success","strict",8],["Correct answerable","correct_answerable",7],["Wrong / unsupported","wrong_or_unsupported_answer",8],["False abstentions","false_abstain",7],["Correct abstention (missing source)","correct_abstain",1],["Clusters with both variants strict","clusters_with_both_variants_strict",4]];
 for(const [label,key,n] of rows){for(const arm of [a,b,c])if(!Number.isInteger(arm[key])||arm[key]<0||arm[key]>n)throw Error("Invalid count");grid.append(el("span",label,"metric"),el("strong",a[key]+"/"+n,"metric"),el("strong",b[key]+"/"+n,"metric"),el("strong",c[key]+"/"+n,"metric"));}
 box.append(el("p","Four base clusters · eight variants · twenty-four arm episodes","meta"),grid,el("p","Reject-only refused unsupported claims but lost three answerable cases. Bounded recovery found the unique literal field and admissible revision in all three cases; the genuine missing-source case remained abstained. These are the same coauthored development fixtures, not a general model performance claim.","limit"));
 const details=el("details",undefined,"proof");details.append(el("summary","Limits and scope"));for(const x of d.limitations)details.append(el("p",x));box.append(details);
}
fetch("synthetic_recovery/results.json",{mode:"same-origin",redirect:"error"}).then(r=>{if(!r.ok)throw Error("Unavailable");return r.json();}).then(showTrial).catch(()=>{$("trial-results").textContent="Trial receipt unavailable or unmatched.";});
