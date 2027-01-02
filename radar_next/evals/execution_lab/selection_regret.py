"""Open-development diagnostic only; not paper replication or promotion gate."""
import argparse
import hashlib
import json
from pathlib import Path

POLICIES = {"BM25": "bm25", "v1": "temporal", "v2": "temporal_v2"}
SUITES = ("original", "descriptive", "named_formatting")
KS = ("1", "3", "5", "10")


def read(path):
    raw = path.read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def extract(directory):
    """Project recorded rows and cross-check overlapping previous runs."""
    names = ("independent_redteam_retrieval_v2_results.json",
             "independent_redteam_retrieval_results.json",
             "open_dev_retrieval_lexical_results.json",
             "open_dev_temporal_lexical_results.json")
    files = {name: read(directory / name) for name in names}
    current, _ = files[names[0]]
    prev, _ = files[names[1]]
    rows = {}
    for suite in SUITES:
        variant = current["variants"][suite]
        rows[suite] = []
        for q in variant["queries"]:
            item = {"id": q["question_id"]}
            for policy, key in POLICIES.items():
                item[policy] = {k: {f: q[key+"_counts"][k][f] for f in ("gold_hits", "gold_total",
                                 "all_gold", "out_of_cutoff_or_unknown_hits")} for k in KS}
            rows[suite].append(item)
        for policy, key in POLICIES.items():
            for k in KS:
                expected = variant["aggregate"][key][k]
                for field in ("gold_hits", "gold_total"):
                    assert sum(q[policy][k][field] for q in rows[suite]) == expected[field]
                if suite != "original" and policy != "v2":
                    assert expected == prev["variants"][suite]["aggregate"][key][k]
                if suite == "original" and policy != "v2":
                    name, system = (names[2], "bm25") if policy == "BM25" else (names[3], "external_predictions")
                    old = files[name][0]["systems"][system]["aggregate"][k]
                    assert all(old[f] == expected[f] for f in ("gold_hits", "gold_total"))
    return {"status": "open_development_reused_questions_not_heldout",
            "source_files_sha256": {name: value[1] for name, value in files.items()},
            "source_commit": current["source_commit"], "v2_sha256": current["v2_sha256"],
            "fixture_sha256": current["fixture_sha256"], "rows": rows}


def best(scores, direction=max):
    value = direction(scores.values())
    return [p for p in POLICIES if scores[p] == value]


def calculate(data):
    results = {}
    ids = None
    for suite in SUITES:
        rows = data["rows"][suite]
        current_ids = [q["id"] for q in rows]
        if len(set(current_ids)) != len(current_ids) or not current_ids:
            raise ValueError("missing or duplicate question IDs")
        if ids is None:
            ids = set(current_ids)
        elif ids != set(current_ids):
            raise ValueError("suite question sets mismatch")
        results[suite] = {}
        for k in KS:
            scores = {}
            for p in POLICIES:
                vals = [q[p][k] for q in rows]
                for q, v in zip(rows, vals):
                    if not (0 <= v["gold_hits"] <= v["gold_total"] and v["gold_total"] > 0
                            and v["gold_total"] == q["BM25"][k]["gold_total"]
                            and v["all_gold"] == int(v["gold_hits"] == v["gold_total"])
                            and v["out_of_cutoff_or_unknown_hits"] >= 0):
                        raise ValueError("invalid or mismatched evidence counts")
                scores[p] = {f: sum(v[f] for v in vals) for f in vals[0]}
            hits = {p: scores[p]["gold_hits"] for p in POLICIES}
            winners = best(hits)
            for p in POLICIES:
                scores[p]["recall"] = hits[p] / scores[p]["gold_total"]
                scores[p]["missing_vs_suite_best"] = max(hits.values()) - hits[p]
            results[suite][k] = {"question_count": len(rows), "best_on_this_suite": winners,
                                  "policies": scores}
    summary = {}
    for k in KS:
        original = results["original"][k]["best_on_this_suite"]
        by_policy = {}
        for p in POLICIES:
            series = [results[s][k]["policies"][p] for s in SUITES]
            by_policy[p] = {
                "pooled_hits_descriptive_only": sum(v["gold_hits"] for v in series),
                "pooled_denominator_repeated_labels": sum(v["gold_total"] for v in series),
                "worst_suite_hits": min(v["gold_hits"] for v in series),
                "max_regret_hits": max(v["missing_vs_suite_best"] for v in series),
                "suite_wins_including_ties": sum(p in results[s][k]["best_on_this_suite"] for s in SUITES),
                "suite_hit_range": max(v["gold_hits"] for v in series) - min(v["gold_hits"] for v in series)}
        summary[k] = {
            "original_only_pick_or_ties": original,
            "original_pick_regret_by_suite": {p: {s: results[s][k]["policies"][p]["missing_vs_suite_best"]
                                                 for s in SUITES} for p in original},
            "descriptive_pooled_best": best({p: v["pooled_hits_descriptive_only"] for p, v in by_policy.items()}),
            "maximin_hits_best": best({p: v["worst_suite_hits"] for p, v in by_policy.items()}),
            "minimax_regret_best": best({p: v["max_regret_hits"] for p, v in by_policy.items()}, min),
            "min_range_best": best({p: v["suite_hit_range"] for p, v in by_policy.items()}, min),
            "policies": by_policy}
    return {"status": data["status"], "source": "https://arxiv.org/html/2612.47170v1",
            "source_lineage": {k: v for k, v in data.items() if k != "rows"},
            "suites": results, "cross_suite": summary, "promotion_eligible": False,
            "interpretation": "Same question IDs and labels; wording variants, not independent units or held-out data. Count regrets are observed retrieval deficits against the highest-scoring tested policy, not paper frozen-choice regret estimates. No inferential statistics."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, help="Original raw result files; regenerate projection")
    parser.add_argument("--input", type=Path, default=Path(__file__).with_name("recorded_counts.json"))
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("selection_regret_results.json"))
    args = parser.parse_args()
    if args.source_dir:
        data = extract(args.source_dir)
        args.input.write_text(json.dumps(data, indent=2) + "\n")
    else:
        data, _ = read(args.input)
    args.output.write_text(json.dumps(calculate(data), indent=2) + "\n")


if __name__ == "__main__":
    main()
