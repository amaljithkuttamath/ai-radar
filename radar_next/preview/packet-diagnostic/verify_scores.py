"""Portable arithmetic verification derived from frozen independent audit; no source packet access or new review."""

import hashlib
import json
from collections import Counter
from pathlib import Path

HASHES = {
    "challenges": "1a160232bf4be965b49bd0760c512568f8585b93fc8a737400914341fc36dedf",
    "gold": "23f8709fa766358ea7aa861a73494bebed1362f87aa719756560a8635bbc0c91",
    "manifest": "8a0c54dc62e17d042ff505525f4912e95319498bb5c68ae04a77132f1d0285bb",
    "predictions": "3eaab5cf0100eb87588e02ec81c61a2e93a5f90e15db93a5c5b12fc68cfe1ed8",
    "source_packet": "db47f3fa89206f289fdc60ceb1a70ceb99eecf371ce11b781028ab7c0993de3b",
}
LABELS = ("entailed", "contradicted", "insufficient")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def read_exact(path, name, *, parse=True):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != HASHES[name]:
        raise ValueError(f"frozen {name} digest mismatch")
    return json.loads(data, object_pairs_hook=unique_object) if parse else None


def confusion(rows, truth):
    return {
        label: {
            predicted: sum(r[truth] == label and r["prediction"] == predicted for r in rows)
            for predicted in LABELS
        }
        for label in LABELS
    }


def stats(rows):
    return {
        "n": len(rows),
        "local_label_correct": sum(r["local_correct"] for r in rows),
        "local_minimal_set_exact": sum(r["minimal_spans_exact"] for r in rows),
        "local_label_and_minimal_set_exact": sum(
            r["local_correct"] and r["minimal_spans_exact"] for r in rows
        ),
        "target_label_agreement_descriptive_only": sum(r["target_agreement"] for r in rows),
        "local_confusion_truth_rows_predicted_columns": confusion(rows, "local_gold"),
        "target_confusion_truth_rows_predicted_columns": confusion(rows, "target_gold"),
    }


def recompute(base):
    challenge = read_exact(base / "challenges.json", "challenges")
    gold = read_exact(base / "gold.json", "gold")["gold"]
    manifest = read_exact(base / "manifest.json", "manifest")
    predictions = read_exact(base / "predictions.json", "predictions")
    require(manifest["challenge_sha256"] == HASHES["challenges"], "frozen fixture/structure mismatch")
    require(manifest["gold_sha256"] == HASHES["gold"], "frozen fixture/structure mismatch")
    require(manifest["source_packet_sha256"] == HASHES["source_packet"], "frozen fixture/structure mismatch")
    ids = [r["id"] for r in challenge["challenges"]]
    pred_ids = [r["id"] for r in predictions]
    require(len(set(ids)) == len(ids) == 24 == manifest["variants"], "frozen fixture/structure mismatch")
    require(set(ids) == set(gold), "frozen fixture/structure mismatch")
    require(pred_ids == ids and len(set(pred_ids)) == len(pred_ids), "frozen fixture/structure mismatch")
    indexed = dict(zip(ids, challenge["challenges"]))
    rows = []
    for prediction in predictions:
        cid = prediction["id"]
        row = gold[cid]
        require(
            set(prediction) == {"id", "verdict", "reason", "evidence_span_ids"},
            "frozen fixture/structure mismatch",
        )
        require(
            prediction["verdict"] in LABELS
            and isinstance(prediction["reason"], str)
            and prediction["reason"].strip(),
            "frozen fixture/structure mismatch",
        )
        supplied = [s["span_id"] for s in indexed[cid]["packet"]]
        require(supplied == row["local_packet"]["packet_span_ids"], "frozen fixture/structure mismatch")
        observed = prediction["evidence_span_ids"]
        minimal = row["local_packet"]["sufficient_minimal_span_ids"]
        require(
            isinstance(observed, list) and all(isinstance(s, str) for s in observed),
            "frozen fixture/structure mismatch",
        )
        require(len(set(observed)) == len(observed), "frozen fixture/structure mismatch")
        local, target = row["local_packet"]["verdict"], row["target"]["verdict"]
        require(local in LABELS and target in LABELS, "frozen fixture/structure mismatch")
        gap = target == "entailed" and local == "insufficient"
        require(gap == row["target_entailed_but_local_insufficient"], "frozen fixture/structure mismatch")
        rows.append(
            {
                "id": cid,
                "variant": row["variant"],
                "target_family_id": row["target_family_id"],
                "target_gold": target,
                "local_gold": local,
                "prediction": prediction["verdict"],
                "local_correct": prediction["verdict"] == local,
                "target_agreement": prediction["verdict"] == target,
                "predicted_span_ids": observed,
                "expected_minimal_span_ids": minimal,
                "minimal_spans_exact": set(observed) == set(minimal),
                "span_ids_in_packet": set(observed) <= set(supplied),
                "target_entailed_local_insufficient": gap,
            }
        )
    gaps = [r for r in rows if r["target_entailed_local_insufficient"]]
    per_variant = {
        v: stats([r for r in rows if r["variant"] == v]) for v in sorted({r["variant"] for r in rows})
    }
    return {
        "scope": "Historical Dec31 open-development supplied-packet diagnostic; single agent, no population or held-out claim",
        "freeze_sha256": HASHES,
        "exact_ids_and_order": True,
        "overall": stats(rows),
        "per_variant": per_variant,
        "local_sufficient_cases_with_correct_label_and_exact_proof": {
            "n": sum(r["local_gold"] != "insufficient" for r in rows),
            "correct": sum(
                r["local_gold"] != "insufficient"
                and r["local_correct"]
                and r["minimal_spans_exact"]
                and r["span_ids_in_packet"]
                for r in rows
            ),
        },
        "local_insufficient_cases_with_empty_proof_and_correct_abstention": {
            "n": sum(r["local_gold"] == "insufficient" for r in rows),
            "correct": sum(
                r["local_gold"] == "insufficient" and r["local_correct"] and not r["predicted_span_ids"]
                for r in rows
            ),
        },
        "target_entailed_vs_local_gap": {
            "target_entailed_total": sum(r["target_gold"] == "entailed" for r in rows),
            "target_entailed_with_local_entailed": sum(
                r["target_gold"] == r["local_gold"] == "entailed" for r in rows
            ),
            "missing_support_packet_count": len(gaps),
            "correct_local_abstentions": sum(
                r["local_correct"] and not r["predicted_span_ids"] for r in gaps
            ),
            "ids": [r["id"] for r in gaps],
            "interpretation": "These are designed retrieval/citation gaps, not reviewer false negatives on local evidence.",
        },
        "out_of_packet_citations": sum(not r["span_ids_in_packet"] for r in rows),
        "predicted_labels": dict(Counter(r["prediction"] for r in rows)),
        "rows": rows,
        "limitations": [
            "No raw packet body reproduced or prediction rerun.",
            "Gold/source receipts were independently audited before prediction access. Verdict and minimal-set scoring is exact against frozen gold; optional scope-boundary citations are not required.",
            "Target agreement is descriptive only: the instructed task was local packet support. Gap cases deliberately omit target evidence.",
            "Twenty-four correlated variants across six historical source families; not prospective, representative, independent human evaluation, or production coverage.",
        ],
    }


def verify(base):
    raw = (base / "grade.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != "d7b650ac76ba97d600e538e8e6bf27d7742a0778e9e6579916e12fb56b875cf7":
        raise ValueError("frozen grader digest mismatch")
    observed = json.loads(raw, object_pairs_hook=unique_object)
    calculated = recompute(base)
    if calculated != observed:
        raise ValueError("frozen grade arithmetic mismatch")
    return observed["overall"]


if __name__ == "__main__":
    verified = verify(Path(__file__).parent / "fixtures")
    print(
        "Frozen grade arithmetic verified against pinned selected fixtures; original source packet not reopened."
    )
