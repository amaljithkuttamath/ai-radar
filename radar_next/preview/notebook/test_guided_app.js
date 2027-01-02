/* Offline event test using a synthetic DOM/corpus, no network or private data. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const core=fs.readFileSync(__dirname+"/notebook.js","utf8"),app=fs.readFileSync(__dirname+"/app.js","utf8");
const ids=["arxiv:1234.00001","arxiv:1234.00002","arxiv:1234.00003"], S=[{date:"2030-01-01"},{date:"2030-01-02"}];
const row=(id,item_id,day)=>({id,item_id,title:item_id,source:"Synthetic",kind:"paper_metadata",observed_at:S[day].date+"T11:00:00Z",captures:[day],body_sha:id,body_status:"captured",url:"https://example.org/paper"});
const corpus={schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",snapshots:S,entities:{[ids[0]]:["a1","a2"],[ids[1]]:["b1"],[ids[2]]:["c2"]},versions:{a1:row("a1",ids[0],0),a2:row("a2",ids[0],1),b1:row("b1",ids[1],0),c2:row("c2",ids[2],1)},bodies:{a1:"old",a2:"new",b1:"past",c2:"later"}};
const KEY="radar-next-local-research-notebook-v1";
function url(items,asof){const u=new URL("https://owner.invalid/notebook/");items.forEach(id=>u.searchParams.append("items",id));u.searchParams.set("asof",asof);return u;}
function harness(items,asof,existing=true,defer=false){
 const map=new Map(),roots=[],cache=new Map(),windowListeners={};let calls=0,fail=false,release;const downloads=[];
 if(existing)cache.set(KEY,JSON.stringify(typeof existing==="object"?existing:{schema_version:1,active:"p1",projects:[{id:"p1",question:"Existing investigation",status:"open",evidence:[]}]}));
 class Node{constructor(tag){this.tagName=tag;this.children=[];this.listeners={};this._text="";this.value="";this.disabled=false;this.attrs={};this.dataset={};}
 set id(id){this._id=id;map.set(id,this)}get id(){return this._id}set textContent(v){this._text=String(v);this.children=[]}get textContent(){return this._text+this.children.map(c=>c.textContent).join("")}
 setAttribute(k,v){this.attrs[k]=String(v)}append(...nodes){this.children.push(...nodes)}replaceChildren(...nodes){this._text="";this.children=nodes}prepend(...nodes){this.children.unshift(...nodes)}
 addEventListener(k,fn){this.listeners[k]=fn}async trigger(k){return this.listeners[k]?.({preventDefault(){}})}focus(){}click(){}remove(){}querySelectorAll(tag){return this.children.flatMap(n=>[...(n.tagName===tag?[n]:[]),...n.querySelectorAll(tag)])} }
 const document={createElement:t=>new Node(t),createTextNode:v=>{const x=new Node("#text");x.textContent=v;return x},getElementById:id=>map.get(id)||null,body:new Node("body")};
 for(const id of ["storage","project-list","project-count","question","create","project","starters","clear-notebook","pending-investigation"]){const root=new Node("div");root.id=id;roots.push(root)}
 const loc=url(items,asof), location={href:loc.href,origin:loc.origin,search:loc.search};
 class TestURL extends URL{static createObjectURL(blob){downloads.push(blob);return "blob:synthetic"}static revokeObjectURL(){}}
 const context=vm.createContext({document,window:{addEventListener:(k,fn)=>windowListeners[k]=fn},URL:TestURL,URLSearchParams,Blob,location,history:{replaceState(_,__,href){const u=new URL(href);location.href=u.href;location.search=u.search}},
 localStorage:{getItem:key=>cache.get(key)||null,setItem:(key,val)=>{if(fail)throw Error("blocked");cache.set(key,val)},removeItem:key=>cache.delete(key)},confirm:()=>true,crypto:{randomUUID:()=>"created"},setTimeout:fn=>fn(),
 fetch:async(u,o)=>{calls++;assert.equal(u.href,"https://owner.invalid/explorer/corpus.json");assert.equal(o.redirect,"error");assert.equal(o.mode,"same-origin");if(defer)await new Promise(resolve=>{release=resolve});return {ok:true,json:async()=>corpus}}});
 vm.runInContext(core+"\n"+fs.readFileSync(__dirname+"/matrix.js","utf8")+"\nconst RadarMatrixCatalog={schema_version:1,mode:\"curated_comparison_not_semantic_review\",publication_eligible:false,items:{}};\n"+app,context);
 function find(n,fn){if(fn(n))return n;for(const c of n.children){const r=find(c,fn);if(r)return r}return null}
 return {downloads,get:id=>map.get(id),find:fn=>roots.map(r=>find(r,fn)).find(Boolean),calls:()=>calls,stored:()=>JSON.parse(cache.get(KEY)||"{}"),location,fail:val=>{fail=val},release:()=>release?.()};
}

(async()=>{
 const start=harness([],"2030-01-01",false);start.get("question").value="Do these two approaches beat my baseline?";
 await start.get("create").trigger("submit");assert.equal(start.calls(),0);
 const project=start.stored().projects[0];assert.equal(project.question,"Do these two approaches beat my baseline?");
 const explore=start.find(n=>n.tagName==="a"&&n.textContent==="Find 2–5 papers");assert.equal(explore.href,"../explorer/");
 // Explorer selection/handoff is independently exercised in test_batch_explorer.js.
 // Run the actual same batch handoff generator and resume a new synthetic page
 // using the persisted project from the question-first step.
 const handoff=require("../explorer/batch.js");
 const u=new URL(handoff.url(ids.slice(0,2),"2030-01-01"),"https://owner.invalid/explorer/");
 assert.deepEqual([...u.searchParams.keys()],["items","items","asof"]);
 assert.ok(!u.href.includes("baseline"));const resume=harness(u.searchParams.getAll("items"),u.searchParams.get("asof"),start.stored());
 assert.equal(resume.calls(),0);assert.equal(resume.stored().projects[0].evidence.length,0);
 let targetEvents=0,attachClicks=0;
 assert.equal(resume.get("batch-project").value,"");assert.equal(resume.get("attach-batch").disabled,true);
 const direct=resume.get("attach-current");assert.ok(direct.attrs["aria-label"].includes(project.question));assert.ok(direct.attrs["aria-label"].includes("2030-01-01"));
 await direct.trigger("click");attachClicks++;
 assert.equal(resume.calls(),1);const after=resume.stored().projects[0];
 assert.equal(after.evidence.length,2);assert.ok(after.evidence.every(e=>e.asOf==="2030-01-01"));assert.equal(after.evidence[0].after.id,"a1");
 assert.ok(resume.find(n=>n.tagName==="table"),"matrix rendered");
 assert.equal(resume.find(n=>n.tagName==="a"&&n.textContent==="Review pinned research").href,"#compare-research");
 assert.ok(resume.get("compare-research"));assert.equal(resume.find(n=>n.tagName==="a"&&n.textContent==="Record decision").href,"#reader-decision");assert.ok(resume.get("reader-decision"));assert.equal(resume.find(n=>n.tagName==="a"&&n.textContent==="Export project").href,"#export-project");assert.ok(resume.get("export-project"));
 const decisionForm=resume.find(n=>n.tagName==="form"&&n.children.some(x=>x.children.some(y=>y.id==="save-decision")));
 assert.ok(decisionForm);resume.get("decision-action").value="watch";resume.get("decision-criterion").value="Revisit if independently replicated";
 await decisionForm.trigger("submit");assert.equal(resume.stored().projects[0].decision.action,"watch");
 const exportButton=resume.find(n=>n.tagName==="button"&&n.textContent==="Export JSON");await exportButton.trigger("click");
 const exported=JSON.parse(await resume.downloads.at(-1).text());assert.equal(exported.projects[0].decision.criterion,"Revisit if independently replicated");
 // Direct route must preserve existing target choices and shared rollback.
 const otherState=JSON.parse(JSON.stringify(start.stored()));otherState.projects.push({id:"other",question:"Other investigation",status:"open",evidence:[]});
 const alternative=harness(ids.slice(0,2),"2030-01-01",otherState);
 alternative.get("batch-project").value="other";await alternative.get("batch-project").trigger("change");
 const staleDirect=alternative.get("attach-current");await staleDirect.trigger("click");assert.equal(alternative.calls(),0);
 await alternative.get("attach-batch").trigger("click");assert.equal(alternative.stored().projects[0].evidence.length,0);assert.equal(alternative.stored().projects[1].evidence.length,2);
 const denied=harness(ids.slice(0,2),"2030-01-01",start.stored());denied.fail(true);
 await denied.get("attach-current").trigger("click");assert.equal(denied.stored().projects[0].evidence.length,0);assert.ok(denied.get("pending-investigation").textContent.includes("persistent write could not be confirmed"));
 const interrupted=harness(ids.slice(0,2),"2030-01-01",start.stored(),true);
 const pending=interrupted.get("attach-current").trigger("click");assert.equal(interrupted.calls(),1);
 await interrupted.get("clear-notebook").trigger("click");interrupted.release();await pending;assert.deepEqual(interrupted.stored(),{});
 assert.equal(resume.calls(),1);console.log(JSON.stringify({baseline:false,targetSelectionChangeEvents:targetEvents,attachClickEvents:attachClicks,totalTargetAndAttachEvents:targetEvents+attachClicks,workspaceQuestionPersisted:true,exactCutoff:"2030-01-01",matrixRendered:true,decisionExported:true,notebookFetchCalls:resume.calls()}));
})().catch(e=>{console.error(e);process.exitCode=1});
