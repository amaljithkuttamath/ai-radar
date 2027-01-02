import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent
SEM = "29d168a52efad9226617def324a4fb47ddaa33d8173b036eeedf7f6c5120ca63"
BOUND = "fd41b3db2b27aeb0ab82257d37a60f7aa2bffd2735e7d161ca5fcec733648088"
EARLIER = "5d853a5d4b9acda04b21511bbcae2561a1c4d735fb93d12c35ce88c82c1e566f"


def load(p, h):
    b = Path(p).read_bytes()
    if hashlib.sha256(b).hexdigest() != h:
        raise ValueError("receipt digest mismatch")
    return json.loads(b)


def project(s, b, e):
    s = load(s, SEM)
    b = load(b, BOUND)
    e = load(e, EARLIER)
    if (
        s["pins"]["boundary"] != BOUND
        or s["pins"]["earlier"] != EARLIER
        or not (s["completed_queries"] == b["completed_queries"] == e["completed_queries"])
    ):
        raise ValueError("receipt binding")
    arms = {}
    for a, m in (("X", "baseline_exact"), ("Y", "sentence_matched")):
        arms[a] = {}
        for g in ("all", "proof_eligible", "scope_only"):
            x = s["aggregate"][g][a]
            if x["chars"] != b["aggregates"][g][m]["all_selected_doc_chars"]:
                raise ValueError("actual chars mismatch")
            arms[a][g] = {
                k: x[k]
                for k in (
                    "n",
                    "strict_joint",
                    "strict_label",
                    "exact_set",
                    "local_proof_joint",
                    "local_proof_n",
                    "local_empty_abstention_joint",
                    "reader_target",
                    "reference_target",
                    "target_joint",
                    "chars",
                    "unavailable",
                    "alternates_present",
                    "alternate_label_sensitivity",
                    "alternate_joint_sensitivity",
                )
            }
    return {
        "scope": "retrospective matching-day semantic diagnostic",
        "semantic_sha256": SEM,
        "boundary_sha256": BOUND,
        "earlier_semantic_sha256": EARLIER,
        "arms": arms,
        "strict_pairs": s["paired"]["all"]["strict_joint"],
        "target_pairs": s["paired"]["all"]["target_joint"],
        "earlier_target_joint": {a: e["aggregate"]["all"][a]["target_joint"] for a in ("X", "Y")},
        "earlier_target_pairs": e["paired"]["all"]["target_joint"],
        "selected_families": s["selected_families"],
        "completed_queries": s["completed_queries"],
        "planned_queries": s["planned_queries"],
        "missing_queries": s["missing_queries"],
        "missing_date": s["missing_date"],
        "candidate_counts": b["paper_candidate_counts"],
        "rank1": b["aggregates"]["all"]["rank1"],
        "top3": b["aggregates"]["all"]["top3"],
    }


if __name__ == "__main__":
    (ROOT / "aggregate.json").write_text(json.dumps(project(*sys.argv[1:]), sort_keys=True, indent=2) + "\n")
