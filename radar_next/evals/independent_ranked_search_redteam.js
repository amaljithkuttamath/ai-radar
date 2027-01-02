const fs=require('fs'),crypto=require('crypto');
const path=require('path');
if(!process.argv[2])throw Error("Usage: node independent_ranked_search_redteam.js <private-corpus.json> [output.json]");
const p=path.resolve(__dirname,'../preview/explorer/ranked_search.js');
const s=require(p), d=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const f=require('./open_dev_retrieval_questions.json'), variants=require('./independent_redteam_retrieval_questions.json').variants;
const old=require('../preview/explorer/search.js');
const idx=s.index(d),oldIdx=old.index(d);
const report={candidateSha:crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex'),sets:{}};
for(const [name,qs] of Object.entries({original:f.queries, ...variants})){
 const rows=qs.map((q,n)=>{
  const orig=f.queries[n],asOf=d.snapshots.findIndex(x=>x.completed_at===orig.as_of),opts={asOf,query:q.query,limit:10};
  const gold=orig.gold_observation_ids,identity=d.versions[gold[0]].item_id;
  const proposed=s.search(idx,opts), baseline=old.search(oldIdx,opts).slice(0,10), results=proposed.results;
  const score=rs=>({identityRank:rs.findIndex(r=>r.id===identity)+1,selectedGold:rs.filter(r=>gold.includes(r.version)).length,selectedTop1Gold:gold.includes(rs[0]?.version),rankedIDs:rs.map(r=>[r.id,r.version]),expandedGold:rs.some(r=>r.id===identity)?s.history(idx,identity,opts).filter(v=>gold.includes(v.id)).length:0});
  return {id:orig.id,route:proposed.intent,baseline:score(baseline),ranked:score(results),goldTotal:gold.length};
 });
 report.sets[name]={rows,summary:Object.fromEntries(['baseline','ranked'].map(k=>[k,{top1:rows.filter(r=>r[k].identityRank===1).length,top10:rows.filter(r=>r[k].identityRank>0).length,selectedTop1Gold:rows.filter(r=>r[k].selectedTop1Gold).length,selectedGold:rows.reduce((sum,r)=>sum+r[k].selectedGold,0),expandedGold:rows.reduce((sum,r)=>sum+r[k].expandedGold,0),denominator:rows.reduce((sum,r)=>sum+r.goldTotal,0)}]))};
}
function truncate(a){
 const x=JSON.parse(JSON.stringify(d));x.snapshots=x.snapshots.slice(0,a+1);
 for(const v of Object.values(x.versions)){v.captures=v.captures.filter(n=>n<=a);if(!v.captures.length)delete x.versions[v.id]}
 for(const [id,vs] of Object.entries(x.entities)){x.entities[id]=vs.filter(v=>v in x.versions);if(!x.entities[id].length)delete x.entities[id]}
 x.counts.identities=Object.keys(x.entities).length;x.counts.unique_observations=Object.keys(x.versions).length;x.counts.memberships=Object.values(x.versions).reduce((sum,v)=>sum+v.captures.length,0);return x;
}
let tests=0,fail=[];
for(let a=0;a<5;a++){
 const cut=s.index(truncate(a));
 for(const q of ['Selection Regret','What is the latest Blue Widget version?','GLM-5.4 latest?','between Dec 28–31','2026/12/30 vs 2026/12/31','What is difference between GLM-5.4 and SkyCUA?','GAIA','???','']){
  for(const mode of ['lookup','ranked']){let opts={asOf:a,query:q,mode,limit:10};let x=s.search(idx,opts),y=s.search(cut,opts);if(JSON.stringify(x)!==JSON.stringify(y))fail.push({a,q,mode});tests++;}
 }
}
report.scope={tests,fail};
const probes=['???','between Dec 28–31','2026/12/30 vs 2026/12/31','What is the latest GLM-5.4 version?','What is the first GLM-5.4 version?','GAIA','What is difference between GLM-5.4 and SkyCUA?'];
report.probes=probes.map(query=>{const r=s.search(idx,{asOf:4,query,mode:'ranked',limit:5});return {query,ids:r.results.map(x=>({id:x.id,date:x.date,match:x.match}))}});
const x=truncate(0), [v]=Object.values(x.versions);v.body_status='withheld';x.bodies[v.body_sha]='quuxsecretword uniquewithheldtoken';
const w=s.index(x);report.withheld={search:s.search(w,{asOf:0,query:'quuxsecretword uniquewithheldtoken',mode:'ranked'}).results.length,historyHasBody:s.history(w,v.item_id,{asOf:0}).some(z=>'body' in z)};
if(process.argv[3])fs.writeFileSync(process.argv[3],JSON.stringify(report,null,2));
console.log(JSON.stringify({sha:report.candidateSha,summaries:Object.fromEntries(Object.entries(report.sets).map(([k,v])=>[k,v.summary])),scope:report.scope,probes:report.probes,withheld:report.withheld},null,2));
