"use strict";
const RadarThemes=(()=>{
const norm=x=>String(x||"").normalize("NFKC").toLowerCase().replace(/[^\p{L}\p{N}]+/gu," ").trim();
function prepare(g,t){
 if(g.schema_version!==1||g.graph_kind!=="exploratory_lexical_theme_map_not_semantic_citation_or_quality"||g.external_coverage!=="unassessed"||t.schema_version!==1||t.graph_compact_sha256!==g.compact_sha256)throw Error("Unknown graph/title map contract");
 const nodes=new Map(g.nodes.map(n=>[n.id,n]));
 if(nodes.size!==g.counts.admitted_nodes||Object.keys(t.titles).length!==g.counts.distinct_exact_ids||g.excluded.length!==g.counts.excluded_nodes||
 g.communities.length!==g.counts.communities_size_ge_2||g.edges.length!==g.counts.lexical_edges||g.exploration_edges.length!==g.counts.exploration_edges_at_min_threshold)throw Error("Graph count mismatch");
 if([...nodes.keys(),...g.excluded.map(x=>x.item_id)].some(id=>!t.titles[id]))throw Error("Missing exact title join");
 const clusters=g.communities.map(c=>{
   if(c.size!==c.member_ids.length||c.size>29||c.member_ids.some(id=>nodes.get(id)?.community_id!==c.id))throw Error("Invalid selected-community membership");
   const set=new Set(c.member_ids);
   const edges=g.exploration_edges.filter(e=>set.has(e.source)&&set.has(e.target));
   if(edges.filter(e=>e.default_community_edge).length!==c.edge_count)throw Error("Community edge count mismatch");
   const text=norm(c.title_terms.map(x=>x.term).join(" ")+" "+c.member_ids.map(id=>t.titles[id].title+" "+id).join(" ")+" "+Object.keys(c.source_counts).join(" "));
   return {...c,edges,text};
 });
 return {g,t,nodes,clusters};
}
function filter(i,query,source,size){
 const terms=norm(query).split(/\s+/).filter(Boolean);
 return i.clusters.filter(c=>terms.every(term=>c.text.includes(term))&&(!source||c.source_counts[source])&&
 (!size||size==="small"&&c.size<=4||size==="medium"&&c.size>=5&&c.size<=9||size==="large"&&c.size>=10));
}
function selected(i,id,threshold){
 const c=i.clusters.find(c=>c.id===id);
 if(!c)return null;
 const edges=c.edges.filter(e=>e.cosine>=threshold);
 return {community:c,nodes:c.member_ids.map(id=>({...i.nodes.get(id),title:i.t.titles[id].title,capture_date:i.t.titles[id].date})),edges};
}
function layout(view){
 // Deterministic force layout on the default (not lower-threshold) edges only.
 // Positions express visual convenience, not similarity or quality magnitudes.
 const count=view.nodes.length;
 const points=view.nodes.map((n,i)=>({id:n.id,x:350+205*Math.cos(2*Math.PI*i/count-Math.PI/2),y:260+190*Math.sin(2*Math.PI*i/count-Math.PI/2)}));
 const map=new Map(points.map((p,i)=>[p.id,i]));
 const edges=view.community.edges.filter(e=>e.default_community_edge);
 for(let step=0;step<100;step++){
   const forces=points.map(()=>[0,0]);
   for(let a=0;a<count;a++)for(let b=a+1;b<count;b++){
     const dx=points[a].x-points[b].x,dy=points[a].y-points[b].y,d2=Math.max(dx*dx+dy*dy,9);
     const scale=10000/(d2*Math.sqrt(d2));
     forces[a][0]+=dx*scale;forces[a][1]+=dy*scale;forces[b][0]-=dx*scale;forces[b][1]-=dy*scale;
   }
   for(const edge of edges){
     const a=map.get(edge.source), b=map.get(edge.target), dx=points[b].x-points[a].x,dy=points[b].y-points[a].y,d=Math.max(Math.hypot(dx,dy),1);
     const scale=(d-105)*.022/d;
     forces[a][0]+=dx*scale;forces[a][1]+=dy*scale;forces[b][0]-=dx*scale;forces[b][1]-=dy*scale;
   }
   const damp=1-step/160;
   points.forEach((p,k)=>{
    const fx=forces[k][0]+(350-p.x)*.012,fy=forces[k][1]+(260-p.y)*.012;
    p.x=Math.max(35,Math.min(665,p.x+Math.max(-11,Math.min(11,fx))*damp));
    p.y=Math.max(35,Math.min(485,p.y+Math.max(-11,Math.min(11,fy))*damp));
   });
 }
 return new Map(points.map((p,i)=>[p.id,{x:+p.x.toFixed(2),y:+p.y.toFixed(2),number:i+1}]));
}
return {prepare,filter,selected,layout};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=RadarThemes;
