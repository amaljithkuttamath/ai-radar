"use strict";
/* Optional UI adapter: no ranking changes relative to ranked_search.js.
   User must explicitly choose ranked lexical research leads. Keyword lookup
   remains the default in the existing Explorer. Date language is not parsed
   into an answer or filter; caller's as-of/date dropdowns are authoritative. */
const RadarRankedResearchLeads = (() => {
  const base=typeof module!=="undefined"&&module.exports?require("./ranked_search.js"):RadarRankedSearch;
  const TEMPORAL=new Set((
    "a an and as at about before after between by date dates days day earlier earliest end "+
    "first from in january jan february feb march mar april apr may june jun july jul august aug "+
    "september sep sept october oct november nov december dec last latest later month months next "+
    "of on period prior recent recently since snapshot snapshots start the then through till time "+
    "times today tomorrow yesterday to until versus vs week weeks when year years "+
    "monday mon tuesday tue tues wednesday wed thursday thu thurs friday fri saturday sat sunday sun "+
    "this that these those up what which did were was is are show list me please utc gmt"
  ).split(/\s+/));
  const GUIDANCE="Choose the as-of/date dropdown and enter a paper name, project, topic or other substantive evidence terms.";
  const CAUTION="Ranked lexical research leads only. No answers, contradiction resolution, semantic confidence, earliest/latest resolution, or automatic interpretation of query dates. Examine exact versions in the selected scope.";
  function topicTokens(query){
    const withoutIsoDates=String(query??"").replace(/\b\d{4}-\d{2}-\d{2}(?:[Tt]\d{2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?(?:[Zz]|[+-]\d{2}:\d{2})?)?\b/g," ");
    return base.normalize(withoutIsoDates).split(/\s+/).filter(Boolean).filter(t=>!TEMPORAL.has(t)&&
      !/^\d+(?:st|nd|rd|th)?$/i.test(t));
  }
  function search(index,opts) {
    if(opts.mode!=="ranked")throw Error("Explicit ranked research leads opt-in required");
    const cutoff=Number(opts.asOf), raw=String(opts.query??"").trim();
    if((typeof opts.asOf!=="number"&&typeof opts.asOf!=="string")||
        (typeof opts.asOf==="string"&&!/^\d+$/.test(opts.asOf))||!Number.isInteger(cutoff)||
        cutoff<0||cutoff>=index.cutoffs.length)throw Error("Explicit valid asOf snapshot required");
    // Numeric exact platform identifiers can still be meaningful if they have
    // an explicit namespace; all-numeric dates without namespace are not.
    if(!topicTokens(raw).length)return {
      status:"needs_topic",intent:"ranked_research_leads",results:[],totalMatchedIdentities:0,
      scope:{asOf:cutoff,date:opts.date||"",source:opts.source||"",kind:opts.kind||""},
      displayLabel:"Ranked lexical research leads",guidance:GUIDANCE,interpretation:CAUTION};
    const result=base.search(index,{...opts,mode:"ranked"});
    return {...result,status:result.results.length?"research_leads":"no_lexical_leads",
      intent:"ranked_research_leads",displayLabel:"Ranked lexical research leads",
      guidance:result.results.length?"":GUIDANCE,interpretation:CAUTION,
      temporal_scope_basis:"explicit dropdowns only; query dates and earliest/latest words not resolved"};
  }
  return {index:base.index,search,history:base.history,topicTokens,GUIDANCE,CAUTION};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=RadarRankedResearchLeads;

