"use strict";
const $=id=>document.getElementById(id), el=(tag,text,cls)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x;};
const KEY="radar-next-local-research-notebook-v1";
const claimLabels={predicate:"Predicate / claimed finding",scope:"Scope or population",unit:"Unit",denominator:"Denominator",comparator:"Comparator / baseline",negative:"Negative finding or caveat",unknown:"Unknown / unanswered"};
const experimentLabels={baseline:"Baseline to beat",acceptance:"Acceptance criterion",stop:"Stop / reversal condition",budget:"Time or compute budget"};
let state, canSave=true,catalog=null, loading=null, selectedItem=null,pendingItem=null,corpusGeneration=0,lastStored;
let pendingBatch=null,batchTarget=null,batchError="",batchIssues=[],batchBusy=false,batchOutcome="",batchOutcomeTarget=null;
try{
 const params=new URLSearchParams(location.search);pendingBatch=RadarNotebook.parseBatch(params);
 if(!pendingBatch){const id=params.get("id");if(id)pendingItem=RadarNotebook.itemId(id)}
}catch(error){if(new URLSearchParams(location.search).has("items"))batchError=error.message}

try{lastStored=localStorage.getItem(KEY);state=RadarNotebook.load(lastStored)}catch{state=RadarNotebook.load(null);canSave=false;}
function storageLine(message){
 $("storage").textContent=message||(canSave?"This browser profile and site only · not encrypted by the notebook or synced. Downloads are separate files. Close other Notebook tabs and export before clearing.":"Session-only · browser storage unavailable. Prior stored data may remain; export changes before leaving or use Clear notebook.");
}
function clearBatchURL(){
 try{const u=new URL(location.href);if(u.origin!==location.origin||!u.searchParams.has("items"))return;u.search="";history.replaceState(null,"",u.href)}catch{}
}
function discardBatch(){
 pendingBatch=null;batchTarget=null;batchIssues=[];batchError="";batchBusy=false;batchOutcome="";batchOutcomeTarget=null;clearBatchURL();drawPending();
}
function drawPending(){
 const root=$("pending-investigation");if(!root)return;root.replaceChildren();
 if(!pendingBatch&&!batchError&&!batchOutcome){root.hidden=true;return}root.hidden=false;
 root.append(el("h2",pendingBatch?"Explorer selection pending":batchOutcome?"Investigation attachment":"Invalid investigation selection"));
 if(batchOutcome&&!pendingBatch){root.append(el("p",batchOutcome,"status-line"));if(active()?.id===batchOutcomeTarget){const review=el("a","Review pinned research");review.href="#compare-research";root.append(review)}const dismiss=el("button","Dismiss message");dismiss.type="button";dismiss.addEventListener("click",discardBatch);root.append(dismiss);return}
 if(!pendingBatch){root.append(el("p",batchError,"status-line error"));const dismiss=el("button","Dismiss invalid selection");dismiss.type="button";dismiss.addEventListener("click",discardBatch);root.append(dismiss);return}
 root.append(el("p",pendingBatch.ids.length+" exact item IDs · through "+pendingBatch.asOf+" UTC · no evidence attached automatically."));
 root.append(el("p","Only identity IDs and this capture cutoff were handed over. Source/type/exact-date filters are not carried; captured versions through cutoff may be compared. Choose or create a project, then explicitly attach.","sub"));
 const items=el("ul",undefined,"pending-list");
 for(const id of pendingBatch.ids){
   const li=el("li"),label=el("span",id),remove=el("button","Remove");remove.type="button";remove.setAttribute("aria-label","Remove "+id+" from pending selection");remove.disabled=batchBusy;
   remove.addEventListener("click",()=>{pendingBatch.ids=pendingBatch.ids.filter(x=>x!==id);batchIssues=[];batchError="";drawPending()});li.append(label,remove);items.append(li);
 }
 root.append(items);
 if(batchTarget&&!state.projects.some(p=>p.id===batchTarget))batchTarget=null;
 // Question-first return: one explicit action can choose the already open
 // local question AND confirm attachment. The question is never in the URL.
 const current=active();
 if(current&&!batchTarget){
   const suggested=el("div",undefined,"pending-current"),context=el("p");
   context.append(el("span","Current local question: "),el("strong",current.question));
   const direct=el("button","Attach selected to this question","primary");direct.type="button";direct.id="attach-current";direct.disabled=batchBusy||pendingBatch.ids.length<2;
   direct.setAttribute("aria-label","Attach selected to current question: "+current.question+" through "+pendingBatch.asOf+" UTC");
   const request=pendingBatch;
   direct.addEventListener("click",()=>{
     if(batchBusy||pendingBatch!==request||batchTarget||state.active!==current.id||!state.projects.includes(current))return;
     batchTarget=current.id;batchIssues=[];batchError="";return attachSelected();
   });
   suggested.append(context,direct,el("p","Or choose a different local investigation below.","sub"));root.append(suggested);
 }
 const controls=el("div",undefined,"pending-controls"),box=el("div",undefined,"pending-target"),l=el("label","Target investigation");l.htmlFor="batch-project";
 const select=el("select");select.id="batch-project";option(select,"","Choose or create a project");state.projects.forEach(p=>option(select,p.id,p.question));select.value=batchTarget||"";select.disabled=batchBusy;
 select.addEventListener("change",()=>{batchTarget=select.value||null;batchIssues=[];batchError="";drawPending()});box.append(l,select);
 const attach=el("button",batchBusy?"Checking selected items…":"Attach selected","primary");attach.id="attach-batch";attach.type="button";attach.disabled=batchBusy||!batchTarget||pendingBatch.ids.length<2;attach.addEventListener("click",attachSelected);
 const dismiss=el("button","Dismiss pending selection");dismiss.type="button";dismiss.addEventListener("click",discardBatch);controls.append(box,attach,dismiss);root.append(controls);
 if(pendingBatch.ids.length<2)root.append(el("p","Batch requires at least two distinct identities. Return to Explorer or use the individual Add evidence form.","sub"));
 if(batchError)root.append(el("p",batchError,"status-line error"));
 if(batchIssues.length){const list=el("ul",undefined,"pending-issues");batchIssues.forEach(issue=>list.append(el("li",(issue.id?issue.id+": ":"")+issue.reason)));root.append(list)}
}
async function attachSelected(){
 if(batchBusy||!pendingBatch||!batchTarget||pendingBatch.ids.length<2)return;
 const request=pendingBatch,target=state.projects.find(p=>p.id===batchTarget);
 if(!target)return;
 const targetId=target.id,ids=[...request.ids],scope=request.asOf;batchBusy=true;batchError="";batchIssues=[];drawPending();
 try{
    const data=await loadCorpus();
    if(pendingBatch!==request||batchTarget!==targetId||!state.projects.includes(target))return;
    const plan=RadarNotebook.prepareBatch(target,data,ids,scope);
    if(!plan.ok){batchError="Nothing was attached. Resolve the following scope or capture issues and retry.";batchIssues=plan.issues;return}
    const prior=JSON.stringify(state),originalState=state,wasSavable=canSave;
    target.evidence=plan.evidence;state.active=target.id;
    const saved=persist();
    if(wasSavable&&!saved){
      if(state===originalState){state=RadarNotebook.load(prior);batchError="Batch not attached: persistent write could not be confirmed. The prior project is retained in this view.";drawProjects();drawProject()}
      return;
    }
    selectedItem=plan.added[0]||plan.existing[0]||null;
    batchOutcomeTarget=target.id;batchOutcome=plan.added.length+" attached; "+plan.existing.length+" already pinned at the same cutoff. "+(saved?"Saved in this browser profile and site only.":"Session only; export before leaving.");
    pendingBatch=null;batchTarget=null;batchError="";batchIssues=[];clearBatchURL();
    drawProjects();drawProject();
 }catch(error){if(pendingBatch===request)batchError=error.message}
 finally{batchBusy=false;drawPending()}
}
let importGeneration=0;
function resetImport(){importGeneration++;if($("import-file"))$("import-file").value="";if($("import-status"))message($("import-status"),"");if($("import-copy"))$("import-copy").disabled=false;}
function invalidateExternal(raw){
 resetImport();
 lastStored=raw;try{state=RadarNotebook.load(raw);canSave=true}catch{state=RadarNotebook.load(null);canSave=false;}
 if(typeof RadarMatrix!=="undefined")RadarMatrix.clear();catalog=null;corpusGeneration++;loading=null;selectedItem=null;pendingItem=null;discardBatch();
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
 if(!confirm("Clear ALL Radar Notebook questions, claims, decisions, evidence references and notes from this browser profile and this site? Close other Notebook tabs first: an active tab may retain unsaved state. No undo. Exported files, the Explorer shortlist and source corpus are not affected."))return;
 try{const actual=localStorage.getItem(KEY);if(lastStored!==undefined&&actual!==lastStored){invalidateExternal(actual);return}localStorage.removeItem(KEY);lastStored=null}catch{storageLine("Could not confirm clearing stored notebook data. No deletion was reported. Use browser site-data settings for this origin.");return}
 resetImport();state=RadarNotebook.load(null);canSave=true;if(typeof RadarMatrix!=="undefined")RadarMatrix.clear();catalog=null;corpusGeneration++;loading=null;selectedItem=null;pendingItem=null;discardBatch();
 drawProjects();drawProject();storageLine("Notebook storage cleared for this browser profile and site. Exported files and Explorer data were not affected.");
}
// Native project disclosure is a presentation preference, never stored as research state.
const mobileProjectNav=typeof window.matchMedia==="function"?window.matchMedia("(max-width:760px)"):null;
function updateProjectManager(initial=false){
 const manager=$("project-manager"),summary=$("project-manager-summary");if(!manager||!summary)return;
 const p=active(),name=p?Array.from(p.question).slice(0,80).join(""):"No active question";
 summary.textContent="Investigations · "+state.projects.length+" · "+name+(p&&Array.from(p.question).length>80?"…":"");
 if(!mobileProjectNav?.matches||!p)manager.open=true;
 else if(initial)manager.open=false;
}
function focusSelectedProject(id){
 if(!mobileProjectNav?.matches||state.active!==id)return;
 const manager=$("project-manager"),pane=$("project");if(!manager||!pane)return;
 manager.open=false;pane.focus({preventScroll:true});pane.scrollIntoView?.({block:"start",behavior:"auto"});
}
mobileProjectNav?.addEventListener?.("change",()=>updateProjectManager(true));
function drawProjects(){
 const list=$("project-list");list.replaceChildren();$("project-count").textContent=state.projects.length+" local investigation"+(state.projects.length===1?"":"s");
 state.projects.forEach(p=>{
   const b=el("button",p.question,"project-button");b.type="button";b.setAttribute("aria-pressed",String(p.id===state.active));b.setAttribute("aria-controls","project");
   b.append(el("small",p.status+" · "+p.evidence.length+" pinned item"+(p.evidence.length===1?"":"s")));
   b.addEventListener("click",()=>{state.active=p.id;selectedItem=null;if(pendingBatch){batchTarget=p.id;batchIssues=[];batchError=""}persist();drawProjects();drawProject();focusSelectedProject(p.id);});
   list.append(b);
 });drawPending();updateProjectManager();
}
function sourceVersionBlock(entry,rows,slot,onChange){
 const wrap=el("div",undefined,"version-card"),id="version-"+slot,l=el("label",slot==="before"?"Before observation":"After observation");l.htmlFor=id;wrap.append(l);
 const select=el("select");select.id=id;
 rows.forEach(row=>option(select,row.id,row.date+" · "+row.source));
 select.value=entry[slot]?.id||"";
 if(!rows.some(r=>RadarNotebook.matchesRef(r,entry[slot]))){const missing=el("option","Previously saved observation unavailable");missing.value="";select.prepend(missing);select.value="";}
 select.addEventListener("change",()=>{if(select.value)onChange(slot,select.value);});wrap.append(select);
 const chosen=rows.find(r=>RadarNotebook.matchesRef(r,entry[slot]));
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
// Scope/version changes and the derived decision-pin update are one local
// storage transaction. A denied write restores both; a newer external state
// remains authoritative. Session-only edits are explicitly labeled.
function changeReference(action,focusId){
 const before=JSON.stringify(state),originalState=state,wasSavable=canSave;
 try{action()}catch(error){if(state===originalState){state=RadarNotebook.load(before);drawProjects();drawProject();storageLine(error.message)}return}
 const saved=persist();
 if(wasSavable&&!saved){
   if(state===originalState){
     state=RadarNotebook.load(before);drawProjects();drawProject();
     storageLine("Reference change not saved. Prior capture scope/version and decision reference retained. Reload to retry persistent storage.");
   }
   // invalidateExternal has already drawn the newer authoritative state.
   return;
 }
 drawProjects();drawProject();
 if(!saved)storageLine("Reference changed for this session only. Prior persistent storage may still exist; export before leaving.");
 $(focusId)?.focus({preventScroll:true});
}
function comparison(entry,imported=false,project=null){
 const box=el("div",undefined,"comparison");
 if(!catalog){
   box.append(el("p","Saved references remain local. Scope: "+(entry.asOf?"through "+entry.asOf+" UTC":"all frozen capture dates")+". Explorer identity links do not inherit cutoff. Load frozen evidence to inspect captured text; nothing is fetched until you choose.","sub"));
   for(const [label,ref] of [["Before",entry.before],["After",entry.after]])box.append(el("p",label+": "+(ref?ref.date+" · "+ref.source+" · "+ref.id:"Not selected"),"receipt"));
   const button=el("button","Load captured evidence");button.type="button";const progress=el("p",undefined,"status-line");progress.setAttribute("role","status");
   button.addEventListener("click",async()=>{button.disabled=true;message(progress,"Loading frozen corpus…");try{await loadCorpus();drawProject()}catch(error){message(progress,error.message,true);button.disabled=false}});
   box.append(button,progress);return box;
 }
 const scope=el("div",undefined,"scope-control"),sl=el("label","Capture scope · UTC");sl.htmlFor="evidence-scope";
 const invalidImportedScope=imported&&!RadarNotebook.scopeAvailable(catalog,entry.asOf);
 const cutoffSelect=el("select");cutoffSelect.id="evidence-scope";if(!invalidImportedScope)option(cutoffSelect,"","All frozen capture dates");
 const dates=[...new Set(catalog.snapshots.map(s=>s.date))].sort();dates.forEach(date=>option(cutoffSelect,date,"Through "+date));
 if(entry.asOf&&!dates.includes(entry.asOf))option(cutoffSelect,entry.asOf,"Through "+entry.asOf+" (saved cutoff)");
 cutoffSelect.value=entry.asOf||"";cutoffSelect.addEventListener("change",()=>{
   const next=cutoffSelect.value;
   if(next===entry.asOf)return;
   if(invalidImportedScope&&(!next||!RadarNotebook.scopeAvailable(catalog,next))){cutoffSelect.value=entry.asOf;return}
   if(!confirm("Change this item's capture scope and reset before/after to the first and last eligible observations? Your notes and claim draft remain unverified; review them against the new references. A decision pin that no longer matches will be unlinked; its criterion stays.")){cutoffSelect.value=entry.asOf||"";return}
   changeReference(()=>{RadarNotebook.setScope(entry,catalog,next);if(project)RadarNotebook.clearStaleDecisionPin(project)},"evidence-scope");
 });
 scope.append(sl,cutoffSelect,el("p","Scope is explicit and does not inherit an Explorer link's filters. Select dated observations below.","scope-info"));box.append(scope);
 if(invalidImportedScope){
   box.append(el("p","Imported cutoff is not an actual frozen snapshot date; saved references remain unverified. Select an actual snapshot date and confirm the scope change before comparison.","claim-note"));
   for(const [label,ref] of [["Before",entry.before],["After",entry.after]])box.append(el("p","Saved "+label+": "+(ref?ref.date+" · "+ref.source+" · "+ref.id:"Not selected"),"receipt"));
   return box;
 }
 let rows;try{rows=RadarNotebook.history(catalog,entry.itemId,entry.asOf)}catch(error){box.append(el("p",error.message,"claim-note"));return box}
 if(!rows.length){box.append(el("p","No captured observation for this exact item through this cutoff. Change scope explicitly if you want later captured evidence; no absence claim.","claim-note"));return box}
 const onChange=(slot,id)=>changeReference(()=>{RadarNotebook.chooseVersion(entry,rows,slot,id);if(project)RadarNotebook.clearStaleDecisionPin(project)},"version-"+slot);
 const grid=el("div",undefined,"version-grid");grid.append(sourceVersionBlock(entry,rows,"before",onChange),sourceVersionBlock(entry,rows,"after",onChange));box.append(grid);
 const before=rows.find(r=>RadarNotebook.matchesRef(r,entry.before)),after=rows.find(r=>RadarNotebook.matchesRef(r,entry.after));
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
function nextReviewControl(p){
 const wrap=el("div",undefined,"next-review");
 wrap.append(el("p","Keep this decision as history. A next review starts open with the same exact pinned references and cutoffs; choose later evidence yourself. Notes, claim drafts, experiment and decision stay in the original.","sub"));
 const button=el("button","Start next review as local copy");button.id="next-review-copy";button.type="button";
 const feedback=el("p",undefined,"status-line");feedback.id="next-review-feedback";feedback.setAttribute("role","status");wrap.append(button,feedback);
 let busy=false;
 const current=()=>state.active===p.id&&state.projects.includes(p)&&$("next-review-copy")===button;
 button.addEventListener("click",()=>{
   if(busy||!current())return;
   if(!canSave){message(feedback,"A persistent local review copy cannot be verified. Reload or resolve browser storage first; original unchanged.",true);return;}
   busy=true;button.disabled=true;
   try{
     if(!confirm("Create a new open local review with this question and exact pinned references/cutoffs? The original investigation and its decision remain unchanged. Notes, claims, experiment, rationale and criterion stay only in the original. No later scope, evidence loading, or decision is automatic.")){message(feedback,"Next review canceled. Original unchanged.");return;}
     if(!current())return;
     const actual=localStorage.getItem(KEY);if(actual!==lastStored){invalidateExternal(actual);return;}
     // A legacy/corrupt saved representation may be normalized by load().
     // The review action must not silently rewrite any original project bytes.
     if(!RadarNotebook.reviewCopySourceMatches(actual,state)){message(feedback,"Saved state differs from this normalized view. A review copy would change stored records, so nothing changed. Inspect or export the original before any separate correction.",true);return;}
     let id=typeof crypto.randomUUID==="function"?crypto.randomUUID():"review-"+Date.now();
     if(state.projects.some(p=>p.id===id)){const base=id;let i=1;while(state.projects.some(p=>p.id===id))id=base+"-"+(i++);}
     const next=RadarNotebook.prepareReviewCopy(state,p.id,id),payload=JSON.stringify(next);
     // Keep original view/state until storage write is verified. No session-only
     // fork on failure; stale external state is authoritative.
     try{localStorage.setItem(KEY,payload)}catch{
       canSave=false;storageLine("Next review not confirmed. Original retained in this view; reload to verify browser storage before retrying.");message(feedback,"Could not save a persistent review copy. No copy confirmed.",true);return;
     }
     let verified;
     try{verified=localStorage.getItem(KEY)}catch{canSave=false;storageLine("Could not confirm review copy storage. Original retained in this view; reload before retrying.");message(feedback,"Could not verify persistent storage; no copy confirmed.",true);return;}
     if(verified!==payload){
       if(verified!==actual){invalidateExternal(verified);return;}
       canSave=false;storageLine("Next review not saved. Original investigation is retained. Reload to retry persistent storage.");message(feedback,"Could not verify the review copy write. Original unchanged.",true);return;
     }
     state=next;lastStored=payload;selectedItem=null;drawProjects();drawProject();storageLine("Next review saved locally. Original decision retained; this draft has no adopted decision. Choose capture scope explicitly.");
   }catch(error){if(current())message(feedback,error.message,true)}
   finally{busy=false;if(current())button.disabled=false;}
 });
 return wrap;
}
function decisionSection(p){
 const wrap=el("section",undefined,"decision-section section");wrap.id="reader-decision";wrap.tabIndex=-1;wrap.append(el("h3","Your decision · Revisit when…"),el("p","Your judgment, not verified evidence. No automatic monitoring, reminders, or action. Save explicitly; unsaved edits are discarded on navigation.","sub"));
 const d=p.decision,form=el("form"),controls=el("div",undefined,"decision-controls");
 const actionBox=el("div",undefined,"field"),actionLabel=el("label","Action");actionLabel.htmlFor="decision-action";
 const action=el("select");action.id="decision-action";option(action,"","Choose action");RadarNotebook.ACTIONS.forEach(a=>option(action,a,a[0].toUpperCase()+a.slice(1)));action.value=d?.action||"";actionBox.append(actionLabel,action);
 const pinBox=el("div",undefined,"field"),pinLabel=el("label","Optional saved reference");pinLabel.htmlFor="decision-pin";
 const pin=el("select");pin.id="decision-pin";option(pin,"","No reference");
 const choices=[];let selected="";
 for(const e of p.evidence)for(const slot of ["before","after"]){
   if(!e[slot])continue;
   const key=String(choices.length);choices.push({item:e.itemId,slot});
   option(pin,key,e.itemId+" · "+slot+" · "+e[slot].date+" · "+(e.asOf?"Through "+e.asOf+" UTC":"All frozen dates"));
   if(d?.pin?.itemId===e.itemId&&d.pin.slot===slot)selected=key;
 }
 pin.value=selected;pinBox.append(pinLabel,pin);controls.append(actionBox,pinBox);form.append(controls);
 function note(id,label,value,placeholder){
   const box=el("div",undefined,"field"),l=el("label",label);l.htmlFor=id;
   const input=el("textarea");input.id=id;input.rows=2;input.maxLength=8000;input.value=value||"";input.placeholder=placeholder;box.append(l,input);form.append(box);return input;
 }
 const rationale=note("decision-rationale","Why this action?",d?.rationale,"What would make this worthwhile?");
 const criterion=note("decision-criterion","Revisit when…",d?.criterion,"A concrete event or result that would change your mind.");
 if(d?.pin){
   let stateLabel="Saved reference metadata only; not independently verified.";
   if(catalog){try{const valid=RadarNotebook.scopeAvailable(catalog,d.pin.asOf)&&RadarNotebook.history(catalog,d.pin.itemId,d.pin.asOf).some(r=>RadarNotebook.matchesRef(r,d.pin.ref));stateLabel=valid?"Exact saved reference matches loaded capture; semantic support unassessed.":"Saved reference unavailable or cutoff not represented; unverified."}catch{stateLabel="Saved reference unavailable; unverified."}}
   form.append(el("p",stateLabel+" Changing its evidence scope/version or removing it unlinks the pin without changing your criterion.","sub"));
 }
 const buttons=el("div",undefined,"actions"),save=el("button","Save decision","primary");save.type="submit";save.id="save-decision";buttons.append(save);
 if(d&&p.evidence.length&&typeof RadarChangeReview!=="undefined"){
   const revisit=el("button","Revisit saved decision");revisit.type="button";revisit.id="revisit-saved-decision";revisit.setAttribute("aria-controls","capture-review");
   revisit.addEventListener("click",()=>{
     if(!state.projects.includes(p)||state.active!==p.id)return;
     const panel=$("capture-review");if(!panel)return;
     // Explicit navigation only: reveal the existing read-only review, without loading or saving anything.
     panel.open=true;panel.focus();panel.scrollIntoView?.({block:"start"});
   });buttons.append(revisit);
 }
 if(d){const clear=el("button","Clear decision","danger");clear.type="button";clear.addEventListener("click",()=>removeConfirmed(()=>delete p.decision,"Clear the saved reader decision, rationale, revisit criterion and optional reference?"));buttons.append(clear)}
 const status=el("p",undefined,"status-line");status.id="decision-feedback";status.setAttribute("role","status");form.append(buttons,status);
 form.addEventListener("submit",event=>{
   event.preventDefault();if(!state.projects.includes(p))return;
   const selection=pin.value===""?null:choices[Number(pin.value)];
   if(pin.value!==""&&!selection){message(status,"Choose an available saved reference.",true);return}
   try{
     const decision=RadarNotebook.prepareDecision(p,action.value,rationale.value,criterion.value,selection?.item,selection?.slot);
     const prior=p.decision,originalState=state,wasSavable=canSave;p.decision=decision;const saved=persist();
     if(wasSavable&&!saved){
       if(state===originalState){if(prior)p.decision=prior;else delete p.decision;message(status,"Decision not saved. Prior decision retained; your unsaved draft remains here.",true)}
       return;
     }
     drawProject();message($("decision-feedback"),saved?"Decision saved locally. No monitor was created.":"Saved for this session only; export before leaving.");
   }catch(error){message(status,error.message,true)}
 });
 wrap.append(form);if(d&&p.evidence.length)wrap.append(nextReviewControl(p));return wrap;
}
function investigationGuide(p){
 const nav=el("nav",undefined,"investigation-guide");nav.setAttribute("aria-label","Investigation steps");
 const title=el("span","Next steps:","guide-label");nav.append(title);
 for(const [label,href] of [["Find 2–5 papers","../explorer/"],["Review captures","#review-captures"],...(p.evidence.length>=2?[["Compare pinned research","#compare-research"]]:[]),["Record decision","#reader-decision"],["Export project","#export-project"]]){
   const link=el("a",label);link.href=href;nav.append(link);
 }
 const hint=el("p",p.evidence.length<2?"In Explorer, set a capture cutoff and select 2–5 papers. Returning shows the exact IDs and asks before attaching to your current local question. Your question isn’t sent to Explorer.":"Review selected captured versions and the cross-paper matrix before recording a reader decision; unknown metrics remain unassessed.","sub");
 const box=el("div",undefined,"guide");box.append(nav,hint);return box;
}
function decisionHandoff(p){
 const panel=detail("Copy selected decision handoff");panel.className="handoff";
 panel.append(el("p","Choose 1–5 exact Before/After slots, then preview. Uses the same public receipt rules and only exact captured-only curated fields when available. Private titles, question, notes, rationale and experiment text are excluded. Unknowns stay explicit. Review before copying to your system clipboard; nothing is sent.","sub"));
 const list=el("div",undefined,"handoff-choices"),checks=[];
 p.evidence.forEach((entry,index)=>{for(const slot of ["before","after"]){if(!entry[slot])continue;const label=el("label",undefined,"receipt-opt-in"),check=el("input");check.type="checkbox";check.id="handoff-"+(index+1)+"-"+slot;check.checked=false;checks.push({check,attachment:index+1,slot});label.append(check,document.createTextNode(" Attachment "+(index+1)+" · "+(slot==="before"?"Before":"After")+" · "+(entry[slot].title||entry.itemId)));list.append(label)}});
 panel.append(list);
 const dirLabel=el("label",undefined,"receipt-opt-in"),dir=el("input");dir.type="checkbox";dir.id="handoff-direction";dir.checked=false;dir.disabled=!p.decision;dirLabel.append(dir,document.createTextNode(" Include saved reader action direction only (unverified)."));panel.append(dirLabel);
 const preview=el("button","Preview selected handoff");preview.type="button";preview.id="handoff-preview";preview.disabled=true;
 const text=el("textarea");text.id="handoff-text";text.rows=9;text.readOnly=true;text.hidden=true;text.setAttribute("aria-label","Read-only selected decision handoff preview");
 const copy=el("button","Copy preview");copy.type="button";copy.id="handoff-copy";copy.disabled=true;
 const status=el("p",undefined,"status-line");status.id="handoff-status";status.setAttribute("role","status");
 let current=null;
 const selected=()=>checks.filter(x=>x.check.checked).map(({attachment,slot})=>({attachment,slot}));
 function reset(){current=null;text.value="";text.hidden=true;copy.disabled=true;const n=selected().length;preview.disabled=n<1||n>5;message(status,n>5?"Choose no more than five slots.":n?"Preview the "+n+" selected slot(s) before copying.":"Choose at least one exact slot.");}
 for(const {check} of checks)check.addEventListener("change",reset);dir.addEventListener("change",reset);
 const activeProject=()=>state.projects.includes(p)&&state.active===p.id&&$("handoff-preview")===preview;
 function build(){return RadarHandoff.build(p,catalog,selected(),typeof RadarMatrixCatalog!=="undefined"?RadarMatrixCatalog:null,dir.checked===true)}
 preview.addEventListener("click",()=>{if(!activeProject())return;try{current=build().text;text.value=current;text.hidden=false;copy.disabled=false;message(status,"Review the local preview before copying. Nothing sent or fetched.");}catch(error){reset();message(status,error.message,true)}});
 copy.addEventListener("click",async()=>{if(!activeProject()||!current)return;try{if(build().text!==current||text.value!==current){reset();message(status,"Selection or reference changed. Preview again before copying.",true);return}if(typeof navigator==="undefined"||!navigator.clipboard||typeof navigator.clipboard.writeText!=="function")throw Error("Clipboard unavailable");const payload=current;await navigator.clipboard.writeText(payload);if(activeProject()&&current===payload)message(status,"Copied preview to your clipboard. Nothing sent.");}catch{if(activeProject())message(status,"Could not copy automatically. Select the preview text and copy it manually.",true)}});
 panel.append(preview,text,copy,status);reset();return panel;
}
function evidenceReceiptExport(p){
 const wrap=el("section",undefined,"receipt-export section");
 wrap.append(el("h3","Evidence receipt · no personal notes"),el("p","Download selected public-source capture metadata only. Nothing is shared or fetched. The file may still reveal which topics and capture dates you selected; review it before sharing. All free-text titles, your question, notes, claims, rationale, criterion, project ID and private links are excluded. Only bounded numeric arXiv/HN identifiers; other source identities stay unsupported. Body hashes are reported metadata, not locally rehashed.","sub"),
 el("p",catalog?"Already loaded frozen captures are matched to exact saved Before/After references. Unknown, unsupported source types or mismatches stay explicit; no fact verification.":"No corpus loaded. Export marks unavailable receipts as unknown without copying unverified imported metadata. To include matching public metadata, explicitly Load captured evidence first.","sub"));
 const label=el("label",undefined,"receipt-opt-in"),check=el("input");check.type="checkbox";check.id="receipt-decision-direction";check.checked=false;check.disabled=!p.decision;
 label.append(check,document.createTextNode(" Include saved decision direction only (Adopt / Test / Watch / Reject; not verified)."));wrap.append(label);
 const button=el("button","Export evidence receipt (no personal notes)");button.id="export-receipt";button.type="button";button.disabled=!p.evidence.length;
 const feedback=el("p",undefined,"status-line");feedback.id="receipt-feedback";feedback.setAttribute("role","status");
 button.addEventListener("click",()=>{
   if(!state.projects.includes(p)||state.active!==p.id||!p.evidence.length)return;
   try{
     const payload=JSON.stringify(RadarReceipt.build(p,catalog,check.checked===true),null,2);
     const blob=new Blob([payload],{type:"application/json"}),url=URL.createObjectURL(blob),a=el("a");
     a.href=url;a.download="radar-evidence-receipt.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
     message(feedback,"Receipt download requested locally. No data was sent or fetched; review the downloaded file before sharing.");
   }catch(error){message(feedback,"Evidence receipt unavailable: "+error.message,true)}
 });
 wrap.append(button,feedback);if(typeof RadarHandoff!=="undefined"&&p.evidence.length)wrap.append(decisionHandoff(p));return wrap;
}
function capturedChangeReview(p){
 const panel=detail("Review later captured changes · read only");panel.className="capture-review";panel.id="capture-review";panel.tabIndex=-1;
 panel.append(el("p","Compare each item's saved exact cutoff and selected After receipt with later frozen capture membership. This does not broaden the saved scope, change a note/decision, trigger reminders, or assess materiality.","sub"));
 const global=el("a","Browse all historical capture changes");global.href="../research/changes/";panel.append(global);
 if(p.decision){
   const criterion=el("p","Review changes manually against your saved Revisit when… criterion. No automatic condition matching or decision change.","claim-note");
   const link=el("a","View your reader decision");link.href="#reader-decision";criterion.append(document.createTextNode(" "),link);panel.append(criterion);
 }
 if(!catalog){panel.append(el("p","No frozen evidence loaded. Use the existing Load captured evidence action first; this review never fetches anything.","sub"));return panel}
 let dates;try{dates=RadarChangeReview.dates(catalog)}catch{panel.append(el("p","Loaded capture dates unavailable or malformed; no review inferred.","claim-note"));return panel}
 const form=el("div",undefined,"review-controls"),label=el("label","Later frozen cutoff UTC");label.htmlFor="review-later-cutoff";
 const select=el("select");select.id="review-later-cutoff";option(select,"","Choose cutoff");
 const laterDates=dates.filter(d=>p.evidence.some(e=>dates.includes(e.asOf)&&e.asOf<d));laterDates.forEach(d=>option(select,d,d));select.value="";
 if(!laterDates.length)panel.append(el("p","No later frozen date is available for any attached exact saved cutoff. All-frozen-date scopes have no historical review baseline.","sub"));
 const run=el("button","Review captured changes");run.type="button";run.id="run-capture-review";run.disabled=true;
 const output=el("div",undefined,"review-output");output.id="capture-review-output";output.setAttribute("aria-live","polite");
 select.addEventListener("change",()=>{output.replaceChildren();run.disabled=!select.value});
 function receiptLine(r){
   if(!r)return "";
   return r.capture_date+" · observed "+r.observed_at_utc+" · "+r.observation+" · reported body SHA "+(r.body_sha256||"withheld")+" · source version "+(r.source_version||"not recorded in captured locator");
 }
 const labels={no_fixed_saved_cutoff:"No fixed saved cutoff; explicitly set a historical capture scope first.",saved_cutoff_unavailable:"Saved cutoff unavailable in the frozen catalog.",target_not_later:"Selected cutoff is not later than this item's saved cutoff.",saved_after_not_selected:"No saved After reference selected.",capture_data_unavailable:"Captured data unavailable; unknown.",capture_metadata_invalid:"Malformed capture metadata; unknown.",saved_after_unavailable_or_mismatched:"Exact saved After reference unavailable or mismatched; unknown.",ambiguous_capture_membership:"Ambiguous capture membership; unknown.",not_reobserved_in_window_unknown:"Not reobserved in this window; current existence unknown.",reviewed_observed_capture_window:"Observed capture review only.",
 not_reobserved_unknown:"Not reobserved; unknown.",reported_body_hash_changed:"Reported body hash changed; materiality unassessed.",same_body_hash_compared_metadata_changed:"Same reported body hash; compared metadata changed.",same_observation_reobserved:"Same captured observation reobserved.",same_body_hash_no_compared_metadata_change:"Same reported body hash; no change in compared fields; other metadata unassessed.",body_comparison_unavailable:"Body comparison unavailable (withheld); unknown."};
 run.addEventListener("click",()=>{
   if(!state.projects.includes(p)||state.active!==p.id||!catalog)return;
   output.replaceChildren();
   try{
     const result=RadarChangeReview.review(p,catalog,select.value);
     output.append(el("p","Read-only review through "+select.value+" UTC. No saved state changed. Hashes are captured metadata, not rehashed bytes; compared metadata is title, declared source, category, locator and body status only. No materiality, deletion or live status claim.","sub"));
     for(const r of result){
       const row=el("article",undefined,"review-item");row.append(el("h4",r.item_id),el("p",(r.saved_cutoff?"Saved cutoff "+r.saved_cutoff+" UTC · ":"")+labels[r.status]));
       if(r.baseline){
         row.append(el("p","Saved After: "+receiptLine(r.baseline),"receipt"));
         if(!r.baseline_is_latest_at_saved_cutoff)row.append(el("p","Saved After is not the unambiguous last observed version at saved cutoff; this review intentionally uses your selected reference.","claim-note"));
       }
       if(r.target_reobserved===false)row.append(el("p","Not reobserved at selected target cutoff; no absence/deletion inference.","claim-note"));
       if(r.latest_observed){
         row.append(el("p","Latest observed vs saved After: "+labels[r.latest_vs_saved_after.status]),el("p",receiptLine(r.latest_observed),"receipt"));
       }
       if(r.events.length){
         const trail=detail("Observed membership and transitions · "+r.events.length+" snapshots");
         for(const event of r.events){
           trail.append(el("p",event.date+" UTC · collection "+event.collection_status+" · "+labels[event.status]+(event.compared_with_date?" Compared with "+(event.comparison_basis==="selected_saved_after"?"selected saved After on ":"prior observed review-window capture on ")+event.compared_with_date+" UTC.":"")));
           if(event.changed_fields?.length)trail.append(el("p","Changed compared fields: "+event.changed_fields.join(", "),"sub"));
           if(event.receipt)trail.append(el("p",receiptLine(event.receipt),"receipt"));
         }
         row.append(trail);
       }
       output.append(row);
     }
   }catch{output.append(el("p","Select a valid later frozen cutoff; review unavailable.","claim-note"))}
 });
 form.append(label,select,run);panel.append(form,output);return panel;
}
function drawProject(){
 if(typeof RadarMatrix!=="undefined"){RadarMatrix.prune(state.projects.map(p=>p.id));RadarMatrix.resetLater();}
 const root=$("project"),p=active();root.replaceChildren();
 if(!p){const empty=el("div",undefined,"empty");empty.append(el("h2","Start with one question."),el("p","Pin exact captured identities, compare versions, and write your own hypotheses. No corpus fetch until you choose to attach or load an item."));root.append(empty);return}
 if(p.imported)root.append(el("p","Imported local copy · saved receipt metadata is supplied by your file, not independently verified. No latest observation is selected automatically; load corpus and compare only exact matching references.","claim-note"));
 const top=el("div",undefined,"project-top"),q=el("div"),label=el("label","Investigation question");label.htmlFor="edit-question";const input=el("textarea");input.id="edit-question";input.className="question-edit";input.rows=2;input.maxLength=1000;input.value=p.question;input.addEventListener("change",()=>{if(input.value.trim()){p.question=input.value.trim();persist();drawProjects()}else input.value=p.question});q.append(label,input);
 const st=el("div"),sl=el("label","Status");sl.htmlFor="project-status";const status=el("select");status.id="project-status";RadarNotebook.STATUS.forEach(s=>option(status,s,s[0].toUpperCase()+s.slice(1)));status.value=p.status;
 status.addEventListener("change",()=>{p.status=status.value;persist();drawProjects()});st.append(sl,status);top.append(q,st);root.append(top);root.append(investigationGuide(p));
 const notes=detail("Project note");notes.append(field("What matters to this investigation?",p.notes,"project-note",v=>p.notes=v,3));root.append(notes);root.append(decisionSection(p));
 const evidence=el("section",undefined,"section");evidence.id="review-captures";evidence.tabIndex=-1;evidence.append(el("h3","Pin captured evidence"),el("p","Paste an exact captured item ID or an Explorer item link. Links carry identity only, not date filters. Empty capture cutoff uses all frozen dates; set a date for historical investigations. Nothing is fetched from the pasted URL.","sub"));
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
   select.value=selectedItem;select.addEventListener("change",()=>{selectedItem=select.value;drawProject();$("pinned-item")?.focus({preventScroll:true})});const open=el("a","Open in Explorer");open.href=explorer(entry.itemId);const remove=el("button","Remove evidence","danger");remove.type="button";remove.addEventListener("click",()=>removeConfirmed(()=>RadarNotebook.removeEvidence(p,entry.itemId),"Remove this pinned item and its notes/claim draft from the investigation? A referencing decision pin will be unlinked; its criterion stays."));
   bar.append(label,select,open,remove);evidence.append(bar,comparison(entry,p.imported===true,p));
   const detailPanel=detail("Your evidence notes (not verified)");detailPanel.append(field("Condition or setup",entry.conditions,"conditions",v=>entry.conditions=v),field("Your observation / uncertainty",entry.notes,"evidence-note",v=>entry.notes=v,4));evidence.append(detailPanel);
   const claim=detail("Your structured claim draft (optional)");claim.append(el("p","Your note, not verified. The selected evidence reference below does not establish semantic support.","claim-note"));
   claim.append(el("p","Evidence: "+entry.itemId+" · capture scope "+(entry.asOf?"through "+entry.asOf+" UTC":"all frozen captures")+" · after observation "+(entry.after?.id||"not selected"),"receipt"));
   const cl=el("a","Open captured evidence identity");cl.href=explorer(entry.itemId);claim.append(cl);
   const grid=el("div",undefined,"field-grid");RadarNotebook.CLAIM.forEach(key=>grid.append(field(claimLabels[key],entry.claim[key],"claim-"+key,v=>entry.claim[key]=v)));claim.append(grid);evidence.append(claim);
 }else evidence.append(el("p","No evidence pinned yet. Browse Explorer to choose an item, then attach its exact ID here.","sub"));
 root.append(evidence);if(typeof RadarChangeReview!=="undefined"&&p.evidence.length)root.append(capturedChangeReview(p));
 if(typeof RadarMatrix!=="undefined"&&typeof RadarMatrixCatalog!=="undefined"){
   const resolved=!p.imported||catalog&&p.evidence.every(e=>{try{if(!RadarNotebook.scopeAvailable(catalog,e.asOf))return false;const rows=RadarNotebook.history(catalog,e.itemId,e.asOf);return [e.before,e.after].every(r=>!r||rows.some(row=>RadarNotebook.matchesRef(row,r)))}catch{return false}});
   if(resolved){const matrix=RadarMatrix.view(p,RadarMatrixCatalog);matrix.id="compare-research";matrix.tabIndex=-1;root.append(matrix)}else{const unavailable=el("p","Comparison matrix unavailable for imported references until exact saved receipts have been matched against loaded captured evidence.","sub");unavailable.id="compare-research";unavailable.tabIndex=-1;root.append(unavailable)}
 }
 const exp=detail("Proposed experiment (not executed)");exp.append(el("p","Record the next test and stopping condition. Nothing here executes a model, purchases compute, or verifies your claim.","claim-note"));
 const expGrid=el("div",undefined,"field-grid");RadarNotebook.EXPERIMENT.forEach(key=>expGrid.append(field(experimentLabels[key],p.experiment[key],"exp-"+key,v=>p.experiment[key]=v)));exp.append(expGrid);root.append(exp);
 const actions=el("div",undefined,"actions");actions.id="export-project";actions.tabIndex=-1;
 for(const [format,label] of [["md","Export Markdown"],["json","Export JSON"]]){const b=el("button",label);b.type="button";b.addEventListener("click",()=>downloads(p,format));actions.append(b)}
 const deleteProject=el("button","Delete project","danger");deleteProject.type="button";deleteProject.addEventListener("click",()=>removeConfirmed(()=>RadarNotebook.removeProject(state,p.id),"Delete this investigation and all its pinned evidence, claims, decisions, notes and proposed experiments?"));actions.append(deleteProject);root.append(actions);if(typeof RadarReceipt!=="undefined")root.append(evidenceReceiptExport(p));
}
$("create").addEventListener("submit",event=>{event.preventDefault();try{
 const id=typeof crypto.randomUUID==="function"?crypto.randomUUID():"project-"+Date.now()+"-"+state.projects.length;
 RadarNotebook.create(state,$("question").value,id);if(pendingBatch){batchTarget=id;batchIssues=[];batchError=""}selectedItem=null;$("question").value="";persist();drawProjects();drawProject();focusSelectedProject(id);
}catch(error){storageLine(error.message)}});
async function importCopy(){
 const button=$("import-copy"),input=$("import-file"),feedback=$("import-status"),file=input.files?.[0];
 if(!file){message(feedback,"Choose one exported JSON file.",true);return}
 if(file.size>16000000){message(feedback,"Choose a Notebook JSON export under 16 MB.",true);return}
 const generation=++importGeneration;button.disabled=true;
 try{
   const raw=await file.text();if(generation!==importGeneration)return;
   const imported=RadarNotebook.parseImport(raw);
   if(!confirm("Import a new copy of “"+imported.question+"” with "+imported.evidence.length+" saved item reference(s)? Existing projects remain unchanged. Notes and saved receipt metadata are unverified. Nothing is fetched.")){message(feedback,"Import canceled. No project added.");return}
   let id=typeof crypto.randomUUID==="function"?crypto.randomUUID():"import-"+Date.now();
   if(id===imported.id||state.projects.some(p=>p.id===id)){const base=id;let i=1;while(id===imported.id||state.projects.some(p=>p.id===id))id=base+"-"+(i++);}
   const old=state,next=RadarNotebook.prepareImport(state,raw,id),wasSavable=canSave;state=next;
   const saved=persist();
   if(wasSavable&&!saved){if(state===next){state=old;message(feedback,"Import not saved. Prior investigations retained; no copy added.",true);drawProjects();drawProject()}return}
   selectedItem=null;input.value="";drawProjects();drawProject();
   message(feedback,"Imported as new copy. "+(saved?"Saved in this browser profile and site only.":"Session only; export before leaving."));
 }catch(error){if(generation===importGeneration)message(feedback,error.message,true)}
 finally{if(generation===importGeneration)button.disabled=false}
}
$("import-copy")?.addEventListener("click",importCopy);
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
storageLine();drawProjects();drawProject();updateProjectManager(true);
