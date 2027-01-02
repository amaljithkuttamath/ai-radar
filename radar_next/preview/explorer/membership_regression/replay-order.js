const fs=require("node:fs"),crypto=require("node:crypto"),assert=require("node:assert/strict");
const fixture=JSON.parse(fs.readFileSync(__dirname+"/fixture-order.json"));
function run(c){
 const mod=require("../search.js");
 const v=(id,at,idx)=>({id,item_id:"paper:a",title:"Synthetic fixture",source:"Fixture",kind:"paper_metadata",captures:[idx],body_sha:id,body_status:"captured",observed_at:at,links:[],url:null});
 const data={schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",semantic_support:"unassessed",
 snapshots:[{id:"s0",date:"2030-01-01",completed_at:"2030-01-01T13:00:00Z",count:1,issues:[]},{id:"s1",date:"2030-01-02",completed_at:"2030-01-02T13:00:00Z",count:1,issues:[]}],
 entities:{"paper:a":["early","late"]},versions:{early:v("early",c.early,0),late:v("late",c.late,1)},bodies:{early:"Synthetic early",late:"Synthetic later"},counts:{identities:1,unique_observations:2,memberships:2}};
 const idx=mod.index(data);
 return {selected:mod.search(idx,{query:"synthetic fixture",asOf:1})[0].version,history:mod.history(idx,"paper:a",1).map(x=>x.id)};
}
function replay(){return fixture.cases.map(c=>({id:c.id,expected:c.expected,candidate:run(c)}));}
module.exports={replay};
