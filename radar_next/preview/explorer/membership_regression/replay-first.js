const assert=require("node:assert/strict"),fs=require("node:fs"),crypto=require("node:crypto"),path=require("node:path");
const sha=x=>crypto.createHash("sha256").update(x).digest("hex");
const fixture=JSON.parse(fs.readFileSync(__dirname+"/first-fixture.json"));
function build(c){
 const cutoffs=c.cutoffs||["2030-01-01T13:00:00.000001Z","2030-01-02T13:00:00Z"];
 const counts=[0,0];for(const i of c.captures)if(Number(i)>=0&&Number(i)<2)counts[Number(i)]++;
 return {schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",semantic_support:"unassessed",
  snapshots:cutoffs.map((at,i)=>({id:"s"+i,date:"2030-01-0"+(i+1),completed_at:at,count:counts[i],issues:[]})),
  entities:{"paper:synthetic":["v"]},versions:{v:{id:"v",item_id:"paper:synthetic",title:"Synthetic fixture",source:"Fixture",kind:"paper_metadata",
  captures:c.captures,body_sha:"b",body_status:"captured",observed_at:c.observed,url:null,links:[]}},bodies:{b:"Synthetic fixture text"},
  counts:{identities:1,unique_observations:1,memberships:c.captures.length}};
}
function run(c){
 const lookup=require("../search.js"),ranked=require("../ranked_search.js");
 return Object.fromEntries([["lookup",lookup],["ranked",ranked]].map(([mode,mod])=>{
  try{const idx=mod.index(build(c));const presence=[0,1].map(asOf=>{const result=mod.search(idx,{query:"synthetic fixture",asOf});return (Array.isArray(result)?result:result.results).length>0});return [mode,{status:"accept",presence}];}
  catch(e){return [mode,{status:"reject",reason:e.message}];}
 }));
}
function replay(){return fixture.cases.map(c=>({id:c.id,gold:c.gold,candidate:run(c)}));}
module.exports={replay};
