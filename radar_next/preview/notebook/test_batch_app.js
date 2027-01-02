/* Offline event test using a synthetic DOM/corpus, no network or private data. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const core=fs.readFileSync(__dirname+"/notebook.js","utf8"),app=fs.readFileSync(__dirname+"/app.js","utf8");
const ids=["arxiv:1234.00001","arxiv:1234.00002","arxiv:1234.00003"], S=[{date:"2030-01-01"},{date:"2030-01-02"}];
const row=(id,item_id,day)=>({id,item_id,title:item_id,source:"Synthetic",kind:"paper_metadata",observed_at:S[day].date+"T11:00:00Z",captures:[day],body_sha:id,body_status:"captured",url:"https://example.org/paper"});
const corpus={schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",snapshots:S,entities:{[ids[0]]:["a1","a2"],[ids[1]]:["b1"],[ids[2]]:["c2"]},versions:{a1:row("a1",ids[0],0),a2:row("a2",ids[0],1),b1:row("b1",ids[1],0),c2:row("c2",ids[2],1)},bodies:{a1:"old",a2:"new",b1:"past",c2:"later"}};
const KEY="radar-next-local-research-notebook-v1";
function url(items,asof){const u=new URL("https://owner.invalid/notebook/");items.forEach(id=>u.searchParams.append("items",id));u.searchParams.set("asof",asof);return u;}
function harness(items,asof,existing=true,defer=false){
 const map=new Map(),roots=[],cache=new Map(),windowListeners={};let calls=0,fail=false,release;
 if(existing)cache.set(KEY,JSON.stringify({schema_version:1,active:"p1",projects:[{id:"p1",question:"Existing investigation",status:"open",evidence:[]}]}));
 class Node{constructor(tag){this.tagName=tag;this.children=[];this.listeners={};this._text="";this.value="";this.disabled=false;this.attrs={};}
 set id(id){this._id=id;map.set(id,this)}get id(){return this._id}set textContent(v){this._text=String(v);this.children=[]}get textContent(){return this._text+this.children.map(c=>c.textContent).join("")}
 setAttribute(k,v){this.attrs[k]=String(v)}append(...nodes){this.children.push(...nodes)}replaceChildren(...nodes){this._text="";this.children=nodes}prepend(...nodes){this.children.unshift(...nodes)}
 addEventListener(k,fn){this.listeners[k]=fn}async trigger(k){return this.listeners[k]?.({preventDefault(){}})}focus(){} }
 const document={createElement:t=>new Node(t),createTextNode:v=>{const x=new Node("#text");x.textContent=v;return x},getElementById:id=>map.get(id)||null,body:new Node("body")};
 for(const id of ["storage","project-list","project-count","question","create","project","starters","clear-notebook","pending-investigation"]){const root=new Node("div");root.id=id;roots.push(root)}
 const loc=url(items,asof), location={href:loc.href,origin:loc.origin,search:loc.search};
 const context=vm.createContext({document,window:{addEventListener:(k,fn)=>windowListeners[k]=fn},URL,URLSearchParams,Blob,location,history:{replaceState(_,__,href){const u=new URL(href);location.href=u.href;location.search=u.search}},
 localStorage:{getItem:key=>cache.get(key)||null,setItem:(key,val)=>{if(fail)throw Error("blocked");cache.set(key,val)},removeItem:key=>cache.delete(key)},confirm:()=>true,crypto:{randomUUID:()=>"created"},setTimeout:fn=>fn(),
 fetch:async(u,o)=>{calls++;assert.equal(u.href,"https://owner.invalid/explorer/corpus.json");assert.equal(o.redirect,"error");assert.equal(o.mode,"same-origin");if(defer)await new Promise(resolve=>{release=resolve});return {ok:true,json:async()=>corpus}}});
 vm.runInContext(core+"\n"+app,context);
 function find(n,fn){if(fn(n))return n;for(const c of n.children){const r=find(c,fn);if(r)return r}return null}
 return {get:id=>map.get(id),find:fn=>roots.map(r=>find(r,fn)).find(Boolean),calls:()=>calls,stored:()=>JSON.parse(cache.get(KEY)||"{}"),location,fail:val=>{fail=val},release:()=>release?.()};
}
(async()=>{
 const existing=harness(ids.slice(0,2),"2030-01-01");
 assert.equal(existing.calls(),0);assert.equal(existing.get("attach-batch").disabled,true);assert.equal(existing.get("batch-project").value,"");assert.equal(existing.stored().projects[0].evidence.length,0);
 existing.get("batch-project").value="p1";await existing.get("batch-project").trigger("change");assert.equal(existing.calls(),0);
 await existing.get("attach-batch").trigger("click");assert.equal(existing.calls(),1);assert.equal(existing.stored().projects[0].evidence.length,2);
 assert.ok(existing.stored().projects[0].evidence.every(e=>e.asOf==="2030-01-01"&&e.after.date==="2030-01-01"));
 assert.equal(existing.stored().projects[0].evidence[0].after.id,"a1");assert.equal(existing.location.search,"");
 assert.ok(existing.get("pending-investigation").textContent.includes("2 attached"));
 const fresh=harness(ids,"2030-01-01",false);
 assert.equal(fresh.calls(),0);assert.equal(fresh.get("attach-batch").disabled,true);
 fresh.get("question").value="New question";await fresh.get("create").trigger("submit");assert.equal(fresh.calls(),0);assert.equal(fresh.get("batch-project").value,"created");
 await fresh.get("attach-batch").trigger("click");assert.equal(fresh.calls(),1);assert.equal(fresh.stored().projects[0].evidence.length,0);
 assert.ok(fresh.get("pending-investigation").textContent.includes("Nothing was attached"));assert.ok(fresh.get("pending-investigation").textContent.includes("status unknown"));
 const remove=fresh.find(n=>n.attrs["aria-label"]==="Remove "+ids[2]+" from pending selection");await remove.trigger("click");
 await fresh.get("attach-batch").trigger("click");assert.equal(fresh.calls(),1);assert.equal(fresh.stored().projects[0].evidence.length,2);
 const fail=harness(ids.slice(0,2),"2030-01-01");fail.get("batch-project").value="p1";await fail.get("batch-project").trigger("change");fail.fail(true);
 await fail.get("attach-batch").trigger("click");assert.equal(fail.stored().projects[0].evidence.length,0);assert.ok(fail.get("pending-investigation").textContent.includes("persistent write could not be confirmed"));
 const interrupted=harness(ids.slice(0,2),"2030-01-01",true,true);
 interrupted.get("batch-project").value="p1";await interrupted.get("batch-project").trigger("change");
 const inFlight=interrupted.get("attach-batch").trigger("click");assert.equal(interrupted.calls(),1);
 await interrupted.get("clear-notebook").trigger("click");assert.equal(interrupted.location.search,"");interrupted.release();await inFlight;
 assert.deepEqual(interrupted.stored(),{});assert.equal(interrupted.get("pending-investigation").hidden,true);
 const invalid=harness(ids.slice(0,2),"2030-02-30");assert.equal(invalid.calls(),0);assert.ok(invalid.get("pending-investigation").textContent.includes("Invalid"));
 console.log("PASS: synthetic app arrival pending only, explicit existing/new project, attach at cutoff, missing item all-or-nothing and retry, persistent rollback, invalid handoff no fetch.");
})().catch(e=>{console.error(e);process.exitCode=1});
