"""Only aggregate counts from exact independent grade and reservation receipts."""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent
GRADE = "bcd7bcfe0a542a1c8a5a736610081f0299f24a4d9606b05bff8a44b54b064b0d"
ROSTER = "8fee9af536670f0c87686a913036136b903ed5aa795fcf23c11570d79fc0b631"


def load(path, pin):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError("digest mismatch")
    return json.loads(raw)


def project(grade, roster):
    g = load(grade, GRADE)
    r = load(roster, ROSTER)
    if g["pins"]["roster"] != ROSTER or g["selected_families"] != r["selected_count"]:
        raise ValueError("roster mismatch")
    if not g["all_fixed_rank_and_exact_offset_sha_checks_passed"] or g["doc_budget_violations"] != 0:
        raise ValueError("grade invariant failure")
    groups = {}
    for k in ("all", "proof_eligible", "scope_only"):
        a = g["aggregates"][k]
        groups[k] = {
            "n": a["n"],
            "methods": {
                m: {f: v[f] for f in ("complete", "partial", "missing", "chars")}
                for m, v in a["methods"].items()
            },
            "ordinal": a["paired_queries"]["ordinal"],
        }
    return {
        "scope": "retrospective_reserved_boundary_only",
        "grade_sha256": GRADE,
        "roster_sha256": ROSTER,
        "selected_families": r["selected_count"],
        "planned_families": r["slot_count"],
        "prior_excluded_ids": r["excluded_exact_id_count"],
        "unlisted_overlap": r["prior_overlap_outside_enumerated_exact_literals"],
        "completed_queries": g["completed_queries"],
        "planned_queries": g["planned_queries"],
        "absent_date": g["absent_date"],
        "absent_queries": g["absent_queries"],
        "rank1": g["aggregates"]["all"]["rank1"],
        "top3": g["aggregates"]["all"]["top3"],
        "unavailable_sentence_docs": g["unavailable_sentence_docs"],
        "doc_budget_violations": g["doc_budget_violations"],
        "groups": groups,
    }


if __name__ == "__main__":
    (ROOT / "aggregate.json").write_text(json.dumps(project(*sys.argv[1:]), sort_keys=True, indent=2) + "\n")
