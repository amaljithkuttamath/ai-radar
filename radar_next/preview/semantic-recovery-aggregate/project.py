"""Project frozen mechanical grade into public aggregate only; no raw rows."""

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).parent
EXPECTED = "2fbbafd572827939b046f85a83fc9f371e2e23387e042bb2466ed625ecd41618"
FIELDS = (
    "n",
    "actual_chars",
    "joint_exact",
    "local_reference_vs_target",
    "prediction_vs_target",
    "intended_proof_eligible_n",
    "intended_proof_target_and_local_joint_exact",
    "label_match_with_explicit_ambiguity_alternate",
    "ambiguity",
    "out_of_packet_citations",
)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    d = {}
    for k, v in pairs:
        require(k not in d, "duplicate JSON key")
        d[k] = v
    return d


def projection(path):
    raw = path.read_bytes()
    require(sha(raw) == EXPECTED, "frozen grade receipt digest mismatch")
    grade = json.loads(raw, object_pairs_hook=unique)
    require(
        grade["arm_mapping"] == {"adjacent_merge_360": "packet-1", "baseline_exact": "packet-2"},
        "arm mapping mismatch",
    )
    arms = {}
    for name, alias in (("baseline", "packet-2"), ("adjacent", "packet-1")):
        a = grade["aggregate_by_arm"][alias]
        gaps = grade["engineered_gap_queries_by_arm"][alias]
        arms[name] = {k: a[k] for k in FIELDS}
        arms[name]["gaps"] = {
            k: gaps[k]
            for k in ("n", "joint_exact", "local_reference_vs_target", "prediction_vs_target", "actual_chars")
        }
    # Summaries of the two explicitly documented alternative interpretations,
    # not relabeled gold or raw snippets/reviewer text.
    ambiguity = []
    for alias, rows in grade["rows"].items():
        for row in rows:
            if not row["local_label_match"]:
                require(
                    row["ambiguity"] and row["alternative_label_proof_unadjudicated"],
                    "unexplained disagreement",
                )
                ambiguity.append(
                    {
                        "arm": "adjacent" if alias == "packet-1" else "baseline",
                        "strict_reference": row["local_reference"],
                        "reader_label": row["prediction"],
                        "explicit_alternate_label": row["explicit_alt_label_for_disagreement"],
                        "alternate_proof_adjudicated": False,
                    }
                )
    require(len(ambiguity) == 2, "unexpected disagreement count")
    for a in ambiguity:
        a["interpretation"] = (
            "A reported exploratory comparison was attributed to a real-world setting. The strict reference treats that as contradiction; the reader treats it as insufficient because an independent result is not ruled out."
            if a["arm"] == "adjacent"
            else "A passage reports a direction of improvement but omits the named dataset. The strict reference treats that as insufficient; the reader treats the unscoped result as contradictory."
        )
    return {
        "schema_version": 1,
        "scope": "historical_open_development_same_family_packet_recovery_aggregate_only",
        "grade_receipt_sha256": EXPECTED,
        "arms": arms,
        "paired_local_joint": grade["paired_summary_distinct_queries"]["joint_exact"],
        "paired_target_reference": grade["paired_summary_distinct_queries"]["local_reference_vs_target"],
        "paired_target_prediction": grade["paired_summary_distinct_queries"]["prediction_vs_target"],
        "ambiguities": ambiguity,
        "publication_eligible": False,
        "limitations": [
            "18 repeated distinct queries across two arms; six correlated source families.",
            "Separate context-isolated same-family readers and local references; not independent human gold, held-out, authenticated or provider evaluation.",
            "Local proof is exact minimal-set agreement against authored local references, not true support or broad model accuracy. Target agreement descriptive only.",
            "Same maximum per-document character ceiling but unequal actual characters; no token, cost, equal-budget or superiority claim.",
        ],
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("receipt", type=Path)
    args = p.parse_args()
    out = projection(args.receipt)
    (ROOT / "aggregate.json").write_text(json.dumps(out, sort_keys=True, indent=2) + "\n")
