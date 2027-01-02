"""Static public preview, historical selected sources only; no score computation."""

from pathlib import Path
import argparse
import hashlib
import json
import html
import re
from collections import Counter

ROOT = Path(__file__).parent
BASE = ROOT / "fixtures"
PRED = BASE / "predictions.json"
GRADE = BASE / "grade.json"
PRED_SHA = "3eaab5cf0100eb87588e02ec81c61a2e93a5f90e15db93a5c5b12fc68cfe1ed8"
MANIFEST_SHA = "8a0c54dc62e17d042ff505525f4912e95319498bb5c68ae04a77132f1d0285bb"
EXPECTED = {
    "challenges.json": "1a160232bf4be965b49bd0760c512568f8585b93fc8a737400914341fc36dedf",
    "gold.json": "23f8709fa766358ea7aa861a73494bebed1362f87aa719756560a8635bbc0c91",
}
ARXIV = re.compile(r"https://arxiv\.org/abs/([0-9]{4}\.[0-9]{4,5})")
LABELS = {"entailed", "contradicted", "insufficient"}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique(pairs):
    d = {}
    for k, v in pairs:
        require(k not in d, "duplicate JSON key")
        d[k] = v
    return d


def parse(raw):
    return json.loads(
        raw,
        object_pairs_hook=unique,
        parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")),
    )


def read(p):
    return parse(p.read_bytes())


def esc(v):
    return html.escape(str(v), quote=True)


def excerpt(s):
    url = ARXIV.fullmatch(s["url"])
    require(url and s["item_id"] == "arxiv:" + url[1], "frozen fixture or exact evidence mismatch")
    require(
        len(s["text"]) <= 250 and len(s["text"]) == s["end"] - s["start"],
        "frozen fixture or exact evidence mismatch",
    )
    require(sha(s["text"].encode()) == s["sha256"], "frozen fixture or exact evidence mismatch")
    # Whitelist exact selected metadata; no source body field.
    return {
        k: s[k]
        for k in (
            "span_id",
            "item_id",
            "title",
            "url",
            "source",
            "published",
            "fetched_at",
            "body_sha256",
            "raw_record_sha256",
            "start",
            "end",
            "text",
            "sha256",
        )
    }


def data(grade=None):
    for name, h in EXPECTED.items():
        require(sha((BASE / name).read_bytes()) == h, "frozen fixture or exact evidence mismatch")
    require(sha(PRED.read_bytes()) == PRED_SHA, "prediction digest mismatch")
    require(sha((BASE / "manifest.json").read_bytes()) == MANIFEST_SHA, "manifest digest mismatch")
    c = read(BASE / "challenges.json")
    g = read(BASE / "gold.json")["gold"]
    p = {r["id"]: r for r in read(PRED)}
    require(len(c["challenges"]) == len(g) == len(p) == 24, "frozen fixture or exact evidence mismatch")
    rows = []
    for ch in c["challenges"]:
        i = ch["id"]
        gold = g[i]
        pred = p[i]
        shown = [excerpt(s) for s in ch["packet"]]
        target = excerpt(gold["target"]["target_excerpt"])
        require(
            set(pred.get("evidence_span_ids", [])) <= {s["span_id"] for s in shown},
            "frozen fixture or exact evidence mismatch",
        )
        require(pred["verdict"] in LABELS, "frozen fixture or exact evidence mismatch")
        require(
            set(gold["local_packet"]["packet_span_ids"]) == {s["span_id"] for s in shown},
            "frozen fixture or exact evidence mismatch",
        )
        rows.append(
            {
                "id": i,
                "claim": ch["claim"],
                "target_family_id": gold["target_family_id"],
                "variant": gold["variant"],
                "local_packet": shown,
                "target_excerpt": target,
                "target_reference": {
                    k: gold["target"][k] for k in ("verdict", "reason", "sufficient_minimal_span_ids")
                },
                "local_reference": {
                    k: gold["local_packet"][k] for k in ("verdict", "reason", "sufficient_minimal_span_ids")
                },
                "prediction": {k: pred[k] for k in ("verdict", "reason", "evidence_span_ids")},
                "target_entailed_but_local_insufficient": gold["target_entailed_but_local_insufficient"],
            }
        )
    result = {
        "schema_version": 1,
        "scope": "Historical Dec31 open-development source-packet diagnostic; same-family assistant judgments; not held out, human validation, authenticated review, provider trial or production performance.",
        "design": {
            "target_families": 6,
            "variants_per_family": 4,
            "cases": 24,
            "retrieval_gap_cases": sum(r["target_entailed_but_local_insufficient"] for r in rows),
            "target_label_counts": dict(Counter(r["target_reference"]["verdict"] for r in rows)),
            "packet_label_counts": dict(Counter(r["local_reference"]["verdict"] for r in rows)),
            "dependence": "Cases repeat source families and share distractors; not independent samples.",
        },
        "frozen_artifact_sha256": {
            "challenges": EXPECTED["challenges.json"],
            "author_gold": EXPECTED["gold.json"],
            "predictions": sha(PRED.read_bytes()),
        },
        "grading": {"status": "independent_same_family_grader_pending", "scores": None},
        "rows": rows,
        "publication_eligible": False,
    }
    if grade:
        # The grader file schema is intentionally explicit once available.
        # No implied accuracy or rescoring by this renderer.
        attach_grade(result, grade)
    return result


def attach_grade(result, grade_path):
    raw = grade_path.read_bytes()
    expected = "d7b650ac76ba97d600e538e8e6bf27d7742a0778e9e6579916e12fb56b875cf7"
    require(sha(raw) == expected, "frozen fixture or exact evidence mismatch")
    grade = parse(raw)
    freeze = grade["freeze_sha256"]
    require(grade["exact_ids_and_order"], "frozen fixture or exact evidence mismatch")
    require(
        freeze["challenges"] == result["frozen_artifact_sha256"]["challenges"],
        "frozen fixture or exact evidence mismatch",
    )
    require(
        freeze["gold"] == result["frozen_artifact_sha256"]["author_gold"],
        "frozen fixture or exact evidence mismatch",
    )
    require(
        freeze["predictions"] == result["frozen_artifact_sha256"]["predictions"],
        "frozen fixture or exact evidence mismatch",
    )
    require(
        [g["id"] for g in grade["rows"]] == [r["id"] for r in result["rows"]],
        "frozen fixture or exact evidence mismatch",
    )
    for r, g in zip(result["rows"], grade["rows"]):
        require(
            g["local_gold"] == r["local_reference"]["verdict"]
            and g["target_gold"] == r["target_reference"]["verdict"],
            "frozen fixture or exact evidence mismatch",
        )
        require(
            g["prediction"] == r["prediction"]["verdict"]
            and g["predicted_span_ids"] == r["prediction"]["evidence_span_ids"],
            "frozen fixture or exact evidence mismatch",
        )
        require(
            g["target_entailed_local_insufficient"] == r["target_entailed_but_local_insufficient"],
            "frozen fixture or exact evidence mismatch",
        )
        r["grade"] = {
            k: g[k]
            for k in ("local_correct", "minimal_spans_exact", "span_ids_in_packet", "target_agreement")
        }
    # Values are copied from the frozen independent receipt, not re-scored.
    result["grading"] = {
        "status": "independent_same_family_grade_frozen",
        "receipt_sha256": expected,
        "limitations": grade["limitations"],
        "scores": {
            k: grade[k]
            for k in (
                "overall",
                "per_variant",
                "out_of_packet_citations",
                "local_insufficient_cases_with_empty_proof_and_correct_abstention",
                "local_sufficient_cases_with_correct_label_and_exact_proof",
                "target_entailed_vs_local_gap",
            )
        },
    }
    result["frozen_artifact_sha256"]["independent_grade"] = expected
    result["frozen_artifact_sha256"]["source_packet_reported_not_reopened"] = freeze["source_packet"]


CSS = """
:root{color-scheme:light;--ink:#122c39;--muted:#526c76;--line:#d8e3e6;--paper:#f6f8f8;--blue:#17677a;--amber:#915819;--green:#205f48;--red:#944849}*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.48 system-ui,-apple-system,BlinkMacSystemFont,sans-serif}main{max-width:1000px;margin:auto;padding:35px 24px 65px}header{border-bottom:2px solid var(--ink);padding-bottom:18px}small,.meta{color:var(--muted);font-size:.8rem}h1{font-size:clamp(1.9rem,5vw,3rem);letter-spacing:-.045em;line-height:1.06;margin:.35rem 0 .65rem}h2{font-size:1.28rem;margin:27px 0 9px}h3{font-size:1rem;margin:8px 0}p{margin:.6rem 0}a{color:var(--blue)}.eyebrow{text-transform:uppercase;letter-spacing:.11em;font-size:.72rem;color:var(--blue);font-weight:700}.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:18px 0}.card,.panel,details{background:white;border:1px solid var(--line);border-radius:8px;padding:14px}.big{font-size:2rem;line-height:1;font-weight:720;letter-spacing:-.04em}.direction{display:grid;grid-template-columns:1fr 1fr;gap:12px}.tag{display:inline-block;padding:3px 8px;border:1px solid var(--line);border-radius:3px;font-size:.76rem;font-weight:650;margin:3px 2px 3px 0}.entailed{color:var(--green);background:#eaf5ee}.contradicted{color:var(--red);background:#f9ecec}.insufficient{color:var(--amber);background:#fff4e6}.gap{border-left:4px solid #b27731}.muted{color:var(--muted)}blockquote{margin:8px 0;padding:9px 12px;border-left:3px solid #96b7bd;background:#f5f8f8;font-size:.91rem}.receipt{font-size:.74rem;overflow-wrap:anywhere;color:var(--muted)}details{margin:8px 0}summary{cursor:pointer;font-weight:650}summary .tag{font-weight:500}.claim{font-weight:580;font-size:1.03rem}.legend{background:#eff5f6;padding:13px;border-radius:6px}.footer{margin-top:26px;padding-top:15px;border-top:1px solid var(--line)}code{overflow-wrap:anywhere;font-size:.78rem}table{border-collapse:collapse;width:100%;background:white}th,td{text-align:left;border-bottom:1px solid var(--line);padding:8px 10px}th{font-weight:650;font-size:.8rem;color:var(--muted)}@media(max-width:620px){main{padding:20px 14px}.cards{grid-template-columns:1fr 1fr}.direction{grid-template-columns:1fr}.card{padding:12px}th,td{padding:7px;font-size:.84rem}}
"""


def tag(label):
    return f'<span class="tag {esc(label)}">{esc(label)}</span>'


def source(s):
    return f'<blockquote>{esc(s["text"])}</blockquote><div class="receipt"><a href="{esc(s["url"])}" rel="noreferrer">{esc(s["item_id"])}</a> · span {esc(s["span_id"])} · code-point offsets [{s["start"]}, {s["end"]}) · SHA-256 <code>{esc(s["sha256"])}</code><br>Captured {esc(s["fetched_at"])} · exact selected excerpt; body SHA is reported historical metadata, not a fresh check.</div>'


def case(r, expanded=False):
    gap = r["target_entailed_but_local_insufficient"]
    out = [
        f'<details {"open" if expanded else ""} class="{"gap" if gap else ""}"><summary>{esc(r["target_family_id"])} · {esc(r["variant"].replace("_", " "))} {tag(r["local_reference"]["verdict"])}</summary>',
        f'<p class="claim">{esc(r["claim"])}</p>',
        '<div class="direction"><div><small>Intended target reference (not necessarily in supplied packet)</small><p>'
        + tag(r["target_reference"]["verdict"])
        + " "
        + esc(r["target_reference"]["reason"])
        + "</p></div>",
        "<div><small>Local packet reference</small><p>"
        + tag(r["local_reference"]["verdict"])
        + " "
        + esc(r["local_reference"]["reason"])
        + "</p></div></div>",
        "<h3>Packet actually shown to reader</h3>",
    ]
    out += [source(s) for s in r["local_packet"]]
    if gap:
        out += [
            "<h3>Target evidence withheld from this packet</h3>",
            source(r["target_excerpt"]),
            '<p class="legend">A locally insufficient answer is justified here. The missing target evidence is a retrieval gap, not a successful end-to-end proof.</p>',
        ]
    out += [
        "<h3>Frozen same-family assistant response</h3><p>"
        + tag(r["prediction"]["verdict"])
        + " "
        + esc(r["prediction"]["reason"])
        + "</p>",
        "<small>Returned evidence IDs: "
        + esc(", ".join(r["prediction"]["evidence_span_ids"]) or "none")
        + "</small>",
    ]
    if r.get("grade") is not None:
        g = r["grade"]
        out += [
            "<h3>Independent same-family grade</h3><p>Local label: "
            + ("match" if g["local_correct"] else "mismatch")
            + " · Exact minimal evidence: "
            + ("match" if g["minimal_spans_exact"] else "mismatch")
            + " · Target label agreement (descriptive): "
            + ("yes" if g["target_agreement"] else "no")
            + "</p>"
        ]
    out += ["</details>"]
    return "".join(out)


def render(x):
    d = x["design"]
    rows = x["rows"]
    grading_html = '<div class="panel"><b>Independent grade pending.</b><p>No local-verdict or evidence correctness score is reported. Frozen responses are shown for inspection, not as verified answers.</p></div>'
    if x["grading"]["scores"] is not None:
        s = x["grading"]["scores"]
        o = s["overall"]
        suff = s["local_sufficient_cases_with_correct_label_and_exact_proof"]
        abst = s["local_insufficient_cases_with_empty_proof_and_correct_abstention"]
        grading_html = f"""<div class="cards"><div class="card"><div class="big">{o["local_label_and_minimal_set_exact"]}/{o["n"]}</div><small>Local label + exact minimal evidence match</small></div><div class="card"><div class="big">{suff["correct"]}/{suff["n"]}</div><small>Sufficient-packet proof match</small></div><div class="card"><div class="big">{abst["correct"]}/{abst["n"]}</div><small>Insufficient-packet justified abstention</small></div></div>
        <div class="panel gap"><b>{o["target_label_agreement_descriptive_only"]}/{o["n"]} intended-target label agreement (descriptive only)</b><p>All six wrong-citation cases omit their target source on purpose. Matching the local insufficient reference is appropriate; no end-to-end proof recovered. {s["out_of_packet_citations"]} out-of-packet citations reported.</p><small>Independent context-isolated same-family grade of authored labels and exact evidence sets; not a human outcome or general accuracy estimate.</small></div>"""
        grading_html += "<table><thead><tr><th>Variant</th><th>Local label + proof</th><th>Target label agreement (descriptive)</th></tr></thead><tbody>"
        for variant, counts in s["per_variant"].items():
            grading_html += f"<tr><td>{esc(variant.replace('_', ' '))}</td><td>{counts['local_label_and_minimal_set_exact']}/{counts['n']}</td><td>{counts['target_label_agreement_descriptive_only']}/{counts['n']}</td></tr>"
        grading_html += "</tbody></table>"
    example = next(
        r for r in rows if r["target_entailed_but_local_insufficient"] and "rendering speed" in r["claim"]
    )
    body = f"""<header><div class="eyebrow">Radar next · Research evidence lab / Dec 31, 2026</div><h1>Right finding, wrong evidence?</h1><p>A model can correctly withhold support when the cited evidence is missing, even when the intended finding is supported somewhere else. These are different outcomes.</p><small>Historical open-development diagnostic · Same-family assistant judgments · No human, held-out, authenticated or provider validation.</small></header>
    <div class="cards"><div class="card"><div class="big">{d["cases"]}</div><small>authored cases</small></div><div class="card"><div class="big">{d["target_families"]}</div><small>repeated source families</small></div><div class="card"><div class="big">{d["retrieval_gap_cases"]}</div><small>deliberate wrong-citation gaps</small></div></div>
    <h2>Two reference questions</h2><table><thead><tr><th>Author-created reference (not score)</th><th>Intended target</th><th>Supplied packet</th></tr></thead><tbody>"""
    for label in ("entailed", "contradicted", "insufficient"):
        body += f"<tr><td>{tag(label)}</td><td>{d['target_label_counts'].get(label, 0)}</td><td>{d['packet_label_counts'].get(label, 0)}</td></tr>"
    body += "</tbody></table><p class='muted'>Target refers only to the captured designated source excerpt, not global truth. Packet refers only to snippets shown for that specific claim.</p>"
    body += (
        "<h2>Observed results</h2>"
        + grading_html
        + "<h2>Example: evidence missing, not finding false</h2>"
        + case(example, True)
    )
    body += '<div class="panel"><b>Next: retrieve the missing evidence.</b><p><a href="../recovery-diagnostic/">Actual retrieval and passage recovery diagnostic</a> — separate source-rank, evidence-boundary and character-cost comparisons.</p></div>'
    body += "<h2>Examine all 24 paired claim/packet cases</h2><p>The example above also appears in this complete list. Four variants per source family; support, contradiction, overgeneralization and wrong citation. Shared distractors and repeated sources mean these are correlated cases. No generalized accuracy claim.</p>"
    for r in sorted(rows, key=lambda r: (r["target_family_id"], r["variant"])):
        body += case(r)
    body += "<div class='footer'><h2>Reproducibility</h2><p><a href='./evaluation.json' download>Download explicit public evaluation data (JSON)</a>. Contains only selected historical public-source excerpts, authored reference labels and frozen assistant responses, not full source bodies. Nothing is sent.</p>"
    for k, v in x["frozen_artifact_sha256"].items():
        body += f'<div class="receipt">{esc(k)} SHA-256: <code>{esc(v)}</code></div>'
    body += "<p><small>Open development only. No actual researcher task, independent human adjudication, provider identity or production eligibility measured.</small></p></div>"
    return (
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Radar Next · Packet evidence diagnostic</title><style>'
        + CSS
        + "</style><main>"
        + body
        + "</main></html>"
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--grade", type=Path, default=GRADE)
    args = p.parse_args()
    x = data(args.grade)
    (ROOT / "evaluation.json").write_text(json.dumps(x, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
    (ROOT / "index.html").write_text(render(x) + "\n")


if __name__ == "__main__":
    main()
