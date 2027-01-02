"""Project only allowed aggregate fields from pinned independent receipts."""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent
BOUNDARY = "bbfd4d6d54befe1730197d43b71b1206eb3dd0217b42a3941b7d77d0de80ba1f"
SEMANTIC = "66b98740e86da01ae6b110a27612dd3efa8ad9f1a4b802092bc164b2b2a9146b"


def load(path, expected):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("receipt digest mismatch")
    return json.loads(raw)


def project(boundary, semantic):
    data = load(boundary, BOUNDARY)
    sem = load(semantic, SEMANTIC)
    a = {}
    for arm, method in zip(
        ("baseline", "centered", "sentence"), ("baseline_exact", "centered_matched", "sentence_matched")
    ):
        b = data["aggregate"]["distinct"]["methods"][method]
        s = sem["aggregate"][arm]
        g = sem["six_original_gap_queries"][arm]
        if b["chars"] != s["actual_chars"] or s["n"] != 18 or g["n"] != 6:
            raise ValueError("receipts disagree")
        a[arm] = {
            "boundary_complete": b["complete"],
            **{
                k: s[k]
                for k in (
                    "n",
                    "actual_chars",
                    "strict_joint",
                    "local_reference_vs_target",
                    "reader_vs_target",
                    "intended_proof_target_and_local_joint",
                    "intended_proof_eligible_n",
                    "label_sensitivity",
                    "joint_sensitivity_explicit_proof_only",
                    "explicit_alternate_adjudications",
                    "unavailable_documents",
                    "out_of_packet_citations",
                )
            },
            "gaps": {k: g[k] for k in ("n", "strict_joint", "target_and_local_exact_joint")},
        }
    if (
        len(data["absent_selected_doc_passages"]) != a["sentence"]["unavailable_documents"]
        or "anchored budgets validated" not in data["invariants"]
    ):
        raise ValueError("boundary invariants mismatch")
    return {
        "scope": "historical_open_development_aggregate_only",
        "boundary_sha256": BOUNDARY,
        "semantic_sha256": SEMANTIC,
        "arms": a,
        "recorded_anchored_character_budgets_validated": "anchored budgets validated" in data["invariants"],
        "paired": {
            k: sem["paired_summary"][k]["strict_joint"]
            for k in ("sentence_minus_baseline", "sentence_minus_centered")
        },
    }


if __name__ == "__main__":
    (ROOT / "aggregate.json").write_text(json.dumps(project(*sys.argv[1:]), sort_keys=True, indent=2) + "\n")
