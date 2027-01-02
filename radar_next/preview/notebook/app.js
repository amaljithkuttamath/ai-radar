"use strict";
const $=id=>document.getElementById(id), el=(tag,text,cls)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x;};
const KEY="radar-next-local-research-notebook-v1";
const claimLabels={predicate:"Predicate / claimed finding",scope:"Scope or population",unit:"Unit",denominator:"Denominator",comparator:"Comparator / baseline",negative:"Negative finding or caveat",unknown:"Unknown / unanswered"};
const experimentLabels={baseline:"Baseline to beat",acceptance:"Acceptance criterion",stop:"Stop / reversal condition",budget:"Time or compute budget"};
let state, canSave=true,catalog=null, loading=null, selectedItem=null,pendingItem=null,corpusGeneration=0,lastStored;
try{const id=new URLSearchParams(location.search).get("id");if(id)pendingItem=RadarNotebook.itemId(id)}catch{}
try{lastStored=localStorage.getItem(KEY);state=RadarNotebook.load(lastStored)}catch{state=RadarNotebook.load(null);canSave=false;}
function storageLine(message){
 $("storage").textContent=message||(canSave?"This browser profile and site only · not encrypted by the notebook or synced. Downloads are separate files. Close other Notebook tabs and export before clearing.":"Session-only · browser storage unavailable. Prior stored data may remain; export changes before leaving or use Clear notebook.");
}
function invalidateExternal(raw){
 lastStored=raw;try{state=RadarNotebook.load(raw);canSave=true}catch{state=RadarNotebook.load(null);canSave=false;}
 if(typeof RadarMatrix!=="undefined")RadarMatrix.clear();catalog=null;corpusGeneration++;loading=null;selectedItem=null;pendingItem=null;
 drawProjects();drawProject();storageLine("Another tab changed Notebook storage. Reloaded the current saved state (or session-only if unavailable); stale edits were not written. Close other Notebook tabs before clearing.");
}
function persist(){
 if(canSave){try{
   const actual=localStorage.getItem(KEY);if(actual!==lastStored){invalidateExternal(actual);return false;}
   const next=JSON.stringify(state);localStorage.setItem(KEY,next);lastStored=next;storageLine();return true
 }catch{canSave=false;storageLine()}}return false;
}
function active(){return state.projects.find(p=>p.id===state.active)}
function option(s,id,label){const o=el("option",label);o.value=id;s.append(o)}
function explorer(item){return "../explorer/?id="+encodeURIComponent(item)}
function sourceLink(raw,label){
 try{const u=new URL(raw);if(u.protocol!=="https:"||u.username||u.password)return null;const a=el("a",label);a.href=u.href;a.target="_blank";a.rel="noopener noreferrer";return a;}catch{return null;}
}
function field(label,value,id,save,rows=2){
 const box=el("div",undefined,"field"),l=el("label",label);l.htmlFor=id;
 const input=el("textarea");input.id=id;input.rows=rows;input.maxLength=8000;input.value=value||"";
 input.addEventListener("input",()=>{save(input.value);persist()});box.append(l,input);return box;
}
function detail(label){const d=el("details");d.append(el("summary",label));return d;}
function message(node,msg,error=false){node.textContent=msg;node.className="status-line"+(error?" error":"");}
async function loadCorpus(){
 if(catalog)return catalog;
 if(!loading){
   // Only called from the explicit Add evidence / Load corpus button.
   // Same-origin fixed route; pasted URLs are never fetched.
   const generation=corpusGeneration;
   loading=(async()=>{const url=new URL("../explorer/corpus.json",location.href);if(url.origin!==location.origin)throw Error("Captured corpus must be same-origin.");
     const response=await fetch(url,{mode:"same-origin",redirect:"error",credentials:"same-origin"});if(!response.ok)throw Error("Captured corpus could not be loaded.");
     const data=await response.json();if(data.schema_version!==1||data.mode!=="private_frozen_full_corpus_search"||data.external_coverage!=="unassessed")throw Error("Unexpected captured corpus format.");
     if(generation!==corpusGeneration)throw Error("Notebook cleared; load captured evidence explicitly again.");catalog=data;return data;
   })().finally(()=>{if(generation===corpusGeneration)loading=null});
 }
 return loading;
}
function removeConfirmed(action,description){
 if(!confirm(description+" This removes local notebook notes/references, cannot be undone here, and does not affect exported downloads or the Explorer corpus. Export first if needed."))return false;
 const before=JSON.stringify(state),originalState=state,wasSavable=canSave;action();
 if(wasSavable&&!persist()){
   if(state===originalState){state=RadarNotebook.load(before);storageLine("Could not confirm removal from persistent browser storage. The investigation is retained in this view. Use Clear notebook or browser site-data settings.");}
 }else if(!wasSavable)storageLine("Removed from session only. Prior persistent storage may still exist; use Clear notebook to remove site-local notebook data.");
 selectedItem=null;drawProjects();drawProject();return true;
}
function clearNotebook(){
 if(!confirm("Clear ALL Radar Notebook questions, claims, evidence references and notes from this browser profile and this site? Close other Notebook tabs first: an active tab may retain unsaved state. No undo. Exported files, the Explorer shortlist and source corpus are not affected."))return;
 try{const actual=localStorage.getItem(KEY);if(lastStored!==undefined&&actual!==lastStored){invalidateExternal(actual);return}localStorage.removeItem(KEY);lastStored=null}catch{storageLine("Could not confirm clearing stored notebook data. No deletion was reported. Use browser site-data settings for this origin.");return}
 state=RadarNotebook.load(null);canSave=true;if(typeof RadarMatrix!=="undefined")RadarMatrix.clear();catalog=null;corpusGeneration++;loading=null;selectedItem=null;pendingItem=null;
 drawProjects();drawProject();storageLine("Notebook storage cleared for this browser profile and site. Exported files and Explorer data were not affected.");
}
function drawProjects(){
 const list=$("project-list");list.replaceChildren();$("project-count").textContent=state.projects.length+" local investigation"+(state.projects.length===1?"":"s");
 state.projects.forEach(p=>{
   const b=el("button",p.question,"project-button");b.type="button";b.setAttribute("aria-pressed",String(p.id===state.active));b.setAttribute("aria-controls","project");
   b.append(el("small",p.status+" · "+p.evidence.length+" pinned item"+(p.evidence.length===1?"":"s")));
   b.addEventListener("click",()=>{state.active=p.id;selectedItem=null;persist();drawProjects();drawProject();});
   list.append(b);
 });
}
function sourceVersionBlock(entry,rows,slot,onChange){
 const wrap=el("div",undefined,"version-card"),id="version-"+slot,l=el("label",slot==="before"?"Before observation":"After observation");l.htmlFor=id;wrap.append(l);
 const select=el("select");select.id=id;
 rows.forEach(row=>option(select,row.id,row.date+" · "+row.source));
 select.value=entry[slot]?.id||"";
 if(!rows.some(r=>r.id===select.value)){const missing=el("option","Previously saved observation unavailable");missing.value="";select.prepend(missing);select.value="";}
 select.addEventListener("change",()=>{if(select.value)onChange(slot,select.value);});wrap.append(select);
 const chosen=rows.find(r=>r.id===entry[slot]?.id);
 if(chosen){wrap.append(el("p",chosen.title),el("p","Capture "+chosen.date+" · "+chosen.kind.replaceAll("_"," ")));
   const source=sourceLink(chosen.url,"Captured source reference");if(source)wrap.append(source);
   const receipt=detail("Observation receipt");receipt.append(el("p",chosen.id+"\nObserved UTC: "+chosen.observedAt+"\nBody SHA-256: "+chosen.bodySha,"receipt"));wrap.append(receipt);
 }else wrap.append(el("p","This exact saved observation is unavailable in the loaded corpus."));
 return wrap;
}
function diffBlock(label,before,after){
 const d=RadarNotebook.diff(before,after),box=el("div",undefined,"diff-panel");box.append(el("h4",label));
 if(d.mode==="unavailable"){box.append(el("p","A captured value is missing or withheld. No comparison inferred.","sub"));return box}
 const note=d.mode==="identical"?"Identical captured value.":d.mode==="grouped"?"Exact changed span grouped for long text; not a semantic judgment.":"Captured wording diff only; effect on meaning unassessed.";
 box.append(el("p",note,"tag"));
 const body=el("div",undefined,"diff-text");body.tabIndex=0;
 d.chunks.forEach(chunk=>{if(chunk.op==="same")body.append(document.createTextNode(chunk.text));else body.append(el(chunk.op==="remove"?"del":"ins",chunk.text))});
 box.append(body);return box;
}
function comparison(entry){
 const box=el("div",undefined,"comparison");
 if(!catalog){
   box.append(el("p","Saved references remain local. Scope: "+(entry.asOf?"through "+entry.asOf+" UTC":"all frozen capture dates")+". Explorer identity links do not inherit cutoff. Load frozen evidence to inspect captured text; nothing is fetched until you choose.","sub"));
   for(const [label,ref] of [["Before",entry.before],["After",entry.after]])box.append(el("p",label+": "+(ref?ref.date+" · "+ref.source+" · "+ref.id:"Not selected"),"receipt"));
   const button=el("button","Load captured evidence");button.type="button";const progress=el("p",undefined,"status-line");progress.setAttribute("role","status");
   button.addEventListener("click",async()=>{button.disabled=true;message(progress,"Loading frozen corpus…");try{await loadCorpus();drawProject()}catch(error){message(progress,error.message,true);button.disabled=false}});
   box.append(button,progress);return box;
 }
 const scope=el("div",undefined,"scope-control"),sl=el("label","Capture scope · UTC");sl.htmlFor="evidence-scope";
 const cutoffSelect=el("select");cutoffSelect.id="evidence-scope";option(cutoffSelect,"","All frozen capture dates");
 const dates=[...new Set(catalog.snapshots.map(s=>s.date))].sort();dates.forEach(date=>option(cutoffSelect,date,"Through "+date));
 if(entry.asOf&&!dates.includes(entry.asOf))option(cutoffSelect,entry.asOf,"Through "+entry.asOf+" (saved cutoff)");
 cutoffSelect.value=entry.asOf||"";cutoffSelect.addEventListener("change",()=>{
   const next=cutoffSelect.value;
   if(next===entry.asOf)return;
   if(!confirm("Change this item's capture scope and reset before/after to the first and last eligible observations? Your notes and claim draft remain unverified; review them against the new references.")){cutoffSelect.value=entry.asOf||"";return}
   try{RadarNotebook.setScope(entry,catalog,next);persist();drawProject();$("evidence-scope")?.focus({preventScroll:true})}catch(error){cutoffSelect.value=entry.asOf||"";storageLine(error.message)}
 });
 scope.append(sl,cutoffSelect,el("p","Scope is explicit and does not inherit an Explorer link's filters. Select dated observations below.","scope-info"));box.append(scope);
 let rows;try{rows=RadarNotebook.history(catalog,entry.itemId,entry.asOf)}catch(error){box.append(el("p",error.message,"claim-note"));return box}
 if(!rows.length){box.append(el("p","No captured observation for this exact item through this cutoff. Change scope explicitly if you want later captured evidence; no absence claim.","claim-note"));return box}
 const onChange=(slot,id)=>{RadarNotebook.chooseVersion(entry,rows,slot,id);persist();drawProject();$("version-"+slot)?.focus({preventScroll:true})};
 const grid=el("div",undefined,"version-grid");grid.append(sourceVersionBlock(entry,rows,"before",onChange),sourceVersionBlock(entry,rows,"after",onChange));box.append(grid);
 const before=rows.find(r=>r.id===entry.before?.id),after=rows.find(r=>r.id===entry.after?.id);
 box.append(el("p","Source references are historical; access and semantic support unassessed. Red = removed wording; green = added wording.","tag"));
 if(before&&after){if(before.observedAt>after.observedAt)box.append(el("p","The selected Before observation is later than After; this is a reverse comparison, not forward history.","claim-note"));box.append(diffBlock("Title comparison",before.title,after.title),diffBlock("Captured text comparison",before.body,after.body));}
 return box;
}
function downloads(project,format){
 const base=new URL("../explorer/",location.href).href;
 const payload=format==="json"?JSON.stringify({schema_version:1,active:project.id,projects:[project]},null,2):RadarNotebook.markdown(project,base);
 const blob=new Blob([payload],{type:format==="json"?"application/json":"text/markdown;charset=utf-8"});
 const url=URL.createObjectURL(blob),a=el("a");a.href=url;a.download="radar-investigation."+(format==="json"?"json":"md");document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function drawProject(){
 if(typeof RadarMatrix!=="undefined"){RadarMatrix.prune(state.projects.map(p=>p.id));RadarMatrix.resetLater();}
 const root=$("project"),p=active();root.replaceChildren();
 if(!p){const empty=el("div",undefined,"empty");empty.append(el("h2","Start with one question."),el("p","Pin exact captured identities, compare versions, and write your own hypotheses. No corpus fetch until you choose to attach or load an item."));root.append(empty);return}
 const top=el("div",undefined,"project-top"),q=el("div"),label=el("label","Investigation question");label.htmlFor="edit-question";const input=el("textarea");input.id="edit-question";input.className="question-edit";input.rows=2;input.maxLength=1000;input.value=p.question;input.addEventListener("change",()=>{if(input.value.trim()){p.question=input.value.trim();persist();drawProjects()}else input.value=p.question});q.append(label,input);
 const st=el("div"),sl=el("label","Status");sl.htmlFor="project-status";const status=el("select");status.id="project-status";RadarNotebook.STATUS.forEach(s=>option(status,s,s[0].toUpperCase()+s.slice(1)));status.value=p.status;
 status.addEventListener("change",()=>{p.status=status.value;persist();drawProjects()});st.append(sl,status);top.append(q,st);root.append(top);
 const notes=detail("Project note");notes.append(field("What matters to this investigation?",p.notes,"project-note",v=>p.notes=v,3));root.append(notes);
 const evidence=el("section",undefined,"section");evidence.append(el("h3","Pin captured evidence"),el("p","Paste an exact captured item ID or an Explorer item link. Links carry identity only, not date filters. Empty capture cutoff uses all frozen dates; set a date for historical investigations. Nothing is fetched from the pasted URL.","sub"));
 const form=el("form"),il=el("label","Exact item ID or Explorer item URL");il.htmlFor="evidence-id";const line=el("div",undefined,"add-row"),entryInput=el("input");entryInput.id="evidence-id";entryInput.placeholder="arxiv:2612.47147";entryInput.maxLength=700;entryInput.required=true;entryInput.type="text";if(pendingItem)entryInput.value=pendingItem;const add=el("button","Add evidence","primary");add.type="submit";line.append(entryInput,add);form.append(il,line);
 const cutoffBox=el("div",undefined,"cutoff-field"),cutoffLabel=el("label","Capture cutoff UTC (optional)");cutoffLabel.htmlFor="attach-asof";
 const cutoffInput=el("input");cutoffInput.id="attach-asof";cutoffInput.type="date";
 cutoffBox.append(cutoffLabel,cutoffInput);form.append(cutoffBox);
 const feedback=el("p",undefined,"status-line");feedback.setAttribute("role","status");
 form.addEventListener("submit",async event=>{event.preventDefault();let id,limit;try{id=RadarNotebook.itemId(entryInput.value);limit=RadarNotebook.cutoff(cutoffInput.value)}catch(error){message(feedback,error.message,true);return}
   add.disabled=true;message(feedback,"Loading exact captured evidence…");
   try{const data=await loadCorpus();if(!state.projects.includes(p))return;const entry=RadarNotebook.addEvidence(p,data,id,limit);pendingItem=null;persist();if(state.active===p.id){selectedItem=entry.itemId;drawProject()}drawProjects();}
   catch(error){message(feedback,error.message,true);add.disabled=false}
 });evidence.append(form,feedback);
 if(p.evidence.length){
   if(!p.evidence.some(e=>e.itemId===selectedItem))selectedItem=p.evidence[0].itemId;
   const entry=p.evidence.find(e=>e.itemId===selectedItem),bar=el("div",undefined,"evidence-bar"),label=el("label","Pinned exact item");label.htmlFor="pinned-item";const select=el("select");select.id="pinned-item";
   p.evidence.forEach(e=>option(select,e.itemId,(e.after?.title||e.itemId)+" · "+e.itemId));
   select.value=selectedItem;select.addEventListener("change",()=>{selectedItem=select.value;drawProject();$("pinned-item")?.focus({preventScroll:true})});const open=el("a","Open in Explorer");open.href=explorer(entry.itemId);const remove=el("button","Remove evidence","danger");remove.type="button";remove.addEventListener("click",()=>removeConfirmed(()=>RadarNotebook.removeEvidence(p,entry.itemId),"Remove this pinned item and its notes/claim draft from the investigation?"));
   bar.append(label,select,open,remove);evidence.append(bar,comparison(entry));
   const detailPanel=detail("Your evidence notes (not verified)");detailPanel.append(field("Condition or setup",entry.conditions,"conditions",v=>entry.conditions=v),field("Your observation / uncertainty",entry.notes,"evidence-note",v=>entry.notes=v,4));evidence.append(detailPanel);
   const claim=detail("Your structured claim draft (optional)");claim.append(el("p","Your note, not verified. The selected evidence reference below does not establish semantic support.","claim-note"));
   claim.append(el("p","Evidence: "+entry.itemId+" · capture scope "+(entry.asOf?"through "+entry.asOf+" UTC":"all frozen captures")+" · after observation "+(entry.after?.id||"not selected"),"receipt"));
   const cl=el("a","Open captured evidence identity");cl.href=explorer(entry.itemId);claim.append(cl);
   const grid=el("div",undefined,"field-grid");RadarNotebook.CLAIM.forEach(key=>grid.append(field(claimLabels[key],entry.claim[key],"claim-"+key,v=>entry.claim[key]=v)));claim.append(grid);evidence.append(claim);
 }else evidence.append(el("p","No evidence pinned yet. Browse Explorer to choose an item, then attach its exact ID here.","sub"));
 root.append(evidence);
 if(typeof RadarMatrix!=="undefined"&&typeof RadarMatrixCatalog!=="undefined")root.append(RadarMatrix.view(p,RadarMatrixCatalog));
 const exp=detail("Proposed experiment (not executed)");exp.append(el("p","Record the next test and stopping condition. Nothing here executes a model, purchases compute, or verifies your claim.","claim-note"));
 const expGrid=el("div",undefined,"field-grid");RadarNotebook.EXPERIMENT.forEach(key=>expGrid.append(field(experimentLabels[key],p.experiment[key],"exp-"+key,v=>p.experiment[key]=v)));exp.append(expGrid);root.append(exp);
 const actions=el("div",undefined,"actions");
 for(const [format,label] of [["md","Export Markdown"],["json","Export JSON"]]){const b=el("button",label);b.type="button";b.addEventListener("click",()=>downloads(p,format));actions.append(b)}
 const deleteProject=el("button","Delete project","danger");deleteProject.type="button";deleteProject.addEventListener("click",()=>removeConfirmed(()=>RadarNotebook.removeProject(state,p.id),"Delete this investigation and all its pinned evidence, claims, notes and proposed experiments?"));actions.append(deleteProject);root.append(actions);
}
$("create").addEventListener("submit",event=>{event.preventDefault();try{
 const id=typeof crypto.randomUUID==="function"?crypto.randomUUID():"project-"+Date.now()+"-"+state.projects.length;
 RadarNotebook.create(state,$("question").value,id);selectedItem=null;$("question").value="";persist();drawProjects();drawProject();
}catch(error){storageLine(error.message)}});
$("clear-notebook").addEventListener("click",clearNotebook);
// Best-effort cross-tab fence; localStorage has no atomic compare-and-set.
// A stale tab reloads current storage rather than resurrecting a cleared project.
window.addEventListener("storage",event=>{
 if(event.key!==KEY&&event.key!==null)return;
 try{const raw=localStorage.getItem(KEY);if(raw!==lastStored)invalidateExternal(raw)}catch{canSave=false;storageLine()}
});
const starters=$("starters");
if(starters)for(const sample of ["How do we measure agent outcome reliability?","Does a cheaper model preserve policy?","What changed since the previous snapshot?"]){
 const b=el("button",sample);b.type="button";b.addEventListener("click",()=>{$("question").value=sample;$("question").focus()});starters.append(b);
}
storageLine();drawProjects();drawProject();
