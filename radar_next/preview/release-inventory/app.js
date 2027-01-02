/* Offline static inventory. No fetch, upload, storage, external model or links from imported data. */
"use strict";
(function(global){
const LANES={
 repository_activity_proxy:"GitHub repository activity",
 model_registry_trending_proxy:"HF model registry trending",
 dataset_registry_trending_proxy:"HF dataset registry trending",
 configured_vendor_or_research_feed_metadata:"Vendor / research feed",
 configured_vendor_page_metadata:"Vendor page",
 configured_editorial_feed_metadata:"Editorial / expert feed",
 community_discussion_proxy:"Community discussion",
 unrecognized_release_metadata:"Unrecognized capture lane"
};
const LABELS={
 within_48h_of_capture:"Within 48h of capture",
 older_than_48h:"Older than 48h",
 future_vs_capture:"Future relative to capture",
 explicit_null:"Explicit null",
 absent_field:"Field absent",
 invalid_or_unrecognized_timestamp:"Invalid admitted field"
};
const STATES=Object.keys(LABELS);
const SOURCES={
 "GitHub Search":"repository_activity_proxy",
 "HF Trending Models":"model_registry_trending_proxy",
 "HF Trending Datasets":"dataset_registry_trending_proxy",
 "Hacker News":"community_discussion_proxy",
 "Anthropic News":"configured_vendor_page_metadata","Meta AI Blog":"configured_vendor_page_metadata","Mistral AI News":"configured_vendor_page_metadata",
 "AWS Machine Learning Blog":"configured_vendor_or_research_feed_metadata","Google AI Blog":"configured_vendor_or_research_feed_metadata",
 "Google DeepMind":"configured_vendor_or_research_feed_metadata","Hugging Face Blog":"configured_vendor_or_research_feed_metadata",
 "MIT News AI":"configured_vendor_or_research_feed_metadata",
 "Ahead of AI":"configured_editorial_feed_metadata","IEEE Spectrum AI":"configured_editorial_feed_metadata",
 "Interconnects":"configured_editorial_feed_metadata","Latent Space":"configured_editorial_feed_metadata",
 "Simon Willison":"configured_editorial_feed_metadata","TechCrunch AI":"configured_editorial_feed_metadata",
 "unrecognized_source":"unrecognized_release_metadata"
};
const PROXIES=["repository_activity_proxy","model_registry_trending_proxy","dataset_registry_trending_proxy"];
const HEX=/^[0-9a-f]{64}$/;
const MAX_PRIVATE_BYTES=2_000_000;
const PAGE=20;
const empty=()=>({memberships:0,distinct_exact_identities:0,first_seen_in_selected_window:0,
 reobserved_contiguous:0,reobserved_after_gap:0,reported_published_timestamp_states:{},
 reported_created_timestamp_states:{},reported_published_timestamp_distinct_identity_counts:{},
 reported_created_timestamp_distinct_identity_counts:{}});
const fmt=n=>Number(n).toLocaleString("en-US");
const percent=(n,d)=>d?100*n/d:0;
const pct=(n,d)=>percent(n,d).toFixed(1)+"%";
const reobs=s=>s.reobserved_contiguous+s.reobserved_after_gap;
const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
const object=o=>o!==null&&typeof o==="object"&&!Array.isArray(o);
const keys=(o,expected)=>object(o)&&Object.keys(o).length===expected.length&&expected.every(k=>own(o,k));
const int=x=>Number.isInteger(x)&&x>=0;
const digest=x=>typeof x==="string"&&HEX.test(x);
const sorted=o=>Object.keys(o).sort();
function requireValue(v){if(!v)throw new Error("Invalid metadata");}
function validateStats(s){
 requireValue(object(s)&&["memberships","distinct_exact_identities","first_seen_in_selected_window","reobserved_contiguous","reobserved_after_gap"].every(k=>int(s[k])));
 requireValue(s.distinct_exact_identities<=s.memberships&&s.first_seen_in_selected_window+reobs(s)===s.memberships);
 for(const field of ["published","created"]){
  const a=s["reported_"+field+"_timestamp_states"],b=s["reported_"+field+"_timestamp_distinct_identity_counts"];
  requireValue(object(a)&&object(b)&&Object.keys(a).every(k=>STATES.includes(k)&&int(a[k]))&&
   Object.keys(b).every(k=>STATES.includes(k)&&int(b[k])&&b[k]<=(a[k]||0)&&b[k]<=s.distinct_exact_identities));
  requireValue(Object.values(a).reduce((v,n)=>v+n,0)===s.memberships&&sorted(a).join("|")===sorted(b).join("|"));
 }
 return s;
}
function validateAggregate(a){
 requireValue(object(a)&&a.schema_version===1&&digest(a.aggregate_sha256)&&a.publication_eligible===false&&
  a.actual_product_launch_count==="unassessed"&&a.external_recall==="unassessed"&&Array.isArray(a.snapshots)&&a.snapshots.length===5);
 validateStats(a.release_inventory);
 for(const group of [a.by_capture_lane,a.by_source_label,a.by_capture_date_utc]){
  requireValue(object(group));Object.values(group).forEach(validateStats);
  requireValue(Object.values(group).reduce((n,s)=>n+s.memberships,0)===a.release_inventory.memberships);
 }
 requireValue(Object.keys(a.by_capture_lane).every(k=>own(LANES,k))&&Object.keys(a.by_source_label).every(k=>own(SOURCES,k)));
 const seen=new Set();
 for(const s of a.snapshots){
  requireValue(typeof s.snapshot_id==="string"&&!seen.has(s.snapshot_id)&&s.collection_status==="degraded");
  seen.add(s.snapshot_id);validateStats(s.release_inventory);
  for(const group of [s.by_lane,s.by_source]){requireValue(object(group));Object.values(group).forEach(validateStats);}
 }
 return a;
}
function batch(a,date){return date==="all"?null:a.snapshots.find(s=>s.completed_at.slice(0,10)===date);}
function sourceGroup(a,date,lane){
 const snap=batch(a,date);
 if(date!=="all"&&!snap)return {};
 const groups=snap?snap.by_source:a.by_source_label;
 return Object.fromEntries(Object.entries(groups).filter(([k])=>lane==="all"||SOURCES[k]===lane));
}
function slice(a,{date="all",lane="all",source="all"}={}){
 const snap=batch(a,date);
 if(date!=="all"&&!snap)return empty();
 const sources=sourceGroup(a,date,lane);
 if(source!=="all")return own(sources,source)?sources[source]:empty();
 if(lane!=="all")return (snap?snap.by_lane:a.by_capture_lane)[lane]||empty();
 return snap?snap.release_inventory:a.release_inventory;
}
function timeSlice(s,field="published",state="all"){
 requireValue(["published","created"].includes(field)&&["all",...STATES].includes(state));
 if(state==="all")return {memberships:s.memberships,identities:s.distinct_exact_identities};
 return {memberships:s["reported_"+field+"_timestamp_states"][state]||0,
         identities:s["reported_"+field+"_timestamp_distinct_identity_counts"][state]||0};
}
const idPattern=/^[A-Za-z0-9][A-Za-z0-9._-]{0,99}(?:\/[A-Za-z0-9][A-Za-z0-9._-]{0,99})?$/;
function safeIdentifier(value,identity){
 if(value===null)return true;
 if(typeof value!=="string")return false;
 const k=value.indexOf(":");if(k<1)return false;
 const prefix=value.slice(0,k),name=value.slice(k+1);
 const expected={ghrepo:"repository_activity_proxy",hfmodel:"model_registry_trending_proxy",hfdataset:"dataset_registry_trending_proxy",hn:"community_discussion_proxy"};
 if(!own(expected,prefix)||identity.captures.some(r=>r.capture_lane!==expected[prefix]))return false;
 return prefix==="hn"?/^[1-9][0-9]{0,19}$/.test(name):idPattern.test(name)&&
   (prefix!=="ghrepo"||name.includes("/"))&&!name.split("/").some(x=>x==="."||x==="..");
}
function utcMicros(value){
 requireValue(typeof value==="string");
 const m=/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,6}))?\+00:00$/.exec(value);
 requireValue(m);
 const [y,mo,day,h,mi,sec]=m.slice(1,7).map(Number);
 requireValue(y>=1&&mo>=1&&mo<=12&&day>=1&&day<=31&&h<=23&&mi<=59&&sec<=59);
 const d=new Date(0);d.setUTCFullYear(y,mo-1,day);d.setUTCHours(h,mi,sec,0);
 requireValue(d.getUTCFullYear()===y&&d.getUTCMonth()===mo-1&&d.getUTCDate()===day&&
   d.getUTCHours()===h&&d.getUTCMinutes()===mi&&d.getUTCSeconds()===sec);
 return BigInt(d.getTime())*1000n+BigInt((m[7]||"").padEnd(6,"0"));
}
function timeRecord(t,captured){
 requireValue(keys(t,["state","timestamp","age_seconds"])&&STATES.includes(t.state));
 if(["within_48h_of_capture","older_than_48h","future_vs_capture"].includes(t.state)){
  requireValue(typeof t.age_seconds==="number"&&Number.isFinite(t.age_seconds));
  const elapsed=captured-utcMicros(t.timestamp);
  requireValue(t.age_seconds===Number(elapsed)/1000000);
  const state=elapsed<0n?"future_vs_capture":elapsed<=172800000000n?"within_48h_of_capture":"older_than_48h";
  requireValue(state===t.state);
 } else requireValue(t.timestamp===null&&t.age_seconds===null);
}
const CAPTURE_KEYS=["identity_sha256","snapshot_id","observation_id","captured_at","capture_date_utc","category",
 "ledger_source_kind","capture_lane","source_label","capture_recurrence","reported_published","reported_created",
 "published_field_semantics","created_field_semantics"];
const SEMANTICS={
 repository_activity_proxy:["pushed_at_activity_not_release","repository_created_at"],
 model_registry_trending_proxy:["lastModified_or_createdAt_not_release","registry_createdAt"],
 dataset_registry_trending_proxy:["lastModified_or_createdAt_not_release","registry_createdAt"],
 community_discussion_proxy:["story_timestamp_not_product_launch","unassessed_created_field"],
 configured_vendor_or_research_feed_metadata:["feed_reported_publication_not_product_launch","unassessed_created_field"],
 configured_editorial_feed_metadata:["feed_reported_publication_not_product_launch","unassessed_created_field"],
 configured_vendor_page_metadata:["page_reported_publication_unassessed","unassessed_created_field"],
 unrecognized_release_metadata:["unassessed_field_semantics","unassessed_created_field"]
};
function verifyPrivateCounts(rows,s){
 requireValue(rows.length===s.memberships&&new Set(rows.map(r=>r.identity_sha256)).size===s.distinct_exact_identities);
 for(const state of ["first_seen_in_window","reobserved_contiguous","reobserved_after_gap"]){
  const key=state==="first_seen_in_window"?"first_seen_in_selected_window":state;
  requireValue(rows.filter(r=>r.capture_recurrence===state).length===s[key]);
 }
 for(const field of ["published","created"]){
  for(const state of STATES){
   const matched=rows.filter(r=>r["reported_"+field].state===state);
   const t=timeSlice(s,field,state);
   requireValue(matched.length===t.memberships&&new Set(matched.map(r=>r.identity_sha256)).size===t.identities);
  }
 }
}
function validatePrivate(index,a){
 requireValue(keys(index,["schema_version","scope","aggregate_sha256","identities","exact_identity_basis",
  "raw_text_or_locator_included","actual_launch_verified","publication_eligible","index_sha256"]));
 requireValue(index.schema_version===1&&index.aggregate_sha256===a.aggregate_sha256&&digest(index.index_sha256)&&
  index.scope==="owner-private metadata-only index; never publish or commit"&&
  index.exact_identity_basis==="SHA256 of exact UTF8 item ID, safe recognized structured ID only when allowlisted; opaque IDs retained hash-only"&&
  index.raw_text_or_locator_included===false&&index.actual_launch_verified===false&&index.publication_eligible===false);
 requireValue(Array.isArray(index.identities)&&index.identities.length===a.release_inventory.distinct_exact_identities);
 const snapshots=new Map(a.snapshots.map((s,i)=>[s.snapshot_id,{position:i,completed:utcMicros(s.completed_at)}])),ids=new Set(),members=new Set();
 let total=0;
 const allRows=[];
 for(const i of index.identities){
  requireValue(keys(i,["identity_sha256","owner_private_safe_identifier","captures"])&&digest(i.identity_sha256)&&
   !ids.has(i.identity_sha256)&&Array.isArray(i.captures)&&i.captures.length>0&&safeIdentifier(i.owner_private_safe_identifier,i));
  ids.add(i.identity_sha256);
  for(const r of i.captures){
   requireValue(keys(r,CAPTURE_KEYS)&&r.identity_sha256===i.identity_sha256&&snapshots.has(r.snapshot_id)&&
    typeof r.observation_id==="string"&&/^obs:[0-9a-f]{64}$/.test(r.observation_id)&&typeof r.captured_at==="string"&&
    r.capture_date_utc===r.captured_at.slice(0,10)&&["releases","hardware"].includes(r.category)&&
    ["community","unassessed"].includes(r.ledger_source_kind)&&own(LANES,r.capture_lane)&&
    own(SOURCES,r.source_label)&&SOURCES[r.source_label]===r.capture_lane&&
    ["first_seen_in_window","reobserved_contiguous","reobserved_after_gap"].includes(r.capture_recurrence)&&
    r.published_field_semantics===SEMANTICS[r.capture_lane][0]&&r.created_field_semantics===SEMANTICS[r.capture_lane][1]&&
    (r.capture_lane==="community_discussion_proxy"?r.ledger_source_kind==="community":
     r.capture_lane==="unrecognized_release_metadata"||r.ledger_source_kind==="unassessed"));
   const captured=utcMicros(r.captured_at);
   requireValue(captured<=snapshots.get(r.snapshot_id).completed);
   const key=r.snapshot_id+"|"+i.identity_sha256;
   requireValue(!members.has(key));members.add(key);
   timeRecord(r.reported_published,captured);timeRecord(r.reported_created,captured);total++;allRows.push(r);
  }
  const ordered=[...i.captures].sort((x,y)=>snapshots.get(x.snapshot_id).position-snapshots.get(y.snapshot_id).position);
  let previous=null;
  for(const r of ordered){
   const pos=snapshots.get(r.snapshot_id).position;
   const expected=previous===null?"first_seen_in_window":pos-previous===1?"reobserved_contiguous":"reobserved_after_gap";
   requireValue(r.capture_recurrence===expected);previous=pos;
  }
 }
 requireValue(total===a.release_inventory.memberships);
 verifyPrivateCounts(allRows,a.release_inventory);
 for(const [key,stats] of Object.entries(a.by_capture_lane))verifyPrivateCounts(allRows.filter(r=>r.capture_lane===key),stats);
 for(const [key,stats] of Object.entries(a.by_source_label))verifyPrivateCounts(allRows.filter(r=>r.source_label===key),stats);
 for(const [key,stats] of Object.entries(a.by_capture_date_utc))verifyPrivateCounts(allRows.filter(r=>r.capture_date_utc===key),stats);
 for(const snap of a.snapshots){
  const sr=allRows.filter(r=>r.snapshot_id===snap.snapshot_id);
  verifyPrivateCounts(sr,snap.release_inventory);
  for(const [key,stats] of Object.entries(snap.by_lane))verifyPrivateCounts(sr.filter(r=>r.capture_lane===key),stats);
  for(const [key,stats] of Object.entries(snap.by_source))verifyPrivateCounts(sr.filter(r=>r.source_label===key),stats);
 }
 return index;
}
function privateSlice(index,a,{date="all",lane="all",source="all",field="published",state="all"}={}){
 const snap=batch(a,date);
 if(date!=="all"&&!snap)return [];
 return index.identities.map(i=>({safe:i.owner_private_safe_identifier,captures:i.captures.filter(r=>
  (!snap||r.snapshot_id===snap.snapshot_id)&&(lane==="all"||r.capture_lane===lane)&&
  (source==="all"||r.source_label===source)&&(state==="all"||r["reported_"+field].state===state))}))
 .filter(i=>i.captures.length);
}
async function hashBytes(bytes,cryptoObject){
 requireValue(cryptoObject&&cryptoObject.subtle);
 return Array.from(new Uint8Array(await cryptoObject.subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join("");
}
async function verifyFile(bytes,expected,cryptoObject){
 requireValue(digest(expected)&&bytes.byteLength>0&&bytes.byteLength<=MAX_PRIVATE_BYTES);
 const hash=await hashBytes(bytes,cryptoObject);requireValue(hash===expected);return hash;
}
function codepointCompare(a,b){
 const aa=Array.from(a),bb=Array.from(b);
 for(let i=0;i<Math.min(aa.length,bb.length);i++){const d=aa[i].codePointAt(0)-bb[i].codePointAt(0);if(d)return d;}
 return aa.length-bb.length;
}
function parseCanonicalJson(text){
 // The producer uses sorted compact UTF-8 JSON. Preserve numeric lexemes
 // exactly (Python may serialize a float as 3600.0 while JS emits 3600).
 // Duplicate decoded keys/noncanonical order/whitespace/strings fail closed.
 if(text.endsWith("\n"))text=text.slice(0,-1);
 let pos=0,entries=null;
 function string(){
  requireValue(text[pos]==='"');const begin=pos++;let escaped=false,closed=false;
  while(pos<text.length){const c=text[pos++];if(escaped){escaped=false;continue;}
   if(c==="\\"){escaped=true;continue;}if(c==='"'){closed=true;break;}}
  requireValue(closed);
  const lex=text.slice(begin,pos),v=JSON.parse(lex);
  requireValue(typeof v==="string"&&!/[\uD800-\uDFFF]/u.test(v)&&JSON.stringify(v)===lex);
  return v;
 }
 function value(depth){
  requireValue(depth<=64);
  const begin=pos,c=text[pos];
  if(c==="{"){
   pos++;const obj=Object.create(null),parts=[];let prev=null;
   if(text[pos]!=="}"){while(true){
    const k=string();requireValue(!own(obj,k)&&(prev===null||codepointCompare(prev,k)<0)&&text[pos++]===":");
    prev=k;const v=value(depth+1);obj[k]=v.value;parts.push([k,v.raw]);
    if(text[pos]===","){pos++;continue;}break;
   }}
   requireValue(text[pos++]==="}");if(depth===0)entries=parts;
   return {value:obj,raw:text.slice(begin,pos)};
  }
  if(c==="["){
   pos++;const arr=[];if(text[pos]!=="]"){while(true){arr.push(value(depth+1).value);if(text[pos]===","){pos++;continue;}break;}}
   requireValue(text[pos++] === "]");return {value:arr,raw:text.slice(begin,pos)};
  }
  if(c==='"'){const v=string();return {value:v,raw:text.slice(begin,pos)};}
  for(const [lex,v] of [["true",true],["false",false],["null",null]])if(text.startsWith(lex,pos)){pos+=lex.length;return {value:v,raw:lex};}
  const m=/-?(?:0|[1-9]\d*)(?:\.\d+)?(?:e[+-]?\d+)?/y;m.lastIndex=pos;const n=m.exec(text);
  requireValue(n&&Number.isFinite(Number(n[0]))&&n[0]!=="-0");
  const [mantissa,exponent]=n[0].split("e");
  requireValue(!mantissa.includes(".")||!mantissa.endsWith("0")||mantissa.endsWith(".0"));
  if(exponent!==undefined)requireValue(/^[+-](?:0[1-9]|[1-9]\d{1,2})$/.test(exponent));
  pos=m.lastIndex;return {value:Number(n[0]),raw:n[0]};
 }
 const parsed=value(0);requireValue(pos===text.length&&entries&&object(parsed.value)&&own(parsed.value,"index_sha256"));
 const without="{"+entries.filter(([k])=>k!=="index_sha256").map(([k,v])=>JSON.stringify(k)+":"+v).join(",")+"}";
 return {index:parsed.value,withoutSelfDigest:without};
}
async function verifyPrivateBytes(bytes,expected,a,cryptoObject){
 await verifyFile(bytes,expected,cryptoObject);
 const {index,withoutSelfDigest}=parseCanonicalJson(new TextDecoder("utf-8",{fatal:true}).decode(bytes));
 requireValue(digest(index.index_sha256)&&
  await hashBytes(new TextEncoder().encode(withoutSelfDigest),cryptoObject)===index.index_sha256);
 validatePrivate(index,a);
 await Promise.all(index.identities.filter(i=>i.owner_private_safe_identifier!==null).map(async i=>{
  requireValue(await hashBytes(new TextEncoder().encode(i.owner_private_safe_identifier),cryptoObject)===i.identity_sha256);
 }));
 return index;
}
function resetControls(get){
 for(const id of ["date","lane","source","time"])get(id).value="all";
 get("field").value="published";
}
function mount(a){
 const $=id=>document.getElementById(id);
 const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
 const put=(id,text)=>{$(id).textContent=text;};
 const s=validateAggregate(a).release_inventory;
 put("total-memberships",fmt(s.memberships));put("total-identities",fmt(s.distinct_exact_identities));
 put("total-returns",fmt(reobs(s)));put("total-return-share",pct(reobs(s),s.memberships)+" of memberships");
 put("total-proxy-share",pct(PROXIES.reduce((n,k)=>n+(a.by_capture_lane[k]||empty()).memberships,0),s.memberships));
 put("aggregate-hash","Aggregate content SHA-256: "+a.aggregate_sha256);
 let index=null,page=0,loadGeneration=0;
 function rowBar(root,label,stats,max){
  const row=el("div",undefined,"lane-row");row.append(el("span",label,"lane-name"));
  const shell=el("div",undefined,"bar-shell"),bar=el("div",undefined,"bar-track");
  bar.style.width=percent(stats.memberships,max)+"%";
  for(const [n,cls] of [[stats.first_seen_in_selected_window,"fresh"],[reobs(stats),"return"]]){
   const part=el("span",undefined,cls);part.style.width=percent(n,stats.memberships)+"%";bar.append(part);
  }
  shell.setAttribute("aria-hidden","true");shell.append(bar);row.append(shell);
  row.append(el("span",fmt(stats.memberships)+" / "+fmt(reobs(stats))+" repeat","lane-value"));root.append(row);
 }
 const lanes=Object.entries(a.by_capture_lane).sort((x,y)=>y[1].memberships-x[1].memberships);
 lanes.forEach(([k,v])=>rowBar($("lanes"),LANES[k],v,Math.max(...lanes.map(x=>x[1].memberships))));
 const dates=Object.entries(a.by_capture_date_utc);
 dates.forEach(([k,v])=>rowBar($("dates"),k+" UTC",v,Math.max(...dates.map(x=>x[1].memberships))));
 function options(id,values,all,preferred="all"){
  const select=$(id);select.replaceChildren(el("option",all));select.firstChild.value="all";
  for(const [value,label] of values){const o=el("option",label);o.value=value;select.append(o);}
  select.value=[...select.options].some(o=>o.value===preferred)?preferred:"all";
 }
 options("date",a.snapshots.map(s=>[s.completed_at.slice(0,10),s.completed_at.slice(0,10)+" UTC"]),"All five batches");
 options("lane",lanes.map(([k])=>[k,LANES[k]]),"All capture lanes");
 options("time",STATES.map(k=>[k,LABELS[k]]),"All timestamp states");
 function filters(){return {date:$("date").value,lane:$("lane").value,source:$("source").value,field:$("field").value,state:$("time").value};}
 function resetSources(){const f=filters();options("source",sorted(sourceGroup(a,f.date,f.lane)).map(k=>[k,k]),"All declared sources",f.source);}
 function metric(root,label,value,small){const box=el("div");box.append(el("span",label,"metric-label"),el("strong",fmt(value)),el("small",small));root.append(box);}
 function tableRow(root,label,columns){
  const tr=el("tr"),th=el("th",label);th.scope="row";tr.append(th);columns.forEach(x=>tr.append(el("td",fmt(x))));root.append(tr);
 }
 function renderPrivate(f){
  const root=$("private-results");root.replaceChildren();root.hidden=!index;if(!index)return;
  const matches=privateSlice(index,a,f);
  const n=matches.reduce((v,i)=>v+i.captures.length,0);
  put("private-status","Verified file bytes, self-digest, identifier hashes and aggregate counts. "+fmt(n)+" matching memberships, "+fmt(matches.length)+" matching exact identities. Local only.");
  const pages=Math.max(1,Math.ceil(matches.length/PAGE));page=Math.min(page,pages-1);
  for(const entry of matches.slice(page*PAGE,(page+1)*PAGE)){
   const row=el("article",undefined,"private-row");
   row.append(el("b",entry.safe||"Opaque identity (identifier withheld)"),el("p",fmt(entry.captures.length)+" matching capture memberships","meta"));
   const list=el("ul");
   for(const cap of entry.captures){
    const t=cap["reported_"+f.field];
    list.append(el("li",cap.captured_at+" · "+cap.source_label+" · "+LABELS[t.state]+(t.timestamp?" · "+t.timestamp:"")+" · "+cap.capture_recurrence.replaceAll("_"," ")));
   }
   row.append(list);root.append(row);
  }
  const pager=el("div",undefined,"private-pager"),prev=el("button","Previous","secondary"),next=el("button","Next","secondary");
  prev.type=next.type="button";prev.disabled=page===0;next.disabled=page>=pages-1;
  prev.addEventListener("click",()=>{page--;renderPrivate(f);});next.addEventListener("click",()=>{page++;renderPrivate(f);});
  pager.append(prev,el("span","Page "+(page+1)+" of "+pages+" · "+fmt(matches.length)+" identities","meta"),next);root.append(pager);
 }
 function render(){
  const f=filters(),stats=slice(a,f),t=timeSlice(stats,f.field,f.state);
  put("filter-scope","Capture group: "+(f.date==="all"?"all dates":f.date+" batch")+" · "+(f.lane==="all"?"all lanes":LANES[f.lane])+" · "+(f.source==="all"?"all sources":f.source)+". Group denominators below are before timestamp-state filter.");
  const gm=$("group-metrics");gm.replaceChildren();
  metric(gm,"Memberships",stats.memberships,"All captures in group");
  metric(gm,"Distinct exact identities",stats.distinct_exact_identities,"Within capture group");
  metric(gm,"First seen in window",stats.first_seen_in_selected_window,"Not product novelty");
  metric(gm,"Reobserved in window",reobs(stats),"Including "+stats.reobserved_after_gap+" after gap");
  put("time-title",(f.field==="published"?"Legacy published":"Created")+" · "+(f.state==="all"?"All states":LABELS[f.state]));
  put("time-count",fmt(t.memberships)+" memberships · "+fmt(t.identities)+" distinct IDs");
  const bar=$("time-bar");bar.replaceChildren();const x=el("span");x.style.width=percent(t.memberships,stats.memberships)+"%";bar.append(x);
  bar.setAttribute("aria-label",pct(t.memberships,stats.memberships)+" of group memberships");
  put("time-caption",pct(t.memberships,stats.memberships)+" of capture group memberships. Timestamp state is relative to each capture, not the current time or launch date.");
  const table=$("time-table");table.replaceChildren();const tbl=el("table"),h=el("thead"),tr=el("tr");
  ["Timestamp state","Memberships","Distinct IDs"].forEach(v=>{const th=el("th",v);th.scope="col";tr.append(th);});h.append(tr);tbl.append(h);const tb=el("tbody");
  for(const state of STATES){const t=timeSlice(stats,f.field,state);tableRow(tb,LABELS[state],[t.memberships,t.identities]);}
  tbl.append(tb);table.append(tbl);
  const sr=$("source-rows");sr.replaceChildren();
  const groups=sourceGroup(a,f.date,f.lane);
  for(const [k,v] of Object.entries(groups)){if(f.source==="all"||f.source===k)tableRow(sr,k,[v.memberships,v.distinct_exact_identities,reobs(v)]);}
  renderPrivate(f);
 }
 function changed(){page=0;render();}
 for(const id of ["date","lane"]){$(id).addEventListener("change",()=>{resetSources();changed();});}
 for(const id of ["source","field","time"]){$(id).addEventListener("change",changed);}
 $("reset").addEventListener("click",()=>{resetControls($);resetSources();changed();});
 function clear(){loadGeneration++;index=null;page=0;$("private-file").value="";$("private-sha").value="";put("private-status","No private index loaded. Aggregate only.");renderPrivate(filters());}
 $("clear-private").addEventListener("click",clear);
 function changedPrivateInput(){
  loadGeneration++;index=null;page=0;renderPrivate(filters());
  put("private-status","File or expected digest changed. Verify and load again; no private index retained.");
 }
 $("private-file").addEventListener("change",changedPrivateInput);
 $("private-sha").addEventListener("input",changedPrivateInput);
 $("load-private").addEventListener("click",async()=>{
  const generation=++loadGeneration;index=null;page=0;renderPrivate(filters());
  const file=$("private-file").files[0],pin=$("private-sha").value.trim();
  put("private-status","Checking local file bytes…");
  try{
   requireValue(file&&file.size>0&&file.size<=MAX_PRIVATE_BYTES);
   const bytes=await file.arrayBuffer();const parsed=await verifyPrivateBytes(bytes,pin,a,global.crypto);
   if(generation!==loadGeneration)return;
   index=parsed;renderPrivate(filters());
  }catch(_){if(generation!==loadGeneration)return;index=null;renderPrivate(filters());
   put("private-status","Private file refused: verify file size, independently supplied digest, aggregate binding, metadata shape, and secure-context hashing. Aggregate remains available.");}
 });
 resetSources();render();
}
const api={LANES,LABELS,SOURCES,PROXIES,validateAggregate,sourceGroup,slice,timeSlice,validatePrivate,privateSlice,verifyFile,verifyPrivateBytes,parseCanonicalJson,utcMicros,resetControls};
if(typeof module!=="undefined"&&module.exports)module.exports=api;
if(typeof document!=="undefined")document.addEventListener("DOMContentLoaded",()=>{
 try{mount(global.RadarReleaseAggregate);}catch(_){const e=document.getElementById("boundary");e.textContent="Frozen aggregate unavailable or invalid; interactive view refused.";e.classList.add("error");}
});
})(globalThis);
