/* Offline event test using a synthetic DOM/corpus, no network or private data. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const core=fs.readFileSync(__dirname+"/notebook.js","utf8"),app=fs.readFileSync(__dirname+"/app.js","utf8");
const ids=["arxiv:1234.56789","arxiv:9876.54321","arxiv:1234.00003"], S=[{date:"2030-01-01"},{date:"2030-01-02"}];
const row=(id,item_id,day)=>({id,item_id,title:item_id,source:"Synthetic",kind:"paper_metadata",observed_at:S[day].date+"T11:00:00Z",captures:[day],body_sha:id,body_status:"captured",url:"https://example.org/paper"});
const corpus={schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",snapshots:S,entities:{[ids[0]]:["o1","o2"],[ids[1]]:["o3"],[ids[2]]:["c2"]},versions:{o1:row("o1",ids[0],0),o2:row("o2",ids[0],1),o3:row("o3",ids[1],0),c2:row("c2",ids[2],1)},bodies:{o1:"old",o2:"new",o3:"past",c2:"later"}};
const KEY="radar-next-local-research-notebook-v1";
function url(items,asof){const u=new URL("https://owner.invalid/notebook/");items.forEach(id=>u.searchParams.append("items",id));u.searchParams.set("asof",asof);return u;}
function harness(items,asof,existing=true,defer=false,width=390,baseline=false){
 const map=new Map(),roots=[],cache=new Map(),windowListeners={};let calls=0,fail=false,release;
 const N=require("./notebook.js"),prior=N.load(null);if(existing){for(let i=1;i<=20;i++)N.create(prior,"Synthetic navigation question "+String(i).padStart(2,"0")+": compare recorded options","synthetic-mobile-p"+String(i).padStart(2,"0"));N.addEvidence(prior.projects[16],corpus,ids[0]);prior.projects[16].experiment.baseline="Synthetic baseline";prior.projects[16].decision=N.prepareDecision(prior.projects[16],"watch","Synthetic reason","Synthetic criterion",ids[0],"after");prior.active="synthetic-mobile-p03"}cache.set(KEY,JSON.stringify(prior));const events=[];let confirmValue=true;
 class Node{constructor(tag){this.tagName=tag;this.children=[];this.listeners={};this._text="";this.value="";this.disabled=false;this.attrs={};}
 set id(id){this._id=id;map.set(id,this)}get id(){return this._id}set textContent(v){this._text=String(v);this.children=[]}get textContent(){return this._text+this.children.map(c=>c.textContent).join("")}
 setAttribute(k,v){this.attrs[k]=String(v)}append(...nodes){this.children.push(...nodes)}replaceChildren(...nodes){this._text="";this.children=nodes}prepend(...nodes){this.children.unshift(...nodes)}
 addEventListener(k,fn){this.listeners[k]=fn}async trigger(k){return this.listeners[k]?.({preventDefault(){}})}focus(options){events.push(["focus",this.id,options])}scrollIntoView(options){events.push(["scroll",this.id,options])} }
 const document={createElement:t=>new Node(t),createTextNode:v=>{const x=new Node("#text");x.textContent=v;return x},getElementById:id=>map.get(id)||null,body:new Node("body")};
 for(const id of ["storage","project-list","project-count","question","create","project","starters","clear-notebook","pending-investigation","import-copy","import-file","import-status",...(baseline?[]:["project-manager","project-manager-summary"])]){const root=new Node("div");root.id=id;roots.push(root)}
 const loc=items.length?url(items,asof):new URL("https://owner.invalid/notebook/"), location={href:loc.href,origin:loc.origin,search:loc.search};
 const context=vm.createContext({document,window:{matchMedia:()=>({matches:width<=760,addEventListener(){}}),addEventListener:(k,fn)=>windowListeners[k]=fn},URL,URLSearchParams,Blob,location,history:{replaceState(_,__,href){const u=new URL(href);location.href=u.href;location.search=u.search}},
 localStorage:{getItem:key=>cache.get(key)||null,setItem:(key,val)=>{if(fail)throw Error("blocked");cache.set(key,val)},removeItem:key=>cache.delete(key)},confirm:()=>confirmValue,crypto:{randomUUID:()=>"created"},setTimeout:fn=>fn(),
 fetch:async(u,o)=>{calls++;assert.equal(u.href,"https://owner.invalid/explorer/corpus.json");assert.equal(o.redirect,"error");assert.equal(o.mode,"same-origin");if(defer)await new Promise(resolve=>{release=resolve});return {ok:true,json:async()=>corpus}}});
 vm.runInContext(core+"\n"+(baseline?fs.readFileSync(process.env.BASELINE_APP,"utf8"):app),context);
 function find(n,fn){if(fn(n))return n;for(const c of n.children){const r=find(c,fn);if(r)return r}return null}
 return {get:id=>map.get(id),find:fn=>roots.map(r=>find(r,fn)).find(Boolean),calls:()=>calls,stored:()=>JSON.parse(cache.get(KEY)||"{}"),location,fail:val=>{fail=val},release:()=>release?.(),events,prior,confirm:v=>confirmValue=v,storageEvent:v=>{cache.set(KEY,JSON.stringify(v));windowListeners.storage?.({key:KEY})}};
}
function nav(h){assert.deepEqual(h.events.map(e=>e.slice(0,2)),[["focus","project"],["scroll","project"]])}
(async()=>{
 const crypto=require("node:crypto"),fixture=fs.readFileSync(__dirname+"/mobile_navigation_fixture.json"),protocol=JSON.parse(fs.readFileSync(__dirname+"/mobile_navigation_protocol.json"));
 assert.equal(crypto.createHash("sha256").update(fixture).digest("hex"),protocol.fixture_sha256);
 const html=fs.readFileSync(__dirname+"/index.html","utf8"),css=fs.readFileSync(__dirname+"/style.css","utf8");
 assert.match(html,/<details id="project-manager" open><summary id="project-manager-summary">/);assert.match(html,/<section id="project" tabindex="-1"/);
 assert.match(css,/@media\(min-width:761px\)\{#project-manager-summary\{display:none\}\}/);
 for(const width of [320,390]){
 const h=harness([],"2030-01-02",true,false,width);assert.equal(h.get("project-manager").open,false);assert.match(h.get("project-manager-summary").textContent,/Investigations · 20 · Synthetic navigation question 03/);assert.equal(h.events.length,0);assert.equal(h.calls(),0);
 h.get("project-manager").open=true;await h.get("project-list").children[16].trigger("click");assert.equal(h.get("project-manager").open,false);nav(h);assert.equal(h.stored().active,"synthetic-mobile-p17");assert.deepEqual(h.stored().projects,h.prior.projects);assert.equal(h.calls(),0);
 const empty=harness([],"2030-01-02",false,false,width);assert.equal(empty.get("project-manager").open,true);empty.get("question").value=" ";await empty.get("create").trigger("submit");assert.equal(empty.events.length,0);assert.equal(empty.get("project-manager").open,true);empty.get("question").value="New synthetic question";await empty.get("create").trigger("submit");nav(empty);assert.equal(empty.get("project-manager").open,false);assert.equal(empty.stored().projects.length,1);
 for(const existing of [false,true]){
 const batch=harness(ids.slice(0,2),"2030-01-02",existing,false,width);assert.equal(batch.get("pending-investigation").hidden,false);assert.equal(batch.calls(),0);assert.equal(batch.events.length,0);
 if(!existing){batch.get("question").value="Batch synthetic";await batch.get("create").trigger("submit");nav(batch)}else{assert.ok(batch.get("attach-current"));batch.get("batch-project").value=batch.stored().active;await batch.get("batch-project").trigger("change")}
 const n=batch.events.length;await batch.get("attach-batch").trigger("click");assert.equal(batch.calls(),1);assert.equal(batch.events.length,n);assert.ok(batch.stored().projects.find(p=>p.id===batch.stored().active).evidence.every(e=>e.asOf==="2030-01-02"));
 }
 h.get("project-manager").open=true;const n=h.events.length;h.get("edit-question").value="Edited synthetic question";await h.get("edit-question").trigger("change");assert.equal(h.events.length,n);assert.equal(h.get("project-manager").open,true);const before=h.stored();h.confirm(false);await h.get("clear-notebook").trigger("click");assert.deepEqual(h.stored(),before);assert.equal(h.events.length,n);
 const changed=JSON.parse(JSON.stringify(before));changed.projects[0].notes="Synthetic external change";h.storageEvent(changed);assert.equal(h.events.length,n);assert.match(h.get("storage").textContent,/Another tab changed/);
 const N=require("./notebook.js"),exp=N.load(null);N.create(exp,"Synthetic import","imported-source");const raw=JSON.stringify(exp);h.get("import-file").files=[{size:raw.length,text:async()=>raw}];h.confirm(true);await h.get("import-copy").trigger("click");assert.equal(h.events.length,n);assert.equal(h.get("project-manager").open,true);assert.ok(h.stored().projects.some(p=>p.imported));assert.equal(h.calls(),0);
 }
 const desk=harness([],"2030-01-02",true,false,1024);assert.equal(desk.get("project-manager").open,true);await desk.get("project-list").children[16].trigger("click");desk.get("question").value="Desktop synthetic";await desk.get("create").trigger("submit");assert.equal(desk.events.length,0);assert.equal(desk.get("project-manager").open,true);assert.equal(desk.calls(),0);
 if(process.env.BASELINE_APP&&process.env.BASELINE_INDEX){const prev=harness([],"2030-01-02",true,false,390,true);const old=fs.readFileSync(process.env.BASELINE_INDEX,"utf8");assert.ok(!old.includes('id="project-manager"'));assert.equal(prev.get("project-list").children.length,20);await prev.get("project-list").children[16].trigger("click");assert.equal(prev.events.length,0);assert.equal(prev.stored().active,"synthetic-mobile-p17");console.log("Baseline: 20 project buttons precede active panel; no disclosure or selection focus/scroll.")}
 console.log("PASS six synthetic tasks at 320/390 mobile and 1024 desktop; native keyboard activation and actual iOS rendering untested.");
})().catch(e=>{console.error(e);process.exitCode=1});
