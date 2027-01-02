"""Evaluate fixed retrievers on frozen paraphrases and separately check temporal negatives."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from radar_next.evals.retrieval_benchmark import (
    FIXTURE,
    K,
    bm25,
    corpus_before,
    load_and_verify,
    require,
    score,
    sha,
)
from radar_next.evals.temporal_lexical import temporal_rank
from radar_next.ledger import Ledger

HERE = Path(__file__).parent


def verify_variants(parent, stress):
    require(stress["parent_fixture_sha256"] == sha(FIXTURE.read_bytes()), "parent fixture hash mismatch")
    require(stress["status"] == "predeclared_unrun_open_development_paraphrase_adversarial", "stress status mismatch")
    original = {q["id"]: q for q in parent["queries"]}
    ids = set()
    counts = {qid: 0 for qid in original}
    for variant in stress["variant_queries"]:
        require(variant["id"] not in ids, "duplicate variant ID")
        ids.add(variant["id"])
        source = original[variant["original_id"]]
        counts[source["id"]] += 1
        for field in ("as_of", "expected_answer", "gold_observation_ids", "known_distractors", "manifest_checks"):
            require(variant[field] == source[field], f"variant altered inherited {field}")
        require(variant["query"] != source["query"], "variant is identical to original")
    require(all(count == 2 for count in counts.values()), "expected two variants per original")
    for negative in stress["unsupported_future_queries"]:
        require(negative["id"] not in ids, "duplicate negative ID")
        ids.add(negative["id"])
        require(negative["requested_date"] > negative["as_of"][:10], "negative request not future")
        require("gold_observation_ids" not in negative, "unsupported case must not have recall gold")
    return original


def summarize(rows):
    by_k = {}
    for k in K:
        parts = [row["counts"][str(k)] for row in rows]
        old = [row["original_counts"][str(k)] for row in rows]
        gold_hits = sum(part["gold_hits"] for part in parts)
        gold_total = sum(part["gold_total"] for part in parts)
        regressions = sum(p["gold_hits"] < b["gold_hits"] for p, b in zip(parts, old, strict=True))
        improvements = sum(p["gold_hits"] > b["gold_hits"] for p, b in zip(parts, old, strict=True))
        by_k[str(k)] = {
            "gold_hits": gold_hits,
            "gold_total": gold_total,
            "micro_recall": gold_hits / gold_total,
            "macro_recall": sum(part["recall"] for part in parts) / len(parts),
            "all_gold_queries": sum(part["all_gold"] for part in parts),
            "query_count": len(parts),
            "mrr": sum(part["rr"] for part in parts) / len(parts),
            "known_distractor_hits": sum(part["known_distractor_hits"] for part in parts),
            "out_of_cutoff_or_unknown_hits": sum(part["out_of_cutoff_or_unknown_hits"] for part in parts),
            "gold_hit_regressions_vs_original": regressions,
            "gold_hit_improvements_vs_original": improvements,
            "unchanged_vs_original": len(parts) - regressions - improvements,
        }
    return by_k


def row_ref(row):
    return {key: row[key] for key in ("id", "item_id", "title", "source", "observed_at")}


def run(ledger, stress, previous):
    variants = {"bm25": [], "temporal_lexical": []}
    negatives = {"bm25": [], "temporal_lexical": []}
    cache = {}
    latest = max(v["as_of"] for v in stress["variant_queries"] + stress["unsupported_future_queries"])
    all_rows = {row["id"]: row for row in corpus_before(ledger, latest)}

    def candidates(question):
        cutoff = question["as_of"]
        if cutoff not in cache:
            cache[cutoff] = corpus_before(ledger, cutoff)
        rows = cache[cutoff]
        return {row["id"]: row for row in rows}, {
            "bm25": bm25(rows, question["query"]),
            "temporal_lexical": temporal_rank(rows, question["query"], cutoff),
        }

    for question in stress["variant_queries"]:
        eligible, ranked = candidates(question)
        require(set(question["gold_observation_ids"]) <= set(eligible), "variant gold ID unavailable")
        for system, ids in ranked.items():
            gold = set(question["gold_observation_ids"])
            missing = sorted(gold.difference(ids[:10]))
            variants[system].append({
                "variant_id": question["id"],
                "original_id": question["original_id"],
                "variant_type": question["variant_type"],
                "query": question["query"],
                "counts": score(question, ids, eligible),
                "original_counts": previous[system][question["original_id"]]["counts"],
                "top_10_observation_ids": ids,
                "top_3_observations": [row_ref(all_rows[oid]) for oid in ids[:3]],
                "missing_gold_at_10": [row_ref(all_rows[oid]) for oid in missing],
            })

    for question in stress["unsupported_future_queries"]:
        eligible, ranked = candidates(question)
        forbidden = set(question["forbidden_future_observation_ids"])
        require(forbidden <= set(all_rows), "known forbidden source not found in full open-dev corpus")
        require(not forbidden.intersection(eligible), "future source wrongly eligible")
        target_future = {
            oid for oid, row in all_rows.items()
            if row["item_id"] == question["target_item_id"] and oid not in eligible
        }
        for system, ids in ranked.items():
            negatives[system].append({
                "id": question["id"],
                "query": question["query"],
                "eligible_count": len(eligible),
                "ranked_count": len(ids),
                "out_of_cutoff_or_unknown_ids": [oid for oid in ids if oid not in eligible],
                "explicit_forbidden_future_ids_returned": sorted(forbidden.intersection(ids)),
                "future_target_ids_returned": sorted(target_future.intersection(ids)),
                "known_future_target_ids_in_open_dev_corpus": sorted(target_future),
                "older_eligible_target_context": [
                    row_ref(eligible[oid]) for oid in ids
                    if oid in eligible and eligible[oid]["item_id"] == question["target_item_id"]
                ],
                "correct_answer_abstention": "not_measured",
            })
    return {
        system: {
            "aggregate": summarize(rows),
            "variants": rows,
            "future_negatives": negatives[system],
        }
        for system, rows in variants.items()
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, nargs="+", required=True)
    args = parser.parse_args()
    parent = json.loads(FIXTURE.read_text())
    stress_path = HERE / "open_dev_retrieval_paraphrases.json"
    stress = json.loads(stress_path.read_text())
    verify_variants(parent, stress)
    base = json.loads((HERE / "open_dev_retrieval_lexical_results.json").read_text())
    alt = json.loads((HERE / "open_dev_temporal_lexical_results.json").read_text())
    require(base["fixture_sha256"] == stress["parent_fixture_sha256"], "base parent results mismatch")
    require(alt["fixture_sha256"] == stress["parent_fixture_sha256"], "alt parent results mismatch")
    previous = {
        "bm25": {q["question_id"]: q for q in base["systems"]["bm25"]["queries"]},
        "temporal_lexical": {q["question_id"]: q for q in alt["systems"]["external_predictions"]["queries"]},
    }
    with Ledger(":memory:") as ledger:
        checks = load_and_verify(args.archives, parent, ledger)
        results = run(ledger, stress, previous)
    print(json.dumps({
        "status": "open_development_paraphrase_diagnostic_no_tuning",
        "stress_fixture_sha256": sha(stress_path.read_bytes()),
        "parent_fixture_sha256": stress["parent_fixture_sha256"],
        "bm25_code_sha256": sha((HERE / "retrieval_benchmark.py").read_bytes()),
        "temporal_code_sha256": sha((HERE / "temporal_lexical.py").read_bytes()),
        "literal_source_distractor_membership_checks": checks,
        "not_measured": ["semantic answer quality", "human reading", "actual abstention", "heldout generalization"],
        "systems": results,
    }, indent=2))


if __name__ == "__main__":
    main()
