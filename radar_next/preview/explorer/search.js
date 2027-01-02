"use strict";
/* Pure, deterministic local lexical retrieval. No model, popularity, or network. */
const RadarSearch = (() => {
  const normalize = value => String(value || "").normalize("NFKC").toLowerCase().replace(/[^\p{L}\p{N}]+/gu," ").trim();
  const tokens = text => normalize(text).split(/\s+/).filter(Boolean);
  const whole = (text, phrase) => (" "+text+" ").includes(" "+phrase+" ");
  const compact = value => tokens(value).join("");
  // Availability is local captured raw_summary text, not a claim or source quality.
  const TEXT_LABELS={available:"Captured text available",empty:"Metadata only · no captured text",withheld:"Captured text withheld",unknown:"Capture/text availability unknown"};
  function textAvailability(data,v){
    const unavailable=(status,reason)=>({status,label:TEXT_LABELS[status],body:"",reason});
    // Do not inspect the body map at all for withheld/empty/unknown status.
    if(v?.body_status==="withheld")return unavailable("withheld","withheld_status");
    if(v?.body_status==="empty")return unavailable("empty","empty_status");
    if(v?.body_status!=="captured")return unavailable("unknown","unknown_status");
    if(typeof v.body_sha!=="string"||!data?.bodies||typeof data.bodies!=="object")return unavailable("unknown","invalid_body_reference");
    // Require an own data property; never use inherited values or a getter.
    const d=Object.getOwnPropertyDescriptor(data.bodies,v.body_sha);
    if(!d||!Object.prototype.hasOwnProperty.call(d,"value")||typeof d.value!=="string")return unavailable("unknown","invalid_body_reference");
    if(!d.value.trim())return unavailable("unknown","blank_captured_text");
    return {status:"available",label:TEXT_LABELS.available,body:d.value,reason:"readable_captured_text"};
  }
  // Shared exact snapshot chronology and membership checks for both search modes.
  // Fractional precision is preserved; Date.parse's calendar rollover is refused.
  function micros(value) {
    const m=typeof value==="string"&&/^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,6}))?(Z|[+-]\d{2}:\d{2})$/.exec(value);
    if(!m)throw Error("Timestamp must include timezone and valid microsecond precision");
    const [y,month,day]=m[1].slice(0,10).split("-").map(Number);
    const leap=y%4===0&&(y%100!==0||y%400===0);
    const last=[31,leap?29:28,31,30,31,30,31,31,30,31,30,31][month-1];
    if(y<1||!last||day<1||day>last||Number(m[1].slice(11,13))>23||Number(m[1].slice(14,16))>59||Number(m[1].slice(17,19))>59)
      throw Error("Invalid timestamp calendar");
    const millis=Date.parse(m[1]+m[3]);
    if(!Number.isFinite(millis))throw Error("Invalid timestamp");
    const utcYear=new Date(millis).getUTCFullYear();
    if(utcYear<1||utcYear>9999)throw Error("Timestamp outside exporter-supported year");
    return BigInt(millis)*1000n+BigInt((m[2]||"").padEnd(6,"0"));
  }
  function validateMembership(data) {
    if (data.schema_version!==1 || data.mode!=="private_frozen_full_corpus_search" || data.external_coverage!=="unassessed" || data.semantic_support!=="unassessed") throw Error("Unexpected corpus contract");
    const own=(obj,key)=>Object.prototype.hasOwnProperty.call(obj,key);
    const ownData=(obj,key)=>{
      const d=Object.getOwnPropertyDescriptor(obj,key);
      if(!d||!own(d,"value"))throw Error("Invalid observation reference: not own data");
      return d.value;
    };
    const nonempty=x=>typeof x==="string"&&!!x.trim();
    const object=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
    if(!Array.isArray(data.snapshots)||!object(data.entities)||!object(data.versions))throw Error("Invalid observation reference");
    const snapshotIds=new Set();
    const cutoffs=data.snapshots.map(s=>{
      const t=micros(s.completed_at);
      if(!nonempty(s.id)||snapshotIds.has(s.id)||s.date!==new Date(Number(t/1000n-(t<0n&&t%1000n!==0n?1n:0n))).toISOString().slice(0,10))
        throw Error("Invalid snapshot chronology or identity/date");
      snapshotIds.add(s.id);
      return t;
    });
    if(cutoffs.some((t,i)=>i>0&&t<=cutoffs[i-1]))throw Error("Invalid snapshot chronology");
    const ids=Object.keys(data.entities),keys=Object.keys(data.versions);
    const count=Array(cutoffs.length).fill(0),versions=[],referenced=new Set();
    // Validate both directions before interpreting any version body.
    for(const item of ids) {
      const refs=ownData(data.entities,item);
      if(!nonempty(item)||!Array.isArray(refs)||!refs.length||new Set(refs).size!==refs.length)throw Error("Invalid observation reference");
      for(const ref of refs) {
        if(!nonempty(ref)||referenced.has(ref)||!own(data.versions,ref))throw Error("Invalid observation reference");
        const v=ownData(data.versions,ref);
        if(!object(v)||v.id!==ref||v.item_id!==item)throw Error("Invalid observation reference");
        referenced.add(ref);
      }
    }
    const itemCaptures=new Map();
    for(const key of keys) {
      const v=ownData(data.versions,key);
      if(!nonempty(key)||!referenced.has(key)||v.id!==key||!nonempty(v.source)||!Array.isArray(v.captures)||!v.captures.length||
        new Set(v.captures).size!==v.captures.length||
        (v.body_status==="captured"&&textAvailability(data,v).reason==="invalid_body_reference"))throw Error("Invalid observation reference");
      const observed=micros(v.observed_at);
      const occupied=itemCaptures.get(v.item_id)||new Set();
      for(const [j,i] of v.captures.entries()) {
        if(!Number.isInteger(i)||i<0||i>=cutoffs.length||observed>cutoffs[i]||(j>0&&i<=v.captures[j-1])||occupied.has(i))
          throw Error("Out-of-cutoff observation membership or ambiguous capture");
        occupied.add(i);
        count[i]++;
      }
      itemCaptures.set(v.item_id,occupied);
      versions.push(v);
    }
    if(ids.length!==data.counts.identities||versions.length!==data.counts.unique_observations||
      count.some((n,i)=>n!==data.snapshots[i].count)||count.reduce((a,b)=>a+b,0)!==data.counts.memberships)throw Error("Corpus count mismatch");
    return {versions,cutoffs};
  }
  function index(data) {
    const {versions}=validateMembership(data);
    const searchRows=versions.map(v=>{
      const body=textAvailability(data,v).body;
      const plainTitle=normalize(v.title), source=normalize(v.source), item=normalize(v.item_id);
      const bodyWords=normalize(body);
      const leaf=v.item_id.split(":").slice(1).join(":").split("/").filter(Boolean).pop()||"";
      const prefix=v.title.split(/[:—–(]/,1)[0];
      return {v,body,plainTitle,source,item,bodyWords,aliases:new Set([compact(leaf),compact(prefix)].filter(x=>x.length>=4&&/[a-z]/.test(x)))};
    });
    return {data,searchRows};
  }
  function snapshotFilter(index, asOf, date) {
    return new Set(index.data.snapshots.map((s,i)=>({s,i})).filter(x=>x.i<=asOf&&(!date||x.s.date===date)).map(x=>x.i));
  }
  function coverage(index, asOf, date="", source="", kind="") {
    const allowed=snapshotFilter(index,asOf,date);
    const rows=index.searchRows.filter(r=>r.v.captures.some(i=>allowed.has(i))&&(!source||r.v.source===source)&&(!kind||r.v.kind===kind));
    const snapshots=[...allowed].map(i=>index.data.snapshots[i]);
    return {identities:new Set(rows.map(r=>r.v.item_id)).size, observations:rows.length,
            memberships:rows.reduce((sum,r)=>sum+r.v.captures.filter(i=>allowed.has(i)).length,0),
            snapshots, issues:snapshots.flatMap(s=>s.issues.map(issue=>({...issue,date:s.date})))};
  }
  function relevance(row, query, terms, rawQuery) {
    if (!terms.length) return 0;
    const exactId=rawQuery===row.v.item_id;
    const alias=row.aliases.has(compact(query));
    // Exact identity or whole title prefix lookup can bridge formatting
    // variants (e.g. AI Skill Tree vs aiskilltree); never arbitrary substring.
    const titleExact=query===row.plainTitle;
    let score=0;
    for (const term of terms){
      const t=whole(row.plainTitle,term), id=whole(row.item,term), body=whole(row.bodyWords,term), source=whole(row.source,term);
      if(!t&&!id&&!body&&!source&&!alias&&!exactId)return -1;
      score+=(t?6:0)+(id?4:0)+(body?1:0)+(source?1:0);
    }
    return score+(exactId?50:0)+(titleExact?35:0)+(alias?28:0)+(whole(row.plainTitle,query)?15:0)+(whole(row.bodyWords,query)?3:0);
  }
  function excerpts(body, terms, length=200){
    if(!body)return "";
    let at=-1;
    const lower=body.toLowerCase();
    for(const t of terms.sort((a,b)=>b.length-a.length)) {
      if(t.length<3)continue;
      at=lower.indexOf(t);
      if(at>=0)break;
    }
    const start=Math.max(0,at<0?0:at-45);
    return (start?"…":"")+body.slice(start,start+length).trim()+(start+length<body.length?"…":"");
  }
  function search(index, opts) {
    const asOf=Number(opts.asOf), allowed=snapshotFilter(index,asOf,opts.date);
    const rawQuery=String(opts.query||"").trim(), query=normalize(rawQuery), terms=[...new Set(tokens(query))];
    if(rawQuery&&!query)return [];
    const aliasIds=new Set(index.searchRows.filter(r=>r.v.captures.some(i=>allowed.has(i))&&(!opts.source||r.v.source===opts.source)&&(!opts.kind||r.v.kind===opts.kind)&&r.aliases.has(compact(query))).map(r=>r.v.item_id));
    const groups=new Map();
    for(const row of index.searchRows){
      const v=row.v;
      const captures=v.captures.filter(i=>allowed.has(i));
      if(!captures.length || (opts.source&&v.source!==opts.source) || (opts.kind&&v.kind!==opts.kind))continue;
      const score=relevance(row,query,terms,rawQuery);
      if(score<0)continue;
      const candidate={id:v.item_id,version:v.id,title:v.title,source:v.source,kind:v.kind,
                       date:index.data.snapshots[captures[captures.length-1]].date,observed_at:v.observed_at,score,
                       match:!query?"Captured":rawQuery===v.item_id?"Exact identity":row.aliases.has(compact(query))?(aliasIds.size>1?"Matching alias · ambiguous":"Matching alias"):whole(row.plainTitle,query)||whole(row.bodyWords,query)?"Exact phrase":"All terms · not necessarily same phrase",
                       excerpt:excerpts(row.body,[...terms]),body_status:v.body_status};
      const existing=groups.get(v.item_id);
      if(!existing||candidate.score>existing.score||candidate.score===existing.score&&micros(candidate.observed_at)>micros(existing.observed_at))
        groups.set(v.item_id,candidate);
    }
    const sorted=[...groups.values()].sort((a,b)=>b.score-a.score||(micros(b.observed_at)>micros(a.observed_at)?1:micros(b.observed_at)<micros(a.observed_at)?-1:0)||a.id.localeCompare(b.id));
    return sorted;
  }
  function history(index,itemId,asOf) {
    return (index.data.entities[itemId]||[]).map(id=>index.data.versions[id])
      .map(v=>({...v,captures:v.captures.filter(i=>i<=asOf)})).filter(v=>v.captures.length)
      .sort((a,b)=>(micros(b.observed_at)>micros(a.observed_at)?1:micros(b.observed_at)<micros(a.observed_at)?-1:0)||a.id.localeCompare(b.id));
  }
  function sources(index,asOf,date=""){
    const allowed=snapshotFilter(index,asOf,date), bySource=new Map();
    function record(name){if(!bySource.has(name))bySource.set(name,{name,ids:new Set(),issues:0});return bySource.get(name);}
    for(const r of index.searchRows)if(r.v.captures.some(i=>allowed.has(i)))record(r.v.source).ids.add(r.v.item_id);
    for(const i of allowed)for(const issue of index.data.snapshots[i].issues)record(issue.source).issues++;
    return [...bySource.values()].map(x=>({name:x.name,identities:x.ids.size,issues:x.issues})).sort((a,b)=>a.name.localeCompare(b.name));
  }
  function savedCount(index,asOf,saved){
    return [...saved].filter(id=>history(index,id,asOf).length>0).length;
  }
  return {normalize,tokens,index,coverage,search,history,sources,savedCount,textAvailability,validateMembership,micros};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=RadarSearch;
