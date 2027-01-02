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
