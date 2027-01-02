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
 const cleanRef=r=>r&&typeof r.id==="string"?{id:text(r.id,200),date:text(r.date,1000),title:text(r.title,600),source:text(r.source,100),bodySha:text(r.bodySha,100)}:null;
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
           notes:text(project.notes),experiment:fields(project.experiment,EXPERIMENT),evidence,...(project.imported===true?{imported:true}:{})};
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
 // Only called after native JSON.parse validates syntax. Scan lexical JSON
 // tokens (including escaped quotes and Unicode keys) to detect duplicate
 // decoded property names before accepting the parsed last-wins object.
 function rejectDuplicateKeys(raw){
   const stack=[];
   for(let i=0;i<raw.length;i++){
     const c=raw[i];
     if(c==="{"||c==="["){
       if(stack.length>=32)throw Error("Notebook JSON nesting exceeds the supported export format.");
       stack.push(c==="{"?new Set():null);
     }else if(c==="}"||c==="]"){stack.pop();}
     else if(c==='"'){
       const start=i;
       while(++i<raw.length){if(raw[i]==="\\"){i++;continue}if(raw[i]==='"')break;}
       let j=i+1;while(j<raw.length&&(" \t\r\n".includes(raw[j])))j++;
       if(raw[j]===":"){
         const keys=stack.at(-1),key=JSON.parse(raw.slice(start,i+1));
         if(!keys||keys.has(key))throw Error("Duplicate JSON property name; no project was imported.");
         keys.add(key);
       }
     }
   }
 }
 // Strict parser for one project exported by this Notebook. Reject unsupported or
 // lossy inputs rather than silently sanitizing a reference or dropping a note.
 function parseImport(raw){
   if(typeof raw!=="string"||raw.length>16000000)throw Error("Choose a Notebook JSON export under 16 MB.");
   const fail=()=>{throw Error("Invalid or unsupported single-project Notebook export. No project was imported.");};
   function record(value,required,optional=[]){
     if(!value||typeof value!=="object"||Array.isArray(value)||required.some(k=>!own(value,k))||Object.keys(value).some(k=>!required.includes(k)&&!optional.includes(k)))fail();
   }
   function str(v,max){if(typeof v!=="string"||v.length>max)fail();return v}
   function strings(value,keys){record(value,keys);keys.forEach(k=>str(value[k],8000))}
   let data;try{data=JSON.parse(raw)}catch{fail()}
   rejectDuplicateKeys(raw);
   record(data,["schema_version","active","projects"]);
   if(data.schema_version!==1||!Array.isArray(data.projects)||data.projects.length!==1)fail();
   const p=data.projects[0];record(p,["id","question","status","notes","experiment","evidence"],["imported"]);
   if(!str(p.id,100)||data.active!==p.id||!str(p.question,1000).trim()||p.question!==p.question.trim()||!STATUS.includes(p.status)||(own(p,"imported")&&p.imported!==true))fail();
   str(p.notes,8000);strings(p.experiment,EXPERIMENT);
   if(!Array.isArray(p.evidence)||p.evidence.length>100)fail();
   const seen=new Set();
   for(const e of p.evidence){
     record(e,["itemId","asOf","before","after","conditions","notes","claim"]);
     if(itemId(e.itemId)!==e.itemId||seen.has(e.itemId)||cutoff(e.asOf)!==e.asOf)fail();seen.add(e.itemId);
     str(e.conditions,8000);str(e.notes,8000);strings(e.claim,CLAIM);
     for(const r of [e.before,e.after]){
       if(r===null)continue;
       record(r,["id","date","title","source","bodySha"]);
       if(!str(r.id,200)||/\x00|\x1f/.test(r.id))fail();
       const dates=str(r.date,1000).split(", ");
       if(!dates.length||dates.some(d=>!cutoff(d)||(e.asOf&&d>e.asOf))||dates.join(", ")!==[...new Set(dates)].sort().join(", "))fail();
       str(r.title,600);str(r.source,100);str(r.bodySha,100);
     }
   }
   return cleanProject({...p,imported:true});
 }
 function prepareImport(state,raw,newId){
   if(state.projects.length>=100)throw Error("Notebook project limit reached. No copy imported.");
   if(typeof newId!=="string"||!newId||newId.length>100||state.projects.some(p=>p.id===newId))throw Error("Cannot create a unique copy identity.");
   const copy=parseImport(raw);if(copy.id===newId)throw Error("Copy requires a new project identity.");copy.id=newId;
   return {...state,projects:[...state.projects,copy],active:newId};
 }
 function scopeAvailable(catalog,asOf){
   const limit=cutoff(asOf);return Array.isArray(catalog?.snapshots)&&catalog.snapshots.length>0&&(!limit||catalog.snapshots.some(s=>s.date===limit));
 }
 function matchesRef(row,ref){
   if(!row||!ref)return false;
   const clean=cleanRef(row);return ["id","date","title","source","bodySha"].every(k=>clean[k]===ref[k]);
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
 function batchIds(values){
   if(!Array.isArray(values)||values.length<2||values.length>5)throw Error("Batch needs 2–5 exact captured identities.");
   const ids=[];
   for(const value of values){const id=itemId(value);if(id!==value)throw Error("Batch accepts exact IDs only, not links.");if(!ids.includes(id))ids.push(id);}
   if(ids.length<2)throw Error("Batch needs at least two distinct captured IDs after deduplication.");
   return ids;
 }
 function parseBatch(params){
   const values=params.getAll("items");
   if(!values.length)return null;
   if([...params.keys()].some(key=>key!=="items"&&key!=="asof"))throw Error("Batch handoff accepts exact item IDs and a UTC cutoff only.");
   const scopes=params.getAll("asof");
   if(scopes.length!==1||!cutoff(scopes[0]))throw Error("An explicit batch UTC capture cutoff is required.");
   return {ids:batchIds(values),asOf:cutoff(scopes[0])};
 }
 function prepareBatch(project,catalog,values,asOf){
   const ids=batchIds(values),limit=cutoff(asOf);
   if(!limit)throw Error("An explicit batch capture cutoff is required.");
   if(!Array.isArray(catalog?.snapshots)||!catalog.snapshots.some(snapshot=>snapshot.date===limit))throw Error("Batch cutoff must be an actual frozen snapshot date. Nothing attached.");
   const added=[],existing=[],issues=[],staged=[];
   for(const id of ids){
     const previous=project.evidence.find(e=>e.itemId===id);
     if(previous&&previous.asOf!==limit){
       issues.push({id,reason:"Already pinned at "+(previous.asOf?previous.asOf+" UTC":"all frozen dates")+"; scope conflict, no change."});continue;
     }
     let rows;
     try{rows=history(catalog,id,limit)}catch{issues.push({id,reason:"Captured observation data unavailable or invalid; no absence claim."});continue}
     if(!rows.length){issues.push({id,reason:"No captured observation through "+limit+" UTC; current status unknown."});continue}
     if(previous){existing.push(id);continue}
     staged.push(cleanEntry({itemId:id,asOf:limit,before:rows[0],after:rows[rows.length-1]}));added.push(id);
   }
   if(project.evidence.length+staged.length>100)issues.push({id:null,reason:"Evidence limit would be exceeded; no batch attachment was performed."});
   // No mutations until every exact ID and requested scope has passed.
   if(issues.length)return {ok:false,issues,added:[],existing:[]};
   return {ok:true,issues:[],added,existing,evidence:[...project.evidence,...staged]};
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
   const p=cleanProject(project);const lines=["# "+escapeMD(p.question),"","Status: "+p.status,"","Your notes and hypotheses are not independently verified. Captured receipts are historical references; missing evidence does not establish absence.",...(p.imported?["","Imported copy: saved receipt metadata was supplied by the source file, not independently verified."]:[]),"","## Project note",escapeMD(p.notes||"—"),""];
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
 return {STATUS,CLAIM,EXPERIMENT,itemId,cutoff,load,create,parseImport,prepareImport,scopeAvailable,matchesRef,history,addEvidence,batchIds,parseBatch,prepareBatch,setScope,removeEvidence,removeProject,chooseVersion,diff,markdown};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=RadarNotebook;
