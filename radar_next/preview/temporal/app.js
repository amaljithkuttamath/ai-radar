"use strict";
const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n;};
const fmt=n=>Number(n).toLocaleString("en-US");
const labels={first_seen_in_window:"First seen in selected window",reobserved_contiguous:"Observed again",rediscovered_after_gap:"Reappeared after observation gap",not_observed_partial_collection:"Not observed in partial collection",not_observed_collection_reported_ok:"Not observed; collection reported OK"};
const style=t=>!t?"before":t.body_change==="captured_body_changed"?"changed":t.state==="first_seen_in_window"?"first":t.state==="rediscovered_after_gap"?"rediscovered":t.state==="reobserved_contiguous"?"seen":"missing";
const short=s=>new Date(s.completed_at).toLocaleDateString("en-US",{month:"short",day:"numeric",timeZone:"UTC"});
function draw(data){
 const c=data.counts;for(const [id,key] of Object.entries({memberships:"memberships",distinct:"distinct_item_ids",repeated:"repeated_item_ids",changed:"captured_body_changed_item_ids"}))document.getElementById(id).textContent=fmt(c[key]);
 const snaps=document.getElementById("snapshots"),max=Math.max(...data.snapshots.map(s=>s.observation_count));
 for(const s of data.snapshots){const col=el("div","snapshot"),area=el("div","bararea"),bar=el("i","bar");bar.style.height=(100*s.observation_count/max)+"%";bar.setAttribute("aria-hidden","true");area.append(bar);col.append(area,el("strong","",fmt(s.observation_count)),el("small","",short(s)),el("small","","partial"));snaps.append(col);}
 const trails=document.getElementById("trails"),head=el("div","trail"),dates=el("div","cells");head.append(el("span","","Research item"));for(const s of data.snapshots)dates.append(el("span","datecell",short(s)));head.append(dates);trails.append(head);
 const exampleMap=new Map;for(const [group,examples] of Object.entries(data.examples))for(const entry of examples)if(!exampleMap.has(entry.entity_id))exampleMap.set(entry.entity_id,{entry,group});
 const buttons=[];
 function show(entry,button){
  buttons.forEach(b=>b.setAttribute("aria-pressed",String(b===button)));
  const box=document.getElementById("inspect");box.replaceChildren(el("h3","",entry.title_last_seen),el("p","",entry.entity_id),el("p","",fmt(entry.seen_count)+" captured snapshots · "+fmt(entry.body_changed_count)+" text changes · "+fmt(entry.rediscovered_count)+" reappearances"));
  const list=el("ul");for(const s of data.snapshots){const t=entry.timeline.find(v=>v.snapshot_id===s.snapshot_id);list.append(el("li","",short(s)+": "+(!t?"Before first capture; unknown":labels[t.state]+(t.body_change==="captured_body_changed"?" · captured body hash changed":"")+(t.body_sha256?" · body "+t.body_sha256.slice(0,12):""))));} box.append(list);
  try{const url=new URL(entry.url_last_seen);if(["https:","http:"].includes(url.protocol)){const link=el("a","","Captured source link (live availability unverified)");link.href=url.href;link.target="_blank";link.rel="noopener noreferrer";box.append(link);}}catch{}
 }
 for(const {entry,group} of exampleMap.values()){
  const row=el("div","trail"),button=el("button","",entry.title_last_seen);button.type="button";button.setAttribute("aria-pressed","false");button.append(el("small","",group.replaceAll("_"," ")));buttons.push(button);button.addEventListener("click",()=>show(entry,button));const cs=el("div","cells");
  for(const s of data.snapshots){const t=entry.timeline.find(v=>v.snapshot_id===s.snapshot_id),kind=style(t),cell=el("div","cell "+kind),point=el("span","point "+kind);point.setAttribute("role","img");point.setAttribute("aria-label",short(s)+": "+(!t?"Before first capture":labels[t.state]+(kind==="changed"?", captured text changed":"")));point.title=point.getAttribute("aria-label");cell.append(point);cs.append(cell);}row.append(button,cs);trails.append(row);
 }
 if(buttons.length)buttons[0].click();
}
fetch("summary.json").then(r=>{if(!r.ok)throw Error("Snapshot export unavailable");return r.json();}).then(draw).catch(()=>{document.getElementById("inspect").textContent="Could not load the frozen snapshot export.";});
