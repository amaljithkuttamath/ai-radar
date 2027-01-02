/* Synthetic DOM workflow test. No browser, private corpus, external network or hosting. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const core=fs.readFileSync(__dirname+"/notebook.js","utf8"), app=fs.readFileSync(__dirname+"/app.js","utf8");
const synthetic={
 schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",snapshots:[{date:"2030-01-01"},{date:"2030-01-02"}],
 entities:{"arxiv:1234.56789":["o1","o2"]},
 versions:{o1:{id:"o1",item_id:"arxiv:1234.56789",title:"Synthetic study",source:"Paper feed",kind:"paper_metadata",observed_at:"2030-01-01T11:00:00Z",captures:[0],body_sha:"x",body_status:"captured",url:"https://example.org/paper"},
 o2:{id:"o2",item_id:"arxiv:1234.56789",title:"Synthetic revised",source:"Paper feed",kind:"paper_metadata",observed_at:"2030-01-02T11:00:00Z",captures:[1],body_sha:"y",body_status:"captured",url:"https://example.org/paper"}},
 bodies:{x:"The synthetic experiment saved 10%.",y:"The synthetic experiment saved 11%."}
};
const cache=new Map(),downloaded=[];
function harness(){
 const ids=new Map(),roots=[];
 class Node{
  constructor(tag){this.tagName=tag;this.children=[];this.listeners={};this._text="";this.value="";this.disabled=false;}
  set id(id){this._id=id;ids.set(id,this)} get id(){return this._id}
  set textContent(v){this._text=String(v);this.children=[]}get textContent(){return this._text+this.children.map(c=>c.textContent).join("")}
  setAttribute(k,v){this[k]=String(v)}
  append(...nodes){this.children.push(...nodes)} replaceChildren(...nodes){this._text="";this.children=nodes}
  prepend(...nodes){this.children.unshift(...nodes)}
  addEventListener(k,fn){this.listeners[k]=fn}
  async trigger(k){return this.listeners[k]?.({preventDefault(){}})}
  focus(){}click(){}remove(){}
 }
 const document={createElement:t=>new Node(t),createTextNode:v=>{const n=new Node("#text");n.textContent=v;return n},getElementById:id=>ids.get(id)||null,body:new Node("body")};
 for(const id of ["storage","project-list","project-count","question","create","project","starters","clear-notebook"]){const root=new Node("div");root.id=id;roots.push(root)}
 let calls=0, decision=true, failWrites=false, failRemove=false; const prompts=[],windowListeners={};
 class TestURL extends URL{static createObjectURL(blob){downloaded.push(blob);return "blob:synthetic"}static revokeObjectURL(){}}
 const context=vm.createContext({document,window:{addEventListener:(k,fn)=>windowListeners[k]=fn},URL:TestURL,URLSearchParams,Blob,location:{href:"https://owner.invalid/notebook/?id=arxiv%3A1234.56789",origin:"https://owner.invalid",search:"?id=arxiv%3A1234.56789"},
 localStorage:{getItem:key=>cache.get(key)||null,setItem:(key,v)=>{if(failWrites)throw Error("write denied");cache.set(key,v)},removeItem:key=>{if(failRemove)throw Error("remove denied");cache.delete(key)}},confirm:text=>{prompts.push(text);return decision},crypto:{randomUUID:()=>"p1"},
 setTimeout:fn=>fn(),fetch:async(url,options)=>{calls++;assert.equal(url.href,"https://owner.invalid/explorer/corpus.json");assert.equal(options.credentials,"same-origin");assert.equal(options.mode,"same-origin");assert.equal(options.redirect,"error");return {ok:true,json:async()=>synthetic}}});
 vm.runInContext(core+"\n"+app,context);
 function findText(node,tag,text){if(node.tagName===tag&&node.textContent===text)return node;for(const child of node.children){const r=findText(child,tag,text);if(r)return r}return null}
 return {get:id=>ids.get(id),find:(tag,text)=>roots.map(root=>findText(root,tag,text)).find(Boolean),calls:()=>calls,confirm:value=>{decision=value},failWrites:value=>{failWrites=value},failRemove:value=>{failRemove=value},storageEvent:key=>windowListeners.storage?.({key}),prompts};
}
(async()=>{
 const h=harness();assert.equal(h.calls(),0);await h.find("button","Does a cheaper model preserve policy?").trigger("click");assert.equal(h.get("question").value,"Does a cheaper model preserve policy?");assert.equal(h.calls(),0);h.get("question").value="Does the result change?";await h.get("create").trigger("submit");
 assert.equal(h.calls(),0);assert.equal(h.get("evidence-id").value,"arxiv:1234.56789");
 // The Add evidence form is created dynamically; submit its explicit action.
 const button=h.find("button","Add evidence");assert.ok(button);
 // Locate its enclosing form by scanning current project nodes.
 const findForm=node=>node.tagName==="form"&&node.children.some(c=>c.textContent.includes("Add evidence"))?node:node.children.map(findForm).find(Boolean);
 const form=findForm(h.get("project"));assert.ok(form);h.get("attach-asof").value="2030-01-01";
 await form.trigger("submit");assert.equal(h.calls(),1);
 assert.ok(h.get("project").textContent.includes("Title comparison"));
 assert.ok(h.get("project").textContent.includes("Captured text comparison"));
 assert.equal(h.get("version-before").value,"o1");assert.equal(h.get("version-after").value,"o1");
 assert.equal(h.get("evidence-scope").value,"2030-01-01");
 h.confirm(false);h.get("evidence-scope").value="";await h.get("evidence-scope").trigger("change");
 assert.equal(h.get("evidence-scope").value,"2030-01-01");assert.equal(h.get("version-after").value,"o1");
 h.confirm(true);h.get("evidence-scope").value="";await h.get("evidence-scope").trigger("change");
 assert.equal(h.get("version-after").value,"o2");
 h.get("claim-predicate").value="<svg>my own hypothesis";await h.get("claim-predicate").trigger("input");
 h.get("exp-stop").value="Reject if validity fails";await h.get("exp-stop").trigger("input");
 const saved=JSON.parse([...cache.values()][0]);
 assert.equal(saved.projects[0].evidence[0].claim.predicate,"<svg>my own hypothesis");
 assert.equal(saved.projects[0].experiment.stop,"Reject if validity fails");
 assert.ok(!JSON.stringify(saved).includes(synthetic.bodies.x));
 await h.find("button","Export Markdown").trigger("click");
 const md=await downloaded.at(-1).text();assert.ok(md.includes("&lt;svg&gt;my own hypothesis"));assert.ok(md.includes("not independently verified"));
 await h.find("button","Export JSON").trigger("click");
 const json=JSON.parse(await downloaded.at(-1).text());assert.equal(json.projects[0].evidence[0].after.id,"o2");
 // Restore notebook state without implicit corpus retrieval.
 const restored=harness();assert.equal(restored.calls(),0);assert.ok(restored.find("button","Load captured evidence"));
 await restored.find("button","Load captured evidence").trigger("click");assert.equal(restored.calls(),1);
 assert.ok(restored.get("project").textContent.includes("Captured text comparison"));
 // Explicitly cancel evidence, project and clear confirmations.
 const before=[...cache.values()][0];
 const denied=harness();denied.confirm(true);denied.failWrites(true);await denied.find("button","Remove evidence").trigger("click");
 assert.equal([...cache.values()][0],before);assert.ok(denied.get("storage").textContent.includes("Could not confirm removal"));assert.ok(denied.find("button","Remove evidence"));
 restored.confirm(false);await restored.find("button","Remove evidence").trigger("click");assert.equal([...cache.values()][0],before);
 await restored.find("button","Delete project").trigger("click");assert.equal([...cache.values()][0],before);
 await restored.get("clear-notebook").trigger("click");assert.equal([...cache.values()][0],before);
 // Confirm removal and verify actual persistent storage changes.
 restored.confirm(true);await restored.find("button","Remove evidence").trigger("click");
 assert.equal(JSON.parse([...cache.values()][0]).projects[0].evidence.length,0);
 await restored.find("button","Delete project").trigger("click");
 assert.equal(JSON.parse([...cache.values()][0]).projects.length,0);
 restored.get("question").value="Clear this test";await restored.get("create").trigger("submit");
 const storedBeforeClear=[...cache.values()][0];assert.ok(storedBeforeClear.includes("Clear this test"));
 restored.failRemove(true);await restored.get("clear-notebook").trigger("click");assert.equal([...cache.values()][0],storedBeforeClear);assert.ok(restored.get("storage").textContent.includes("Could not confirm"));
 restored.failRemove(false);
 const stale=harness();
 await restored.get("clear-notebook").trigger("click");assert.equal(cache.size,0);
 // A delayed cross-tab event cannot resurrect cleared notes: pre-write check.
 stale.get("edit-question").value="stale overwrite attempt";await stale.get("edit-question").trigger("change");
 assert.equal(cache.size,0);assert.ok(stale.get("storage").textContent.includes("Another tab changed"));
 stale.storageEvent("radar-next-local-research-notebook-v1");assert.equal(cache.size,0);
 const newTab=harness();newTab.get("question").value="new saved project";await newTab.get("create").trigger("submit");
 stale.storageEvent("radar-next-local-research-notebook-v1");assert.ok(stale.get("project").textContent.includes("Investigation question"));
 await newTab.get("clear-notebook").trigger("click");stale.storageEvent("radar-next-local-research-notebook-v1");assert.equal(cache.size,0);assert.ok(stale.get("project").textContent.includes("Start with one question"));
 assert.ok(restored.get("storage").textContent.includes("cleared"));
 console.log("PASS: actual app event flow (synthetic DOM): explicit Add/Load only with same-origin no redirects; historical cutoff and cancel; structured notes and exports; delete/removal/clear cancellations, persistent deletion, clear failure.");
})().catch(e=>{console.error(e);process.exitCode=1});
