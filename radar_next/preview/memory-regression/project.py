import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent
PIN = "d65cddd74a24e14c4842b09a35de9786e498b140a2564e63fdc9c82200a39f6d"
CONSERVATIVE = "e7e381a0218b6d7b562914e39e53b44d68cb0b8ca3d28a9b77af0b7fba35463c"
PLAN = "ac12de6d79512e0a8340e38580fc0f5d4eba41b2e9d3fdae7f41ba6d6d2ee7ea"


def load(path, pin):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError("receipt digest mismatch")
    return json.loads(raw)


def project(path, conservative, plan):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("grade digest mismatch")
    d = json.loads(raw)
    if not all(
        d[k]
        for k in (
            "same_memory_contents_verified",
            "structured_projection_verified",
            "all_record_indices_and_local_citations_verified",
        )
    ):
        raise ValueError("grade invariants failed")
    c = load(conservative, CONSERVATIVE)
    p = load(plan, PLAN)
    if (
        c["plan_sha256"] != PLAN
        or c["source_history_sha256"] != d["pins"]["source_history"]
        or p["source_history_expected_sha256"] != d["pins"]["source_history"]
    ):
        raise ValueError("follow-up binding mismatch")
    if (
        c["original_characters"] != d["evidence_chars"]["A1"]
        or c["record_count"] != d["record_notes_omitted"]
        or c["records_changed"] != 0
        or c["semantic_rerun"]
        or c["semantic_outcomes_inferred"]
    ):
        raise ValueError("identity receipt mismatch")
    return {
        "conservative_followup": {
            "receipt_sha256": CONSERVATIVE,
            "plan_sha256": PLAN,
            **{
                k: c[k]
                for k in (
                    "record_count",
                    "nonempty_notes_preserved",
                    "notes_dropped",
                    "original_characters",
                    "projected_characters",
                    "characters_saved",
                    "records_changed",
                    "semantic_rerun",
                    "semantic_outcomes_inferred",
                )
            },
        },
        "scope": "designed synthetic decision regression",
        "grade_sha256": PIN,
        "n": d["n"],
        "gold_decisions": d["gold_decisions"],
        "arms": d["arms"],
        "pairs": d["pairs"],
        "evidence_chars": d["evidence_chars"],
        "evidence_char_reduction_percent": d["evidence_char_reduction_percent"],
        "notes_omitted": d["record_notes_omitted"],
        "identity_and_order_verified": True,
        "loss_mechanisms": {
            "provisional_score": "Provisional score mistaken for a measured score.",
            "scope_note": "Offline approval mistaken for distribution approval.",
            "invalidated_clearance": "Safety clearance invalidated without replacement, but treated as valid.",
        },
    }


if __name__ == "__main__":
    (ROOT / "aggregate.json").write_text(json.dumps(project(*sys.argv[1:]), sort_keys=True, indent=2) + "\n")
