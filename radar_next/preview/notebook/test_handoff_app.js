/* Six precommitted fabricated handoff tasks, exact old app optional. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const N=require("./notebook.js"),H=require("./handoff.js");
const core=fs.readFileSync(__dirname+"/notebook.js","utf8"),app=fs.readFileSync(__dirname+"/app.js","utf8");
const fixture=JSON.parse(fs.readFileSync(__dirname+"/handoff_fixture.json","utf8"));
const KEY="radar-next-local-research-notebook-v1",hashes=["a","b","c","d","e"].map(x=>x.repeat(64)),obsIds=["1","2","3","4","5"].map(x=>"obs:"+x.repeat(64));
const items=["arxiv:3001.00001","arxiv:3001.00002","hf:PRIVATE_TOKEN","arxiv:3001.00004"];
const snapshots=[{date:"2030-01-01",status:"degraded"},{date:"2030-01-02",status:"degraded"}];
const synthetic={schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",snapshots,entities:{},versions:{},bodies:{}};
for(const [i,item,day] of [[0,0,0],[1,1,0],[2,1,1],[3,2,0],[4,3,0]]){
 const id=obsIds[i],itemId=items[item],withheld=i===4;synthetic.versions[id]={id,item_id:itemId,title:"PRIVATE TITLE "+i,source:i===3?"Other feed":"arXiv cs.CL",kind:i===3?"unassessed":"paper_metadata",observed_at:snapshots[day].date+"T11:00:00Z",captures:[day],body_sha:hashes[i],body_status:withheld?"withheld":"captured",url:i===3?"https://owner.invalid/PRIVATE_LOCATOR":"https://arxiv.org/abs/"+itemId.slice(6)+"v1"};(synthetic.entities[itemId]??=[]).push(id);if(!withheld)synthetic.bodies[hashes[i]]="PRIVATE BODY "+i;
}
const fact="fact:"+"f".repeat(64),record=(item,i,fields)=>({item_id:item,observation:obsIds[i],body_sha:hashes[i],capture_date:snapshots[i===2?1:0].date,packet_sha256:"7".repeat(64),receipts:{r:{receipt_id:fact,start:0,end:8,span_sha256:"8".repeat(64)}},fields:{...Object.fromEntries(["task","actor","metric","denominator","baseline","conditions","adverse","uncertainty"].map(k=>[k,[]])),...fields}});
const captured=text=>[{basis:"captured",text,refs:["r"]}],matrix={schema_version:1,mode:"curated_comparison_not_semantic_review",publication_eligible:false,items:{
 [items[0]]:record(items[0],0,{task:captured("Synthetic task scope"),actor:captured("Synthetic actor"),metric:captured("Synthetic 2 of 5 outcome"),denominator:captured("Five fabricated tasks"),baseline:captured("Synthetic comparator"),conditions:captured("Synthetic limit"),adverse:captured("Synthetic adverse result"),uncertainty:[{basis:"post_replay",text:"FUTURE_ONLY_SENTINEL"}]}),
 [items[1]]:record(items[1],2,{metric:[{basis:"post_replay",text:"FUTURE_ONLY_SENTINEL"}]}),
 [items[3]]:record(items[3],4,{metric:captured("WITHHELD_FACT_SENTINEL")})
}};
const state=N.load(null);N.create(state,"PRIVATE QUESTION","p1");const p=state.projects[0];for(const item of items)N.addEvidence(p,synthetic,item,"");p.notes="PRIVATE NOTE";p.evidence.forEach(e=>{e.notes="PRIVATE EVIDENCE NOTE";e.claim.predicate="PRIVATE CLAIM"});p.decision=N.prepareDecision(p,"test","PRIVATE RATIONALE","PRIVATE CRITERION");const stored=JSON.stringify(state);
function harness({baseline=false,mismatch=false,clipboardDenied=false,matrixOverride=matrix}={}){
 const cache=new Map([[KEY,stored]]),downloaded=[],filenames=[],copied=[];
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
 let calls=0, writes=0, events=0, decision=true, failWrites=false, failRemove=false; const prompts=[],windowListeners={};
 class TestURL extends URL{static createObjectURL(blob){downloaded.push(blob);return "blob:synthetic"}static revokeObjectURL(){}}
 const context=vm.createContext({document,window:{addEventListener:(k,fn)=>windowListeners[k]=fn},URL:TestURL,URLSearchParams,Blob,location:{href:"https://owner.invalid/notebook/?id=arxiv%3A3001.56789",origin:"https://owner.invalid",search:"?id=arxiv%3A3001.56789"},
 navigator:{clipboard:{writeText:async value=>{if(clipboardDenied)throw Error("Clipboard denied");copied.push(value)}}},localStorage:{getItem:key=>cache.get(key)||null,setItem:(key,v)=>{writes++;if(failWrites)throw Error("write denied");cache.set(key,v)},removeItem:key=>{if(failRemove)throw Error("remove denied");cache.delete(key)}},confirm:text=>{prompts.push(text);return decision},crypto:{randomUUID:()=>"p1"},
 setTimeout:fn=>fn(),fetch:async(url,options)=>{calls++;assert.equal(url.href,"https://owner.invalid/explorer/corpus.json");assert.equal(options.credentials,"same-origin");assert.equal(options.mode,"same-origin");assert.equal(options.redirect,"error");return {ok:true,json:async()=>mismatch?{...synthetic,versions:{...synthetic.versions,[obsIds[0]]:{...synthetic.versions[obsIds[0]],title:"changed synthetic title"}}}:synthetic}}});
 vm.runInContext(core+"\n"+fs.readFileSync(__dirname+"/receipt.js","utf8")+"\nconst RadarMatrixCatalog="+JSON.stringify(matrixOverride)+";\n"+fs.readFileSync(__dirname+"/dependency.js","utf8")+"\n"+fs.readFileSync(__dirname+"/handoff.js","utf8")+"\n"+(baseline&&process.env.BASELINE_APP?fs.readFileSync(process.env.BASELINE_APP,"utf8"):app),context);
 function findText(node,tag,text){if(node.tagName===tag&&node.textContent===text)return node;for(const child of node.children){const r=findText(child,tag,text);if(r)return r}return null}
 return {get:id=>ids.get(id),act:async(id,type)=>{events++;await ids.get(id).trigger(type)},events:()=>events,writes:()=>writes,copied,downloaded,cache,find:(tag,text)=>roots.map(root=>findText(root,tag,text)).find(Boolean),calls:()=>calls,confirm:value=>{decision=value},failWrites:value=>{failWrites=value},failRemove:value=>{failRemove=value},storageEvent:key=>windowListeners.storage?.({key}),prompts};
}

const forbidden=["PRIVATE","owner.invalid","FUTURE_ONLY_SENTINEL","WITHHELD_FACT_SENTINEL",hashes[4]];
function checkText(text,task,matches,curated){assert.equal((text.match(/Receipt: matched_captured_public_metadata_only/g)||[]).length,matches);assert.equal((text.match(/Scoped finding \/ metric: Synthetic 2 of 5 outcome/g)||[]).length,curated);assert.equal(text.includes("Reader next action: test (saved user judgment; unverified, no execution)"),task.expect.direction);for(const s of forbidden)assert.ok(!text.includes(s),task.id+" forbidden output");assert.ok(text.includes("Unresolved / uncertainty: Unknown"));assert.ok(text.includes("not independently verified"));assert.equal((text.match(/^Attachment /gm)||[]).length,task.select.length);}
(async()=>{
 const counts=[];
 for(const t of fixture.tasks){
  const variants=t.id==="H4"?["unloaded","mismatch"]:["loaded"];
  for(const variant of variants){
   const catalog=variant==="unloaded"?null:variant==="mismatch"?{...synthetic,versions:{...synthetic.versions,[obsIds[0]]:{...synthetic.versions[obsIds[0]],title:"different fabricated title"}}}:synthetic;
   const expected=H.build(p,catalog,t.select,matrix,t.includeDirection);assert.equal(expected.matchedCount,t.expect.matched);assert.equal(expected.curatedCount,t.expect.curated);checkText(expected.text,t,t.expect.matched,t.expect.curated);
   const h=harness({mismatch:variant==="mismatch",clipboardDenied:t.id==="H6"});assert.equal(h.calls(),0);if(variant!=="unloaded")await h.find("button","Load captured evidence").trigger("click");const loadedCalls=h.calls(),prior=h.cache.get(KEY),writes=h.writes();
   assert.equal(h.get("handoff-preview").disabled,true);assert.equal(h.get("handoff-copy").disabled,true);assert.equal(h.copied.length,0);
   for(const choice of t.select){const id="handoff-"+choice.attachment+"-"+choice.slot;h.get(id).checked=true;await h.act(id,"change")}
   if(t.includeDirection){h.get("handoff-direction").checked=true;await h.act("handoff-direction","change")}
   assert.equal(h.copied.length,0);await h.act("handoff-preview","click");assert.equal(h.get("handoff-text").value,expected.text);assert.equal(h.copied.length,0);assert.equal(h.get("handoff-copy").disabled,false);
   await h.act("handoff-copy","click");if(t.id==="H6"){assert.equal(h.copied.length,0);assert.match(h.get("handoff-status").textContent,/copy it manually/);assert.equal(h.get("handoff-text").value,expected.text)}else assert.deepEqual(h.copied,[expected.text]);
   assert.equal(h.calls(),loadedCalls);assert.equal(h.writes(),writes);assert.equal(h.cache.get(KEY),prior);
   const e=h.events();let baselineEvents=null,baselineNativeExact=false;
   if(process.env.BASELINE_APP){const old=harness({baseline:true,mismatch:variant==="mismatch"});if(variant!=="unloaded")await old.find("button","Load captured evidence").trigger("click");if(t.includeDirection){old.get("receipt-decision-direction").checked=true;await old.act("receipt-decision-direction","change")}await old.act("export-receipt","click");const receipt=JSON.parse(await old.downloaded.at(-1).text());assert.equal(receipt.evidence.length,4);assert.ok(!JSON.stringify(receipt).includes("Synthetic 2 of 5 outcome"));assert.equal(old.get("handoff-preview"),undefined);baselineEvents=old.events();}
   counts.push({id:t.id,variant,baselineReceiptControlEvents:baselineEvents,baselineNativeExact,candidateControlEvents:e,candidatePreviewExact:true,clipboardCopied:t.id!=="H6"});
   // Alter selection after preview: copy disabled, no stale output.
   const chosen=t.select[0],id="handoff-"+chosen.attachment+"-"+chosen.slot;h.get(id).checked=false;await h.act(id,"change");assert.equal(h.get("handoff-copy").disabled,true);assert.equal(h.get("handoff-text").value,"");
  }
 }
 const dependencyFixture=JSON.parse(fs.readFileSync(__dirname+"/dependency_handoff_fixture.json","utf8"));
 for(const t of dependencyFixture.cases){
  const direct=H.build(p,synthetic,t.select,matrix,false).text;
  assert.ok(direct.split("\n").includes(t.summary),t.name+" summary");
  assert.deepEqual(direct.split("\n").filter(line=>line.startsWith("Warning: shared captured")),t.warning?[t.warning]:[],t.name+" warning");
  for(const secret of forbidden)assert.ok(!direct.includes(secret),t.name+" private leak");
  assert.equal((direct.match(/^Public identity: /gm)||[]).length,t.name==="matched plus unknown"?1:2);
  assert.ok(direct.includes("Distinct captured item IDs do not establish independent scientific evidence"));
  assert.ok(direct.includes("Reader next action: Unknown / not included"));
  const h=harness();await h.find("button","Load captured evidence").trigger("click");
  const before=h.cache.get(KEY),calls=h.calls(),writes=h.writes();
  for(const choice of t.select){const key="handoff-"+choice.attachment+"-"+choice.slot;h.get(key).checked=true;await h.act(key,"change")}
  assert.equal(h.copied.length,0);await h.act("handoff-preview","click");
  assert.equal(h.get("handoff-text").value,direct);assert.equal(h.copied.length,0);
  await h.act("handoff-copy","click");assert.deepEqual(h.copied,[direct]);
  assert.equal(h.cache.get(KEY),before);assert.equal(h.calls(),calls);assert.equal(h.writes(),writes);
 }
 const malformed=JSON.parse(fs.readFileSync(__dirname+"/dependency_handoff_malformed_fixture.json","utf8"));
 for(const t of malformed.cases){
  const modified=JSON.parse(JSON.stringify(matrix)),item=modified.items[items[0]];
  if(t.mutation==="null_receipt")item.receipts.r=null;
  else if(t.mutation==="invalid_end")item.receipts.r.end=0;
  else if(t.mutation==="missing_receipt")delete item.receipts.r;
  const selection=[{attachment:1,slot:"after"}];
  const direct=H.build(p,synthetic,selection,modified,false);
  assert.equal(direct.matchedCount,t.matched,t.name);
  assert.equal(direct.curatedCount,t.curated,t.name);
  assert.equal(direct.text.includes("Synthetic 2 of 5 outcome"),t.curated===1,t.name);
  assert.equal(direct.text.includes("admitted slots without matched curated fact metadata: "+(1-t.curated)+"."),true,t.name);
  if(!t.curated)assert.ok(direct.text.includes("Scoped finding / metric: Unknown / not included in matched captured-only catalog."));
  for(const secret of forbidden)assert.ok(!direct.text.includes(secret));
  const h=harness({matrixOverride:modified});await h.find("button","Load captured evidence").trigger("click");
  const prior=h.cache.get(KEY),calls=h.calls(),writes=h.writes();
  h.get("handoff-1-after").checked=true;await h.act("handoff-1-after","change");await h.act("handoff-preview","click");
  assert.equal(h.get("handoff-text").value,direct.text);assert.equal(h.copied.length,0);
  await h.act("handoff-copy","click");assert.deepEqual(h.copied,[direct.text]);assert.equal(h.calls(),calls);assert.equal(h.writes(),writes);assert.equal(h.cache.get(KEY),prior);
 }
 assert.throws(()=>H.build(p,synthetic,[],matrix));assert.throws(()=>H.build(p,synthetic,[{attachment:1,slot:"after"},{attachment:1,slot:"after"}],matrix));
 const imported=H.build({...p,imported:true},synthetic,[{attachment:1,slot:"after"}],matrix,true);assert.ok(imported.text.includes("saved imported judgment; unverified"));
 const result=H.build(p,synthetic,[{attachment:1,slot:"after"}],matrix,false);assert.ok(result.text.includes("https://arxiv.org/abs/3001.00001v1"));assert.ok(result.text.includes(obsIds[0]));assert.ok(result.text.includes(hashes[0]));assert.ok(result.text.includes("2030-01-01T11:00:00Z"));assert.ok(result.text.includes("Synthetic comparator"));assert.ok(result.text.includes("Synthetic limit"));
 console.log(JSON.stringify({scope:fixture.scope,counts,baselineSource:process.env.BASELINE_APP?"exact prior local app":"not replayed",caveat:"Native baseline exports all attachment metadata, not same handoff. Manual reconstruction and native details disclosure opening/loading not counted; no human time or semantic accuracy claim."}));
 console.log("PASS private exclusion, selected exact slots, captured-only context, future/withheld omissions, unknowns, explicit preview/copy, denied clipboard manual fallback, no network/storage changes.");
})().catch(e=>{console.error(e);process.exitCode=1});
