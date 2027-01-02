"use strict";
const $ = id => document.getElementById(id);
const el = (name, text, klass) => {
  const node = document.createElement(name);
  if (text !== undefined) node.textContent = text;
  if (klass) node.className = klass;
  return node;
};
const stateLabel = t => {
  if (t.state.startsWith("not_observed")) return "Not observed · current status unknown";
  if (t.body_change === "captured_body_changed") return "Reobserved · captured text changed";
  if (t.body_change === "same_body") return "Reobserved · identical captured text";
  if (t.state === "first_seen_in_window") return "First captured in this window";
  return "Observed · comparison unassessed";
};
function section(label, text, klass="segment") {
  const item=el("div",undefined,klass);
  item.append(el("h3",label),el("p",text));
  return item;
}
function sourceLink(url, label) {
  const parsed=new URL(url);
  if(parsed.protocol!=="https:" || parsed.username || parsed.password) throw Error("Invalid source URL");
  const link=el("a",label); link.href=parsed.href; link.target="_blank"; link.rel="noopener noreferrer"; return link;
}
function render(q) {
  $("status").textContent=q.topic;
  $("track-select").value=q.id;
  $("tracks").querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.id===q.id)));
  const question=el("h2",q.question); question.id="question";
  const verdict=el("p",q.verdict,"verdict "+q.tone);
  const segments=el("div",undefined,"segments");
  const delta=section("What changed in capture",q.delta);
  q.changes.forEach(change=>{
    const diff=el("div",undefined,"diff");
    const old=el("span"); old.append(change.before?el("del",change.before):el("small","No prior token"));
    const next=el("span"); next.append(el("ins",change.after));
    diff.append(old,el("span","→"),next); delta.append(diff);
  });
  segments.append(section("Previous known state",q.prior),delta);
  const action=section("What would change our next action?",q.action,"action");
  const unknown=el("p","Unresolved: "+q.unknown,"unknown");
  const history=el("section",undefined,"history"); history.append(el("h3","Dated capture history"));
  const list=el("ol",undefined,"timeline");
  q.timeline.forEach(t=>{
    const item=el("li"); const date=el("time",t.date); date.dateTime=t.date;
    const body=el("div"); body.append(el("strong",stateLabel(t),t.state.startsWith("not_observed")?"missing":""));
    body.append(el("small",t.body_sha256?"Captured via "+t.source+" · body "+t.body_sha256.slice(0,16):"Partial collection · absence is not deletion"));
    item.append(date,body);list.append(item);
  });
  history.append(list);
  const sources=el("section",undefined,"sources"); sources.append(el("h3","Inspect source evidence"),sourceLink(q.url,q.source_label));
  const proof=el("details");proof.append(el("summary","Show exact captured excerpts and receipts"));
  q.receipts.forEach(r=>{
    const quote=el("blockquote",undefined,"evidence");
    quote.append(el("small",r.date+" · "+r.source),el("p",r.text),el("small","Offsets "+r.start+"–"+r.end+" · span SHA-256 "+r.sha256),el("small","Body "+r.body_sha256),el("small",r.observation));
    proof.append(quote);
  });sources.append(proof);
  $("content").replaceChildren(question,verdict,segments,action,unknown,history,sources);
}
async function start(){
  const res=await fetch("questions.json"); if(!res.ok)throw Error("Fixture unavailable");
  const data=await res.json();
  if(data.schema_version!==1 || data.mode!=="curated_frozen_question_tracks" || data.external_coverage!=="unassessed" || !data.queries.length) throw Error("Unknown fixture contract");
  $("scope").textContent=data.window_start.slice(0,10)+" → "+data.window_end.slice(0,10)+" UTC · "+data.snapshot_ids.length+" partial collections · external coverage unassessed";
  $("hashes").textContent="Capture graph SHA-256: "+data.graph_sha256+" · Question fixture SHA-256: "+data.fixture_sha256+" · cutoff "+data.as_of;
  for (const q of data.queries){
    const btn=el("button",q.label,"track");btn.type="button";btn.dataset.id=q.id;btn.setAttribute("aria-pressed","false");btn.setAttribute("aria-controls","answer");
    btn.append(el("small",q.topic));btn.addEventListener("click",()=>render(q));$("tracks").append(btn);
    const option=el("option",q.label); option.value=q.id; $("track-select").append(option);
  }
  $("track-select").addEventListener("change",()=>{const selected=data.queries.find(q=>q.id===$("track-select").value); if(selected)render(selected);});
  render(data.queries[0]);
}
start().catch(()=>{$("status").textContent="Frozen question evidence could not be loaded. No answer is available.";});
