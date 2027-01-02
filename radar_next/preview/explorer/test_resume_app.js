/* Six precommitted matched synthetic interrupted-search tasks; no private corpus. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const fixture=JSON.parse(fs.readFileSync(__dirname+"/resume_fixture.json","utf8"));
const first=fixture.corpus.first_date,last=fixture.corpus.last_date,n=fixture.corpus.n;
const snapshots=[{id:"s0",date:first,completed_at:first+"T13:00:00Z",count:20,status:"degraded",issues:[]},{id:"s1",date:last,completed_at:last+"T13:00:00Z",count:20,status:"degraded",issues:[]}];
const data={schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",semantic_support:"unassessed",export_sha256:"a".repeat(64),snapshots,entities:{},versions:{},bodies:{},counts:{identities:n,unique_observations:n,memberships:n}};
const topics=["evaluation","inference latency","retrieval","agent runtime"];
for(let i=0;i<n;i++){
 const id="paper:s"+i,ref="o"+i,day=i<20?0:1,topic=topics[i%4];
 data.entities[id]=[ref];data.versions[ref]={id:ref,item_id:id,title:"Synthetic "+i+" "+topic,source:day?"Other feed":"Paper feed",kind:i%7===6?"community":"paper_metadata",captures:[day],body_sha:ref,observed_at:snapshots[day].date+"T12:00:00Z",body_status:"captured",url:"https://example.org/source",links:[]};data.bodies[ref]="Synthetic captured "+topic;
}
const KEY="radar-next-private-search-checkpoint-v1";
function harness({search="",storage=new Map([["radar-next-private-shortlist-v1",JSON.stringify(fixture.corpus.shortlist)]]),catalog=data,baseline=false,blocked=false}={}){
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
const ids=["batch-count","batch-scope","batch-message","batch-go","batch-clear","batch-selected","coverage","health-label","health-list","results-status","results-list","previous","next","page-label","search","inspector","shortlist-only","search-mode","as-of","capture-date","source","kind","saved-count","save-note","ranked-note","digest","filters","clear","results-title","lens-buttons","lens-status","reset-filters",...(baseline?[]:["checkpoint-controls","save-search","resume-search","forget-search","resume-status"])];
ids.forEach(id=>{const n=new Node(id==="batch-go"?"a":"div");n.id=id});map.get("search-mode").value="lookup";
const parent=new Node("details");parent.append(map.get("health-list"));
let requests=0;const writes=[];let events=0;
const ctx=vm.createContext({document,URL,URLSearchParams,location:{search},localStorage:{getItem(k){if(blocked)throw Error("storage blocked");return storage.has(k)?storage.get(k):null},setItem(k,v){if(blocked)throw Error("storage blocked");writes.push([k,v]);storage.set(k,v)},removeItem(k){if(blocked)throw Error("storage blocked");storage.delete(k)}},matchMedia:()=>({matches:false}),setTimeout:fn=>fn(),clearTimeout(){},fetch:async(path)=>{requests++;assert.equal(path,"corpus.json");return {ok:true,json:async()=>catalog}}});
const s=fs.readFileSync(__dirname+"/search.js","utf8"),b=fs.readFileSync(__dirname+"/batch.js","utf8"),app=fs.readFileSync(baseline&&process.env.BASELINE_APP?process.env.BASELINE_APP:__dirname+"/app.js","utf8");vm.runInContext(s+"\n"+fs.readFileSync(__dirname+"/ranked_search.js","utf8")+"\n"+fs.readFileSync(__dirname+"/ranked_search_v2.js","utf8")+"\n"+b+"\n"+app,ctx);
return {get:id=>map.get(id),requests:()=>requests,writes,storage,events:()=>events,act:async(id,type)=>{events++;await map.get(id).trigger(type)}};
}

const ready=()=>new Promise(setImmediate);
async function target(h,t){
 const change=async(id,v,ev="change")=>{const node=h.get(id);if(node.value!==v){node.value=v;await h.act(id,ev)}};
 await change("search",t.query,"input");await change("search-mode",t.mode);await change("as-of",t.asOf);await change("capture-date",t.date);await change("source",t.source);await change("kind",t.kind);
 if(h.get("shortlist-only").checked!==t.shortlist){h.get("shortlist-only").checked=t.shortlist;await h.act("shortlist-only","change")}
 for(let p=0;p<t.page;p++){assert.equal(h.get("next").disabled,false,"fixture page must exist");await h.act("next","click")}
}
function state(h){const g=h.get;return {query:g("search").value,mode:g("search-mode").value,asOf:g("as-of").value,date:g("capture-date").value,source:g("source").value,kind:g("kind").value,shortlist:g("shortlist-only").checked,page:g("page-label").textContent,matches:g("results-status").textContent,titles:g("results-list").querySelectorAll(".r-title").map(n=>n.textContent)}}
(async()=>{
 const counts=[];
 for(const task of fixture.tasks){
  const baseline=harness({baseline:true});await ready();await target(baseline,task);const expected=state(baseline);
  const baselineReopen=harness({baseline:true});await ready();await target(baselineReopen,task);assert.deepEqual(state(baselineReopen),expected);
  const candidate=harness();await ready();await target(candidate,task);assert.deepEqual(state(candidate),expected);assert.equal(candidate.storage.has(KEY),false,"no autosave");
  await candidate.act("save-search","click");assert.ok(candidate.storage.has(KEY));
  const stored=JSON.parse(candidate.storage.get(KEY));assert.deepEqual(Object.keys(stored).sort(),["schema","searchContract","exportSha","cutoff","query","mode","date","source","kind","shortlist","page"].sort());assert.ok(!JSON.stringify(stored).includes("example.org/source"));assert.equal(stored.page,task.page);
  const reopened=harness({storage:candidate.storage});await ready();assert.equal(reopened.get("search").value,"","no automatic restore");assert.equal(reopened.get("as-of").value,"1");assert.equal(reopened.get("resume-search").disabled,false);
  await reopened.act("resume-search","click");assert.deepEqual(state(reopened),expected);assert.equal(reopened.requests(),1);assert.equal(candidate.requests(),1);
  counts.push({id:task.id,baselineReconstructionEvents:baselineReopen.events(),candidateResumeEvents:reopened.events(),candidateSaveEvents:1});
 }
 const original=harness();await ready();await target(original,fixture.tasks[1]);await original.act("save-search","click");const raw=original.storage.get(KEY);
 const direct=harness({storage:original.storage,search:"?q=runtime"});await ready();assert.equal(direct.get("search").value,"runtime");assert.equal(direct.storage.get(KEY),raw);
 const changed=harness({storage:original.storage,catalog:{...data,export_sha256:"b".repeat(64)}});await ready();const before=state(changed);await changed.act("resume-search","click");assert.deepEqual(state(changed),before);assert.match(changed.get("resume-status").textContent,/different capture export/);assert.equal(changed.storage.get(KEY),raw);
 for(const mutate of [v=>v.cutoff.completed="2030-01-01T14:00:00Z",v=>v.searchContract="other",v=>v.source="nonexistent",v=>v.page=-1]){
  const v=JSON.parse(raw);mutate(v);const storage=new Map([[KEY,JSON.stringify(v)]]);const h=harness({storage});await ready();const before=state(h);await h.act("resume-search","click");assert.deepEqual(state(h),before);assert.match(h.get("resume-status").textContent,/not applied|not moved|invalid/);
 }
 const bad=harness({storage:new Map([[KEY,"{" ]])});await ready();await bad.act("resume-search","click");assert.match(bad.get("resume-status").textContent,/unavailable or unreadable/);
 const denied=harness({blocked:true});await ready();await denied.act("save-search","click");assert.match(denied.get("resume-status").textContent,/could not be saved/);assert.equal(denied.storage.has(KEY),false);
 const forget=harness({storage:original.storage});await ready();const pre=state(forget);await forget.act("forget-search","click");assert.equal(forget.storage.has(KEY),false);assert.deepEqual(state(forget),pre);assert.equal(forget.get("resume-search").disabled,true);
 // Saved page no longer exists after current shortlist changes; explicit first-page fallback.
 const paged=harness();await ready();await target(paged,fixture.tasks[5]);await paged.act("save-search","click");const p=JSON.parse(paged.storage.get(KEY));p.shortlist=true;paged.storage.set(KEY,JSON.stringify(p));const shrunk=harness({storage:paged.storage});await ready();await shrunk.act("resume-search","click");assert.match(shrunk.get("resume-status").textContent,/saved page is unavailable/);
 console.log(JSON.stringify({scope:fixture.scope,baselineSource:process.env.BASELINE_APP?"exact previous app.js captured from local commit":"unchanged controls without checkpoint UI",tasks:counts,baselineReconstructionEvents:counts.reduce((s,x)=>s+x.baselineReconstructionEvents,0),candidateResumeEvents:counts.reduce((s,x)=>s+x.candidateResumeEvents,0),candidateSaveEvents:counts.length}));
 console.log("PASS six matched state/results, no automatic save/restore, exact export/cutoff/version mismatch, URL precedence, malformed/storage error, explicit forget, unavailable page fallback, one corpus fetch only.");
})().catch(e=>{console.error(e);process.exitCode=1});
