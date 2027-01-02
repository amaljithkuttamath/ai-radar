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
 for(const id of ["storage","project-list","project-count","question","create","project","starters","clear-notebook","import-file","import-copy","import-status"]){const root=new Node("div");root.id=id;roots.push(root)}
 let calls=0, decision=true, failWrites=false, failRemove=false; const prompts=[],windowListeners={};
 class TestURL extends URL{static createObjectURL(blob){downloaded.push(blob);return "blob:synthetic"}static revokeObjectURL(){}}
 let matrixCalls=0;
 const context=vm.createContext({RadarMatrixCatalog:{},RadarMatrix:{clear(){},prune(){},resetLater(){},view(){matrixCalls++;const n=new Node("section");n.textContent="Synthetic matrix";return n}},document,window:{addEventListener:(k,fn)=>windowListeners[k]=fn},URL:TestURL,URLSearchParams,Blob,location:{href:"https://owner.invalid/notebook/?id=arxiv%3A1234.56789",origin:"https://owner.invalid",search:"?id=arxiv%3A1234.56789"},
 localStorage:{getItem:key=>cache.get(key)||null,setItem:(key,v)=>{if(failWrites)throw Error("write denied");cache.set(key,v)},removeItem:key=>{if(failRemove)throw Error("remove denied");cache.delete(key)}},confirm:text=>{prompts.push(text);return decision},crypto:{randomUUID:()=>"p1"},
 setTimeout:fn=>fn(),fetch:async(url,options)=>{calls++;assert.equal(url.href,"https://owner.invalid/explorer/corpus.json");assert.equal(options.credentials,"same-origin");assert.equal(options.mode,"same-origin");assert.equal(options.redirect,"error");return {ok:true,json:async()=>synthetic}}});
 vm.runInContext(core+"\n"+app,context);
 function findText(node,tag,text){if(node.tagName===tag&&node.textContent===text)return node;for(const child of node.children){const r=findText(child,tag,text);if(r)return r}return null}
 return {get:id=>ids.get(id),find:(tag,text)=>roots.map(root=>findText(root,tag,text)).find(Boolean),calls:()=>calls,matrixCalls:()=>matrixCalls,confirm:value=>{decision=value},failWrites:value=>{failWrites=value},failRemove:value=>{failRemove=value},storageEvent:key=>windowListeners.storage?.({key}),prompts};
}
(async()=>{
 const h=harness();h.get("question").value="Unrelated project";await h.get("create").trigger("submit");
 const prior=[...cache.values()][0];const n=require("./notebook.js"),original=n.load(null),p=n.create(original,"Imported question","p1");
 const e=n.addEvidence(p,synthetic,"arxiv:1234.56789","2030-01-01");
 e.notes="<svg>private note";p.experiment.stop="stop if fails";
 const raw=JSON.stringify(original);const file={size:raw.length,text:async()=>raw};
 h.get("import-file").files=[file];h.confirm(false);await h.get("import-copy").trigger("click");
 assert.equal([...cache.values()][0],prior);assert.equal(h.calls(),0);
 h.confirm(true);h.failWrites(true);await h.get("import-copy").trigger("click");
 assert.equal([...cache.values()][0],prior);assert.ok(h.get("import-status").textContent.includes("not saved"));assert.equal(h.calls(),0);
 // New profile: import succeeds without fetching; keep exact old selected version.
 cache.clear();const fresh=harness();fresh.get("import-file").files=[file];await fresh.get("import-copy").trigger("click");
 assert.equal(fresh.calls(),0);const saved=JSON.parse([...cache.values()][0]);assert.equal(saved.projects.length,1);assert.notEqual(saved.active,"p1");
 assert.equal(saved.projects[0].evidence[0].asOf,"2030-01-01");assert.equal(saved.projects[0].evidence[0].after.id,"o1");
 assert.equal(saved.projects[0].evidence[0].notes,"<svg>private note");assert.equal(saved.projects[0].experiment.stop,"stop if fails");
 assert.ok(fresh.get("project").textContent.includes("Imported local copy"));
 // Explicit load may inspect matched references, never silently move to o2.
 await fresh.find("button","Load captured evidence").trigger("click");assert.equal(fresh.calls(),1);assert.equal(fresh.get("version-after").value,"o1");
 cache.clear();const absent=harness();const missing=JSON.parse(raw);missing.projects[0].evidence[0].after.bodySha="missing_or_changed";
 const tampered=JSON.stringify(missing);absent.get("import-file").files=[{size:tampered.length,text:async()=>tampered}];
 await absent.get("import-copy").trigger("click");assert.equal(absent.calls(),0);
 await absent.find("button","Load captured evidence").trigger("click");assert.equal(absent.calls(),1);
 assert.equal(absent.get("version-after").value,"");assert.ok(absent.get("project").textContent.includes("exact saved observation is unavailable"));assert.ok(!absent.get("project").textContent.includes("Captured text comparison"));
 // A fabricated yet syntactically valid cutoff cannot resolve even exact
 // older receipts, and cannot unlock the matrix. Preserve saved scope.
 cache.clear();const future=harness();const forged=JSON.parse(raw);forged.projects[0].evidence[0].asOf="9999-12-31";
 const futureRaw=JSON.stringify(forged);future.get("import-file").files=[{size:futureRaw.length,text:async()=>futureRaw}];
 await future.get("import-copy").trigger("click");assert.equal(future.calls(),0);assert.equal(future.matrixCalls(),0);
 const futureStored=[...cache.values()][0];await future.find("button","Load captured evidence").trigger("click");
 assert.equal(future.calls(),1);assert.equal(future.matrixCalls(),0);assert.equal([...cache.values()][0],futureStored);
 assert.ok(future.get("project").textContent.includes("not an actual frozen snapshot date"));
 assert.ok(!future.get("project").textContent.includes("Captured text comparison"));
 assert.equal(future.get("evidence-scope").value,"9999-12-31");
 future.confirm(false);future.get("evidence-scope").value="2030-01-01";await future.get("evidence-scope").trigger("change");
 assert.equal([...cache.values()][0],futureStored);assert.equal(future.matrixCalls(),0);
 future.confirm(true);future.get("evidence-scope").value="2030-01-01";await future.get("evidence-scope").trigger("change");
 assert.equal(JSON.parse([...cache.values()][0]).projects[0].evidence[0].asOf,"2030-01-01");
 assert.equal(future.matrixCalls(),1);assert.ok(future.get("project").textContent.includes("Captured text comparison"));
 // Clear while file read is pending fences out resurrection.
 const late=harness();let done;late.get("import-file").files=[{size:raw.length,text:()=>new Promise(resolve=>done=resolve)}];
 const pending=late.get("import-copy").trigger("click");await late.get("clear-notebook").trigger("click");done(raw);await pending;
 assert.equal(cache.size,0);assert.equal(late.calls(),0);
 console.log("PASS: synthetic import UI cancel, write rollback preserving existing unrelated project, fresh profile no fetch, historical exact reference only, mismatched receipt unknown, clear during file read fenced.");
})().catch(e=>{console.error(e);process.exitCode=1});
