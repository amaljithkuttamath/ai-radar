const fs=require("node:fs"),crypto=require("node:crypto"),assert=require("node:assert/strict");
const fixture=JSON.parse(fs.readFileSync(__dirname+"/fixture-v2.json"));
const digest=p=>crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
function build(c){
 const v=(id,item,captures,observed)=>({id,item_id:item,title:"Synthetic fixture",source:"Fixture",kind:"paper_metadata",captures,body_sha:id,body_status:"captured",observed_at:observed,links:[],url:null});
 const x={schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",semantic_support:"unassessed",
 snapshots:[{id:"s0",date:"2030-01-01",completed_at:"2030-01-01T13:00:00Z",count:1,issues:[]},{id:"s1",date:"2030-01-02",completed_at:"2030-01-02T13:00:00Z",count:1,issues:[]}],
 entities:{"paper:a":["a","b"]},versions:{a:v("a","paper:a",[0],"2030-01-01T12:00:00Z"),b:v("b","paper:a",[1],"2030-01-02T12:00:00Z")},
 bodies:{a:"Synthetic early",b:"Synthetic later"},counts:{identities:1,unique_observations:2,memberships:2}};
 switch(c.id){
 case "valid_cross_capture":delete x.versions.b;x.entities["paper:a"]=["a"];x.versions.a.captures=[0,1];x.counts.unique_observations=1;break;
 case "valid_nonzero_timezone_utc_day":x.snapshots[0].completed_at="2030-01-02T00:00:00+11:00";break;
 case "swapped_version_keys":[x.versions.a,x.versions.b]=[x.versions.b,x.versions.a];break;
 case "duplicate_inner_version_id":x.versions.b.id="a";break;
 case "entity_cross_item":x.entities["paper:other"]=["b"];x.counts.identities=2;break;
 case "duplicate_entity_reference":x.entities["paper:a"].push("a");break;
 case "dangling_entity_reference":x.entities["paper:a"].push("nonexistent");break;
 case "orphan_version":x.entities["paper:a"]=["a"];break;
 case "empty_entity":x.entities["paper:empty"]=[];x.counts.identities=2;break;
 case "same_item_same_snapshot":x.versions.a.captures=[0,1];x.snapshots[1].count=2;x.counts.memberships=3;break;
 case "unsorted_memberships":delete x.versions.b;x.entities["paper:a"]=["a"];x.versions.a.captures=[1,0];x.counts.unique_observations=1;break;
 case "duplicate_snapshot_id":x.snapshots[1].id="s0";break;
 case "snapshot_date_mismatch":x.snapshots[0].date="2030-01-02";break;
 case "year_zero":x.versions.a.observed_at="0000-01-01T12:00:00Z";break;
 case "null_source":x.versions.a.source=null;break;
 case "inherited_version_key":{const a=x.versions.a;delete x.versions.a;Object.setPrototypeOf(x.versions,{a});x.entities["paper:a"]=["b","a"];x.snapshots[0].count=0;x.counts.unique_observations=1;x.counts.memberships=1;break;}
 case "getter_version_key":{const a=x.versions.a;Object.defineProperty(x.versions,"a",{enumerable:true,get(){return a}});break;}
 }
 return x;
}
function run(c){return Object.fromEntries(["lookup","ranked"].map(mode=>{
 const mod=require("../"+(mode==="lookup"?"search":"ranked_search")+".js");
 try{const idx=mod.index(build(c));const selection=[0,1].map(asOf=>{const result=mod.search(idx,{query:"synthetic fixture",asOf});return (Array.isArray(result)?result:result.results).map(a=>({version:a.version,date:a.date,excerpt:a.excerpt}));});return [mode,{status:"accept",selection}];}
 catch(e){return [mode,{status:"reject",reason:e.message}];}
}));}
function replay(){return fixture.cases.map(c=>({id:c.id,gold:c.gold,candidate:run(c)}));}
module.exports={replay};
