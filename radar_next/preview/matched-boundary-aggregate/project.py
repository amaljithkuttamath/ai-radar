"""Aggregate-only public projection of frozen independent boundary audit."""

from pathlib import Path
import argparse
import hashlib
import json

ROOT = Path(__file__).parent
HASH = "2cdf9f02185dc0b721e37d104ba9578263d140787edb92e367888acdcb72ca4d"
FIELDS = (
    "n",
    "complete_boundary_union",
    "proof_eligible_n",
    "proof_eligible_complete_boundary",
    "insufficient_target_n",
    "insufficient_scope_boundary_complete",
    "actual_selected_chars_all_documents",
    "covered_boundary_chars",
    "total_boundary_chars",
    "per_document_actual_char_comparison_to_baseline",
)


def project(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != HASH:
        raise ValueError("receipt digest mismatch")
    x = json.loads(raw)
    return {
        "scope": "historical_open_development_matched_actual_character_boundary_only",
        "grade_receipt_sha256": HASH,
        "aggregate": {
            group: {method: {k: v[k] for k in FIELDS} for method, v in methods.items()}
            for group, methods in x["aggregate"].items()
        },
        "paired_comparison": x["paired_comparison"],
        "limitations": [
            "Fixed BM25 rankings and selected document identities, 18 distinct reused queries, 6 engineered gaps.",
            "Each variant no greater than baseline actual characters per document/query, lower realized totals after whole-word trimming; not measured tokens or equal monetary cost.",
            "Exact authored boundary coverage is not semantic proof; insufficient scope examples excluded from proof-eligible counts.",
            "Historical open development, not human, heldout, provider, broad corpus or production result.",
        ],
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("receipt", type=Path)
    a = p.parse_args()
    (ROOT / "aggregate.json").write_text(json.dumps(project(a.receipt), sort_keys=True, indent=2) + "\n")
