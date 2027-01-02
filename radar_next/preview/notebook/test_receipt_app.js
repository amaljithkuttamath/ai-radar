/* Synthetic DOM workflow test. No browser, private corpus, external network or hosting. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const core=fs.readFileSync(__dirname+"/notebook.js","utf8"), app=fs.readFileSync(__dirname+"/app.js","utf8");
const synthetic={
 schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",snapshots:[{date:"2030-01-01"},{date:"2030-01-02"}],
 entities:{"arxiv:3001.56789":["o1","o2"]},
 versions:{o1:{id:"o1",item_id:"arxiv:3001.56789",title:"Synthetic study",source:"Paper feed",kind:"paper_metadata",observed_at:"2030-01-01T11:00:00Z",captures:[0],body_sha:"x",body_status:"captured",url:"https://example.org/paper"},
 o2:{id:"o2",item_id:"arxiv:3001.56789",title:"Synthetic revised",source:"Paper feed",kind:"paper_metadata",observed_at:"2030-01-02T11:00:00Z",captures:[1],body_sha:"y",body_status:"captured",url:"https://example.org/paper"}},
 bodies:{x:"The synthetic experiment saved 10%.",y:"The synthetic experiment saved 11%."}
};
const a="a".repeat(64),b="b".repeat(64),one="obs:"+a,two="obs:"+b;
synthetic.snapshots.forEach(s=>s.status="degraded");
synthetic.entities["arxiv:3001.56789"]=[one,two];
synthetic.versions={[one]:{...synthetic.versions.o1,id:one,body_sha:a,source:"arXiv cs.CL",url:"https://arxiv.org/abs/3001.56789v1"},[two]:{...synthetic.versions.o2,id:two,body_sha:b,source:"arXiv cs.CL",url:"https://arxiv.org/abs/3001.56789"}};
synthetic.bodies={[a]:"PRIVATE BODY A",[b]:"PRIVATE BODY B"};
const cache=new Map(),downloaded=[],filenames=[];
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
  focus(){}click(){if(this.download)filenames.push(this.download)}remove(){}
 }
 const document={createElement:t=>new Node(t),createTextNode:v=>{const n=new Node("#text");n.textContent=v;return n},getElementById:id=>ids.get(id)||null,body:new Node("body")};
 for(const id of ["storage","project-list","project-count","question","create","project","starters","clear-notebook"]){const root=new Node("div");root.id=id;roots.push(root)}
 let calls=0, decision=true, failWrites=false, failRemove=false; const prompts=[],windowListeners={};
 class TestURL extends URL{static createObjectURL(blob){downloaded.push(blob);return "blob:synthetic"}static revokeObjectURL(){}}
 const context=vm.createContext({document,window:{addEventListener:(k,fn)=>windowListeners[k]=fn},URL:TestURL,URLSearchParams,Blob,location:{href:"https://owner.invalid/notebook/?id=arxiv%3A3001.56789",origin:"https://owner.invalid",search:"?id=arxiv%3A3001.56789"},
 localStorage:{getItem:key=>cache.get(key)||null,setItem:(key,v)=>{if(failWrites)throw Error("write denied");cache.set(key,v)},removeItem:key=>{if(failRemove)throw Error("remove denied");cache.delete(key)}},confirm:text=>{prompts.push(text);return decision},crypto:{randomUUID:()=>"p1"},
 setTimeout:fn=>fn(),fetch:async(url,options)=>{calls++;assert.equal(url.href,"https://owner.invalid/explorer/corpus.json");assert.equal(options.credentials,"same-origin");assert.equal(options.mode,"same-origin");assert.equal(options.redirect,"error");return {ok:true,json:async()=>synthetic}}});
 vm.runInContext(core+"\n"+fs.readFileSync(__dirname+"/receipt.js","utf8")+"\n"+app,context);
 function findText(node,tag,text){if(node.tagName===tag&&node.textContent===text)return node;for(const child of node.children){const r=findText(child,tag,text);if(r)return r}return null}
 return {get:id=>ids.get(id),find:(tag,text)=>roots.map(root=>findText(root,tag,text)).find(Boolean),calls:()=>calls,confirm:value=>{decision=value},failWrites:value=>{failWrites=value},failRemove:value=>{failRemove=value},storageEvent:key=>windowListeners.storage?.({key}),prompts};
}

(async()=>{
 const h=harness();h.get("question").value="PRIVATE QUESTION";await h.get("create").trigger("submit");
 const getForm=(node,id)=>node.tagName==="form"&&node.children.some(c=>has(c,id))?node:node.children.map(c=>getForm(c,id)).find(Boolean);
 const has=(node,id)=>node.id===id||node.children.some(c=>has(c,id));
 h.get("project-note").value="PRIVATE NOTE";await h.get("project-note").trigger("input");
 assert.equal(h.get("export-receipt").disabled,true);assert.equal(h.calls(),0);
 h.get("attach-asof").value="2030-01-01";await getForm(h.get("project"),"evidence-id").trigger("submit");assert.equal(h.calls(),1);
 h.get("claim-predicate").value="PRIVATE CLAIM";await h.get("claim-predicate").trigger("input");
 h.get("decision-action").value="test";h.get("decision-rationale").value="PRIVATE RATIONALE";h.get("decision-criterion").value="PRIVATE REVISIT";await getForm(h.get("project"),"save-decision").trigger("submit");
 const prior=[...cache.values()][0];assert.equal(h.get("receipt-decision-direction").checked,false);
 await h.get("export-receipt").trigger("click");const receipt=JSON.parse(await downloaded.at(-1).text());
 assert.equal(filenames.at(-1),"radar-evidence-receipt.json");assert.equal(receipt.evidence[0].before.source_url,"https://arxiv.org/abs/3001.56789v1");
 assert.ok(!receipt.reader_decision_direction);assert.ok(!Object.hasOwn(receipt.evidence[0].before,"title"));assert.equal(receipt.evidence[0].before.body_sha256_status,"reported_capture_metadata_unverified_bytes");assert.equal(h.calls(),1);assert.equal([...cache.values()][0],prior);
 const raw=JSON.stringify(receipt);assert.ok(!raw.includes("PRIVATE"));assert.ok(!raw.includes("owner.invalid"));
 h.get("receipt-decision-direction").checked=true;await h.get("export-receipt").trigger("click");
 const opted=JSON.parse(await downloaded.at(-1).text());assert.equal(opted.reader_decision_direction.action,"test");assert.ok(!JSON.stringify(opted).includes("PRIVATE"));
 // Existing personal project JSON remains unchanged and importable.
 await h.find("button","Export JSON").trigger("click");const original=JSON.parse(await downloaded.at(-1).text());
 assert.equal(filenames.at(-1),"radar-investigation.json");assert.equal(original.projects[0].question,"PRIVATE QUESTION");
 // Restore browser-local state without corpus loading. Receipt remains explicitly unknown.
 const restored=harness();assert.equal(restored.calls(),0);assert.equal(restored.get("receipt-decision-direction").checked,false);
 await restored.get("export-receipt").trigger("click");const unknown=JSON.parse(await downloaded.at(-1).text());
 assert.equal(unknown.evidence[0].after.status,"captured_corpus_not_loaded");assert.equal(restored.calls(),0);assert.equal([...cache.values()][0],prior);
 assert.ok(!JSON.stringify(unknown).includes("arxiv:3001.56789"));
 await restored.find("button","Load captured evidence").trigger("click");assert.equal(restored.calls(),1);
 await restored.get("export-receipt").trigger("click");assert.equal(restored.calls(),1);
 assert.equal(JSON.parse(await downloaded.at(-1).text()).evidence[0].before.observation_id,one);
 assert.ok(restored.get("receipt-feedback").textContent.includes("No data was sent or fetched"));
 console.log("PASS: actual synthetic receipt export UI, default opt-out, explicit direction, constant filenames, no fetch/storage mutation, unloaded unknown then explicit load, original export unchanged.");
})().catch(e=>{console.error(e);process.exitCode=1});
