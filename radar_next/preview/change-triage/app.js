"use strict";
const $=id=>document.getElementById(id),el=(tag,text,cls)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x;};
const explorer=(id,label)=>{const a=el("a",label);a.href="/explorer/?id="+encodeURIComponent(id);return a};
function show(d){
 const c=d.counts;
 if(d.publication_eligible!==false||c.memberships!==2444||c.distinct_item_ids!==1979||d.body_changes.length!==7||d.all_changed_exact_item_ids.length!==87||c.all_changed_transitions!==182)throw Error("Unmatched frozen window");
 const counts=$("counts");
 for(const [n,label] of [[c.memberships,"captured observations"],[c.distinct_item_ids,"identities"],[c.consecutive_observed_transitions,"comparisons"],[c.body_hash_changed_item_ids,"body changes"]]){
  const x=el("span");x.append(el("strong",String(n)),document.createTextNode(" "+label));counts.append(x)
 }
 const dest=$("changes");dest.textContent="";
 for(const r of d.body_changes){
  const card=el("article",undefined,"change");card.append(el("h3",r.item_id),el("p",r.lexical_triage.replaceAll("_"," "),"decision"),explorer(r.item_id,"Open captured item"));
  const pair=el("div",undefined,"two");
  for(const [label,x] of [["Previous observed",r.old],["Next observed",r.new]]){
   const col=el("div");col.append(el("strong",label),el("p",x.captured_at,"meta"),el("p","Declared source: "+x.source_label),el("p","Source version: "+x.version.status.replaceAll("_"," "),"meta"),el("p","Body SHA "+x.body_sha256,"meta"));
   if(x.version.later_match){const match=x.version.later_match;col.append(el("p","Later recorded "+match.matched_abstract_version+" match ("+match.audit_date_utc+"), not contemporaneous verification.","meta"))}
   pair.append(col)
  }
  card.append(pair);
  for(const [label,delta] of [["Numeric tokens",r.numeric_token_delta],["Standalone unit tokens",r.standalone_unit_delta],["Scope marker tokens",r.scope_marker_delta]]){
   const changed=delta.sequence_changed===true;
   card.append(el("p",label+": "+(changed?"literal sequence changed":"literal sequence unchanged"),"meta"));
   if(changed){const x=[...delta.removed_examples.map(t=>"− "+t.token+" ×"+t.count),...delta.added_examples.map(t=>"+ "+t.token+" ×"+t.count)];if(x.length)card.append(el("p","Bounded token examples: "+x.join(" · ")))}
  }
  for(const anchor of r.retained_literal_anchors||[])card.append(el("p","Exact retained phrase: "+anchor.anchor+" (literal retention only)","note"));
  card.append(el("p","Review lead: "+r.reader_review_candidate.replaceAll("_"," ")+"; no inferred material effect.","meta"));dest.append(card);
 }
 const ids=$("ids");for(const id of d.all_changed_exact_item_ids)ids.append(explorer(id,id));
}
fetch("brief.json",{mode:"same-origin",redirect:"error"}).then(r=>{if(!r.ok)throw Error("Missing historical receipt");return r.json()}).then(show).catch(()=>{$("changes").textContent="Historical change receipt unavailable or unmatched.";});
