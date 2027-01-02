"""Extract allowlisted aggregate data from two independently graded receipts.
No raw passages, queries, source item IDs or private URLs enter the output.
"""

from __future__ import annotations
import argparse
import hashlib
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINS = {
    "rank_receipt": "3b832f54232d734b7a46b157130e7b9653ba38e6b0d0423380cb0df2b1d0084b",
    "passage_receipt": "942039abb4ec8f08c63de48e189abe6020fb213a124c3a45e0428bd33a4e076c",
    "rank_config": "09b021c086ed614b3414304f59384b2e0bc008322048cf7000fecc2530a045de",
    "passage_config": "fcde3361b9e4097c0a16d10e79c662d27c63d00819363f2be1ac36aaa2963b86",
}


def read(path, key):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[key]:
        raise ValueError(f"Pinned {key} changed")
    return json.loads(raw)


def extract(rank, passage, rc, pc):
    assert rank["scope"] == "historical_open_development_rank_and_exact_boundary_audit_not_semantic_support"
    assert passage["scope"] == "historical_post_diagnostic_open_development_exact_boundary_only"
    assert rank["source_documents"] == 12 and rank["windows"] == 198
    assert rank["input_sha256"]["config"] == PINS["rank_config"] == passage["input_sha256"]["config"]
    assert passage["input_sha256"]["variant_config"] == PINS["passage_config"]
    for key in ["results", "source", "gold"]:
        assert rank["input_sha256"][key] == passage["input_sha256"][key]
    assert passage["all_document_ranks_and_selected_identities_fixed"] is True
    assert (
        rc["top_documents"] == 3
        and rc["passage_sampling"]["maximum_total_characters_per_selected_document"] == 360
    )
    assert pc["budget"]["max_total_unicode_chars_per_document"] == 360
    ra = rank["aggregate"]
    pa = passage["aggregate"]
    rkeys = ("bm25", "bm25_rare_numeric")
    pkeys = ("baseline_exact", "adjacent_merge_360", "coverage_greedy_360")
    rd = ra["distinct_queries"]
    rg = ra["engineered_local_gaps"]
    pd = pa["distinct_queries"]
    pg = pa["engineered_local_gaps"]
    assert all(
        rd[k]["n"] == 18 and rd[k]["top1"] == 18 and rd[k]["total_boundary_chars"] == 3513 for k in rkeys
    )
    assert all(
        pd[k]["n"] == 18 and pd[k]["total_boundary_chars"] == 3513 and pd[k]["proof_eligible_n"] == 12
        for k in pkeys
    )
    assert all(rg[k]["n"] == 6 for k in rkeys) and all(pg[k]["n"] == 6 for k in pkeys)
    assert rd["bm25"]["complete_boundary_union"] == pd["baseline_exact"]["complete_boundary_union"]
    assert rd["bm25"]["covered_boundary_chars"] == pd["baseline_exact"]["covered_boundary_chars"]
    assert rg["bm25"]["complete_boundary_union"] == pg["baseline_exact"]["complete_boundary_union"]

    def rank_row(k):
        d = rd[k]
        g = rg[k]
        return {
            "method": k,
            "target_rank1": d["top1"],
            "complete_boundary": d["complete_boundary_union"],
            "engineered_gap_complete": g["complete_boundary_union"],
            "covered_boundary_chars": d["covered_boundary_chars"],
        }

    def passage_row(k):
        d = pd[k]
        g = pg[k]
        return {
            "method": k,
            "complete_boundary": d["complete_boundary_union"],
            "engineered_gap_complete": g["complete_boundary_union"],
            "proof_eligible_complete_boundary": d["proof_eligible_complete_boundary"],
            "covered_boundary_chars": d["covered_boundary_chars"],
            "actual_selected_chars_all_documents": d["actual_selected_chars_all_documents"],
        }

    rp = rank["paired_comparisons"]["distinct_queries"]
    pp = passage["paired_comparison"]["distinct_queries"]
    return {
        "schema_version": 1,
        "mode": "historical_dec31_aggregate_boundary_recovery_diagnostic",
        "scope": {
            "capture_date_utc": "2026-12-31",
            "source_documents": 12,
            "cases": 24,
            "distinct_queries": 18,
            "engineered_gaps": 6,
            "proof_eligible_distinct_queries": 12,
            "authored_boundary_chars_distinct": 3513,
            "max_characters_per_selected_document": 360,
            "retrieval_cap_documents": 3,
            "relationship": "Six engineered gaps repeat supported query texts; not independent additional cases.",
        },
        "rankers": {
            "status": "independently_reconstructed_historical_boundary_audit",
            "rows": [rank_row(k) for k in rkeys],
            "rare_numeric_vs_bm25": {
                k: rp[k]
                for k in (
                    "boundary_char_coverage_improved",
                    "boundary_char_coverage_regressed",
                    "boundary_char_coverage_tied",
                    "rank_tied",
                )
            },
        },
        "passage_variants": {
            "status": "independently_graded_post_diagnostic_reused_sample",
            "fixed_document_ranks_and_selected_identities": True,
            "rows": [passage_row(k) for k in pkeys],
            "paired_distinct_vs_baseline": {
                k: {
                    f: pp[k][f]
                    for f in (
                        "complete_boundary_win",
                        "complete_boundary_loss",
                        "complete_boundary_tie",
                        "actual_chars_up",
                        "boundary_gain_at_no_greater_actual_cost",
                    )
                }
                for k in pkeys[1:]
            },
        },
        "receipt_sha256": PINS,
        "input_sha256": {
            "rank_results": rank["input_sha256"]["results"],
            "source_packet": rank["input_sha256"]["source"],
            "authored_boundary_reference": rank["input_sha256"]["gold"],
            "passage_results": passage["input_sha256"]["variant_results"],
        },
        "interpretation": "Historical exact authored source-boundary coverage, not semantic adequacy, clinical/research proof, model outcome, reader outcome, broad-corpus retrieval or held-out efficacy. Same character ceiling is not equal actual characters, token count or financial cost. No promotion.",
    }


NAMES = {
    "bm25": "BM25",
    "bm25_rare_numeric": "BM25 + rare/numeric",
    "baseline_exact": "BM25 original passages",
    "adjacent_merge_360": "Adjacent context expansion",
    "coverage_greedy_360": "Greedy new-term coverage",
}


def render(d):
    h = html.escape
    s = d["scope"]
    n = s["distinct_queries"]
    total = s["authored_boundary_chars_distinct"]
    ranks = d["rankers"]["rows"]
    passages = d["passage_variants"]["rows"]
    paired = d["passage_variants"]["paired_distinct_vs_baseline"]
    bm, rare = ranks
    orig, adj, greedy = passages
    delta = d["rankers"]["rare_numeric_vs_bm25"]
    basechars = orig["actual_selected_chars_all_documents"]

    def pct(x):
        return 100 * (x - basechars) / basechars

    # Lead with the newest pinned aggregate; historical comparisons remain
    # fully navigable below, rather than hiding existing fragment anchors.
    sentence_raw = (HERE.parent / "sentence-semantic-aggregate" / "aggregate.json").read_bytes()
    if (
        hashlib.sha256(sentence_raw).hexdigest()
        != "f97095718de9ca9f7f3796392a31ed0449a41cd0e739eed0a5d9e6192584c77f"
    ):
        raise ValueError("Frozen sentence-aware aggregate changed")
    sentence_data = json.loads(sentence_raw)["arms"]
    baseline_sentence, sentence = sentence_data["baseline"], sentence_data["sentence"]
    drop = 100 * (1 - sentence["actual_chars"] / baseline_sentence["actual_chars"])
    decision = (
        '<section class="decision-lead" aria-labelledby="action-title"><h2 id="action-title">What to test next</h2>'
        f"<p><b>TEST sentence-aware passages, not a promotion.</b> On {sentence['n']} reused historical queries, "
        f"{sentence['boundary_complete']}/{sentence['n']} authored boundaries complete and "
        f"{sentence['strict_joint']}/{sentence['n']} strict packet-local verdict + exact-span agreements "
        f"(baseline {baseline_sentence['strict_joint']}/{baseline_sentence['n']}); "
        f"{drop:.1f}% fewer actual selected characters, not tokens or cost. "
        '<a href="#sentence-semantic-grade">Inspect the sentence-aware comparison</a>.</p>'
        '<p><b>DISCOVERY: generic intent ranked a direct excerpt first for 4/8 queries.</b> <a href="#generic-intent">Inspect the blind relevance review</a>. No ranker promotion.</p>'
        "<p><b>HOLD rare/numeric rank boost.</b> Keep BM25 as baseline; "
        f"{delta['boundary_char_coverage_regressed']} boundary-character regressions, "
        f'{delta["boundary_char_coverage_improved"]} gains in this diagnostic. <a href="#rank-title">Inspect rank comparison</a>.</p>'
        '<p class="small">Next proposed test: matched unseen sources, exact boundary + actual character count, '
        "then separate support, abstention and useful reader decisions. These reused cases do not establish "
        "semantic truth, general efficacy, or human/production readiness.</p></section>"
    )
    parts = [
        """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Radar Next | Evidence recovery diagnostic</title><link rel="stylesheet" href="style.css"></head><body><main>
<header><nav aria-label="Research diagnostic"><a href="../../">Research workspace</a><a href="../packet-diagnostic/">Earlier packet-evidence diagnostic</a></nav><p class="eyebrow">HISTORICAL DEC 31 · INDEPENDENT AGGREGATE AUDIT</p><h1>Rank 1 is not enough.</h1><p class="lede">Finding the right paper is not the same as retrieving the condition, comparator and measured result needed to use it.</p><p class="scope">12 selected captured documents · 24 authored cases / 18 distinct query texts · 6 engineered missing-source cases repeat supported text. Open development, not a broad-corpus or human outcome study.</p></header>""",
        decision,
        """<section aria-labelledby="rank-title"><h2 id="rank-title">1. Ranker change did not fix evidence recovery</h2>""",
        f'<div class="score-pair"><article><strong>{bm["target_rank1"]}/{n}</strong><span>Designated target at rank 1, both rankers</span></article><article class="low"><strong>{bm["complete_boundary"]}/{n}</strong><span>Complete authored source boundary, both rankers</span></article><article><strong>{bm["engineered_gap_complete"]}/{s["engineered_gaps"]}</strong><span>Complete target boundary in engineered gaps, both rankers</span></article></div>',
        '<div class="table-scroll" role="region" aria-label="Rank comparison table; scroll horizontally if needed" tabindex="0"><table><caption>Distinct-query retrieval comparison; rank and boundary are separate</caption><thead><tr><th>Method</th><th>Target rank 1</th><th>Complete boundary</th><th>Covered boundary characters</th></tr></thead><tbody>',
    ]
    for row in ranks:
        parts.append(
            f'<tr><th scope="row">{h(NAMES[row["method"]])}</th><td>{row["target_rank1"]}/{n}</td><td>{row["complete_boundary"]}/{n}</td><td>{row["covered_boundary_chars"]:,}/{total:,}</td></tr>'
        )
    parts.extend(
        [
            "</tbody></table></div>",
            f'<p class="call negative"><b>HOLD rare/numeric boost.</b> {delta["boundary_char_coverage_regressed"]} distinct-query character-coverage regressions, {delta["boundary_char_coverage_improved"]} gains, {delta["boundary_char_coverage_tied"]} ties. Target ranks tied on all {delta["rank_tied"]} distinct queries.</p>',
            '<p class="small">Queries name the designated entities directly; rank 1 on this small selected packet may be easy. The authored exact boundary is a source-excerpt interval, not semantic proof or a complete answer.</p></section>',
            '<section aria-labelledby="passage-title"><p class="eyebrow">SECOND DIAGNOSTIC · SAME DOCUMENT SELECTION</p><h2 id="passage-title">2. Adjacent context covered the missing boundary</h2><p>Frozen BM25 document ranks and selected identities held fixed. Three passage choices share a maximum of 360 characters per document, but not the same actual number of characters.</p><div class="bars" role="group" aria-label="Complete authored boundary coverage across 18 distinct queries">',
        ]
    )
    for row in passages:
        k = row["method"]
        count = row["complete_boundary"]
        width = 100 * count / n
        parts.append(
            f'<div class="bar-row"><div><b>{h(NAMES[k])}</b><strong>{count}/{n}</strong></div><div class="track" aria-hidden="true"><div class="fill {"adj" if k == "adjacent_merge_360" else ""}" style="width:{width:.8f}%"></div></div></div>'
        )
    parts.append(
        '</div><div class="table-scroll" role="region" aria-label="Passage comparison table; scroll horizontally if needed" tabindex="0"><table><caption>Exact paired aggregate, distinct query texts; gaps repeat supported texts</caption><thead><tr><th>Passage policy</th><th>Complete boundary</th><th>Engineered gaps</th><th>Authored proof-eligible subset*</th><th>Selected chars, all candidate docs</th></tr></thead><tbody>'
    )
    for row in passages:
        k = row["method"]
        chars = row["actual_selected_chars_all_documents"]
        change = "baseline" if k == "baseline_exact" else f"+{pct(chars):.2f}%"
        parts.append(
            f'<tr><th scope="row">{h(NAMES[k])}</th><td>{row["complete_boundary"]}/{n}</td><td>{row["engineered_gap_complete"]}/{s["engineered_gaps"]}</td><td>{row["proof_eligible_complete_boundary"]}/{s["proof_eligible_distinct_queries"]}</td><td>{chars:,}<small>{change}</small></td></tr>'
        )
    a = paired["adjacent_merge_360"]
    g = paired["coverage_greedy_360"]
    parts.extend(
        [
            "</tbody></table></div>",
            '<p class="small">* Authored proof-eligible subset means reference-supported or reference-contradicted targets; completing the boundary is still not proof. For intended-insufficient targets, boundary coverage is only a scope cue.</p>',
            f"<p><b>Paired outcome:</b> adjacent expansion won {a['complete_boundary_win']}, lost {a['complete_boundary_loss']}, tied {a['complete_boundary_tie']} on complete boundary. Greedy coverage won {g['complete_boundary_win']}, lost {g['complete_boundary_loss']}, tied {g['complete_boundary_tie']}.</p>",
            f'<p class="call hold"><b>Promising, not promoted.</b> Adjacent context selected {adj["actual_selected_chars_all_documents"] - basechars:,} more characters (+{pct(adj["actual_selected_chars_all_documents"]):.2f}%) across the distinct-query set. All {a["actual_chars_up"]}/{n} used more actual characters; <b>{a["boundary_gain_at_no_greater_actual_cost"]} boundary-character gains at no greater actual character count</b>. No equal-consumed-budget, token, dollar-cost, semantic, held-out or end-to-end success claim.</p></section>',
            """<section class="provenance"><h2>Methods and limits</h2><details><summary>Frozen configuration and aggregate provenance</summary><p>Rank comparison: document BM25 versus fixed rare-term and numeric exact-token bonuses; positive top three selected, at most two nonoverlapping bounded passages. Passage comparison: original BM25 receipts, balanced adjacent context around the original primary, and greedy newly covered literal query terms on the same windows. Document ranks and identities unchanged.</p><p>Independent aggregate reconstruction of authored exact intervals, not an authenticated external-provider evaluation or human judgment. No raw source bodies or individual query texts in this aggregate export.</p>""",
        ]
    )
    for k, v in sorted({**d["receipt_sha256"], **d["input_sha256"]}.items()):
        parts.append(f'<p class="hash">{h(k.replace("_", " "))} SHA-256 <code>{h(v)}</code></p>')
    parts.append(
        """</details><p><a href="aggregate.json" download>Download aggregate-only diagnostic data (JSON)</a> · <a href="../packet-diagnostic/">Read the earlier missing-source packet diagnostic</a></p></section><footer>Frozen historical open-development diagnostic · no production promotion or semantic proof.</footer></main></body></html>"""
    )
    page_html = "\n".join(parts) + "\n"
    fragments = (
        ("generic-intent-aggregate", "400482376d0112de13b8cfb3cd337998c1460f83d1b8033bb40372bfff44398d"),
        ("semantic-recovery-aggregate", "329ec762c2cfaad6d60f7584b71942daff6f707d2a6d6fab8644842fec3089c1"),
        ("matched-boundary-aggregate", "74de85085ad69fe950cf8a1d22aed938db8db646ebd0d70f465f2dfb115a2079"),
        ("centered-semantic-aggregate", "b1e8ba2c61c553244279021b37f99c07cb1aa8cf81fa6d41431aa1a2d1e80997"),
        ("sentence-semantic-aggregate", "339573c93f240c8068c9deaaac792db59c3646862a55b8bc192a5fda9cdea225"),
        ("crossdate-boundary-aggregate", "102265b06917de789fe05c12530e4f17a208cac7055d7c5a4b2c69a1313c936a"),
        ("crossdate-semantic-aggregate", "2be302f4ed0c3393863e4ac361d433d74d92d6e16843bb6492687099f79ca131"),
        (
            "captured-day-boundary-aggregate",
            "733c5bb6e61e858c46412cb2916bc8ddbf9ef29bfd425ff7a212a8a663ab3e62",
        ),
        (
            "captured-day-semantic-aggregate",
            "82c691fced2acf9eb11ff789fef3023d92e4a44d019590ab72ceb24e1a26f5c3",
        ),
    )
    sections = []
    for folder, digest in fragments:
        raw = (HERE.parent / folder / "section.html").read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Frozen reader diagnostic section changed")
        section = raw.decode("utf-8")
        if folder == "captured-day-boundary-aggregate":
            section = section.replace("Semantic grading of this broader replay is pending.", "The boundary-only audit preceded the semantic result reported below.")
        sections.append(section)
    return page_html.replace(
        '<section class="provenance">', "\n".join(sections) + '<section class="provenance">', 1
    )


def main():
    p = argparse.ArgumentParser()
    for key in PINS:
        p.add_argument("--" + key.replace("_", "-"), required=True)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    data = extract(
        read(args.rank_receipt, "rank_receipt"),
        read(args.passage_receipt, "passage_receipt"),
        read(args.rank_config, "rank_config"),
        read(args.passage_config, "passage_config"),
    )
    for name, text in (
        ("aggregate.json", json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2) + "\n"),
        ("index.html", render(data)),
    ):
        target = HERE / name
        if args.check:
            assert target.read_text() == text, f"Stale {name}"
        else:
            target.write_text(text)
    print("Verified pinned rank + passage receipts/configs; static aggregate render passes.")


if __name__ == "__main__":
    main()
