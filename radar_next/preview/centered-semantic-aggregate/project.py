"""Aggregate-only projection of the exact frozen centered semantic receipt."""

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).parent
HASH = "d60c78425c1bfa4f496f70c489f601ba8fd9990614c4f3e4e8c481b046dc8628"
FIELDS = (
    "n",
    "actual_chars",
    "strict_joint",
    "local_reference_vs_target",
    "reader_vs_target",
    "intended_proof_eligible_n",
    "intended_proof_target_and_local_joint",
    "label_sensitivity",
    "joint_sensitivity_explicit_proof_only",
    "explicit_alternate_adjudications",
    "out_of_packet_citations",
)


def project(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != HASH:
        raise ValueError("frozen grade digest mismatch")
    d = json.loads(raw)
    arms = {}
    for name in ("baseline", "centered"):
        arms[name] = {k: d["aggregate"][name][k] for k in FIELDS}
        gaps = d["six_original_gap_queries"][name]
        arms[name]["gaps"] = {
            k: gaps[k]
            for k in (
                "n",
                "strict_joint",
                "local_reference_vs_target",
                "reader_vs_target",
                "target_and_local_exact_joint",
                "actual_chars",
            )
        }
    return {
        "scope": "historical_open_development_centered_matched_semantic_aggregate_only",
        "grade_receipt_sha256": HASH,
        "arms": arms,
        "paired_strict_local_joint": d["paired_summary"]["strict_joint"],
        "paired_target_reference": d["paired_summary"]["local_reference_vs_target"],
        "paired_target_reader": d["paired_summary"]["reader_vs_target"],
        "negative_interpretation": "Two centered strict disagreements involve clipped attribution or governing predicate. The reader interpreted the partial source context as sufficient, but the strict reference held both as insufficient. The reference explicitly documented contingent alternative label and proof readings for those cases.",
        "third_alternate": "A separate claim attributes a measured contrast to a different evaluation setting. The strict reference marks insufficient; the alternative interprets the attribution as contradicted. Reader matched the primary label.",
        "limitations": [
            "18 reused distinct queries, six correlated target families, different context-isolated same-family readers and local references.",
            "Local exact joint agreement is not truth or semantic support certification; intended-target agreement is descriptive only.",
            "Character ceiling matched per document/query; actual characters lower, not equal realized cost or measured tokens.",
            "Historical development only; no human, held-out, provider, production or general superiority claim.",
        ],
        "publication_eligible": False,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("receipt", type=Path)
    a = p.parse_args()
    (ROOT / "aggregate.json").write_text(json.dumps(project(a.receipt), sort_keys=True, indent=2) + "\n")
