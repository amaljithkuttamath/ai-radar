/* Offline Explorer event test: synthetic 1,979-item corpus, no outside network. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const snapshots=[{id:"s0",date:"2030-01-01",completed_at:"2030-01-01T13:00:00Z",count:4,status:"degraded",issues:[{source:"Paper feed",status:"failed"}]},{id:"s1",date:"2030-01-02",completed_at:"2030-01-02T13:00:00Z",count:1975,status:"degraded",issues:[]}];
const data={schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",semantic_support:"unassessed",snapshots,entities:{},versions:{},bodies:{},counts:{identities:1979,unique_observations:1979,memberships:1979}};
const topics=["evaluation benchmark reliability verification","inference latency cache memory","retrieval ranking grounding citations","agent orchestration tool trace interruption"];
for(let i=0;i<1979;i++){
 const id="paper:s"+i,ref="o"+i,day=i<4?0:1,topic=topics[i]||"unrelated synthetic records";
 data.entities[id]=[ref];data.versions[ref]={id:ref,item_id:id,title:"Synthetic "+i+" "+topic,source:i<4?"Paper feed":"Other feed",kind:"paper_metadata",captures:[day],body_sha:ref,observed_at:snapshots[day].date+"T12:00:00Z",body_status:"captured",url:"https://example.org/source",links:[]};data.bodies[ref]="Synthetic captured "+topic
}
function harness(search=""){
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
const ids=["batch-count","batch-scope","batch-message","batch-go","batch-clear","batch-selected","coverage","health-label","health-list","results-status","results-list","previous","next","page-label","search","inspector","shortlist-only","search-mode","as-of","capture-date","source","kind","saved-count","save-note","ranked-note","digest","filters","clear","results-title","lens-buttons","lens-status","reset-filters"];
ids.forEach(id=>{const n=new Node(id==="batch-go"?"a":"div");n.id=id});map.get("search-mode").value="lookup";
const parent=new Node("details");parent.append(map.get("health-list"));
let requests=0;const writes=[];const storage=new Map([["radar-next-private-shortlist-v1",JSON.stringify(["paper:s0","paper:s1"])]]);
const ctx=vm.createContext({document,URL,URLSearchParams,location:{search},localStorage:{getItem(k){return storage.get(k)||null},setItem(k,v){writes.push([k,v]);storage.set(k,v)}},matchMedia:()=>({matches:false}),setTimeout:fn=>fn(),clearTimeout(){},fetch:async(path)=>{requests++;assert.equal(path,"corpus.json");return {ok:true,json:async()=>data}}});
const s=fs.readFileSync(__dirname+"/search.js","utf8"),b=fs.readFileSync(__dirname+"/batch.js","utf8"),app=fs.readFileSync(__dirname+"/app.js","utf8");vm.runInContext(s+"\n"+fs.readFileSync(__dirname+"/ranked_search.js","utf8")+"\n"+fs.readFileSync(__dirname+"/ranked_search_v2.js","utf8")+"\n"+b+"\n"+app,ctx);
return {get:id=>map.get(id),requests:()=>requests,writes,storage};
}

(async()=>{
 const h=harness();await new Promise(setImmediate);const get=h.get;
 assert.equal(h.requests(),1);assert.equal(get("search-mode").value,"lookup");
 assert.match(get("results-status").textContent,/1,979 matched \/ 1,979 eligible/);
 assert.match(get("page-label").textContent,/1–20 of 1,979/);
 assert.equal(get("lens-buttons").children.length,4);
 for(const button of get("lens-buttons").children)assert.equal(button.attrs["aria-pressed"],"false");
 get("as-of").value="0";await get("as-of").trigger("change");
 get("capture-date").value="2030-01-01";await get("capture-date").trigger("change");
 get("source").value="Paper feed";await get("source").trigger("change");
 get("kind").value="paper_metadata";await get("kind").trigger("change");
 await get("lens-evaluation").trigger("click");
 assert.equal(get("search").value,topics[0]);assert.equal(get("search-mode").value,"ranked");
 assert.equal(get("lens-evaluation").attrs["aria-pressed"],"true");
 assert.equal(get("as-of").value,"0");assert.equal(get("capture-date").value,"2030-01-01");assert.equal(get("source").value,"Paper feed");assert.equal(get("kind").value,"paper_metadata");
 assert.match(get("results-status").textContent,/1 matched \/ 4 eligible/);
 assert.ok(get("lens-status").textContent.includes(topics[0]));assert.ok(get("lens-status").textContent.includes("1 partial capture"));
 assert.ok(get("lens-status").textContent.includes("Missing items unknown"));assert.ok(get("health-label").textContent.includes("reported source issue"));
 assert.ok(get("results-list").textContent.includes("Indexed query terms: evaluation, benchmark, reliability, verification"));
 // Opt-in shortlist stays selected when changing lens; no new stored keys.
 get("shortlist-only").checked=true;await get("shortlist-only").trigger("change");
 await get("lens-inference").trigger("click");assert.equal(get("shortlist-only").checked,true);
 assert.equal(get("search").value,topics[1]);assert.equal(get("lens-evaluation").attrs["aria-pressed"],"false");
 assert.ok(get("lens-status").textContent.includes("shortlist only"));
 await get("lens-retrieval").trigger("click");assert.match(get("results-status").textContent,/0 matched \/ 4 eligible/);
 assert.ok(get("lens-status").textContent.includes("Missing items unknown"));
 // Custom typing deactivates the preset, while exact query clear restores scoped lookup.
 get("search").value="custom query";await get("search").trigger("input");
 assert.equal(get("lens-retrieval").attrs["aria-pressed"],"false");
 await get("clear").trigger("click");assert.equal(get("search-mode").value,"lookup");assert.equal(get("search").value,"");
 assert.match(get("results-status").textContent,/2 matched \/ 4 eligible/);
 // Reset all filters: full synthetic 1979 inventory, no query or shortlist.
 await get("reset-filters").trigger("click");
 assert.equal(get("as-of").value,"1");assert.equal(get("capture-date").value,"");assert.equal(get("source").value,"");assert.equal(get("kind").value,"");assert.equal(get("shortlist-only").checked,false);
 assert.equal(get("search-mode").value,"lookup");assert.match(get("results-status").textContent,/1,979 matched \/ 1,979 eligible/);
 assert.equal(h.storage.get("radar-next-private-shortlist-v1"),JSON.stringify(["paper:s0","paper:s1"]));
 assert.ok(h.writes.every(([key])=>key==="radar-next-private-shortlist-v1"));assert.equal(h.requests(),1);
 await get("lens-runtime").trigger("click");assert.equal(get("search").value,topics[3]);assert.match(get("results-status").textContent,/1 matched \/ 1,979 eligible/);
 // URL opt-in ranked query is not an automatically selected preset.
 const direct=harness("?q="+encodeURIComponent(topics[0])+"&mode=ranked");await new Promise(setImmediate);
 assert.equal(direct.get("search").value,topics[0]);assert.equal(direct.get("search-mode").value,"ranked");assert.equal(direct.get("lens-evaluation").attrs["aria-pressed"],"false");assert.equal(direct.requests(),1);
 console.log("PASS: explicit preset clicks only, literal queries ranked via existing engine, exact scope/filter preservation, real matched terms, unknown/degraded state, manual clear/reset, full synthetic 1,979 inventory, existing URL routing, no extra fetch/storage keys.");
})().catch(e=>{console.error(e);process.exitCode=1});
