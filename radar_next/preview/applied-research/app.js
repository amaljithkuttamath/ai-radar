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
function showBlind(d){
 if(d.scope!=="separate_context_authored_synthetic_grammar_challenge_not_population_or_model_evaluation"||d.case_variants!==24||d.unique_base_clusters!==12||d.total_episodes!==72||!d.candidate_precommitted_before_labels_opened)throw Error("Unexpected challenge scope");
 const a=d.arms.pass_through,b=d.arms.verifier,c=d.arms.verify_then_recover,box=$("blind-results");box.textContent="";
 const grid=el("div",undefined,"trial-grid");
 grid.append(el("span","Outcome","head"),el("span","Pass","head"),el("span","Reject","head"),el("span","Recover","head"));
 for(const [label,key,n] of [["Strict success","strict",24],["Correct answerable","correct_answerable",16],["Wrong / unsupported","wrong_or_unsupported_answer",24],["False abstention","false_abstain",16],["Correct abstention","correct_abstain",8],["Both variants strict","clusters_both_strict",12]]){
  for(const arm of [a,b,c])if(!Number.isInteger(arm[key])||arm[key]<0||arm[key]>n)throw Error("Invalid count");
  grid.append(el("span",label,"metric"),el("strong",a[key]+"/"+n,"metric"),el("strong",b[key]+"/"+n,"metric"),el("strong",c[key]+"/"+n,"metric"));
 }
 box.append(el("p","12 paired authored clusters · 24 variants · 72 arm episodes · 0 exceptions","meta"),grid,el("p","No real model, clinical workflow or free-text interpretation was evaluated. Same-family context separation and prescribed non-IID synthetic grammar; no population performance estimate. Do not tune on these cases.","limit"));
}
fetch("blind_recovery_0707/scores.json",{mode:"same-origin",redirect:"error"}).then(r=>{if(!r.ok)throw Error("Unavailable");return r.json()}).then(showBlind).catch(()=>{$("blind-results").textContent="Blind challenge receipt unavailable or unmatched."});
function showTyped(d){
 if(d.scope!=="separate_context_authored_typed_literal_development_challenge_non_iid"||d.metrics.case_variants!==32||d.metrics.base_clusters!==16)throw Error("Unexpected typed scope");
 const m=d.metrics,box=$("typed-results");box.textContent="";
 const list=el("ul");for(const [label,k,n] of [["Strict success","strict",32],["Exact answerable","correct_answerable",18],["Correct abstentions","correct_abstain",14],["Wrong/unsupported","wrong_or_unsupported_answer",32],["False abstention","false_abstain",18]]){
  if(!Number.isInteger(m[k])||m[k]<0||m[k]>n)throw Error("Bad count");list.append(el("li",label+": "+m[k]+"/"+n));
 }
 box.append(list,el("p","No comparative superiority claim: typed scope and case distribution differ from the integer-only challenge. Same-family separate-context diagnostic, not tested at population scale or on actual clinical records.","limit"));
}
fetch("typed_blind_0713/scores.json",{mode:"same-origin",redirect:"error"}).then(r=>{if(!r.ok)throw Error("Unavailable");return r.json()}).then(showTyped).catch(()=>{$("typed-results").textContent="Typed challenge receipt unavailable or unmatched."});
