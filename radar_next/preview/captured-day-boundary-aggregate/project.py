import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent
FULL = "fd41b3db2b27aeb0ab82257d37a60f7aa2bffd2735e7d161ca5fcec733648088"
SMALL = "bcd7bcfe0a542a1c8a5a736610081f0299f24a4d9606b05bff8a44b54b064b0d"


def load(p, h):
    b = Path(p).read_bytes()
    if hashlib.sha256(b).hexdigest() != h:
        raise ValueError("digest mismatch")
    return json.loads(b)


def project(full, small):
    f = load(full, FULL)
    s = load(small, SMALL)
    if (
        f["pins"]["earlier_eight_document_receipt"] != SMALL
        or not f["all_fixed_rank_membership_cutoff_offset_sha_checks_passed"]
    ):
        raise ValueError("receipt binding mismatch")
    if f["completed_queries"] != s["completed_queries"] or f["planned_queries"] != s["planned_queries"]:
        raise ValueError("query count mismatch")
    groups = {}
    for k in ("all", "proof_eligible", "scope_only"):
        a = f["aggregates"][k]
        b = s["aggregates"][k]
        groups[k] = {
            "n": a["queries"],
            "ordinal": a["paired_queries"]["ordinal"],
            "rank1": a["rank1"],
            "top3": a["top3"],
            "methods": {
                m: {
                    "complete": a[m]["complete"],
                    "partial": a[m]["partial"],
                    "missing": a[m]["selected_target_no_overlap"] + a[m]["target_not_selected"],
                    "small_complete": b["methods"][m]["complete"],
                }
                for m in ("baseline_exact", "sentence_matched")
            },
        }
    return {
        "scope": "boundary only retrospective matching-day captured inventory",
        "full_sha256": FULL,
        "small_sha256": SMALL,
        "groups": groups,
        "candidate_counts": f["paper_candidate_counts"],
        "completed_queries": f["completed_queries"],
        "planned_queries": f["planned_queries"],
        "missing_queries": f["missing_queries"],
        "missing_date": f["missing_date"],
        "earlier_eight_document_rank": f["earlier_eight_document_rank"],
        "selected_characters": f["selected_characters"],
        "per_document_budget": f["per_document_budget"],
        "stored_rank_receipts_verified": True,
        "independent_bm25_rescore": False,
    }


if __name__ == "__main__":
    (ROOT / "aggregate.json").write_text(json.dumps(project(*sys.argv[1:]), sort_keys=True, indent=2) + "\n")
