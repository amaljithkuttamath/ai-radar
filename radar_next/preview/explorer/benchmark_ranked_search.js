"use strict";
// Open development retrieval diagnostic. Requires private corpus and frozen
// benchmark file paths at runtime; never includes raw body excerpts in output.
const fs=require("node:fs"), crypto=require("node:crypto"), path=require("node:path");
const candidate=require("./ranked_search.js");
const [corpusPath, baselinePath, fixturePath, variantPath, outputPath]=process.argv.slice(2);
if(!corpusPath||!baselinePath||!fixturePath||!variantPath||!outputPath)
  throw Error("Usage: node benchmark_ranked_search.js CORPUS BASELINE_SEARCH_JS FROZEN_QUESTIONS FROZEN_PARAPHRASES OUTPUT");
const parse=file=>JSON.parse(fs.readFileSync(file,"utf8"));
const sha=file=>crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex");
const data=parse(corpusPath), baseline=require(path.resolve(baselinePath));
const frozen=parse(fixturePath), variants=parse(variantPath);
const oldIdx=baseline.index(data), newIdx=candidate.index(data);
const originals=Object.fromEntries(frozen.queries.map(q=>[q.id,q]));
function findScope(q) {
  const asOf=data.snapshots.findIndex(s=>s.completed_at===q.as_of);
  if(asOf<0)throw Error("Frozen question cutoff absent: "+q.id);
  return {query:q.query,asOf,limit:100};
}
function score(q) {
  const scope=findScope(q);
  const required=q.gold_observation_ids||[];
  const gold=[...new Set(required.map(id=>{
    if(!data.versions[id])throw Error("Gold observation absent: "+id);
    return data.versions[id].item_id;
  }))];
  for(const id of required)if(data.versions[id].captures.every(i=>i>scope.asOf))
    throw Error("Gold observation outside frozen cutoff "+id);
  const old=baseline.search(oldIdx,scope), proposed=candidate.search(newIdx,scope);
  const assess=(results,history)=>{
    const i=results.findIndex(r=>gold.includes(r.id));
    const top=results.slice(0,10);
    const seen=new Set(top.filter(r=>gold.includes(r.id)).flatMap(r=>history(r.id).map(v=>v.id)));
    const first=results.find(r=>gold.includes(r.id));
    const distractors=[...new Set((q.known_distractors||[]).map(d=>d.observation.item_id)
      .filter(id=>!gold.includes(id)))];
    return {resultCount:results.length,firstGoldRank:i<0?null:i+1,
      top10:top.map(r=>({id:r.id,version:r.version})),
      exactGoldVersionsInTop10ExpandedHistory:required.filter(id=>seen.has(id)),
      allRequiredVersionsInTop10ExpandedHistory:required.every(id=>seen.has(id)),
      topResultSelectedVersionIsRequired:!!results.length&&required.includes(results[0].version),
      firstGoldSelectedVersionIsRequired:!!first&&required.includes(first.version),
      distractorItemRanks:distractors.map(id=>({id,rank:(results.findIndex(r=>r.id===id)+1)||null})),
      futureObservationLeak:results.some(r=>data.versions[r.version].captures.every(i=>i>scope.asOf)),
      futureExpandedHistoryLeak:top.some(r=>history(r.id).some(v=>v.captures.some(i=>i>scope.asOf)))};
  };
  return {id:q.id,variantType:q.variant_type||null,asOf:scope.asOf,gold,required,route:proposed.intent,
    baseline:assess(old,id=>baseline.history(oldIdx,id,scope.asOf)),
    ranked:assess(proposed.results,id=>candidate.history(newIdx,id,scope))};
}
function summary(rows, field) {
  const values=rows.map(x=>x[field]);
  const hit=k=>values.filter(v=>v.firstGoldRank!==null&&v.firstGoldRank<=k).length;
  return {n:values.length,hitAt1:hit(1),hitAt3:hit(3),hitAt5:hit(5),hitAt10:hit(10),
    mrrAt10:values.reduce((n,v)=>n+(v.firstGoldRank&&v.firstGoldRank<=10?1/v.firstGoldRank:0),0)/values.length,
    allRequiredVersionsInTop10ExpandedHistory:values.filter(v=>v.allRequiredVersionsInTop10ExpandedHistory).length,
    topSelectedVersionRequired:values.filter(v=>v.topResultSelectedVersionIsRequired).length,
    futureObservationLeakCases:values.filter(v=>v.futureObservationLeak).length,
    futureExpandedHistoryLeakCases:values.filter(v=>v.futureExpandedHistoryLeak).length};
}
const primary=frozen.queries.map(score);
const paraphrases=variants.variant_queries.map(q=>{
  if(!originals[q.original_id])throw Error("Unknown original question");
  return score(q);
});
const negative=variants.unsupported_future_queries.map(q=>{
  const scope=findScope(q), result=candidate.search(newIdx,scope);
  const context=result.results.find(r=>r.id===q.target_item_id);
  const visibleVersions=context?candidate.history(newIdx,context.id,scope).map(v=>v.id):[];
  const forbidden=q.forbidden_future_observation_ids||[];
  return {id:q.id,asOf:scope.asOf,route:result.intent,targetRetrievedAsContext:!!context,
    contextVersion:context?.version||null,visibleVersions,
    forbiddenVersionLeak:visibleVersions.some(id=>forbidden.includes(id))||
      result.results.some(r=>forbidden.includes(r.version)),
    futureDateRequested:q.requested_date,interpretation:"retrieval may show earlier context, never establishes answer or abstention"};
});
const report={status:"open_development_retrieval_diagnostic_not_answer_quality_or_heldout",
  corpus_sha256:sha(corpusPath),baseline_js_sha256:sha(baselinePath),fixture_sha256:sha(fixturePath),
  variant_fixture_sha256:sha(variantPath),
  primary:{baseline:summary(primary,"baseline"),ranked:summary(primary,"ranked"),cases:primary},
  paraphrases:{baseline:summary(paraphrases,"baseline"),ranked:summary(paraphrases,"ranked"),cases:paraphrases},
  unsupported_future_queries:negative,
  limitations:["questions may name target exact entity; retrieval is not a factual answer or semantic entailment",
    "historical version coverage means correct item expansion includes required IDs, not automatic answer extraction",
    "ranked scoring includes local title/body term and format alias overlap; no semantic synonym guarantee"]};
fs.writeFileSync(outputPath,JSON.stringify(report,null,2)+"\n");
console.log(JSON.stringify({primary:{baseline:report.primary.baseline,ranked:report.primary.ranked},
  paraphrases:{baseline:report.paraphrases.baseline,ranked:report.paraphrases.ranked},
  negative:negative.map(n=>({id:n.id,context:n.targetRetrievedAsContext,leak:n.forbiddenVersionLeak}))},null,2));

