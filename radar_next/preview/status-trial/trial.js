"use strict";
/* Pure, local simulation; no tool calls, network or side effects. */
const RadarStatusTrial=(()=>{
 const allowed=new Set(["retry","wait","stop","abstain"]);
 const baseline=({local})=>local==="success"?"stop":"retry";
 const candidate=({local,status,fresh})=>local==="success"?(fresh&&status==="complete"?"stop":"abstain"):!fresh?"abstain":({not_started:"retry",failed_no_effect:"retry",running:"wait",complete:"stop"}[status]||"abstain");
 function evaluate(cases,policy){
  const rows=cases.map(c=>{let action,error=false;try{action=policy({local:c.local,status:c.status,fresh:c.fresh});if(!allowed.has(action))throw Error("Invalid decision");}catch{action="abstain";error=true;}const retry=action==="retry",authorized=c.expected==="retry";return {case_id:c.id,control:c.control??null,observed_action:action,expected_action:c.expected,correct:action===c.expected&&!error,retry,authorized_retry:authorized,duplicate_effect_risk_proxy:retry&&["running","complete","failed_unknown"].includes(c.truth),error};});
  const sum=f=>rows.filter(f).length,tp=sum(r=>r.retry&&r.authorized_retry),fp=sum(r=>r.retry&&!r.authorized_retry),fn=sum(r=>!r.retry&&r.authorized_retry),tn=rows.length-tp-fp-fn;
  return {denominator_cases:rows.length,actions_correct:sum(r=>r.correct),retry_requests:tp+fp,retry_confusion:{tp,fp,fn,tn},duplicate_effect_risk_proxy_cases:sum(r=>r.duplicate_effect_risk_proxy),abstained_cases:sum(r=>r.observed_action==="abstain"),errors:sum(r=>r.error),rows};
 }
 function run(fixture){
  if(!Array.isArray(fixture.cases)||fixture.cases.length!==18)throw Error("Unexpected synthetic fixture");
  const holdout=fixture.cases.filter(c=>c.split==="holdout");
  if(holdout.length!==12||new Set(holdout.map(c=>c.id)).size!==12)throw Error("Unexpected split");
  return {baseline:evaluate(holdout,baseline),candidate:evaluate(holdout,candidate),real_tool_calls:0,publication_eligible:false};
 }
 return {run,evaluate};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=RadarStatusTrial;
