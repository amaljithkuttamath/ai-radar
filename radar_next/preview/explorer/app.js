"use strict";
const $=id=>document.getElementById(id), el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
const typeLabel={paper_metadata:"Paper metadata · author-reported, not independent replication",community:"Community discussion · not primary research evidence",unassessed:"Unassessed source class"};
const shortType={paper_metadata:"Paper / author claim",community:"Community discussion",unassessed:"Unassessed source"};
let idx,rankedIdx,rankedState=null, results=[], page=0, selectedItem=null, selectedVersion=null, timer;
const PAGE=20;
const batchSelected=new Set();let batchDate=null,batchMessage="";
const SAVED_KEY="radar-next-private-shortlist-v1";let saved=new Set(),localPersist=true;
function updateSaved(){ $("saved-count").textContent="("+RadarSearch.savedCount(idx,Number($("as-of").value),saved)+")";try{localStorage.setItem(SAVED_KEY,JSON.stringify([...saved]));}catch{localPersist=false;} $("save-note").textContent=localPersist?"Browser-local only · not synced":"Session-only · browser storage unavailable"; }
function option(select,value,label){const n=el("option",label);n.value=value;select.append(n)}
function opts(){return {query:$("search").value,asOf:Number($("as-of").value),date:$("capture-date").value,source:$("source").value,kind:$("kind").value}}
function syncBatchScope(){
 const o=opts(), next=RadarInvestigationBatch.cutoff(idx.data.snapshots,o.asOf,o.date);
 if(batchDate&&batchDate!==next&&batchSelected.size){batchSelected.clear();batchMessage="Selection cleared because the capture cutoff changed."}
 batchDate=next;
}
function updateBatch(){
 const count=batchSelected.size,go=$("batch-go");$("batch-count").textContent=count+" / 5 selected";
 $("batch-scope").textContent="Notebook cutoff: "+batchDate+" UTC. All captures through this date; exact-date, source and type filters are not carried.";
 $("batch-message").textContent=batchMessage;
 $("batch-clear").disabled=count===0;
 if(count>=2){go.href=RadarInvestigationBatch.url(batchSelected,batchDate);go.setAttribute("aria-disabled","false");}
 else{go.removeAttribute("href");go.setAttribute("aria-disabled","true")}
 const list=$("batch-selected");list.replaceChildren();
 for(const id of batchSelected){const remove=el("button",id+" ×");remove.type="button";remove.setAttribute("aria-label","Remove "+id+" from investigation selection");remove.addEventListener("click",()=>{batchSelected.delete(id);batchMessage="";updateBatch()});list.append(remove)}
 $("results-list").querySelectorAll(".batch-check").forEach(check=>{check.checked=batchSelected.has(check.dataset.itemId);check.disabled=!check.checked&&count>=5;});
}
// Four optional literal starter searches. No user profiling, source ranking,
// personalization, persistent lens state or changes to retrieval algorithms.
const LENSES=[
 {id:"evaluation",label:"Evaluation & reliability",query:"evaluation benchmark reliability verification"},
 {id:"inference",label:"Inference & memory",query:"inference latency cache memory"},
 {id:"retrieval",label:"Retrieval",query:"retrieval ranking grounding citations"},
 {id:"runtime",label:"Agent runtime",query:"agent orchestration tool trace interruption"}
];
let activeLens=null;const lensButtons=new Map();
function clearLens(){activeLens=null}
function drawLensStatus(o){
 const status=$("lens-status");if(!status)return;
 for(const [id,b] of lensButtons)b.setAttribute("aria-pressed",String(id===activeLens?.id));
 if(!activeLens){
   status.textContent="Optional ranked lexical queries; no inferred categories or personalization. Choose one explicitly; selected capture/source/type/shortlist filters stay unchanged.";return;
 }
 const all=RadarSearch.coverage(idx,o.asOf,o.date),partial=all.snapshots.filter(s=>s.status!=="ok"&&s.status!=="complete").length;
 status.textContent=activeLens.label+' · query: "'+o.query+'" · ranked lexical leads · as of '+idx.data.snapshots[o.asOf].date+" UTC · "+(o.date?"capture date "+o.date:"all eligible dates")+" · "+(o.source||"all sources")+" · "+(shortType[o.kind]||"all types")+" · "+($("shortlist-only").checked?"shortlist only":"all eligible items")+" · "+partial+" partial capture"+(partial===1?"":"s")+". Missing items unknown; lexical rank is not popularity, semantic support or research quality.";
}
function installLenses(){
 const root=$("lens-buttons");if(!root)return;
 for(const lens of LENSES){
   const b=el("button",undefined,"lens-button");b.id="lens-"+lens.id;b.type="button";b.setAttribute("aria-pressed","false");
   b.append(el("strong",lens.label),el("small",lens.query));
   b.addEventListener("click",()=>{
     clearTimeout(timer);activeLens=lens;$("search").value=lens.query;$("search-mode").value="ranked";refresh();
   });
   lensButtons.set(lens.id,b);root.append(b);
 }
 $("reset-filters")?.addEventListener("click",()=>{
   clearTimeout(timer);clearLens();$("search").value="";$("search-mode").value="lookup";
   $("as-of").value=String(idx.data.snapshots.length-1);$("capture-date").value="";syncDates();
   $("source").value="";$("kind").value="";$("shortlist-only").checked=false;
   refresh();$("search").focus();
 });
}
function rankedMode(){return $("search-mode").value==="ranked"}
function activeHistory(item,o=opts()){return rankedMode()&&rankedIdx?RadarRankedResearchLeads.history(rankedIdx,item,{...o,mode:"ranked"}):RadarSearch.history(idx,item,Number(o.asOf));}
function syncDates(){
 const select=$("capture-date"), old=select.value;
 select.replaceChildren();option(select,"","All dates");
 idx.data.snapshots.filter((s,i)=>i<=Number($("as-of").value)).forEach(s=>option(select,s.date,s.date));
 if([...select.options].some(o=>o.value===old))select.value=old;
}
function syncSources(){
 const select=$("source"),old=select.value;
 select.replaceChildren();option(select,"","All sources");
 const o=opts();
 RadarSearch.sources(idx,o.asOf,o.date).forEach(s=>option(select,s.name,s.name+" · "+s.identities+" captured"+(s.issues?" · "+s.issues+" reported issue"+(s.issues===1?"":"s"):"")));
 if([...select.options].some(x=>x.value===old))select.value=old;
}
function href(url,label){
 try {const u=new URL(url);if(u.protocol!=="https:"||u.username||u.password)return null;const a=el("a",label);a.href=u.href;a.target="_blank";a.rel="noopener noreferrer";return a;}
 catch{return null;}
}
function refreshCoverage(o){
 const c=RadarSearch.coverage(idx,o.asOf,o.date,o.source,o.kind);const all=RadarSearch.coverage(idx,o.asOf,o.date);
 $("coverage").textContent=all.identities.toLocaleString()+" captured identities · "+all.memberships.toLocaleString()+" memberships across "+all.snapshots.length+" eligible snapshot"+(all.snapshots.length===1?"":"s")+" · "+all.snapshots.filter(s=>s.status!=="ok"&&s.status!=="complete").length+" partial · external coverage unassessed";
 const affected=o.source?all.issues.filter(u=>u.source===o.source):all.issues;
 $("health-label").textContent=affected.length?"Collection health · "+affected.length+" reported source issue"+(affected.length===1?"":"s"):"Collection health · external coverage unassessed";
 const list=el("ul");
 affected.forEach(u=>list.append(el("li",u.date+" · "+u.source+": "+u.status)));
 $("health-list").replaceChildren(el("p","As-of uses frozen collection completion, not publication date. Missing items remain unknown."),list);
 if(o.source&&affected.length)$("health-list").parentElement.open=true;
 $("results-status").textContent=results.length.toLocaleString()+" matched / "+c.identities.toLocaleString()+" eligible";
}
function choose(item,version,focus=false){
 selectedItem=item;selectedVersion=version;
 renderResults();renderInspector();
 if(focus&&matchMedia("(max-width:800px)").matches)focusEvidence();
}
function renderResults(){
 const list=$("results-list");list.replaceChildren();
 if(!results.length){
  const raw=$("search").value.trim();
  if(rankedMode()){list.append(el("p",rankedState?.guidance||"No ranked lexical leads in the selected captured scope. Partial capture does not establish absence.","no-results"));}
  else list.append(el("p",raw&&!RadarSearch.normalize(raw)?"Invalid search: enter a name, item ID or keywords. Clear the query to browse.":"No exact-term matches in the selected captured scope. Try a different spelling or filters; partial collection does not establish absence.","no-results"));
 }else{
  for(const r of results.slice(page*PAGE,(page+1)*PAGE)){
   const b=el("button",undefined,"result");b.type="button";b.setAttribute("aria-controls","inspector");b.setAttribute("aria-pressed",String(r.id===selectedItem));
   b.append(el("span",r.title,"r-title"),el("span",r.date+" · "+r.source+" · "+shortType[r.kind]+" · "+r.match,"r-meta"),el("span",r.excerpt||"No captured body text.","r-excerpt"));
   if(activeLens&&rankedMode()&&Array.isArray(r.matched_terms))b.append(el("span","Indexed query terms: "+(r.matched_terms.join(", ")||"none; name text match")+" · lexical matching only","r-terms"));
   b.addEventListener("click",()=>choose(r.id,r.version,true));
   const row=el("div",undefined,"result-row"),label=el("label",undefined,"batch-select"),check=el("input");
   check.className="batch-check";check.type="checkbox";check.dataset.itemId=r.id;check.setAttribute("aria-label","Select "+r.title+" for investigation");
   check.checked=batchSelected.has(r.id);check.disabled=!check.checked&&batchSelected.size>=5;
   check.addEventListener("change",()=>{if(check.checked&&batchSelected.size<5)batchSelected.add(r.id);else if(!check.checked)batchSelected.delete(r.id);batchMessage="";updateBatch()});
   label.append(check);row.append(label,b);list.append(row);
  }
 }
 $("previous").disabled=page===0;
 $("next").disabled=(page+1)*PAGE>=results.length;
 $("page-label").textContent=results.length?(page*PAGE+1)+"–"+Math.min((page+1)*PAGE,results.length)+" of "+results.length.toLocaleString():"0 results";
 updateBatch();
}
function focusEvidence(){const pane=$("inspector");pane.focus({preventScroll:true});pane.scrollTop=0;if(matchMedia("(max-width:800px)").matches)pane.scrollIntoView({block:"start",behavior:"auto"});}
function renderInspector(){
 const inspector=$("inspector");inspector.replaceChildren();
 if(!selectedVersion){inspector.append(el("p","No selected captured observation.","empty"));return}
 const history=activeHistory(selectedItem);
 const v=history.find(r=>r.id===selectedVersion);if(!v){inspector.append(el("p","Observation is outside the selected as-of boundary.","empty"));return}
 const back=el("a","Back to results","back-link");back.href="#results-title";inspector.append(back);
 inspector.append(el("p","SELECTED EVIDENCE","eyebrow"),el("h2",v.title),el("p",v.source+" · "+typeLabel[v.kind],"source-context"));
 const save=el("button",saved.has(v.item_id)?"Remove from my shortlist":"Add to my shortlist","save");save.type="button";save.setAttribute("aria-pressed",String(saved.has(v.item_id)));save.addEventListener("click",()=>{if(saved.has(v.item_id))saved.delete(v.item_id);else saved.add(v.item_id);updateSaved();if($("shortlist-only").checked)refresh();else{renderInspector();$("inspector").querySelector(".save")?.focus();}});inspector.append(save);
 const notebook=el("a","Start investigation (choose cutoff in Notebook)","investigate-link");notebook.href="../notebook/?id="+encodeURIComponent(v.item_id);inspector.append(notebook);
 const captures=v.captures.map(i=>idx.data.snapshots[i].date);
 inspector.append(el("p","Captured "+captures.join(", ")+" UTC · Source-reported publication "+(v.published_at?v.published_at.slice(0,10):"unknown"),"source-context"));
 const urls=el("div",undefined,"source-links");
 const primary=href(v.url,"Captured source reference");if(primary)urls.append(primary);
 v.links.forEach(link=>{const a=href(link.url,({github:"Captured code link",project:"Captured project link",discussion:"Captured discussion link"})[link.kind]||"Captured related link");if(a)urls.append(a)});
 if(urls.children.length)inspector.append(urls);
 inspector.append(el("p","Source links are historical references; current access, release status and source authenticity not verified.","method"));
 inspector.append(el("p","Captured text","label"),el("p",(v.body_status==="captured"?(idx.data.bodies[v.body_sha]||"No source body text captured."):(v.body_status==="withheld"?"Captured body withheld from this export.":"No source body text captured.")),"bodytext"+(v.body_status!=="captured"?" empty":"")));
 inspector.append(el("p","Prior captures of exact item ID · "+history.length,"label"));
 inspector.append(el("p",rankedMode()?"Ranked-mode history is limited to the same selected as-of, date, source and evidence type. Clear filters to view additional eligible captures. This is evidence navigation, not a temporal answer.":"History includes all prior captures of this exact item through the chosen as-of cutoff, independently of search filters.","method"));
 history.forEach(h=>{
   const dates=h.captures.map(i=>idx.data.snapshots[i].date).join(", ");
   const b=el("button",dates+" · "+h.source,"history");b.type="button";b.setAttribute("aria-pressed",String(h.id===v.id));
   b.append(el("small",h.body_sha===v.body_sha?"Same captured body as selected":"Different captured body; semantic change unassessed"));
   b.addEventListener("click",()=>{selectedVersion=h.id;renderInspector();focusEvidence()});inspector.append(b);
 });
 const proof=el("details",undefined,"inspect-meta");proof.append(el("summary","Captured observation reference"),el("p","Item ID: "+v.item_id+"\nObservation ID: "+v.id+"\nObserved UTC: "+v.observed_at+"\nReferenced body SHA-256 (not recomputed here): "+v.body_sha+"\nSnapshot IDs:\n"+v.captures.map(i=>idx.data.snapshots[i].id).join("\n")));
 inspector.append(proof);
}
function refresh(){
 if(!idx)return;
 syncSources();updateSaved();syncBatchScope();const o=opts();
 const note=$("ranked-note");note.hidden=!rankedMode();
 if(rankedMode()){
   try{if(!rankedIdx)rankedIdx=RadarRankedResearchLeads.index(idx.data);rankedState=RadarRankedResearchLeads.search(rankedIdx,{...o,mode:"ranked",limit:2000});results=rankedState.results;note.textContent=rankedState.interpretation+(rankedState.guidance?" "+rankedState.guidance:"");}
   catch{rankedState={guidance:"Ranked mode failed. Switch to exact names and keywords."};results=[];note.textContent=rankedState.guidance;}
 }else{rankedState=null;results=RadarSearch.search(idx,o);note.textContent="";}
 if($("shortlist-only").checked)results=results.filter(r=>saved.has(r.id));page=0;
 if(!results.some(r=>r.id===selectedItem)||!activeHistory(selectedItem,o).some(r=>r.id===selectedVersion)){
   selectedItem=results[0]?.id||null;selectedVersion=results[0]?.version||null;
 }else{
   // When filters change, selected evidence defaults to the matching result;
   // prior captures are still independently inspectable in the history panel.
   selectedVersion=results.find(r=>r.id===selectedItem).version;
 }
 refreshCoverage(o);drawLensStatus(o);renderResults();renderInspector();
}
async function main(){
 const response=await fetch("corpus.json");if(!response.ok)throw Error("Corpus fetch failed");
 idx=RadarSearch.index(await response.json());
 $("batch-clear").addEventListener("click",()=>{batchSelected.clear();batchMessage="Selection cleared.";updateBatch()});
 $("batch-go").addEventListener("click",event=>{if(batchSelected.size<2)event.preventDefault()});
 try{const stored=JSON.parse(localStorage.getItem(SAVED_KEY)||"[]");if(Array.isArray(stored))saved=new Set(stored.filter(id=>typeof id==="string"&&id in idx.data.entities));}catch{localPersist=false;}
 $("shortlist-only").addEventListener("change",refresh);$("search-mode").addEventListener("change",()=>{clearLens();refresh()});
 idx.data.snapshots.forEach((s,i)=>option($("as-of"),String(i),s.date));$("as-of").value=String(idx.data.snapshots.length-1);syncDates();
 $("digest").textContent="Referenced export SHA-256 (not recomputed here): "+idx.data.export_sha256+" · structure/count checks passed.";
 $("search").addEventListener("input",()=>{clearLens();clearTimeout(timer);timer=setTimeout(refresh,110)});
 $("filters").addEventListener("submit",e=>{e.preventDefault();clearTimeout(timer);refresh()});
 $("clear").addEventListener("click",()=>{clearTimeout(timer);clearLens();$("search").value="";$("search-mode").value="lookup";refresh();$("search").focus()});
 $("as-of").addEventListener("change",()=>{syncDates();refresh()});
 ["capture-date","source","kind"].forEach(id=>$(id).addEventListener("change",refresh));
 $("previous").addEventListener("click",()=>{if(page>0){page--;renderResults();$("results-title").scrollIntoView({block:"start"})}});
 $("next").addEventListener("click",()=>{if((page+1)*PAGE<results.length){page++;renderResults();$("results-title").scrollIntoView({block:"start"})}});
 installLenses();
 const params=new URLSearchParams(location.search);
 const exact=params.get("id"), q=params.get("q");
 // Never use query values as markup, URLs or executable instructions.
 if(exact&&Object.prototype.hasOwnProperty.call(idx.data.entities,exact))$("search").value=exact;
 else if(q!==null)$("search").value=q.slice(0,300);
 else if(exact)$("search").value=exact.slice(0,300);
 if(!exact&&q&&params.get("mode")==="ranked")$("search-mode").value="ranked";
 refresh();
 if(exact&&results.some(r=>r.id===exact)){const matched=results.find(r=>r.id===exact);choose(matched.id,matched.version,false);}
}
main().catch(()=>{$("coverage").textContent="Frozen corpus could not be loaded or failed structural/count checks. Search is not available."; $("results-status").textContent="No structurally validated index";});
