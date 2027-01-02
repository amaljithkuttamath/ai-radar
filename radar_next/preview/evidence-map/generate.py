"""Static, offline rendering of the exact published Dec30 diagnostic receipts."""
from __future__ import annotations

import json
import re
from collections import Counter
from hashlib import sha256
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
INPUT = HERE.parent.parent / "evals" / "semantic_review_dev_dec30_0727"
PINS = {
    "challenges.json": "205c92b2a8ec1fa020ee454bb32be5037f5e7a7043a80ab09edc57a353b990f3",
    "gold.json": "fdda80c25e7e6f35203728958997827da89cd6a8bf32d05a82810349cd3fff41",
    "predictions.json": "f5eb808f6a51a14c0c754ec11d1a3f21584728df64067734e7ba9265275d1214",
    "scores.json": "8c9d7f1448bee1ddfaf759c0d828be7c28c3b1a9a797986f26e349a9f18efd45",
}
LABELS = {"entailed", "contradicted", "insufficient"}
HEX = re.compile(r"[0-9a-f]{64}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return sha256(value).hexdigest()


def load(path=INPUT):
    result = {}
    for name, expected in PINS.items():
        raw = (path / name).read_bytes()
        require(digest(raw) == expected, f"input hash mismatch: {name}")
        result[name] = json.loads(raw)
    return result


def unique(rows, key):
    result = {row[key]: row for row in rows}
    require(len(result) == len(rows), "duplicate IDs")
    return result


def compile_graph(data):
    challenges = unique(data["challenges.json"]["challenges"], "id")
    gold = data["gold.json"]["gold"]
    pairs = data["gold.json"]["pairs"]
    predictions = unique(data["predictions.json"]["predictions"], "id")
    scores = unique(data["scores.json"]["scores"], "id")
    require(len(challenges) == 12 and len(pairs) == 6
            and set(challenges) == set(gold) == set(predictions) == set(scores), "ID mismatch")
    require(data["predictions.json"]["challenge_sha256"] == PINS["challenges.json"], "challenge binding")
    require(all(data["scores.json"]["sha256"].get(name) == PINS[name]
                for name in ("challenges.json", "gold.json", "predictions.json")), "score binding")
    nodes, edges, clusters = {}, [], []
    claims_seen = set()

    def node(id_, kind, **fields):
        value = {"id": id_, "type": kind, **fields}
        require(id_ not in nodes or nodes[id_] == value, "inconsistent repeated node")
        nodes[id_] = value
        return id_

    def edge(a, b, kind, record):
        require(a in nodes and b in nodes, "edge endpoint missing")
        e = {"from": a, "to": b, "type": kind, "record": record}
        require(e not in edges, "duplicate edge")
        edges.append(e)

    for pair_id, pair in sorted(pairs.items()):
        require(re.fullmatch(r"E0[1-6]", pair_id), "unsafe pair id")
        ids = pair["claim_ids"]
        require(len(ids) == 2 and len(set(ids)) == 2 and not claims_seen.intersection(ids), "invalid pair")
        claims_seen.update(ids)
        cluster = {"pair_id": pair_id, "question": pair["question"], "claim_ids": []}
        previous = None
        for ix, claim_id in enumerate(ids):
            require(re.fullmatch(r"[0-9a-f]{16}", claim_id), "unsafe claim ID")
            c, g, p, score = challenges[claim_id], gold[claim_id], predictions[claim_id], scores[claim_id]
            s = c["source"]
            item = s["item_id"]
            require(item == pair["source_id"] == g["source_id"]
                    and g["question_id"] == score["question_id"] == pair_id, "source/pair binding")
            require(re.fullmatch(r"arxiv:\d{4}\.\d{4,5}", item)
                    and s["url"] == "https://arxiv.org/abs/" + item.split(":")[1], "unexpected source link")
            require(all(HEX.fullmatch(s[k]) for k in ("body_sha256", "raw_record_sha256")), "invalid source digest")
            source_id = node("source:" + item, "captured_source_receipt", **{k: v for k, v in s.items() if k != "spans"})
            cluster["source_node"] = source_id
            cn = node("claim:" + claim_id, "authored_claim", text=c["claim"], claim_id=claim_id,
                      authored_role="Reference wording" if ix == 0 else "Altered wording", pair_id=pair_id)
            cluster["claim_ids"].append(cn)
            edge(source_id, cn, "source_supplied_for_claim", f"challenges.json:{claim_id}.source")
            span_ids = {}
            require(len(s["spans"]) == 2, "expected two supplied spans")
            for t in s["spans"]:
                sid = t["span_id"]
                require(type(t["start"]) is int and type(t["end"]) is int and 0 <= t["start"] < t["end"]
                        and len(t["text"]) == t["end"]-t["start"]
                        and digest(t["text"].encode("utf-8")) == t["sha256"]
                        and digest((item+str(t["start"])+str(t["end"])).encode())[:12] == sid,
                        "span receipt mismatch")
                require(sid not in span_ids, "duplicate span")
                sn = "span:" + sid
                new = sn not in nodes
                node(sn, "supplied_exact_excerpt_receipt", source_node=source_id, **t)
                if new:
                    edge(source_id, sn, "source_record_supplies_excerpt", f"challenges.json:{claim_id}.source.spans")
                edge(cn, sn, "claim_supplied_excerpt", f"challenges.json:{claim_id}.source.spans")
                span_ids[sid] = sn
            require(g["verdict"] == g["whole_sentence_verdict"] in LABELS and p["verdict"] in LABELS
                    and score["target"] == g["verdict"] and score["predicted"] == p["verdict"]
                    and score["label_match"] == (g["verdict"] == p["verdict"]), "label receipt mismatch")
            rn = node("reported:" + claim_id, "reviewer_declared_verdict", verdict=p["verdict"],
                      reason=p["reason"], provenance="same-family context-separated reviewer; unauthenticated")
            gn = node("gold:" + claim_id, "author_diagnostic_gold_label", verdict=g["verdict"],
                      reason=g["reason"], provenance="author-created diagnostic label; not human gold")
            edge(cn, rn, "reviewer_declared_verdict_for_claim", f"predictions.json:{claim_id}")
            edge(cn, gn, "diagnostic_gold_label_for_claim", f"gold.json:{claim_id}")
            for n, field, typ, obj, path in (
                (rn, "minimal_span_ids", "reviewer_declared_minimum_excerpt", p, "predictions.json"),
                (rn, "contradiction_span_ids", "reviewer_declared_contradicting_excerpt", p, "predictions.json"),
                (gn, "minimum_evidence_span_ids", "gold_declared_minimum_excerpt", g, "gold.json"),
                (gn, "whole_sentence_context_span_ids", "gold_declared_context_excerpt", g, "gold.json"),
            ):
                refs = obj[field]
                require(len(refs) == len(set(refs)) and set(refs) <= set(span_ids), "foreign/duplicate excerpt reference")
                for ref in refs:
                    edge(n, span_ids[ref], typ, f"{path}:{claim_id}.{field}")
            require(score["minimum_set_covered"] == (set(g["minimum_evidence_span_ids"]) <= set(p["minimal_span_ids"])),
                    "minimum coverage score mismatch")
            if p["verdict"] == "contradicted":
                require(score["contradiction_set_matches"] == (set(p["contradiction_span_ids"])
                        == set(g["minimum_evidence_span_ids"])), "contradiction score mismatch")
            if previous:
                edge(previous, cn, "author_defined_wording_pair", f"gold.json:pairs.{pair_id}.claim_ids")
            previous = cn
        clusters.append(cluster)
    require(claims_seen == set(challenges), "unpaired claims")
    counts = Counter(n["type"] for n in nodes.values())
    edge_counts = Counter(e["type"] for e in edges)
    require(counts == {"captured_source_receipt": 6, "supplied_exact_excerpt_receipt": 12, "authored_claim": 12,
                       "reviewer_declared_verdict": 12, "author_diagnostic_gold_label": 12}, "node count mismatch")
    expected_edge_counts = {"source_supplied_for_claim": 12, "source_record_supplies_excerpt": 12,
                            "claim_supplied_excerpt": 24, "reviewer_declared_verdict_for_claim": 12,
                            "diagnostic_gold_label_for_claim": 12, "reviewer_declared_minimum_excerpt": 18,
                            "reviewer_declared_contradicting_excerpt": 4, "gold_declared_minimum_excerpt": 18,
                            "gold_declared_context_excerpt": 24, "author_defined_wording_pair": 6}
    require(edge_counts == expected_edge_counts, "edge count mismatch")
    actual_metrics = {"claims": len(challenges), "source_clusters": len(pairs),
                      "labels_match": sum(s["label_match"] is True for s in scores.values()),
                      "minimum_sets_covered": sum(s["minimum_set_covered"] is True for s in scores.values()),
                      "contradicted_cases": sum(p["verdict"] == "contradicted" for p in predictions.values()),
                      "contradictions_exact": sum(s["contradiction_set_matches"] is True for s in scores.values()),
                      "clusters_both_label_and_evidence": sum(
                          all(scores[i]["label_match"] is True and scores[i]["minimum_set_covered"] is True
                              for i in pair["claim_ids"]) for pair in pairs.values())}
    require(actual_metrics == data["scores.json"]["metrics"], "aggregate score mismatch")
    return {"scope": "open_development_excerpt_relative_receipt_map_not_truth_or_inferred_graph",
            "input_file_sha256": dict(PINS), "node_counts": dict(counts), "edge_counts": dict(edge_counts),
            "nodes": list(nodes.values()), "edges": edges, "pairs": clusters,
            "scores": actual_metrics, "publication_eligible": False}


def esc(value):
    return escape(str(value), quote=True)


def render(graph):
    n = {node["id"]: node for node in graph["nodes"]}
    def refs(rid, kind):
        found = [n[e["to"]] for e in graph["edges"] if e["from"] == rid and e["type"] == kind]
        if not found:
            return '<span class="muted">None declared.</span>'
        return " ".join(f'<a href="#excerpt-{esc(t["span_id"])}">Excerpt {esc(t["span_id"])}</a>' for t in found)

    def chip(label):
        require(label in LABELS, "unknown verdict")
        return f'<span class="chip {esc(label)}">{esc(label.capitalize())}</span>'

    links, cards = [], []
    for pair in graph["pairs"]:
        sid = pair["pair_id"]
        src = n[pair["source_node"]]
        links.append(f'<a href="#{esc(sid)}">{esc(sid)} · {esc(src["item_id"].split(":")[1])}</a>')
        claims = []
        for cid in pair["claim_ids"]:
            c = n[cid]
            r = n["reported:" + c["claim_id"]]
            g = n["gold:" + c["claim_id"]]
            claims.append(f'''<div class="claim">
<p class="eyebrow">{esc(c["authored_role"])} · {esc(c["claim_id"])}</p>
<p class="claim-text">{esc(c["text"])}</p>
<div class="verdict"><div><small>Reviewer declared</small>{chip(r["verdict"])}</div>
<div><small>Author diagnostic label</small>{chip(g["verdict"])}</div></div>
<details><summary>Why and which excerpts?</summary><p><strong>Reviewer:</strong> {esc(r["reason"])}</p>
<p>Reviewer minimum: {refs(r["id"], "reviewer_declared_minimum_excerpt")}</p>
<p>Reviewer contradiction: {refs(r["id"], "reviewer_declared_contradicting_excerpt")}</p>
<p><strong>Diagnostic author:</strong> {esc(g["reason"])}</p>
<p>Gold minimum: {refs(g["id"], "gold_declared_minimum_excerpt")}</p>
<p>Gold context: {refs(g["id"], "gold_declared_context_excerpt")}</p></details></div>''')
        excerpts = []
        for t in n.values():
            if t["type"] == "supplied_exact_excerpt_receipt" and t["source_node"] == src["id"]:
                excerpts.append(f'''<details id="excerpt-{esc(t["span_id"])}"><summary>Excerpt {esc(t["span_id"])} · offsets {t["start"]}–{t["end"]}</summary>
<blockquote>{esc(t["text"])}</blockquote><p class="hash">Span SHA-256: <code>{esc(t["sha256"])}</code></p></details>''')
        cards.append(f'''<article id="{esc(sid)}"><header><p class="eyebrow">{esc(sid)} · one captured source receipt</p>
<h2>{esc(src["title"])}</h2><a href="{esc(src["url"])}">{esc(src["item_id"])} ↗</a>
<span class="muted">Unversioned source link; not a live availability check.</span>
<p class="question">{esc(pair["question"])}</p></header>
<div class="flow"><span>Source receipt</span><b aria-hidden="true">→</b><span>Authored wording pair</span><b aria-hidden="true">→</b><span>Declared verdicts</span></div>
<div class="pair">{"".join(claims)}</div>
<h3>Two excerpts supplied to both claims</h3>{"".join(excerpts)}
<details><summary>Captured source receipt</summary><p>Captured: {esc(src["fetched_at"])}<br>Reported publication: {esc(src["published"])}</p>
<p class="hash">Body SHA-256 (recorded, not re-read): <code>{esc(src["body_sha256"])}</code></p>
<p class="hash">Raw record SHA-256 (recorded): <code>{esc(src["raw_record_sha256"])}</code></p></details></article>''')
    inputs = "".join(f'<li><a href="../../evals/semantic_review_dev_dec30_0727/{esc(name)}">{esc(name)}</a> <code>{esc(value)}</code></li>' for name,value in graph["input_file_sha256"].items())
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Evidence map · Dec30 diagnostic</title><link rel="stylesheet" href="style.css"></head>
<body><main><p class="eyebrow">AI Radar · historical open-development</p>
<h1>From source to verdict</h1><p class="lead">See how one changed phrase changes the reported assessment, with the same supplied excerpts.</p>
<div class="notice"><strong>Not a truth graph or production approval.</strong> Six author-written pairs, source-excerpt-relative assessment by a same-family, context-separated reviewer whose identity is unauthenticated. Gold labels are diagnostic author labels, not human-adjudicated or held-out evidence.</div>
<div class="stats"><span><strong>6</strong> sources</span><span><strong>12</strong> claims</span><span><strong>{graph["scores"]["labels_match"]}/12</strong> declared labels matched</span></div>
<p class="legend">{chip("entailed")} supported by the supplied excerpt(s). {chip("contradicted")} explicitly conflicts. {chip("insufficient")} not established, not necessarily false.</p>
<nav aria-label="Jump to source pair">{"".join(links)}</nav>
{"".join(cards)}
<footer><details><summary>Graph JSON, input receipts and scope</summary><p><a href="graph.json">Download typed receipt map (JSON)</a></p>
<p>Nodes and edges reflect explicit artifact membership, paired wording and declared verdict/excerpt references only; no semantic, citation, causal, replication or truth relations inferred. Excerpt text, offsets and span hashes verified against supplied records; body/raw hashes are recorded metadata, not re-read. Labels are not new reviews.</p>
<ul>{inputs}</ul></details></footer></main></body></html>'''


def main():
    graph = compile_graph(load())
    (HERE/"graph.json").write_text(json.dumps(graph, ensure_ascii=False, sort_keys=True, indent=2)+"\n", encoding="utf-8")
    (HERE/"index.html").write_text(render(graph)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
