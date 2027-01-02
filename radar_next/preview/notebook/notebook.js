"use strict";
/* Browser-local project/evidence state and exact captured-text comparison.
 * No model, backend, network fetch, or verification of the user's claims. */
const RadarNotebook=(()=>{
 const STATUS=["open","watch","test","closed"];
 const CLAIM=["predicate","scope","unit","denominator","comparator","negative","unknown"];
 const EXPERIMENT=["baseline","acceptance","stop","budget"];
 const own=(obj,key)=>Object.prototype.hasOwnProperty.call(obj,key);
 const text=(value,max=8000)=>typeof value==="string"?value.slice(0,max):"";
 const fields=(value,names)=>Object.fromEntries(names.map(n=>[n,text(value?.[n])]));
 const cleanRef=r=>r&&typeof r.id==="string"?{id:text(r.id,200),date:text(r.date,30),title:text(r.title,600),source:text(r.source,100),bodySha:text(r.bodySha,100)}:null;
 function itemId(input){
   const value=text(input,700).trim();
   if(!value||/[\x00-\x1f]/.test(value))throw Error("Enter an exact captured item ID or Explorer item link.");
   let id=value;
   // Read only an ID parameter. Never fetch, navigate or store the pasted URL.
   if(/^https?:\/\//i.test(value)||value.startsWith("/")||/^(?:\.\.?\/)?explorer\//.test(value)){
     let u;try{u=new URL(value,"https://notebook.invalid")}catch{throw Error("Invalid Explorer item link.")}
     if(!/\/explorer\/?$/.test(u.pathname)||!["https:","http:"].includes(u.protocol)||u.username||u.password)throw Error("Use an exact Explorer item link with an id parameter.");
     id=u.searchParams.get("id")||"";
   }
   if(/^(?:javascript|data|file|mailto):/i.test(id)||!/^[a-z][a-z0-9_-]*:[^\s]{1,600}$/i.test(id))throw Error("Use an exact captured ID like arxiv:2612.47147.");
   return id;
 }
 function cutoff(value){
   if(value===undefined||value===null||value==="")return "";
   if(typeof value!=="string"||!/^\d{4}-\d{2}-\d{2}$/.test(value))throw Error("Use a UTC capture cutoff date (YYYY-MM-DD).");
   const d=new Date(value+"T00:00:00Z");if(!Number.isFinite(d.valueOf())||d.toISOString().slice(0,10)!==value)throw Error("Invalid capture cutoff date.");
   return value;
 }
 function cleanEntry(entry){
   const id=itemId(entry.itemId);
   const asOf=cutoff(entry.asOf);
   function scoped(ref){
     const clean=cleanRef(ref);
     if(!clean||!asOf)return clean;
     try{return clean.date.split(", ").every(date=>cutoff(date)&&date<=asOf)?clean:null}catch{return null}
   }
   return {itemId:id,asOf,before:scoped(entry.before),after:scoped(entry.after),
           conditions:text(entry.conditions),notes:text(entry.notes),claim:fields(entry.claim,CLAIM)};
 }
 function cleanProject(project){
   if(!project||!text(project.id,100)||!text(project.question,1000).trim())throw Error("Notebook project needs an ID and question.");
   const evidence=[],seen=new Set();
   for(const entry of (Array.isArray(project.evidence)?project.evidence:[]).slice(0,100)){
     const e=cleanEntry(entry);if(seen.has(e.itemId))continue;seen.add(e.itemId);evidence.push(e);
   }
   return {id:text(project.id,100),question:text(project.question,1000).trim(),status:STATUS.includes(project.status)?project.status:"open",
           notes:text(project.notes),experiment:fields(project.experiment,EXPERIMENT),evidence};
 }
 function load(raw){
   if(!raw)return {schema_version:1,projects:[],active:null};
   const value=typeof raw==="string"?JSON.parse(raw):raw;if(value.schema_version!==1||!Array.isArray(value.projects))throw Error("Unknown notebook format.");
   const projects=value.projects.slice(0,100).map(cleanProject);
   if(new Set(projects.map(p=>p.id)).size!==projects.length)throw Error("Duplicate project identity.");
   return {schema_version:1,projects,active:projects.some(p=>p.id===value.active)?value.active:projects[0]?.id||null};
 }
 function create(state,question,id){
   if(state.projects.length>=100)throw Error("Notebook project limit reached; export before creating more.");
   if(state.projects.some(p=>p.id===id))throw Error("Duplicate project ID.");
   const p=cleanProject({id,question,status:"open"});
   state.projects.push(p);state.active=id;return p;
 }
 function history(catalog,input,asOf=""){
   const id=itemId(input), limit=cutoff(asOf);
   if(catalog?.schema_version!==1||catalog.mode!=="private_frozen_full_corpus_search"||catalog.external_coverage!=="unassessed")throw Error("Unknown captured corpus format.");
   if(!own(catalog.entities,id))return [];
   const rows=catalog.entities[id].map(ref=>{
     const v=catalog.versions[ref];
     if(!v||v.item_id!==id||!Array.isArray(v.captures)||!v.captures.length||v.captures.some(i=>!catalog.snapshots[i]))throw Error("Invalid exact observation reference.");
     const dates=v.captures.map(i=>catalog.snapshots[i].date).filter(date=>!limit||date<=limit).sort();
     if(!dates.length)return null;
     if(v.body_status==="captured"&&!own(catalog.bodies,v.body_sha))throw Error("Captured body missing.");
     return {id:v.id,itemId:id,title:v.title,source:v.source,date:dates.join(", "),observedAt:v.observed_at,bodySha:v.body_sha,
       bodyStatus:v.body_status,body:v.body_status==="captured"?catalog.bodies[v.body_sha]:null,url:v.url,kind:v.kind,captureDates:dates};
   });
   return rows.filter(Boolean).sort((a,b)=>a.observedAt.localeCompare(b.observedAt)||a.id.localeCompare(b.id));
 }
 function addEvidence(project,catalog,input,asOf=""){
   const id=itemId(input),limit=cutoff(asOf);
   const existing=project.evidence.find(e=>e.itemId===id);
   if(existing){
     if(existing.asOf!==limit)throw Error("This exact item is already pinned with "+(existing.asOf?"cutoff "+existing.asOf+" UTC":"all frozen dates")+". Change its Capture scope selector explicitly; no scope was changed.");
     return existing;
   }
   const rows=history(catalog,id,limit);if(!rows.length)throw Error("No captured observation for this exact ID through the selected cutoff. Missing capture does not establish absence.");
   if(project.evidence.length>=100)throw Error("Evidence limit reached for this project.");
   const e=cleanEntry({itemId:id,asOf:limit,before:rows[0],after:rows[rows.length-1]});project.evidence.push(e);return e;
 }
 function setScope(entry,catalog,date){
   const limit=cutoff(date),rows=history(catalog,entry.itemId,limit);
   entry.asOf=limit;entry.before=cleanRef(rows[0]);entry.after=cleanRef(rows[rows.length-1]);return rows;
 }
 function removeEvidence(project,item){
   const i=project.evidence.findIndex(e=>e.itemId===item);if(i<0)return false;project.evidence.splice(i,1);return true;
 }
 function removeProject(state,id){
   const i=state.projects.findIndex(p=>p.id===id);if(i<0)return false;
   state.projects.splice(i,1);if(state.active===id)state.active=state.projects[0]?.id||null;return true;
 }
 function chooseVersion(entry,rows,slot,ref){
   if(slot!=="before"&&slot!=="after")throw Error("Invalid comparison slot.");
   const row=rows.find(n=>n.id===ref&&n.itemId===entry.itemId);
   if(!row||entry.asOf&&row.captureDates.some(date=>date>entry.asOf))throw Error("Observation not found within selected item and cutoff.");
   entry[slot]=cleanRef(row);return entry[slot];
 }
 function diff(before,after){
   if(before===null||after===null)return {mode:"unavailable",chunks:[]};
   if(before===after)return {mode:"identical",chunks:[{op:"same",text:before}]};
   const a=before.match(/\s+|[^\s]+/g)||[],b=after.match(/\s+|[^\s]+/g)||[];
   const chunks=[];function push(op,t){if(!t)return;if(chunks.at(-1)?.op===op)chunks.at(-1).text+=t;else chunks.push({op,text:t})}
   if(a.length*b.length>2000000||Math.max(a.length,b.length)>12000){
     let i=0,j=0;while(i<Math.min(a.length,b.length)&&a[i]===b[i])i++;
     while(j<Math.min(a.length-i,b.length-i)&&a[a.length-1-j]===b[b.length-1-j])j++;
     push("same",a.slice(0,i).join(""));push("remove",a.slice(i,a.length-j).join(""));push("add",b.slice(i,b.length-j).join(""));push("same",a.slice(a.length-j).join(""));
     return {mode:"grouped",chunks};
   }
   const width=b.length+1,lcs=new Uint16Array((a.length+1)*width);
   for(let i=a.length-1;i>=0;i--)for(let j=b.length-1;j>=0;j--)lcs[i*width+j]=a[i]===b[j]?lcs[(i+1)*width+j+1]+1:Math.max(lcs[(i+1)*width+j],lcs[i*width+j+1]);
   let i=0,j=0;
   while(i<a.length||j<b.length){
     if(i<a.length&&j<b.length&&a[i]===b[j]){push("same",a[i]);i++;j++;}
     else if(j>=b.length||i<a.length&&lcs[(i+1)*width+j]>=lcs[i*width+j+1]){push("remove",a[i]);i++;}
     else{push("add",b[j]);j++;}
   }
   return {mode:"word",chunks};
 }
 const escapeMD=v=>text(v).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replace(/[\\\x60*_{}\[\]()#+.!|~-]/g,"\\$&");
 function markdown(project,explorerBase){
   const p=cleanProject(project);const lines=["# "+escapeMD(p.question),"","Status: "+p.status,"","Your notes and hypotheses are not independently verified. Captured receipts are historical references; missing evidence does not establish absence.","","## Project note",escapeMD(p.notes||"—"),""];
   for(const e of p.evidence){
     const url=new URL(explorerBase);url.search="";url.searchParams.set("id",e.itemId);
     lines.push("## Evidence: "+escapeMD(e.itemId),"", "[Open captured identity]("+url.href+")","","Capture scope: "+(e.asOf?escapeMD("Through "+e.asOf+" UTC"):"All frozen captures")+" (identity URL does not carry cutoff).","");
     for(const [name,ref] of [["Before",e.before],["After",e.after]])lines.push(name+": "+(ref?escapeMD(ref.date+" | "+ref.source+" | "+ref.id+" | body "+ref.bodySha):"Not selected"),"");
     lines.push("Conditions: "+escapeMD(e.conditions||"—"),"","Your note (not verified): "+escapeMD(e.notes||"—"),"","### Your claim draft (not verified)");
     for(const key of CLAIM)lines.push("- "+key+": "+escapeMD(e.claim[key]||"—"));
     lines.push("");
   }
   lines.push("## Proposed experiment (not executed)");for(const key of EXPERIMENT)lines.push("- "+key+": "+escapeMD(p.experiment[key]||"—"));
   return lines.join("\n")+"\n";
 }
 return {STATUS,CLAIM,EXPERIMENT,itemId,cutoff,load,create,history,addEvidence,setScope,removeEvidence,removeProject,chooseVersion,diff,markdown};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=RadarNotebook;
