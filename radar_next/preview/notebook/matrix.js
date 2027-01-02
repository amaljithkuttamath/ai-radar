"use strict";
/* Read-only side-by-side study facts. Never normalize unlike metrics,
 * rank papers, synthesize answers, or mark user notes verified. */
const RadarMatrix=(()=>{
 const ROWS=[["task","Task / domain"],["actor","Actor / harness"],["metric","Metric / unit"],["denominator","Benchmark denominator"],["baseline","Comparator / baseline"],["conditions","Conditions"],["adverse","Adverse / null finding"],["uncertainty","Uncertainty / unknown"]];
 const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
 const choices=new Map();
 function prune(projectIds){for(const id of choices.keys())if(!projectIds.includes(id))choices.delete(id);}
 function clear(){choices.clear();}
 function resetLater(){for(const saved of choices.values())saved.later=false;}
 function matchEntry(entry,catalog,includeLater){
   const candidate=own(catalog.items,entry.itemId)?catalog.items[entry.itemId]:null;
   const refs=[["Before",entry.before],["After",entry.after]];
   let matches=[];
   if(candidate&&(!entry.asOf||candidate.capture_date<=entry.asOf)){
      matches=refs.filter(([,r])=>r?.id===candidate.observation&&r?.bodySha===candidate.body_sha).map(([label])=>label);
   }
   // When later context is off, an unmatched/out-of-scope catalog entry
   // must not reveal its title, existence, body-equivalence or other flags.
   const item=candidate&&(matches.length||includeLater)?candidate:null;
   const title=item?.name||entry.after?.title||entry.before?.title||entry.itemId;
   const sameBody=Boolean(matches.length&&refs.some(([,r])=>r?.id!==candidate.observation&&r?.bodySha===candidate.body_sha));
   return {item,matches,title,sameBody};
 }
 function columns(project,ids,includeLater,catalog){
  if(catalog?.schema_version!==1||catalog.mode!=="curated_comparison_not_semantic_review"||catalog.publication_eligible!==false)throw Error("Unrecognized comparison catalog.");
  const unique=[...new Set(ids)];
  if(unique.length<2||unique.length>5)throw Error("Choose 2–5 distinct attached identities.");
  return unique.map(id=>{
   const entry=project.evidence.find(e=>e.itemId===id);if(!entry)throw Error("Matrix compares attached evidence only.");
   const {item,matches,title,sameBody}=matchEntry(entry,catalog,includeLater);
   const fields={};
   for(const [key] of ROWS)fields[key]=item?item.fields[key].filter(f=>f.basis==="captured"&&matches.length||f.basis==="post_replay"&&includeLater):[];
   return {id,entry,item,matches,title,sameBody,fields,unknown:matches.length?null:"No structured captured-row receipt for the selected observation and cutoff; unassessed."};
  });
 }
 function view(project,catalog){
   const node=(tag,text,cls)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x;};
   const details=node("details",undefined,"evidence-matrix");details.append(node("summary","Compare pinned research (2–5 studies)"));
   if(project.evidence.length<2){details.append(node("p","Pin at least two distinct captured item identities to compare evidence.","sub"));return details}
   details.open=true;
   const saved=choices.get(project.id)||{ids:project.evidence.slice(0,2).map(e=>e.itemId),later:false};
   saved.ids=saved.ids.filter(id=>project.evidence.some(e=>e.itemId===id)).slice(0,5);choices.set(project.id,saved);
   details.append(node("p","Compare measured outcomes with their scope and counterevidence. Different tasks, actors, outcomes, denominators and units are incompatible for direct ranking; no common score or numeric normalization.","claim-note"));
   const form=node("fieldset",undefined,"matrix-picker"),legend=node("legend","Choose 2–5 pinned items");form.append(legend);
   const laterLabel=node("label",undefined,"matrix-later"),later=node("input");later.type="checkbox";later.checked=saved.later;laterLabel.append(later,document.createTextNode(" Include Jan 2 later source-reading context (outside frozen capture window)"));
   const result=node("div",undefined,"matrix-output");result.setAttribute("aria-live","polite");
   function safeSource(url,label){
     try{const u=new URL(url);if(u.protocol!=="https:"||u.username||u.password)return null;const a=node("a",label);a.href=u.href;a.target="_blank";a.rel="noopener noreferrer";return a}catch{return null}
   }
   function render(){
     form.replaceChildren(legend);
     for(const e of project.evidence){
       const label=node("label"),input=node("input");input.type="checkbox";input.checked=saved.ids.includes(e.itemId);input.disabled=!input.checked&&saved.ids.length>=5;
       label.append(input,document.createTextNode(" "+(matchEntry(e,catalog,saved.later).title)));
       input.addEventListener("change",()=>{if(input.checked){if(saved.ids.length<5)saved.ids.push(e.itemId)}else saved.ids=saved.ids.filter(id=>id!==e.itemId);render();const replacement=[...form.querySelectorAll("input")].find(x=>x.dataset.item===e.itemId);replacement?.focus({preventScroll:true})});
       input.dataset.item=e.itemId;form.append(label);
     }
     result.replaceChildren();
     if(saved.ids.length<2){result.append(node("p","Choose at least two pinned items; unknown studies stay visible without invented values.","sub"));return}
     const cols=columns(project,saved.ids,saved.later,catalog);
     const scroll=node("div",undefined,"matrix-scroll");scroll.tabIndex=0;scroll.setAttribute("aria-label","Scrollable evidence comparison");
     const table=node("table",undefined,"matrix-table"),caption=node("caption","Structured source comparison — capture receipts and optional later reading. Author-reported, not independently replicated.");table.append(caption);
     const thead=node("thead"),head=node("tr"),corner=node("th","Evidence dimension");corner.scope="col";head.append(corner);
     cols.forEach(col=>{
       const th=node("th");th.scope="col";th.append(node("strong",col.title));
       const source=node("a","Open captured identity");source.href="../explorer/?id="+encodeURIComponent(col.id);const sourceLine=node("p",undefined,"matrix-small");sourceLine.append(source);th.append(sourceLine);
       th.append(node("p","Selected cutoff: "+(col.entry.asOf?"through "+col.entry.asOf+" UTC":"all frozen dates"),"matrix-small"));
       for(const [label,r] of [["Before",col.entry.before],["After",col.entry.after]])th.append(node("p",label+": "+(r?r.date+" · "+r.id:"not selected"),"matrix-small"));
       if(col.matches.length)th.append(node("p","Captured receipt tied to "+col.matches.join(" and ")+" · "+col.item.capture_date,"matrix-match"));
       else th.append(node("p",col.unknown,"matrix-unknown"));
       if(saved.later&&col.item)th.append(node("p","Jan 2 later reading · outside historical capture scope; selected version may differ.","matrix-later-badge"));
       head.append(th);
     });thead.append(head);table.append(thead);
     const tbody=node("tbody");
     for(const [key,label] of ROWS){
       const tr=node("tr"),th=node("th",label);th.scope="row";tr.append(th);
       cols.forEach(col=>{
         const td=node("td"),facts=col.fields[key];
         if(!facts.length)td.append(node("p","— Not established in selected evidence","matrix-unknown"));
         for(const f of facts){
           const group=node("div",undefined,"matrix-fact");group.append(node("span",f.basis==="captured"?"Captured receipt":"Jan 2 later reading",f.basis==="captured"?"matrix-match":"matrix-later-badge"),node("p",f.text));
           const proof=node("details",undefined,"matrix-proof");proof.append(node("summary",f.basis==="captured"?"Receipt / source":"Later audit source"));
           if(f.basis==="captured"){
             for(const k of f.refs){
               const r=col.item.receipts[k];if(!r)continue;
               const a=safeSource(r.version_url,"Captured paper reference");if(a)proof.append(a);
               proof.append(node("p",r.value+" · offsets "+r.start+"–"+r.end+"\n"+r.receipt_id+"\nSpan SHA-256: "+r.span_sha256+"\nVersion reference: "+r.version_basis+(r.version_at?" · "+r.version_at:" · version date not established"),"receipt"));
             }
           }else{
             const a=safeSource(f.url,f.location);if(a)proof.append(a);
             proof.append(node("p","Later targeted source check "+f.observed_date+" · "+f.audit+(f.anchor?" · source anchor: "+f.anchor:"")+". Not a frozen capture or independent replication.","receipt"));
           }
           group.append(proof);td.append(group);
         }tr.append(td);
       });tbody.append(tr);
     }table.append(tbody);scroll.append(table);result.append(scroll);
   }
   later.addEventListener("change",()=>{saved.later=later.checked;render()});
   details.append(form,laterLabel,node("p","Later source reading was performed Jan 2, not part of Dec 29/30 captured material. It is off by default; enabling adds context, not historical proof or a verified claim.","sub"),result);
   render();return details;
 }
 return {ROWS,columns,view,matchEntry,prune,clear,resetLater};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=RadarMatrix;
