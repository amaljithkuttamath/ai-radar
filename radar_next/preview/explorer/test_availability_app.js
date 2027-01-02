/* Predeclared twelve-case synthetic local text availability fixture. */
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const fixture=JSON.parse(fs.readFileSync(__dirname+"/source_availability_fixture.json","utf8"));
const lookup=require("./search.js"),ranked=require("./ranked_search.js"),Notebook=require("../notebook/notebook.js");
const ready=()=>new Promise(setImmediate);
function build(c){
 const snapshots=[{id:"s0",date:"2030-01-01",completed_at:"2030-01-01T13:00:00Z",count:0,status:"degraded",issues:[]},{id:"s1",date:"2030-01-02",completed_at:"2030-01-02T13:00:00Z",count:0,status:"degraded",issues:[]}];
 const data={schema_version:1,mode:"private_frozen_full_corpus_search",external_coverage:"unassessed",semantic_support:"unassessed",export_sha256:"a".repeat(64),snapshots,entities:{},versions:{},bodies:{...c.bodies},counts:{identities:0,unique_observations:0,memberships:0}};
 const vv=c.versions||[c.version];for(const [j,raw] of vv.entries()){
  const captures=raw.captures||[0],v={...raw,id:raw.id||"target",item_id:"paper:target",title:raw.title||"Synthetic target",source:"Synthetic feed",captures,observed_at:snapshots[captures[0]].date+"T10:00:00Z",links:[],url:raw.url??null,published_at:null};data.versions[v.id]=v;(data.entities[v.item_id]??=[]).push(v.id);
 }
 const d={id:"decoy",item_id:"paper:decoy",title:c.query?"Synthetic QueryTitle decoy":"Synthetic target decoy",source:"Synthetic feed",kind:"paper_metadata",captures:[0],observed_at:"2030-01-01T12:00:00Z",body_sha:"decoybody",body_status:"captured",url:"https://example.org/decoy",links:[],published_at:null};data.versions[d.id]=d;data.entities[d.item_id]=[d.id];data.bodies[d.body_sha]="Synthetic decoy summary";
 for(const v of Object.values(data.versions))for(const i of v.captures){data.snapshots[i].count++;data.counts.memberships++}data.counts.identities=Object.keys(data.entities).length;data.counts.unique_observations=Object.keys(data.versions).length;return data;
}
function harness({catalog,baseline=false}={}){
const map=new Map(),storage=new Map(),search="",blocked=false;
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
const source=baseline?process.env.BASELINE_DIR:__dirname;const scripts=["search.js","ranked_search.js","ranked_search_v2.js","batch.js","app.js"];vm.runInContext(scripts.map(p=>fs.readFileSync(source+"/"+p,"utf8")).join("\n"),ctx);
return {get:id=>map.get(id),requests:()=>requests,writes,storage,events:()=>events,act:async(id,type)=>{events++;await map.get(id).trigger(type)}};
}

async function explore(c,mode,baseline=false){
 const catalog=build(c),h=harness({catalog,baseline});await ready();const g=h.get;
 if(c.id==="A11"){g("as-of").value="0";await h.act("as-of","change")}
 // If the corpus rejected the malformed body contract, a valid row is not counted.
 const failed=g("coverage").textContent.includes("Search is not available");
 if(failed){assert.equal(c.id,"A07");return {case:c.id,mode,validRow:false,explicitVisible:g("coverage").textContent.includes(c.expected_label),attemptOpenEvents:0,withheldExposure:false,withheldTokenMatch:false,globalUnknown:true};}
 g("search").value=c.query||"Synthetic";await h.act("search","input");g("search-mode").value=mode;await h.act("search-mode","change");
 const targets=g("results-list").querySelectorAll(".result").filter(b=>b.querySelector(".r-title")?.textContent===(c.version?.title||"Synthetic target"));assert.equal(targets.length,1,c.id+" "+mode);const target=targets[0];
 const rowText=target.textContent,explicitVisible=target.querySelector(".r-meta").textContent.includes(c.expected_label);
 const exposed=rowText.includes("SYNTHETIC_WITHHELD_SENTINEL");
 if(!baseline){assert.equal(explicitVisible,true,c.id+" "+mode);if(c.preview.startsWith("none"))assert.equal(target.querySelector(".r-excerpt"),null,c.id);if(c.id==="A11")assert.ok(!rowText.includes("later-only"));assert.ok(!exposed);}
 const already=target.attrs["aria-pressed"]==="true";let attemptOpenEvents=0;
 // Count only an actual extra user action needed to inspect a non-selected target with no explicit row label.
 if(!explicitVisible&&!already){await target.trigger("click");attemptOpenEvents++;}
 // Inspect actual selected observation in candidate even when row label already suffices; this is a QA event, not task cost.
 if(!baseline&&target.attrs["aria-pressed"]!=="true")await target.trigger("click");
 if(!baseline){assert.ok(g("inspector").textContent.includes(c.expected_label),c.id+" inspector");assert.ok(!g("inspector").textContent.includes("SYNTHETIC_WITHHELD_SENTINEL"));if(c.id==="A11")assert.ok(!g("inspector").textContent.includes("later-only"));if(c.id==="A10")assert.ok(!g("inspector").textContent.includes("Captured source reference"));}
 let tokenMatch=false;if(c.id==="A04"){g("search").value="WITHHELD_SENTINEL";await h.act("search","input");tokenMatch=g("results-list").querySelectorAll(".r-title").some(n=>n.textContent==="Synthetic target");if(!baseline)assert.equal(tokenMatch,false);}
 assert.equal(h.requests(),1);return {case:c.id,mode,validRow:true,explicitVisible,attemptOpenEvents,withheldExposure:exposed,withheldTokenMatch:tokenMatch,globalUnknown:false};
}
(async()=>{
 const cases=fixture.cases.filter(c=>c.id!=="A12"),candidate=[],baseline=[];
 for(const c of cases)for(const mode of ["lookup","ranked"]){if(process.env.BASELINE_DIR)baseline.push(await explore(c,mode,true));candidate.push(await explore(c,mode));}
 const sum=rows=>({paths:rows.length,validRows:rows.filter(x=>x.validRow).length,explicitVisibleValidRows:rows.filter(x=>x.validRow&&x.explicitVisible).length,globalUnknown:rows.filter(x=>x.globalUnknown).length,explicitUnknownFailClosed:rows.filter(x=>x.globalUnknown&&x.explicitVisible).length,attemptOpenEvents:rows.reduce((s,x)=>s+x.attemptOpenEvents,0),withheldExposure:rows.filter(x=>x.withheldExposure).length,withheldTokenMatch:rows.filter(x=>x.withheldTokenMatch).length});
 const extra=build(cases[3]);const hidden=extra.versions.target;let accessed=0;Object.defineProperty(extra.bodies,hidden.body_sha,{enumerable:true,get(){accessed++;throw Error("must not access withheld getter")}});lookup.index(extra);ranked.index(extra);assert.equal(accessed,0);
 const unknown=build(cases[0]);unknown.versions.target.body_status="unknown_status";assert.equal(lookup.textAvailability(unknown,unknown.versions.target).label,"Capture/text availability unknown");assert.equal(lookup.search(lookup.index(unknown),{query:"summary text",asOf:0}).length,0);
 const empty=build(cases[3]);empty.versions.target.body_status="empty";assert.equal(lookup.search(lookup.index(empty),{query:"WITHHELD_SENTINEL",asOf:0}).length,0);assert.equal(ranked.search(ranked.index(empty),{query:"WITHHELD_SENTINEL",asOf:0,mode:"ranked"}).results.length,0);
 const inher=build(cases[0]);delete inher.bodies.b1;Object.setPrototypeOf(inher.bodies,{b1:"synthetic inherited"});assert.throws(()=>lookup.index(inher),/Invalid observation reference/);assert.throws(()=>ranked.index(inher),/Invalid observation reference/);
 const malformed=build(cases[0]);malformed.bodies.b1={summary:"not text"};assert.throws(()=>lookup.index(malformed),/Invalid observation reference/);assert.throws(()=>ranked.index(malformed),/Invalid observation reference/);
 // A12 unchanged Notebook scope guard: absent/unloaded catalog and mismatched exact saved ref stay unavailable.
 assert.throws(()=>Notebook.history(null,"arxiv:1234.56789"),/Unknown captured corpus format/);const rows=Notebook.history(build(cases[0]),"paper:target");assert.equal(Notebook.matchesRef(rows[0],{id:"not-matching",date:"2030-01-01",title:"Synthetic target",source:"Synthetic feed",bodySha:"b1"}),false);
 console.log(JSON.stringify({fixture:"12 cases, A01–A11 both Explorer modes; A12 unchanged Notebook pure boundary test",baseline:process.env.BASELINE_DIR?sum(baseline):null,candidate:sum(candidate),baselinePaths:baseline,candidatePaths:candidate,caveat:"Counts are actual synthetic DOM events, not human time; fail-closed corpus rejected not valid row; legacy inspector can convey status without exact candidate phrase."}));
 console.log("PASS declared fixtures plus malicious body-map getter/inherited/nonstring, unknown/empty sentinel, historical scope, Notebook no broad change.");
})().catch(e=>{console.error(e);process.exitCode=1});
