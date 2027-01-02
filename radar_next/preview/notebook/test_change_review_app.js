/* Synthetic DOM workflow test. No browser, private corpus, external network or hosting. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const core=fs.readFileSync(__dirname+"/notebook.js","utf8"), app=fs.readFileSync(__dirname+"/app.js","utf8");
const synthetic={
 schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",semantic_support:"unassessed",snapshots:[{date:"2030-01-01",completed_at:"2030-01-01T12:00:00Z"},{date:"2030-01-02",completed_at:"2030-01-02T12:00:00Z"}],
 entities:{"arxiv:1234.56789":["o1","o2"]},
 versions:{o1:{id:"o1",item_id:"arxiv:1234.56789",title:"Synthetic study",source:"Paper feed",kind:"paper_metadata",observed_at:"2030-01-01T11:00:00Z",captures:[0],body_sha:"x",body_status:"captured",url:"https://example.org/paper"},
 o2:{id:"o2",item_id:"arxiv:1234.56789",title:"Synthetic revised",source:"Paper feed",kind:"paper_metadata",observed_at:"2030-01-02T11:00:00Z",captures:[1],body_sha:"y",body_status:"captured",url:"https://example.org/paper"}},
 bodies:{x:"The synthetic experiment saved 10%.",y:"The synthetic experiment saved 11%."}
};
const a="a".repeat(64),b="b".repeat(64),one="obs:"+a,two="obs:"+b;
synthetic.snapshots.push({date:"2030-01-03",completed_at:"2030-01-03T12:00:00Z",status:"degraded"});synthetic.snapshots[0].status="ok";synthetic.snapshots[1].status="ok";
synthetic.entities["arxiv:1234.56789"]=[one,two];
synthetic.versions={[one]:{...synthetic.versions.o1,id:one,body_sha:a,url:"https://arxiv.org/abs/1234.56789v1"},[two]:{...synthetic.versions.o2,id:two,body_sha:b,url:"https://arxiv.org/abs/1234.56789v2"}};
synthetic.bodies={[a]:"PRIVATE BODY A",[b]:"PRIVATE BODY B"};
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
  focus(){this.focused=true}scrollIntoView(){this.scrolled=true}click(){}remove(){}
 }
 const document={createElement:t=>new Node(t),createTextNode:v=>{const n=new Node("#text");n.textContent=v;return n},getElementById:id=>ids.get(id)||null,body:new Node("body")};
 for(const id of ["storage","project-list","project-count","question","create","project","starters","clear-notebook"]){const root=new Node("div");root.id=id;roots.push(root)}
 let calls=0, writes=0, decision=true, failWrites=false, failRemove=false; const prompts=[],windowListeners={};
 class TestURL extends URL{static createObjectURL(blob){downloaded.push(blob);return "blob:synthetic"}static revokeObjectURL(){}}
 const context=vm.createContext({document,window:{addEventListener:(k,fn)=>windowListeners[k]=fn},URL:TestURL,URLSearchParams,Blob,location:{href:"https://owner.invalid/notebook/?id=arxiv%3A1234.56789",origin:"https://owner.invalid",search:"?id=arxiv%3A1234.56789"},
 localStorage:{getItem:key=>cache.get(key)||null,setItem:(key,v)=>{writes++;if(failWrites)throw Error("write denied");cache.set(key,v)},removeItem:key=>{if(failRemove)throw Error("remove denied");cache.delete(key)}},confirm:text=>{prompts.push(text);return decision},crypto:{randomUUID:()=>"p1"},
 setTimeout:fn=>fn(),fetch:async(url,options)=>{calls++;assert.equal(url.href,"https://owner.invalid/explorer/corpus.json");assert.equal(options.credentials,"same-origin");assert.equal(options.mode,"same-origin");assert.equal(options.redirect,"error");return {ok:true,json:async()=>synthetic}}});
 vm.runInContext(core+"\n"+fs.readFileSync(__dirname+"/change_review.js","utf8")+"\n"+app,context);
 function findText(node,tag,text){if(node.tagName===tag&&node.textContent===text)return node;for(const child of node.children){const r=findText(child,tag,text);if(r)return r}return null}
 return {get:id=>ids.get(id),find:(tag,text)=>roots.map(root=>findText(root,tag,text)).find(Boolean),calls:()=>calls,writes:()=>writes,confirm:value=>{decision=value},failWrites:value=>{failWrites=value},failRemove:value=>{failRemove=value},storageEvent:key=>windowListeners.storage?.({key}),prompts};
}

(async()=>{
 const h=harness();h.get("question").value="Read-only review";await h.get("create").trigger("submit");
 const getForm=(node,id)=>node.tagName==="form"&&node.children.some(c=>has(c,id))?node:node.children.map(c=>getForm(c,id)).find(Boolean);
 const has=(node,id)=>node.id===id||node.children.some(c=>has(c,id));
 h.get("attach-asof").value="2030-01-01";await getForm(h.get("project"),"evidence-id").trigger("submit");
 h.get("decision-action").value="watch";h.get("decision-criterion").value="Revisit when verified";h.get("decision-pin").value="1";await getForm(h.get("project"),"save-decision").trigger("submit");
 const stored=[...cache.values()][0],writes=h.writes();assert.equal(h.calls(),1);
 assert.equal(h.get("capture-review").open,undefined);
 assert.equal(h.get("revisit-saved-decision").type,"button");
 assert.equal(h.get("revisit-saved-decision")["aria-controls"],"capture-review");
 await h.get("revisit-saved-decision").trigger("click");
 assert.equal(h.get("capture-review").open,true);
 assert.equal(h.get("capture-review").focused,true);assert.equal(h.get("capture-review").scrolled,true);
 assert.equal(h.calls(),1);assert.equal(h.writes(),writes);assert.equal([...cache.values()][0],stored);
 assert.equal(h.get("run-capture-review").disabled,true);assert.equal(h.get("capture-review-output").textContent,"");
 h.get("review-later-cutoff").value="2030-01-03";await h.get("review-later-cutoff").trigger("change");
 assert.equal(h.get("run-capture-review").disabled,false);assert.equal(h.get("capture-review-output").textContent,"");
 await h.get("run-capture-review").trigger("click");const text=h.get("capture-review-output").textContent;
 assert.ok(text.includes("Reported body hash changed"));assert.ok(text.includes("Not reobserved at selected target cutoff"));assert.ok(text.includes("source version v1"));assert.ok(text.includes("source version v2"));
 assert.ok(!text.includes("PRIVATE BODY"));assert.equal(h.calls(),1);assert.equal(h.writes(),writes);assert.equal([...cache.values()][0],stored);
 assert.equal(h.get("evidence-scope").value,"2030-01-01");assert.equal(h.get("version-after").value,one);assert.equal(h.get("decision-pin").value,"1");assert.equal(h.get("decision-criterion").value,"Revisit when verified");
 // Invalid input cannot be run as a fabricated scope, no side effects.
 h.get("review-later-cutoff").value="9999-12-31";await h.get("review-later-cutoff").trigger("change");await h.get("run-capture-review").trigger("click");
 assert.ok(h.get("capture-review-output").textContent.includes("review unavailable"));assert.equal(h.writes(),writes);assert.equal(h.calls(),1);
 // Even loaded metadata can be malformed. Fail closed rather than
 // showing a future observation as a captured change.
 const actualTime=synthetic.versions[two].observed_at;
 synthetic.versions[two].observed_at="2030-01-02T12:00:00.000001Z";
 h.get("review-later-cutoff").value="2030-01-03";await h.get("review-later-cutoff").trigger("change");await h.get("run-capture-review").trigger("click");
 assert.ok(h.get("capture-review-output").textContent.includes("Malformed capture metadata; unknown"));
 assert.ok(!h.get("capture-review-output").textContent.includes("Reported body hash changed"));
 assert.equal(h.calls(),1);assert.equal(h.writes(),writes);assert.equal([...cache.values()][0],stored);
 synthetic.versions[two].observed_at=actualTime;
 // Reloading project does not fetch; review only becomes available after the existing explicit load.
 const fresh=harness();assert.equal(fresh.calls(),0);assert.ok(fresh.get("capture-review").textContent.includes("No frozen evidence loaded"));assert.equal(fresh.get("run-capture-review"),undefined);
 await fresh.get("revisit-saved-decision").trigger("click");
 assert.equal(fresh.get("capture-review").open,true);assert.equal(fresh.get("capture-review").focused,true);
 assert.equal(fresh.calls(),0);assert.equal(fresh.writes(),0);
 await fresh.find("button","Load captured evidence").trigger("click");assert.equal(fresh.calls(),1);
 fresh.get("review-later-cutoff").value="2030-01-02";await fresh.get("review-later-cutoff").trigger("change");await fresh.get("run-capture-review").trigger("click");
 assert.equal(fresh.calls(),1);assert.equal(fresh.writes(),0);assert.equal([...cache.values()][0],stored);
 console.log("PASS: actual synthetic review UI explicit later cutoff and run, body hash change/missing target, exact timestamp/version, decision/scope/pin unchanged, no writes or additional fetch, invalid/unloaded behavior.");
})().catch(e=>{console.error(e);process.exitCode=1});
