"use strict";
const $=id=>document.getElementById(id), el=(tag,text,cls)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x;};
const SVG="http://www.w3.org/2000/svg";
const svg=(tag,attrs={})=>{const x=document.createElementNS(SVG,tag);for(const [k,v] of Object.entries(attrs))x.setAttribute(k,String(v));return x;};
const kindLabels={paper_abstract:"Paper abstract · author-reported",hf_model_metadata:"HF model metadata · not paper evidence",hf_dataset_metadata:"HF dataset metadata · not paper evidence",repository_description:"Repository description · source class unassessed",captured_source_text:"Captured source text · unassessed"};
const flags={sparse_component_possible_lexical_chaining:"Sparse links can chain dissimilar items.",hf_topic_metadata_not_paper_abstract:"HF topic metadata is not a paper abstract.",mixed_document_types_not_equivalent_evidence:"Mixed document types are not equivalent evidence."};
const excludedLabels={community_engagement_body_not_substantive_evidence:"Community engagement counts, no substantive source text",empty_or_missing_clean_body:"Empty or missing cleaned text",insufficient_clean_body_terms:"Insufficient cleaned body terms",no_topical_text_after_hf_administrative_cleanup:"No topical text after metadata cleanup"};
const link=id=>"../explorer/?id="+encodeURIComponent(id);
const name=c=>c.title_terms.slice(0,4).map(t=>t.term).join(" · ")||"Unlabeled shared terms";
let data, chosen=null, page=0, matches=[], threshold=.25;
const PAGE=8;
function opt(select,value,label){const item=el("option",label);item.value=value;select.append(item)}
function sourceLabel(c){return Object.entries(c.source_counts).map(([s,n])=>s+" "+n).join(" · ")}
function sourceKind(n){return n.document_kind==="paper_abstract"?"paper":n.document_kind.startsWith("hf_")?"hf":n.document_kind==="repository_description"?"repository":"other"}
function choose(id,focus=false){
 chosen=id;drawList();drawSelected();
 if(focus&&matchMedia("(max-width:780px)").matches){$("selected").focus({preventScroll:true});$("selected").scrollIntoView({block:"start"});}
}
function drawList(){
 $("cluster-list").replaceChildren();$("cluster-select").replaceChildren();
 matches.forEach(c=>opt($("cluster-select"),c.id,name(c)+" ("+c.size+")"));$("cluster-select").value=chosen||"";
 matches.slice(page*PAGE,(page+1)*PAGE).forEach(c=>{
  const b=el("button",name(c),"cluster");b.type="button";b.setAttribute("aria-pressed",String(c.id===chosen));b.setAttribute("aria-controls","selected");
  b.append(el("small",c.size+" members · "+c.edge_count+" default lexical links"));
  b.addEventListener("click",()=>choose(c.id,true));$("cluster-list").append(b);
 });
 $("cluster-count").textContent=matches.length+" / "+data.clusters.length+" matched · default 0.25";
 $("prev").disabled=page===0;$("next").disabled=(page+1)*PAGE>=matches.length;
 $("page").textContent=matches.length?(page*PAGE+1)+"–"+Math.min(matches.length,(page+1)*PAGE):"0";
}
function refresh(){
 matches=RadarThemes.filter(data,$("cluster-search").value,$("source").value,$("size").value);page=0;
 if(!matches.some(c=>c.id===chosen))chosen=matches[0]?.id||null;
 drawList();drawSelected();
}
function graphView(view){
 const graph=svg("svg",{viewBox:"0 0 700 520",class:"theme-graph",role:"group","aria-label":"Selected exploratory lexical links. Numbered nodes open captured items in Explorer."});
 const title=svg("title");title.textContent="Numbered captured items in selected default community";graph.append(title);
 const pos=RadarThemes.layout(view);
 view.edges.forEach(e=>{
   const a=pos.get(e.source),b=pos.get(e.target);
   const line=svg("line",{x1:a.x,y1:a.y,x2:b.x,y2:b.y,class:e.default_community_edge?"edge":"explore-edge"});
   const title=svg("title");title.textContent="Lexical cosine "+e.cosine+" · shared terms: "+e.shared_terms.join(", ")+(e.default_community_edge?"":" · lower-threshold exploratory link");line.append(title);graph.append(line);
 });
 view.nodes.forEach(n=>{
   const p=pos.get(n.id),a=svg("a",{href:link(n.id),class:"graph-node","aria-label":"Open "+p.number+": "+n.title+" in Explorer",tabindex:0});
   const t=svg("title");t.textContent=n.title+" · "+n.source+" · "+n.id;
   const circle=svg("circle",{cx:p.x,cy:p.y,r:14,class:"node-"+sourceKind(n)});
   const label=svg("text",{x:p.x,y:p.y});label.textContent=p.number;
   a.append(t,circle,label);graph.append(a);
 });
 return graph;
}
function drawSelected(){
 const box=$("community");box.replaceChildren();
 const view=RadarThemes.selected(data,chosen,threshold);
 if(!view){$("selection-status").textContent="No matching default community. All captured items remain searchable in Explorer.";return}
 const c=view.community;
 $("selection-status").textContent="SELECTED DEFAULT COMMUNITY · "+c.size+" MEMBERS";
 const h=el("h2",name(c),"section-title");box.append(h,el("p","Most frequent title terms, not a semantic topic label. Captured "+c.first_seen_snapshot_at.slice(0,10)+" → "+c.last_seen_snapshot_at.slice(0,10)+" UTC.","sub"),el("p",sourceLabel(c),"sub"));
 const warning=(c.review_flags||[]).map(f=>flags[f]||f.replaceAll("_"," ")).join(" ");
 box.append(el("p","Semantic coherence unassessed. "+warning,"risk"));
 const controls=el("div",undefined,"graph-controls"),label=el("label","Edge display within this fixed community: ");
 const select=el("select");select.id="threshold";select.setAttribute("aria-label","Edge display threshold");
 data.g.threshold_sensitivity.forEach(s=>opt(select,String(s.threshold),s.threshold.toFixed(2)+(s.threshold===data.g.parameters.threshold?" · default":"")));
 select.value=String(threshold);select.addEventListener("change",()=>{threshold=Number(select.value);drawSelected();$("threshold").focus();});
 label.append(select);controls.append(label,el("p",view.edges.length+" visible links · "+c.size+" fixed nodes"));box.append(controls);
 box.append(el("p","Changing the edge display never adds outside nodes or redefines default membership. Dashed lower-threshold links are exploratory.","sub"),graphView(view));
 const legend=el("div",undefined,"legend");
 for(const [cls,text] of [["paper","Paper abstract"],["hf","HF metadata"],["repo","Repository description"],["other","Captured source text"]]){const item=el("span"),dot=el("i",undefined,cls);item.append(dot,document.createTextNode(text));legend.append(item)}
 box.append(legend,el("p","Node numbers match the member list. Each node opens its exact captured item in Explorer. Equal node sizes; layout has no ranking meaning.","sub"));
 const title=el("h3","Read the "+c.size+" captured items","member-title"), list=el("ol",undefined,"member-list");
 view.nodes.forEach(n=>{
   const item=el("li"),a=el("a",n.title);a.href=link(n.id);
   item.append(a,el("small",n.source+" · "+n.capture_date+" · "+(kindLabels[n.document_kind]||n.document_kind)),el("small",n.id));
   list.append(item);
 });
 box.append(title,list);
}
function buildLimits(){
 const g=data.g,n=g.counts;
 $("scope").textContent=n.connected_nodes+" connected items in "+n.communities_size_ge_2+" default communities · "+n.isolated_nodes+" admitted isolates · "+n.excluded_nodes+" excluded · "+g.snapshots.filter(s=>s.manifest_status==="degraded"||s.manifest_status==="failed").length+" partial captures · external coverage unassessed";
 const reasons=el("ul");Object.entries(g.excluded_node_reason_counts).forEach(([r,c])=>reasons.append(el("li",c+" · "+(excludedLabels[r]||r.replaceAll("_"," ")))));
 $("excluded").replaceChildren(el("p",n.distinct_exact_ids.toLocaleString()+" exact captured identities. "+n.isolated_nodes.toLocaleString()+" have no default links and "+n.excluded_nodes+" were excluded from lexical graph construction. They remain in Explorer; absence from a theme is not low quality."),reasons);
 const table=el("table"),head=el("thead"),row=el("tr");
 ["Threshold","Edges","Connected","Isolates","Groups","Largest"].forEach(h=>{const cell=el("th",h);cell.scope="col";row.append(cell)});head.append(row);table.append(head);
 const body=el("tbody");
 g.threshold_sensitivity.forEach(s=>{const tr=el("tr",undefined,s.threshold===g.parameters.threshold?"default-row":"");[s.threshold.toFixed(2),s.edges,s.connected_nodes,s.isolated_nodes,s.communities_size_ge_2,s.largest_community].forEach(v=>tr.append(el("td",String(v))));body.append(tr)});
 table.append(body);const scroll=el("div",undefined,"table-scroll");scroll.append(table);
 $("sensitivity").replaceChildren(el("p","These counts sweep the global cleaned lexical graph at several thresholds. Lower thresholds produce giant components (not automatically more useful). The view above stays within at most 29 default-community nodes."),scroll);
 const health=el("ul");g.snapshots.forEach(s=>s.reported_source_issues.forEach(issue=>health.append(el("li",s.completed_at.slice(0,10)+" · "+issue.source+": "+issue.status))));
 const sources=el("table"),sh=el("thead"),sr=el("tr");["Captured feed","IDs","Admitted","Excluded","Connected"].forEach(label=>{const th=el("th",label);th.scope="col";sr.append(th)});sh.append(sr);sources.append(sh);const sb=el("tbody");
 Object.entries(g.source_coverage).forEach(([source,c])=>{const tr=el("tr");[source,c.distinct_latest_ids,c.admitted_nodes,c.excluded_nodes,c.connected_nodes].forEach(v=>tr.append(el("td",String(v))));sb.append(tr)});sources.append(sb);const sw=el("div",undefined,"table-scroll");sw.append(sources);
 $("coverage").replaceChildren(el("p","Title-weighted sparse TF–IDF cosine, mutual k-nearest neighbors (k="+g.parameters.k+"), at least "+g.parameters.minimum_shared_terms+" shared terms. Connected components use threshold "+g.parameters.threshold+". HF administrative tag scaffolding was removed; no semantic or citation judgment."),el("p","Reported collection issues:"),health,sw);
 $("digest").textContent="Graph compact SHA-256: "+g.compact_sha256+" · exact title map SHA-256: "+data.t.title_map_sha256;
}
async function main(){
 const [r,t]=await Promise.all([fetch("theme_graph.json"),fetch("title_map.json")]);
 if(!r.ok||!t.ok)throw Error("Frozen graph unavailable");
 data=RadarThemes.prepare(await r.json(),await t.json());threshold=data.g.parameters.threshold;
 Object.keys(data.g.source_coverage).sort().forEach(s=>opt($("source"),s,s));
 $("cluster-search").addEventListener("input",refresh);
 $("source").addEventListener("change",refresh);$("size").addEventListener("change",refresh);
 $("cluster-select").addEventListener("change",()=>choose($("cluster-select").value,false));
 $("prev").addEventListener("click",()=>{if(page>0){page--;drawList()}});
 $("next").addEventListener("click",()=>{if((page+1)*PAGE<matches.length){page++;drawList()}});
 buildLimits();refresh();
}
main().catch(()=>{$("scope").textContent="Frozen theme graph could not be loaded or verified. No theme results available.";});
