/* Offline Explorer event test: synthetic seven-item corpus, no outside network. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const snapshots=[{id:"s0",date:"2030-01-01",completed_at:"2030-01-01T13:00:00Z",count:3,status:"degraded",issues:[]},{id:"s1",date:"2030-01-02",completed_at:"2030-01-02T13:00:00Z",count:4,status:"degraded",issues:[]}];
const data={schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",semantic_support:"unassessed",snapshots,entities:{},versions:{},bodies:{},counts:{identities:7,unique_observations:7,memberships:7}};
for(let i=0;i<7;i++){const id="paper:s"+i,ref="o"+i,day=i<3?0:1;data.entities[id]=[ref];data.versions[ref]={id:ref,item_id:id,title:"Synthetic "+i,source:"Paper feed",kind:"paper_metadata",captures:[day],body_sha:ref,observed_at:snapshots[day].date+"T12:00:00Z",body_status:"captured",url:"https://example.org/source",links:[]};data.bodies[ref]="Synthetic captured body "+i}
const map=new Map();
class Node{
 constructor(tag){this.tagName=tag;this.children=[];this.listeners={};this.attrs={};this.dataset={};this._text="";this.value="";this.disabled=false;this.checked=false;}
 set id(id){this._id=id;map.set(id,this)}get id(){return this._id}
 set textContent(v){this._text=String(v);this.children=[]}get textContent(){return this._text+this.children.map(c=>c.textContent).join("")}
 get options(){return this.children.filter(n=>n.tagName==="option")}
 append(...nodes){nodes.forEach(n=>n.parentElement=this);this.children.push(...nodes)}replaceChildren(...nodes){this._text="";this.children=[];this.append(...nodes)}
 setAttribute(k,v){this.attrs[k]=String(v)}removeAttribute(k){delete this.attrs[k];delete this[k]}
 addEventListener(k,fn){this.listeners[k]=fn}async trigger(k){return this.listeners[k]?.({preventDefault(){}})}
 querySelectorAll(selector){return this.children.flatMap(c=>[...(selector.startsWith(".")&&c.className===selector.slice(1)?[c]:[]),...c.querySelectorAll(selector)])}
 querySelector(s){return this.querySelectorAll(s)[0]||null}focus(){}scrollIntoView(){}
}
const document={createElement:t=>new Node(t),getElementById:id=>map.get(id)||null};
const ids=["batch-count","batch-scope","batch-message","batch-go","batch-clear","batch-selected","coverage","health-label","health-list","results-status","results-list","previous","next","page-label","search","inspector","shortlist-only","search-mode","as-of","capture-date","source","kind","saved-count","save-note","ranked-note","digest","filters","clear","results-title"];
ids.forEach(id=>{const n=new Node(id==="batch-go"?"a":"div");n.id=id});map.get("search-mode").value="lookup";
const parent=new Node("details");parent.append(map.get("health-list"));
let requests=0;
const ctx=vm.createContext({document,URL,URLSearchParams,location:{search:""},localStorage:{getItem(){return null},setItem(){}},matchMedia:()=>({matches:false}),setTimeout:fn=>fn(),clearTimeout(){},fetch:async(path)=>{requests++;assert.equal(path,"corpus.json");return {ok:true,json:async()=>data}}});
const s=fs.readFileSync(__dirname+"/search.js","utf8"),b=fs.readFileSync(__dirname+"/batch.js","utf8"),app=fs.readFileSync(__dirname+"/app.js","utf8");vm.runInContext(s+"\n"+b+"\n"+app,ctx);
(async()=>{
 await new Promise(setImmediate);
 const get=id=>map.get(id), checks=()=>get("results-list").querySelectorAll(".batch-check");
 assert.equal(requests,1);assert.equal(checks().length,7);assert.equal(get("batch-go").attrs["aria-disabled"],"true");
 for(let i=0;i<5;i++){checks()[i].checked=true;await checks()[i].trigger("change")}
 assert.ok(get("batch-count").textContent.includes("5 / 5"));assert.ok(checks()[5].disabled);assert.ok(!checks()[0].disabled);
 const params=new URL(get("batch-go").href,"https://owner.invalid/explorer/").searchParams;
 assert.equal(params.getAll("items").length,5);assert.equal(params.get("asof"),"2030-01-02");assert.ok([...params.keys()].every(k=>k==="items"||k==="asof"));
 // Searching and pagination retain selections only within the same cutoff.
 get("search").value="nonexistent";await get("search").trigger("input");assert.ok(get("batch-count").textContent.includes("5 / 5"));
 get("search").value="";await get("search").trigger("input");assert.ok(checks()[0].checked);
 // Restrict exact capture date: clears selections, handoff uses earlier date.
 get("capture-date").value="2030-01-01";await get("capture-date").trigger("change");
 assert.ok(get("batch-count").textContent.includes("0 / 5"));assert.ok(get("batch-message").textContent.includes("cutoff changed"));assert.equal(checks().length,3);
 for(let i=0;i<2;i++){checks()[i].checked=true;await checks()[i].trigger("change")}
 const early=new URL(get("batch-go").href,"https://owner.invalid/explorer/").searchParams;
 assert.equal(early.get("asof"),"2030-01-01");assert.equal(early.getAll("items").length,2);
 await get("batch-clear").trigger("click");assert.ok(get("batch-count").textContent.includes("0 / 5"));assert.ok(!get("batch-go").href);
 assert.equal(requests,1);
 console.log("PASS: actual Explorer synthetic UI events, independent 2–5 selection, max disabled, search persistence, scope-change clear, explicit cutoff-only handoff, no additional fetch.");
})().catch(e=>{console.error(e);process.exitCode=1});
