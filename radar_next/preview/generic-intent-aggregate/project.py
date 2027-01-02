"""Only project compact aggregates; no queries, excerpts, or identifiers."""

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
RANK = "a7b3ed8fa117f662d097b049ed515119d02d720ecc74bbaa5caa928cd2f15889"
RELEVANCE = "af0499eca7e03608e452af00898b83846ca3cbe06a9b7e1feec7ef2109454623"


def read(path, expected):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("receipt digest mismatch")
    return json.loads(raw)


def project(rank, relevance):
    r, s = read(rank, RANK), read(relevance, RELEVANCE)
    if not (
        r["all_rank_order_membership_cutoff_target_mapping_checks_passed"]
        and s["all_packet_labels_pairings_evidence_offsets_and_prefix_hashes_verified"]
        and s["pins"]["prior_rank_grade"] == RANK
        and s["pins"]["results"] == r["pins"]["results"]
        and s["queries"] == r["available_queries"] == 8
        and s["missing_source_slots"] == r["missing_source_slots"] == 4
        and s["candidate_pairs"] == 80
        and not r["substitution"]
    ):
        raise ValueError("receipt relationship mismatch")
    a = r["aggregates"]["all"]
    return {
        "scope": "Retrospective generic-intent rank diagnostic and one blinded excerpt-only relevance review; no external recall, held-out or human performance claim.",
        "rank_receipt_sha256": RANK,
        "relevance_receipt_sha256": RELEVANCE,
        "queries": r["available_queries"],
        "missing_source_slots": r["missing_source_slots"],
        "planned_source_slots": r["planned_source_slots"],
        "candidate_counts": r["candidate_counts"],
        "rank_rows_verified": r["total_verified_rank_rows"],
        "intended_at_cutoff": {str(k): a[f"top{k}"] for k in (1, 3, 5, 10)},
        "intended_rank_histogram": a["rank_distribution"],
        "intended_mrr": a["mean_reciprocal_rank"],
        "previous_source_named": {
            k: r["earlier_source_named_claim_queries"][k] for k in ("queries", "rank1")
        },
        "candidate_pairs": s["candidate_pairs"],
        "truncated_candidate_pairs": s["truncated_candidate_pairs"],
        "excerpt_characters": s["excerpt_characters"],
        "evidence_anchors_verified": s["evidence_anchors_verified"],
        "direct_queries_at_cutoff": s["queries_with_at_least_one_direct_by_cutoff"],
        "partial_queries_at_cutoff": s["queries_with_at_least_one_partial_by_cutoff"],
        "overall_relevance": s["overall_relevance_counts"],
        "intended_selected_relevance": s["intended_selected_relevance_counts"],
        "other_retrieved_relevance": s["other_retrieved_relevance_counts"],
        "intended_not_selected": s["intended_not_selected"],
    }


if __name__ == "__main__":
    (HERE / "aggregate.json").write_text(json.dumps(project(*sys.argv[1:]), sort_keys=True, indent=2) + "\n")
