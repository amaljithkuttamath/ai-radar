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
 const h=harness();h.get("question").value="Decision project";await h.get("create").trigger("submit");
 const findForm=(node,id)=>node.tagName==="form"&&node.children.some(c=>findId(c,id))?node:node.children.map(c=>findForm(c,id)).find(Boolean);
 const findId=(node,id)=>node.id===id||node.children.some(c=>findId(c,id));
 const submit=()=>findForm(h.get("project"),"save-decision").trigger("submit");
 h.get("decision-action").value="watch";h.get("decision-rationale").value="Needs evidence";h.get("decision-criterion").value="When independent baseline is beaten";
 await submit();assert.equal(h.calls(),0);let saved=JSON.parse([...cache.values()][0]);assert.equal(saved.projects[0].decision.action,"watch");assert.equal(saved.projects[0].decision.pin,null);
 // Attach exact evidence explicitly and save scoped Before pin.
 h.get("attach-asof").value="2030-01-01";await findForm(h.get("project"),"evidence-id").trigger("submit");
 assert.equal(h.calls(),1);h.get("decision-pin").value="0";await submit();
 saved=JSON.parse([...cache.values()][0]);assert.equal(saved.projects[0].decision.pin.ref.id,"o1");assert.equal(saved.projects[0].decision.pin.asOf,"2030-01-01");
 const prior=[...cache.values()][0];h.confirm(false);await h.find("button","Clear decision").trigger("click");assert.equal([...cache.values()][0],prior);
 // JSON export includes decision metadata; no body text.
 await h.find("button","Export JSON").trigger("click");
 const out=await downloaded.at(-1).text();assert.ok(out.includes("When independent baseline is beaten"));assert.ok(!out.includes(synthetic.bodies.x));
 // Denied persistent scope write must restore both reference and decision pin.
 const scopeDenied=harness();await scopeDenied.find("button","Load captured evidence").trigger("click");
 scopeDenied.failWrites(true);scopeDenied.get("evidence-scope").value="";await scopeDenied.get("evidence-scope").trigger("change");
 assert.equal([...cache.values()][0],prior);assert.equal(scopeDenied.get("evidence-scope").value,"2030-01-01");
 assert.equal(scopeDenied.get("decision-pin").value,"0");assert.ok(scopeDenied.get("storage").textContent.includes("Prior capture scope/version and decision reference retained"));
 // A subsequent session-only edit is clearly labeled, never presented as persistent.
 scopeDenied.get("evidence-scope").value="";await scopeDenied.get("evidence-scope").trigger("change");
 assert.equal([...cache.values()][0],prior);assert.ok(scopeDenied.get("storage").textContent.includes("session only"));
 // An external tab's newer state takes precedence over a stale scope edit.
 const stale=harness();await stale.find("button","Load captured evidence").trigger("click");
 const key=[...cache.keys()][0];const externallyChanged=JSON.parse(prior);externallyChanged.projects[0].decision.rationale="newer external rationale";cache.set(key,JSON.stringify(externallyChanged));
 stale.get("evidence-scope").value="";await stale.get("evidence-scope").trigger("change");
 assert.equal(JSON.parse(cache.get(key)).projects[0].decision.rationale,"newer external rationale");
 assert.equal(stale.get("decision-rationale").value,"newer external rationale");assert.ok(stale.get("storage").textContent.includes("Another tab changed"));
 // Restore the initial scenario for independent successful write path (synthetic storage only).
 cache.set(key,prior);
 // Existing scope change confirmation unlinks stale decision pin, criterion stays.
 h.confirm(true);h.get("evidence-scope").value="";await h.get("evidence-scope").trigger("change");
 saved=JSON.parse([...cache.values()][0]);assert.equal(saved.projects[0].decision.pin,null);assert.equal(saved.projects[0].decision.criterion,"When independent baseline is beaten");
 // Save another exact pin, then remove evidence.
 h.get("decision-pin").value="1";await submit();assert.equal(JSON.parse([...cache.values()][0]).projects[0].decision.pin.ref.id,"o2");
 // Denied version change and pin unlink roll back together, then a new
 // storage-capable tab can successfully change the same version.
 const beforeVersion=[...cache.values()][0];const versionDenied=harness();await versionDenied.find("button","Load captured evidence").trigger("click");
 versionDenied.failWrites(true);versionDenied.get("version-after").value="o1";await versionDenied.get("version-after").trigger("change");
 assert.equal([...cache.values()][0],beforeVersion);assert.equal(versionDenied.get("version-after").value,"o2");assert.equal(versionDenied.get("decision-pin").value,"1");
 assert.ok(versionDenied.get("storage").textContent.includes("Reference change not saved"));
 h.get("version-after").value="o1";await h.get("version-after").trigger("change");
 let versionSaved=JSON.parse([...cache.values()][0]);assert.equal(versionSaved.projects[0].evidence[0].after.id,"o1");assert.equal(versionSaved.projects[0].decision.pin,null);
 await h.find("button","Remove evidence").trigger("click");saved=JSON.parse([...cache.values()][0]);assert.equal(saved.projects[0].decision.pin,null);assert.equal(saved.projects[0].decision.action,"watch");
 // Failure rolls back prior decision; independent tab reads prior persistent data.
 const before=[...cache.values()][0];h.failWrites(true);h.get("decision-action").value="reject";await submit();assert.equal([...cache.values()][0],before);assert.ok(h.get("decision-feedback").textContent.includes("not saved"));
 const restored=harness();assert.equal(restored.calls(),0);assert.equal(restored.get("decision-action").value,"watch");
 restored.confirm(true);await restored.find("button","Clear decision").trigger("click");assert.ok(!JSON.parse([...cache.values()][0]).projects[0].decision);
 restored.get("decision-action").value="test";restored.get("decision-criterion").value="If model passes";await findForm(restored.get("project"),"save-decision").trigger("submit");
 await restored.find("button","Delete project").trigger("click");assert.equal(JSON.parse([...cache.values()][0]).projects.length,0);
 await restored.get("clear-notebook").trigger("click");assert.equal(cache.size,0);
 console.log("PASS: synthetic decision UI explicit save, no implicit fetch, exact scope pin, cancellation, export, scope/remove unlink, failed write rollback, clear/delete.");
})().catch(e=>{console.error(e);process.exitCode=1});
