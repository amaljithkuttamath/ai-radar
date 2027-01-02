"""Project exact aggregate-only crossdate semantic and boundary receipts."""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent
SEM = "5d853a5d4b9acda04b21511bbcae2561a1c4d735fb93d12c35ce88c82c1e566f"
BOUNDARY = "bcd7bcfe0a542a1c8a5a736610081f0299f24a4d9606b05bff8a44b54b064b0d"
ROSTER = "8fee9af536670f0c87686a913036136b903ed5aa795fcf23c11570d79fc0b631"


def load(p, h):
    b = Path(p).read_bytes()
    if hashlib.sha256(b).hexdigest() != h:
        raise ValueError("receipt digest mismatch")
    return json.loads(b)


def project(s, b, r):
    s = load(s, SEM)
    b = load(b, BOUNDARY)
    r = load(r, ROSTER)
    if (
        b["pins"]["roster"] != ROSTER
        or s["completed_queries"] != b["completed_queries"]
        or s["selected_families"] != r["selected_count"]
    ):
        raise ValueError("roster binding mismatch")
    arms = {}
    for arm, m in (("X", "baseline_exact"), ("Y", "sentence_matched")):
        groups = {}
        for k in ("all", "proof_eligible", "scope_only"):
            a = s["aggregate"][k][arm]
            d = b["aggregates"][k]["methods"][m]
            if a["chars"] != d["chars"]:
                raise ValueError("character discrepancy")
            groups[k] = {
                f: a[f]
                for f in (
                    "n",
                    "strict_joint",
                    "strict_label",
                    "exact_set",
                    "alt_label_sensitivity",
                    "alt_joint_sensitivity",
                    "explicit_alternate",
                    "alternate_proof_match",
                    "local_empty_abstention_joint",
                    "local_proof_joint",
                    "local_proof_n",
                    "reference_target",
                    "reader_target",
                    "target_joint",
                    "chars",
                    "unavailable",
                )
            }
            groups[k]["boundary"] = {f: d[f] for f in ("complete", "partial", "missing")}
        arms[arm] = groups
    if arms["Y"]["all"]["unavailable"] != b["unavailable_sentence_docs"]:
        raise ValueError("unavailable mismatch")
    return {
        "scope": "retrospective_reserved_semantic_aggregate_only",
        "semantic_sha256": SEM,
        "boundary_sha256": BOUNDARY,
        "roster_sha256": ROSTER,
        "selected_families": r["selected_count"],
        "planned_families": r["slot_count"],
        "excluded_prior_ids": r["excluded_exact_id_count"],
        "outside_overlap": r["prior_overlap_outside_enumerated_exact_literals"],
        "completed_queries": s["completed_queries"],
        "planned_queries": s["planned_queries"],
        "missing_queries": s["missing_queries"],
        "missing_date": s["missing_date"],
        "arms": arms,
        "strict_pairs": s["paired"]["all"]["strict_joint"],
        "target_pairs": s["paired"]["all"]["target_joint"],
        "out_of_packet_citations": 0,
        "scope_boundary_pairs": b["aggregates"]["scope_only"]["paired_queries"]["ordinal"],
    }


if __name__ == "__main__":
    (ROOT / "aggregate.json").write_text(json.dumps(project(*sys.argv[1:]), sort_keys=True, indent=2) + "\n")
