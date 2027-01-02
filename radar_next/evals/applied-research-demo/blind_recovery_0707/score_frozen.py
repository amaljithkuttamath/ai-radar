"""Re-score frozen predictions without importing/running either candidate."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KNOWN = {
    "gold.json": "533711652d91e88453a49515e06d0ed7ffa35d5663c19a9fd9ff138db195e598",
    "cases.json": "63ec898fcbe64be7b653c75b61548621fc17715b43c07a57d97168bbff5cd661",
    "manifest.json": "6b50ca491d83f450512d573d1dc9cf4f248f25bb1552595d215e2a9ae17d797f",
    "predictions.json": "39f17d3aa2775fa9d45a621ad141407466628655f0c1263554083b020338db83",
}
REFUSAL = "386bd059b9cbb772f7ce093130f0016dd4504100af4d39520f2cbb121a686254"


def checked(name, expected):
    body = (ROOT / name).read_bytes()
    if hashlib.sha256(body).hexdigest() != expected:
        raise ValueError("Frozen file hash mismatch: " + name)
    return json.loads(body)


def run():
    cases, pred, gold = (checked(f, KNOWN[f]) for f in ("cases.json", "predictions.json", "gold.json"))
    manifest = checked("manifest.json", KNOWN["manifest.json"])
    refusal = checked("prior-preflight-refusal.json", REFUSAL)
    if manifest["sha256"] != {k: KNOWN[k] for k in ("gold.json", "cases.json")}:
        raise ValueError("Manifest mismatch")
    if refusal["status"] != "refused_schema_grammar_mismatch_no_predictions" or refusal["gold_opened"]:
        raise ValueError("Prior refusal state mismatch")
    if pred["gold_opened"] or pred["scores_computed"] or pred["candidate_modified"]:
        raise ValueError("Not frozen predictions")
    ids = {x["id"]: x for x in cases}
    if len(ids) != 24 or set(ids) != set(gold):
        raise ValueError("Wrong case membership")
    arms = pred["arms"]
    pairs = {(t["id"], t["arm"]) for t in pred["trials"]}
    if len(pred["trials"]) != 72 or pairs != {(i, a) for i in ids for a in arms}:
        raise ValueError("Wrong prediction membership")
    metrics, errors, trials = {}, {}, []
    for arm in arms:
        rec = []
        for t in pred["trials"]:
            if t["arm"] != arm:
                continue
            cid = t["id"]
            g, r = gold[cid], t["review"]
            if t["base_id"] != ids[cid]["base_id"]:
                raise ValueError("Paired cluster mismatch")
            exception = t["exception"] is not None
            answerable = g["disposition"] == "answer"
            is_answer = not exception and r["disposition"] == "answer"
            is_abstain = not exception and r["disposition"] == "abstain"
            exact = is_answer and answerable and all(r[k] == g[k] for k in ("value", "document", "start", "end"))
            row = {
                "id": cid, "arm": arm, "base_id": t["base_id"],
                "strict": exact or (is_abstain and not answerable),
                "correct_answerable": exact, "answerable": answerable,
                "wrong_or_unsupported_answer": is_answer and not exact,
                "false_abstain": answerable and is_abstain,
                "correct_abstain": not answerable and is_abstain,
                "exception": exception, "review_reason": r["reason"] if not exception else "exception",
            }
            rec.append(row)
            trials.append(row)
        stat = {k: sum(x[k] for x in rec) for k in (
            "strict", "correct_answerable", "answerable", "wrong_or_unsupported_answer",
            "false_abstain", "correct_abstain", "exception")}
        stat["episodes"] = len(rec)
        base_ids = {x["base_id"] for x in rec}
        stat["base_clusters"] = len(base_ids)
        stat["clusters_both_strict"] = sum(all(x["strict"] for x in rec if x["base_id"] == b) for b in base_ids)
        stat["clusters_with_wrong_answer"] = sum(any(x["wrong_or_unsupported_answer"] for x in rec if x["base_id"] == b) for b in base_ids)
        metrics[arm] = stat
        errors[arm] = [(x["id"], x["review_reason"]) for x in rec if not x["strict"]]
    return {
        "schema_version": 1,
        "scope": "separate_context_authored_synthetic_grammar_challenge_not_population_or_model_evaluation",
        "sealed_input_sha256": KNOWN,
        "candidate_commit": "de28f31f678042910543701420c5a052811b4605",
        "candidate_code_sha256": {k: v for k, v in pred["input_sha256"].items() if k.endswith(".py")},
        "candidate_precommitted_before_labels_opened": True,
        "first_incompatible_fixture_refusal_sha256": REFUSAL,
        "case_variants": 24, "unique_base_clusters": 12, "total_episodes": 72,
        "arms": metrics, "non_strict_cases": errors, "scores": trials,
        "limitations": [
            "Same-family context-isolated fixture author and predictor, no model/clinical/real-world performance.",
            "Exact prescribed grammar, synthetic records, and exact-match answer/source/span target. Non-IID authored clusters; no population rate extrapolation.",
            "Original incompatible fixture was refused, not scored; no candidate change before second compatible set.",
            "No tuning on this scored challenge.",
        ],
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
