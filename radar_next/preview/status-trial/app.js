"use strict";
const $=id=>document.getElementById(id),el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
$("run").addEventListener("click",async()=>{
 $("run").disabled=true;$("status").textContent="Evaluating the local synthetic fixture…";
 try{
  const response=await fetch("cases.json",{mode:"same-origin",redirect:"error"});if(!response.ok)throw Error("Fixture unavailable");
  const result=RadarStatusTrial.run(await response.json()),metrics=el("div",undefined,"run-metrics");
  for(const [k,v] of Object.entries({baseline:result.baseline,candidate:result.candidate})){const card=el("div");card.append(el("small",k==="baseline"?"Naive baseline":"Status-aware candidate"),el("strong",v.actions_correct+"/"+v.denominator_cases+" correct"),el("p",v.retry_confusion.fp+" unauthorized retry requests · "+v.retry_confusion.tp+" authorized retries preserved"),el("small",v.abstained_cases+" abstentions · "+v.duplicate_effect_risk_proxy_cases+" duplicate-risk proxy cases"));metrics.append(card);}
  $("results").replaceChildren(metrics);$("status").textContent="Completed 24 local decisions (12 cases × 2 policies). Zero real tool calls.";
  $("rows").replaceChildren();for(let i=0;i<result.baseline.rows.length;i++){const a=result.baseline.rows[i],b=result.candidate.rows[i],row=el("div",undefined,"case");row.append(el("h3",a.case_id+" · Expected: "+a.expected_action),el("span","Baseline: "+a.observed_action,a.correct?"good":"warn"),el("span","Status-aware: "+b.observed_action,b.correct?"good":"warn"));$("rows").append(row);}$("cases").hidden=false;
 }catch{$("status").textContent="Unable to run the exact synthetic fixture.";}finally{$("run").disabled=false;}
});
