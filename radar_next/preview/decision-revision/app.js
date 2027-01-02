"use strict";
const $=id=>document.getElementById(id),el=(tag,text,cls)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x;};
async function read(name){const r=await fetch(name,{mode:"same-origin",redirect:"error"});if(!r.ok)throw Error("Missing receipt");return r.json()}
function showActual(j){
 if(j.item_id!=="arxiv:2612.49111"||j.observations.length!==2||!j.comparison.metric_span_equal||j.comparison.numeric_field.status!=="same_source_reported_field_not_independent_measurement")throw Error("Unexpected scope");
 $("paper-title").textContent=j.title;
 const m=j.comparison.numeric_field;
 j.observations.forEach((o,i)=>{
  const b=el("article",undefined,"r-card");b.append(el("p",o.observed_at_utc.slice(0,10)+" UTC · "+o.matching_source_version_post_capture+" (later match)","eyebrow"),el("strong",(i?m.after:m.before)+"%"),el("p","Reported GPU time saved · "+m.model+" vs "+m.baseline),el("p","Captured from "+o.captured_source+" · "+o.collection_status,"r-proof"));
  const d=el("details",undefined,"r-proof");d.append(el("summary","Exact receipt and selected excerpt"),el("p","Observed "+o.observed_at_utc),el("p",o.observation_id),el("p","Body SHA-256 "+o.captured_body_sha256));
  const span=o.spans.find(x=>x.field==="scope_and_metric");d.append(el("p","Excerpt: "+span.excerpt),el("p","Full comparison span "+span.start_char+"–"+span.end_char_exclusive+" · SHA-256 "+span.span_sha256));b.append(d);
  const a=el("a","Open later-matched arXiv version");const url=new URL(o.matching_source_url);if(url.protocol!=="https:"||url.hostname!=="arxiv.org"||url.username||url.password)throw Error("Unexpected source host");a.href=url.href;a.target="_blank";a.rel="noopener noreferrer";b.append(a);$("captures").append(b);
 });
 $("delta").textContent="0 percentage point change in the scoped reported metric · not a replication";
 const d=$("actual-decision");const fullHash="3f0c6c6a06e617c6bc7e99dd24265f35ae7097deb86250fa48fe7bc3322f531b";d.append(el("h3","TEST → TEST","decision"),el("p",j.reader_example.what_changed),el("p",j.reader_example.what_did_not_change));if(j.observations.every(o=>o.spans.some(s=>s.field==="scope_and_metric"&&s.span_sha256===fullHash)))d.append(el("blockquote","On Huginn, supervising only loops 1, 2, 4 and 8 induces forgetting across all 64 loops, saving 62% in GPU time compared to NPO at loop 32."));const edits=el("ul");for(const e of j.comparison.word_edits)edits.append(el("li",(e.before||"(added)")+" → "+e.after));d.append(edits,el("p",j.reader_example.decision_dec31,"r-note"),el("p",j.reader_example.decision_jan1),el("p","Still unknown: "+j.reader_example.unknown),el("p",j.comparison.source_history_caveat,"r-proof"));
}
function showSynthetic(d){
 if(d.scope!=="synthetic_development_replay_not_heldout")throw Error("Unexpected synthetic scope");
 const box=$("synthetic"),label=el("label","Choose a fictional next snapshot"),select=el("select"),line=el("div",undefined,"r-card");
 select.id="scenario";label.htmlFor="scenario";for(const k of Object.keys(d.receipts)){const o=el("option",k.replaceAll("_"," "));o.value=k;select.append(o)}
 function show(){const r=d.receipts[select.value],c=r.criteria[0];line.textContent="";line.append(el("p",r.status.replaceAll("_"," ").toUpperCase(),"decision"),el("h3","WATCH · human decides whether to revise"),el("p","Fictional threshold: at least 60 pct. Old "+(c.old_value??"unknown")+"; new "+(c.new_value??"unknown")+"."),el("p",c.reason,"r-note"),el("p","Receipt "+r.receipt_sha256,"r-proof"))}
 select.value="threshold_crossed";select.addEventListener("change",show);box.append(label,select,line);show();
}
read("loopnpo.json").then(showActual).catch(()=>{$("paper-title").textContent="Captured receipt unavailable.";});
read("results.json").then(showSynthetic).catch(()=>{$("synthetic").textContent="Synthetic replay unavailable.";});
