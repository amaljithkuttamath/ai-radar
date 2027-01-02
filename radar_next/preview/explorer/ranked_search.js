"use strict";
/*
 Optional, local lexical evidence discovery. Not a question answering model,
 semantic entailment scorer, confidence estimate or quality rank.
 BM25F-style field weighting is computed ONLY over observations eligible
 under the caller's explicit as-of/date/source/kind scope. Future corpus
 contents cannot affect IDF, average lengths, aliases or the result order.
*/
const RadarRankedSearch = (() => {
  const normalize = v => String(v ?? "").normalize("NFKC").toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, " ").trim();
  const words = v => normalize(v).split(/\s+/).filter(Boolean);
  const compact = v => words(v).join("");
  const whole = (text, phrase) => (" " + text + " ").includes(" " + phrase + " ");
  const STOP = new Set(("a an and are as at be been being by can could did do does doing for from had has "+
    "have having he her here him his how i if in into is it its may me might more most must my no "+
    "of on once only or other our out over own same she should so some such than that the their "+
    "them then there these they this those through to too under until up us very was we were what "+
    "when where which while who why will with would you your about across also among because both "+
    "between each further however versus vs explain distinguish compare contrast tell mention "+
    "captured capture recorded observation observations frozen collection corpus show shows "+
    "establish proof prove evidence justified conclusion").split(/\s+/));
  const MONTH = new Set("january jan february feb march mar april apr june jun july jul august aug september sep sept october oct november nov december dec may".split(" "));
  const K1=1.2, B=0.75, TITLE=3.0, ID=2.0, MAX_QUERY_LENGTH=1000;
  const HISTORY_FIELDS=["id","item_id","title","source","kind","body_sha","body_status","observed_at",
    "published_at","url","links"];

  // Keep the complete fractional precision of frozen UTC timestamps.
  function micros(value) {
    const m=/^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,6}))?(Z|[+-]\d{2}:\d{2})$/.exec(String(value));
    if(!m) throw Error("Timestamp must include timezone and valid microsecond precision");
    const millis=Date.parse(m[1]+m[3]);
    if(!Number.isFinite(millis))throw Error("Invalid timestamp");
    return BigInt(millis)*1000n+BigInt((m[2]||"").padEnd(6,"0"));
  }
  function freqs(xs) {
    const map=new Map();
    for(const x of xs)map.set(x,(map.get(x)||0)+1);
    return map;
  }
  function features(v, body) {
    const title=normalize(v.title), item=normalize(v.item_id), bodyText=normalize(body), source=normalize(v.source);
    const titleWords=words(title), itemWords=words(item), bodyWords=words(bodyText);
    const leaf=v.item_id.split(":").slice(1).join(":").split("/").filter(Boolean).pop()||"";
    const prefix=v.title.split(/[:—–(]/,1)[0];
    const aliases=[...new Set([compact(leaf),compact(prefix)])].filter(a=>a.length>=4&&/\p{L}/u.test(a)&&!STOP.has(a));
    return {v, body, title, item, bodyText, source, aliases,
      fields:[freqs(titleWords),freqs(itemWords),freqs(bodyWords)], lengths:[titleWords.length,itemWords.length,bodyWords.length]};
  }
  function index(data) {
    if(data.schema_version!==1||data.mode!=="private_frozen_full_corpus_search"||
       data.external_coverage!=="unassessed"||data.semantic_support!=="unassessed")
      throw Error("Unexpected private corpus contract");
    const cutoffs=data.snapshots.map(s=>micros(s.completed_at));
    if(cutoffs.some((time,i)=>i>0&&time<=cutoffs[i-1]))throw Error("Invalid snapshot chronology");
    const versions=Object.values(data.versions), ids=Object.keys(data.entities);
    const membership=Array(cutoffs.length).fill(0), rows=[];
    for(const v of versions) {
      if(!data.entities[v.item_id]?.includes(v.id)||!Array.isArray(v.captures)||!v.captures.length||
         new Set(v.captures).size!==v.captures.length||
         (v.body_status==="captured"&&!(v.body_sha in data.bodies)))throw Error("Invalid observation reference");
      const observed=micros(v.observed_at);
      for(const i of v.captures) {
        if(!Number.isInteger(i)||i<0||i>=cutoffs.length||observed>cutoffs[i])
          throw Error("Out-of-cutoff observation membership");
        membership[i]++;
      }
      // Never tokenize withheld or empty bodies, even if a matching key exists.
      const body=v.body_status==="captured"?data.bodies[v.body_sha]:"";
      if(typeof body!=="string")throw Error("Invalid captured body");
      rows.push(features(v,body));
    }
    if(ids.length!==data.counts.identities||versions.length!==data.counts.unique_observations||
      membership.reduce((a,b)=>a+b,0)!==data.counts.memberships||
      membership.some((n,i)=>n!==data.snapshots[i].count))throw Error("Corpus count mismatch");
    return {data,cutoffs,rows};
  }
  function scope(index, opts) {
    const cutoff=Number(opts.asOf);
    if((typeof opts.asOf!=="number"&&typeof opts.asOf!=="string")||
       (typeof opts.asOf==="string"&&!/^\d+$/.test(opts.asOf))||!Number.isInteger(cutoff)||
       cutoff<0||cutoff>=index.cutoffs.length)throw Error("Explicit valid asOf snapshot index required");
    const allowed=new Set(index.data.snapshots.map((s,i)=>({s,i}))
      .filter(({s,i})=>i<=cutoff&&(!opts.date||s.date===opts.date)).map(({i})=>i));
    const eligible=[];
    for(const row of index.rows) {
      const v=row.v;
      if((opts.source&&v.source!==opts.source)||(opts.kind&&v.kind!==opts.kind))continue;
      const captures=v.captures.filter(i=>allowed.has(i)).sort((a,b)=>a-b);
      if(!captures.length||micros(v.observed_at)>index.cutoffs[cutoff])continue;
      eligible.push({row,captures});
    }
    return {cutoff,allowed,eligible};
  }
  function intent(query, mode="auto") {
    if(!["auto","lookup","ranked"].includes(mode))throw Error("Unknown search mode");
    const raw=String(query??"").trim(), ts=words(raw);
    if(!raw)return "browse";
    if(mode!=="auto")return mode;
    if(/^[a-z][a-z0-9_]*:\S+$/i.test(raw)||/^https:\/\/\S+$/i.test(raw))return "lookup";
    return ts.length>5||(/\?/.test(raw)&&ts.length>2)?"ranked":"lookup";
  }
  function rankedTerms(query) {
    const ts=words(query);
    // Date labels are search context, not automatic date filters: the dropdown
    // is the only temporal-scope mechanism. Suppress month-adjacent dates and
    // standalone years; keep model numbers in nearby names.
    return [...new Set(ts.filter((t,i)=>{
      if(STOP.has(t)||MONTH.has(t))return false;
      if(/^\d{4}$/.test(t)&&Number(t)>=1900&&Number(t)<=2200)return false;
      if(/^\d{1,2}$/.test(t)&&(MONTH.has(ts[i-1])||MONTH.has(ts[i+1])))return false;
      // ISO date triplets: query words only, do not infer a temporal filter.
      if(/^\d{1,2}$/.test(t)&&(/^20\d\d$/.test(ts[i-1]||"")||/^20\d\d$/.test(ts[i-2]||"")))return false;
      return t.length>1||/^\d$/.test(t);
    }))];
  }
  function phrases(query) {
    const ts=words(query), values=new Set();
    for(let i=0;i<ts.length;i++)for(let j=i+1;j<=Math.min(i+6,ts.length);j++) {
      const part=ts.slice(i,j).join("");
      if(part.length>=4&&!STOP.has(part))values.add(part);
    }
    return values;
  }
  function rankStats(scopedRows, queryTerms) {
    // DF by distinct identity (not repeated appearances), over eligible rows
    // ONLY. Mean field lengths over all eligible observation versions.
    const hits=new Map(queryTerms.map(t=>[t,new Set()]));
    const sums=[0,0,0], entities=new Set();
    for(const {row} of scopedRows) {
      entities.add(row.v.item_id);
      row.lengths.forEach((n,i)=>sums[i]+=n);
      for(const t of queryTerms)if(row.fields.some(f=>f.has(t)))hits.get(t).add(row.v.item_id);
    }
    const n=entities.size, idf=new Map();
    for(const t of queryTerms) {
      const df=hits.get(t).size;
      idf.set(t,df?Math.log(1+(n-df+0.5)/(df+0.5)):0);
    }
    return {idf,avg:sums.map(n=>n/Math.max(1,scopedRows.length)),identities:n};
  }
  function rankedScore(row, terms, phraseSet, stats) {
    let score=0;
    const matched=[];
    for(const term of terms) {
      let f=0;
      row.fields.forEach((freq,i)=>{
        const count=freq.get(term)||0;
        const normalizer=1-B+B*row.lengths[i]/Math.max(1,stats.avg[i]);
        f+=([TITLE,ID,1][i])*count/normalizer;
      });
      if(f>0) {
        matched.push(term);
        score+=stats.idf.get(term)*(K1+1)*f/(K1+f);
      }
    }
    const alias=row.aliases.filter(a=>phraseSet.has(a)).sort((a,b)=>b.length-a.length||a.localeCompare(b))[0]||"";
    // Generic format-insensitive alias boost only; no names or query-specific rules.
    if(alias)score+=12+Math.min(20,alias.length*0.5);
    if(matched.length<Math.min(2,terms.length)&&!alias)return null;
    if(!matched.length&&!alias)return null;
    return {score,matched,alias,match:alias?"Ranked lexical + name text match":"Ranked lexical evidence · not an answer"};
  }
  function lookupScore(row, raw, query, terms, direct) {
    if(direct.length) {
      if(!direct.includes(row.v.item_id))return null;
      return {score:100,matched:[],alias:"",match:row.v.item_id===raw?
        "Exact captured ID":"Exact captured URL match · candidate identity"};
    }
    const alias=row.aliases.includes(compact(query));
    let score=0;
    const matched=[];
    for(const t of terms) {
      const title=whole(row.title,t), item=whole(row.item,t), body=whole(row.bodyText,t), source=whole(row.source,t);
      if(!title&&!item&&!body&&!source&&!alias)return null;
      if(title||item||body||source)matched.push(t);
      score+=(title?6:0)+(item?4:0)+(body?1:0)+(source?1:0);
    }
    score+=(query===row.item?50:0)+(query===row.title?35:0)+(alias?28:0)+
      (whole(row.title,query)?15:0)+(whole(row.bodyText,query)?3:0);
    return {score,matched,alias:alias?compact(query):"",
      match:alias?"Name/alias text match · identity unverified":
        (whole(row.title,query)||whole(row.bodyText,query)?"Exact phrase":"All lexical terms")};
  }
  function excerpt(body, matched, length=200) {
    const lower=body.toLowerCase();
    let where=-1;
    for(const term of [...matched].sort((a,b)=>b.length-a.length||a.localeCompare(b))) {
      if(term.length>=3)where=lower.indexOf(term);
      if(where>=0)break;
    }
    if(!body)return "";
    const start=Math.max(0,where<0?0:where-45);
    return (start?"…":"")+body.slice(start,start+length).trim()+(start+length<body.length?"…":"");
  }
  function search(index, opts) {
    const scoped=scope(index,opts), raw=String(opts.query??"").trim();
    if(raw.length>MAX_QUERY_LENGTH)throw Error("Search query too long");
    const mode=intent(raw,opts.mode||"auto");
    const limit=opts.limit===undefined?50:Number(opts.limit);
    if(!Number.isInteger(limit)||limit<1||limit>2000)throw Error("Invalid result limit");
    const query=normalize(raw), terms=mode==="ranked"?rankedTerms(raw):[...new Set(words(raw))];
    const phraseSet=mode==="ranked"?phrases(raw):new Set();
    const stats=mode==="ranked"?rankStats(scoped.eligible,terms):null;
    // An exact raw ID or exact URL in the selected scope receives priority and
    // cannot be replaced by similarly punctuated identifiers. Multiple IDs
    // with the same exact URL remain distinguishable.
    const direct=mode==="lookup"?[...new Set(scoped.eligible.filter(({row})=>
      row.v.item_id===raw||row.v.url===raw).map(({row})=>row.v.item_id))]:[];
    const groups=new Map();
    if(mode==="lookup"&&!query&&!direct.length)return {intent:mode,results:[],scope:{eligibleVersions:scoped.eligible.length}};
    for(const {row,captures} of scoped.eligible) {
      const v=row.v;
      const result=mode==="browse"?{score:0,matched:[],alias:"",match:"Captured"}:
        mode==="ranked"?rankedScore(row,terms,phraseSet,stats):lookupScore(row,raw,query,terms,direct);
      if(!result)continue;
      const candidate={id:v.item_id,version:v.id,title:v.title,source:v.source,kind:v.kind,
        date:index.data.snapshots[captures[captures.length-1]].date,observed_at:v.observed_at,
        score:Math.round(result.score*1e6)/1e6,match:result.match,matched_terms:result.matched,
        matched_alias_text:result.alias,excerpt:excerpt(row.body,result.matched),body_status:v.body_status,
        captures:[...captures],ranking_basis:"scope_local_lexical_matching_not_confidence",
        _score:result.score};
      const prev=groups.get(v.item_id);
      if(!prev||candidate._score>prev._score||candidate._score===prev._score&&
          (micros(candidate.observed_at)>micros(prev.observed_at)||
           micros(candidate.observed_at)===micros(prev.observed_at)&&candidate.version.localeCompare(prev.version)<0))
        groups.set(v.item_id,candidate);
    }
    const all=[...groups.values()].sort((a,b)=>b._score-a._score||
      (micros(a.observed_at)>micros(b.observed_at)?-1:micros(a.observed_at)<micros(b.observed_at)?1:0)||
      a.id.localeCompare(b.id));
    const results=all.slice(0,limit).map(({_score,...r})=>r);
    return {intent:mode,results,totalMatchedIdentities:all.length,
      scope:{asOf:scoped.cutoff,date:opts.date||"",source:opts.source||"",kind:opts.kind||"",
        eligibleVersions:scoped.eligible.length,eligibleIdentities:new Set(scoped.eligible.map(({row})=>row.v.item_id)).size},
      interpretation:"lexical evidence discovery only; explicit dropdowns define date/source scope; inspect exact source versions; no answer, entailment or synonym guarantee"};
  }
  function history(index,itemId,opts) {
    const {eligible}=scope(index,opts);
    return eligible.filter(({row})=>row.v.item_id===itemId).map(({row,captures})=>{
      const v=Object.fromEntries(HISTORY_FIELDS.filter(key=>key in row.v).map(key=>[key,row.v[key]]));
      return {...v,captures:[...captures]};
    }).sort((a,b)=>(micros(a.observed_at)>micros(b.observed_at)?-1:micros(a.observed_at)<micros(b.observed_at)?1:0)||
      a.id.localeCompare(b.id));
  }
  return {index,search,history,intent,normalize};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=RadarRankedSearch;

