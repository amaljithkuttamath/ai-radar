"use strict";
/* Pure, deterministic local lexical retrieval. No model, popularity, or network. */
const RadarSearch = (() => {
  const normalize = value => String(value || "").normalize("NFKC").toLowerCase().replace(/[^\p{L}\p{N}]+/gu," ").trim();
  const tokens = text => normalize(text).split(/\s+/).filter(Boolean);
  const whole = (text, phrase) => (" "+text+" ").includes(" "+phrase+" ");
  const compact = value => tokens(value).join("");
  function index(data) {
    if (data.schema_version!==1 || data.mode!=="private_frozen_full_corpus_search" || data.external_coverage!=="unassessed" || data.semantic_support!=="unassessed") throw Error("Unexpected corpus contract");
    const ids=Object.keys(data.entities), versions=Object.values(data.versions);
    const count=Array(data.snapshots.length).fill(0);
    for (const v of versions) {
      if (!data.entities[v.item_id]?.includes(v.id) || v.body_status==="captured" && !(v.body_sha in data.bodies) || !v.captures.length) throw Error("Invalid observation reference");
      v.captures.forEach(i=>{if(i<0||i>=count.length)throw Error("Invalid capture reference");count[i]++});
    }
    if(ids.length!==data.counts.identities || versions.length!==data.counts.unique_observations || count.some((n,i)=>n!==data.snapshots[i].count) || count.reduce((a,b)=>a+b,0)!==data.counts.memberships) throw Error("Corpus count mismatch");
    const searchRows=versions.map(v=>{
      const body=data.bodies[v.body_sha]||"";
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
      if(!existing||candidate.score>existing.score||candidate.score===existing.score&&candidate.observed_at>existing.observed_at)
        groups.set(v.item_id,candidate);
    }
    const sorted=[...groups.values()].sort((a,b)=>b.score-a.score||b.observed_at.localeCompare(a.observed_at)||a.id.localeCompare(b.id));
    return sorted;
  }
  function history(index,itemId,asOf) {
    return (index.data.entities[itemId]||[]).map(id=>index.data.versions[id])
      .map(v=>({...v,captures:v.captures.filter(i=>i<=asOf)})).filter(v=>v.captures.length)
      .sort((a,b)=>b.observed_at.localeCompare(a.observed_at)||a.id.localeCompare(b.id));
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
  return {normalize,tokens,index,coverage,search,history,sources,savedCount};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=RadarSearch;
