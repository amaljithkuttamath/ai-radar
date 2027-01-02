"""Render an inline curated research-method guide from already public receipts.

No network, raw corpus, model, retrieval or automatic recommendation. The
selected source metadata is joined to the exact pinned published repository
files; evidence sentences manually derived from these source checks.
"""
from __future__ import annotations
import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SOURCES = {
    "wide": ("replays/2026-12-30-wide/edition.json", "e078f8f3d66a8e2cf9df2a5f75f5e5296556031acb5f068725c595dfe61fcc86"),
    "wide_audit": ("replays/2026-12-30-wide/post-replay-audit-2027-01-02.json", "5c27536e5f74b702ca40f6b8161ef94b20b6d9e4e80380ccde672f1448a85c0c"),
    "revision": ("evals/decision_revision/loopnpo.json", "cad686236ffeacb382f4527ce5ace1c9f51d088c16a86ab3826bd4235405f3f3"),
    "revision_audit": ("replays/2027-01-02-independent-audit/loopnpo-post-capture-audit.json", "e8ef69071619aa92ccd9ad7a5dca62713056f60272f5f6c4764b95d58cf5f6ee"),
    "applied": ("evals/applied-research-demo/evidence.json", "acdb48531202c62c5aa831ee38bed3c08675a36793261808c8a5287aab29d880"),
}
# Deliberate editorial choices, not ranked output. All NEXT tests are proposals.
METHODS = [
    {
        "task": "Choose an evaluator or policy",
        "method": "Selection regret + uncertainty",
        "action": "ADOPT metric only",
        "baseline": "Rank candidates by correlation alone.",
        "finding": "Selection Regret: eight open-weight evaluator configurations, two real-robot benchmarks. On ArmnetBench, two evaluators with overlapping correlation intervals pick the winner versus a policy 12.5 success points worse. Later Jan 2 source reading: 95% interval 6.1–18.7 points.",
        "limit": "Neither correlation significant under permutation testing. Human reference needed; not a model or policy ranking.",
        "experiment": "Freeze held-out policy sets. Compare top-pick regret and correlation against human references; abstain if reference uncertainty prevents a useful choice.",
        "source": "wide",
        "key": "selection-regret",
        "audit": "wide_audit",
        "assertions": ["12.5", "6.1–18.7", "not a universal evaluator ranking"],
    },
    {
        "task": "Retrieve cross-referenced rules",
        "method": "BM25 first; graph expansion challenger",
        "action": "BASELINE",
        "baseline": "Flat BM25 with fixed reader and token budget.",
        "finding": "RegBench: 827 questions on DNV and US Basel regulations. On strict accuracy, GraphRAG local search falls 16–18 percentage points below BM25; HippoRAG is on par.",
        "limit": "Explicit cross-references; no implied obligations, temporal versions or adversarial ambiguity. No general retrieval winner.",
        "experiment": "Paired policy-document chains including broken links. Match reader and budget; score all required facts plus verdict, citation recall and abstention.",
        "source": "applied",
        "key": "arxiv:2612.49873",
        "assertions": ["827 questions", "GraphRAG local search 16–18 pp below BM25", "No implicit obligations, versioning/adversarial ambiguity"],
    },
    {
        "task": "Add long-lived agent memory",
        "method": "Mem0 vs flat retrieval, budget matched",
        "action": "TEST",
        "baseline": "Flat BM25 and document-order controls at matched evidence and total ingestion budgets.",
        "finding": "ProvGauge: 400 LoCoMo questions. Mem0 vs BM25 differs by +14.2 accuracy percentage points at the evidence-token tier and −7.2 at the separate ingestion-budget tier.",
        "limit": "Ten conversations; reuse and judge can alter ranking. Removal of 34 disputed keys leaves −5.2 points versus BM25, adjusted p=.074.",
        "experiment": "Sweep realistic turn reuse; separately match evidence-token and total ingestion-budget tiers. Compare held-out paired accuracy and total tokens within each tier; audit labels.",
        "source": "applied",
        "key": "arxiv:2612.43880",
        "assertions": ["400 LoCoMo questions", "Mem0 +14.2/+16.2 pp", "−7.2/−6.0 pp ingestion tier", "Ten conversations", "adjusted p=.074"],
    },
    {
        "task": "Speed up recurring multi-agent serving",
        "method": "Cache-affinity scheduling (Cast)",
        "action": "TEST · capture only",
        "baseline": "Agentix scheduler; same model, workload and hardware.",
        "finding": "Cast co-locates recurring agents for prefix KV reuse. Compared with Agentix across four workflows, authors report up to 44% lower mean call latency and up to 42% lower mean job completion time.",
        "limit": "Upper-end results from captured abstract; full-text and artifact access unassessed. No guarantee for cold prefixes, different loads or tail latency.",
        "experiment": "Compare warm/cold shared-prefix workloads. Log KV reuse, queue and p95 latency, memory pressure and completion; stop if tail latency regresses.",
        "source": "wide",
        "key": "arxiv:2612.46239",
        "assertions": ["four multi-agent workflows", "up to 44%", "up to 42%", "Agentix", "prefix KV reuse"],
    },
    {
        "task": "Recover from an interrupted tool call",
        "method": "Durable call ledger + queryable status",
        "action": "TEST",
        "baseline": "Direct retry or truthful uncertainty reporting without server status.",
        "finding": "HarnessCheck, later Jan 2 source reading: in the still-running remote-call case, truthful reporting alone leaves 21/29 repeats; adding queryable status yields 0/15 in each of two arms.",
        "limit": "Controlled scenarios, not a production duplicate-write rate. Local absence alone is not proof of non-execution.",
        "experiment": "Inject timeout before/after commit, running and ambiguous status. In a mock service, retry only after verified non-execution; count duplicate/missing writes and useful completion.",
        "source": "wide",
        "key": "arxiv:2612.46686",
        "audit": "wide_audit",
        "assertions": ["21/29 repeats", "0/15 in each of two arms", "local absence check"],
    },
    {
        "task": "Unlearn a target in looped language models",
        "method": "LoopNPO with multi-loop supervision",
        "action": "TEST · abstract version checked",
        "baseline": "Negative preference optimization (NPO) at loop 32, matched model and task.",
        "finding": "Huginn: supervision at loops 1, 2, 4, 8; authors report forgetting across all 64 loops and 62% less GPU time versus NPO at loop 32. Dec 31 and Jan 1 captured comparison sentence is unchanged.",
        "limit": "Later v1/v2 abstract comparison, not full-paper verification; absolute GPU time, uncertainty, retention and transfer unassessed in selected evidence.",
        "experiment": "Use a controlled forget/retain set; probe every user-queryable loop and measure retention plus GPU time. Reject adoption on a failed forget or utility gate.",
        "source": "revision",
        "key": "arxiv:2612.49111",
        "audit": "revision_audit",
        "assertions": ["supervision at loops 1, 2, 4, 8", "all 64 loops", "62% GPU-time saving", "same_numeric_claims_in_captured_abstracts"],
    },
]


def read_sources():
    result = {}
    for key, (rel, expected) in SOURCES.items():
        payload = (ROOT / rel).read_bytes()
        if hashlib.sha256(payload).hexdigest() != expected:
            raise ValueError(f"Source changed; audit before rendering: {rel}")
        result[key] = json.loads(payload) if rel.endswith(".json") else payload.decode()
    return result


def select(rows, key, value):
    matches = [r for r in rows if r.get(key) == value]
    if len(matches) != 1:
        raise ValueError(f"Expected one exact selected record: {key}={value}")
    return matches[0]


def catalog():
    source = read_sources()
    entries = []
    for method in METHODS:
        src, key = method["source"], method["key"]
        audit = method.get("audit")
        proof = []
        post = None
        previous = None
        if src == "applied":
            row = select(source[src]["evidence_rows"], "item_id", key)
            capture = row["capture"]
            item_id = row["item_id"]
            locator = capture["locator"]
            proof = [capture["span"]["sha256"]]
            post = row["post_capture"]
            searchable = json.dumps(row, ensure_ascii=False)
        elif src == "revision":
            row = source[src]
            if row["item_id"] != key or source[audit]["source_item"] != key:
                raise ValueError("Wrong revision identity")
            selected = select(row["observations"], "matching_source_version_post_capture", "v2")
            source_obs = select(source[audit]["observations"], "source_version_abstract_match", "v2")
            if selected["captured_body_sha256"] != source_obs["captured_body_sha256"] or selected["observed_at_utc"] != source_obs["observed_at"] or selected["matching_source_url"] != source_obs["comparison_url"]:
                raise ValueError("Revision metadata mismatch")
            old = select(row["observations"], "matching_source_version_post_capture", "v1")
            metric = select(selected["spans"], "field", "scope_and_metric")
            if metric["span_sha256"] != select(old["spans"],"field","scope_and_metric")["span_sha256"] or not source[audit]["comparison"]["same_numeric_claims_in_captured_abstracts"]:
                raise ValueError("Scoped metric no longer unchanged")
            capture = {"observation_id":selected["observation_id"],"observed_at":selected["observed_at_utc"],"body_sha256":selected["captured_body_sha256"]}
            item_id = key
            locator = selected["captured_locator"]
            proof = [metric["span_sha256"]]
            previous = {"date":old["observed_at_utc"][:10],"observation_id":old["observation_id"],"body_sha256":old["captured_body_sha256"],"matching_source_url":old["matching_source_url"],"metric_span_sha256":metric["span_sha256"]}
            post = {"checked":"2027-01-02","url":selected["matching_source_url"],"location":"v2 abstract comparison only (not full text)","status":"Later abstract-version comparison; not full-paper verification."}
            searchable = json.dumps(row, ensure_ascii=False)+json.dumps(source[audit],ensure_ascii=False)
        else:
            if src == "wide":
                if key.startswith("arxiv:"):
                    row = select([i for section in source[src]["sections"] for i in section["items"]], "item_id", key)
                else:
                    row = select(source[src]["deep"], "id", key)
            else:
                raise ValueError("Unknown method evidence source")
            receipts = row["receipts"]
            capture = receipts[0]
            item_id = capture["item_id"]
            locator = capture.get("captured_url", capture.get("source_url"))
            if any(r["item_id"] != item_id or r["observation_id"] != capture["observation_id"] or r["body_sha256"] != capture["body_sha256"] for r in receipts):
                raise ValueError("Mixed receipt provenance")
            proof = [r["span_sha256"] for r in receipts]
            searchable = json.dumps(row, ensure_ascii=False)
            if audit == "wide_audit":
                notes = [*source[audit]["deep_notes"], *source[audit]["discovery_notes"]]
                note = select(notes, "id", key)
                post = {"checked":"2027-01-02", "url":note["sources"][0]["url"], "location":note["sources"][0]["label"], "status":"Later source-reading qualification; not frozen capture."}
                searchable += note["text"]
        for anchor in method["assertions"]:
            if anchor.casefold() not in searchable.casefold():
                raise ValueError(f"Missing source-check anchor: {key}: {anchor}")
        if locator != "https://arxiv.org/abs/"+item_id.removeprefix("arxiv:"):
            raise ValueError("Wrong captured locator")
        entry = {k:v for k,v in method.items() if k not in {"assertions","key","source","audit"}}
        entry["capture"] = {"item_id":item_id,"url":locator,"observed_at":capture["observed_at"],"observation_id":capture["observation_id"],"body_sha256":capture["body_sha256"],"span_sha256s":proof}
        entry["post_capture"] = (None if post is None else {k:post[k] for k in ("checked","url","location","status")})
        if previous is not None:
            entry["previous_matching_span"] = previous
        entry["provenance"] = [SOURCES[src][0], *([SOURCES[audit][0]] if audit else [])]
        entries.append(entry)
    return {"schema_version":1,"mode":"curated_method_choice_guide_not_ranked", "research_scope":"Selected prior public receipt files; no raw corpus or live access.", "independent_replication":False,"proposals_executed":False,"entries":entries}


def render(data):
    h = html.escape
    lines = ['<section class="method-guide" id="method-guide" aria-labelledby="method-title">','<p class="kicker">METHOD CHOICE · SIX ENGINEERING TASKS</p>','<h3 id="method-title">What algorithm should I use, and where?</h3>','<p class="method-intro">Start with a strong baseline. These are scoped source-reported examples and proposed next tests, not a ranked list or replicated performance claims.</p>','<div class="method-grid">']
    for row in data["entries"]:
        c, post = row["capture"], row["post_capture"]
        lines.extend(['<article class="method-card">',
            f'<p class="method-task">{h(row["task"])}</p>',
            f'<h4>{h(row["method"])}</h4><span class="method-action">{h(row["action"])}</span>',
            f'<p><b>Compare against (proposed):</b> {h(row["baseline"])}</p>',
            f'<p><b>Evidence:</b> {h(row["finding"])}</p>',
            f'<p class="method-limit"><b>Limit:</b> {h(row["limit"])}</p>',
            f'<p class="method-next"><b>Next test (proposed):</b> {h(row["experiment"])}</p>',
            f'<div class="method-links"><a href="{h(c["url"],quote=True)}">Captured paper · {h(c["observed_at"][:10])} UTC</a>'])
        if post:
            lines.append(f'<a href="{h(post["url"],quote=True)}">Later source reading · {h(post["checked"])} · {h(post["location"])}</a>')
        else:
            lines.append('<span>Captured abstract only · later source reading unassessed</span>')
        if row.get("previous_matching_span"):
            previous=row["previous_matching_span"]
            lines.append(f'<a href="{h(previous["matching_source_url"],quote=True)}">Earlier matching v1 abstract · captured {h(previous["date"])}</a>')
        lines.extend(['</div>', '<details><summary>Exact capture provenance</summary>',
            f'<p>{h(c["observation_id"])}<br>Body SHA-256: {h(c["body_sha256"])}<br>Span SHA-256: {h(", ".join(c["span_sha256s"]))}</p>',
            '</details></article>'])
    lines.extend(['</div>','<p class="method-foot">Metrics are not interchangeable across tasks or papers; use matched controls within each experiment. Captured source links do not establish current artifact access. January 2 source reading is distinct from frozen capture. No proposed test in this guide has been executed.</p>','</section>'])
    return "\n".join(lines)


START = "<!-- GENERATED METHOD GUIDE START -->"
END = "<!-- GENERATED METHOD GUIDE END -->"


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = catalog()
    section = START+"\n"+render(data)+"\n"+END
    page = (HERE/"index.html").read_text()
    if START in page:
        expected = page.split(START,1)[0]+section+page.split(END,1)[1]
    else:
        anchor='<p class="note">Prospective Jan 2–4 evaluation protocol'
        if page.count(anchor)!=1:
            raise ValueError("Build-section insertion anchor missing")
        expected = page.replace(anchor,section+"\n"+anchor)
    payload=json.dumps(data,ensure_ascii=False,indent=2)+"\n"
    if args.check:
        if expected!=page or (HERE/"methods.json").read_text()!=payload:
            raise ValueError("Generated method guide or catalog stale")
    else:
        (HERE/"index.html").write_text(expected)
        (HERE/"methods.json").write_text(payload)


if __name__=="__main__":
    main()
