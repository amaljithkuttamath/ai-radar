"""Re-score frozen predictions only; never import the candidate."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent
KNOWN = {
    "cases.json": "f2210e654e6b32c0afa6538cdc34bf08bf0fa4d70c570f763e1074c261f678c0",
    "gold.json": "47d9679a5335b38a7e4a17c48c83cf40f611cee65863f5c85f2d14087c6f0576",
    "manifest.json": "15ce39165c0fd81c1dbea53c26a4751e76086f8cc7b013d982123ca185571b23",
    "predictions.json": "e262977de2d550f577ed43115637e7850a47cd482e3572275d9cf2a0c4432ffd",
}


def read(name):
    raw = (ROOT / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != KNOWN[name]:
        raise ValueError("Frozen file hash mismatch: " + name)
    return json.loads(raw)


def run():
    cases, gold, manifest, pred = (read(n) for n in ("cases.json", "gold.json", "manifest.json", "predictions.json"))
    if manifest["sha256"] != {k: KNOWN[k] for k in ("cases.json", "gold.json")}:
        raise ValueError("Manifest mismatch")
    ids = {x["id"]: x for x in cases}
    if len(ids) != len(gold) or len(ids) != 32 or set(ids) != set(gold) or set(ids) != {x["id"] for x in pred["predictions"]} or len(pred["predictions"]) != 32:
        raise ValueError("Wrong case membership")
    if pred["gold_opened"] or pred["candidate_modified"] or pred["scores_computed"]:
        raise ValueError("Not frozen predictions")
    rows = []
    for t in pred["predictions"]:
        cid = t["id"]
        g, case, r = gold[cid], ids[cid], t["prediction"]
        e, ex = r["evidence"], t["exception"] is not None
        ans = g["disposition"] == "answer"
        is_answer = not ex and r["disposition"] == "answer"
        is_abstain = not ex and r["disposition"] == "abstain"
        exact = is_answer and ans and isinstance(e, dict) and all(e[k] == g[k] for k in (
            "observation_id", "value", "unit", "start", "end", "span", "span_sha256", "body_sha256"))
        if exact:
            docs = [d for d in case["documents"] if d["observation_id"] == e["observation_id"]]
            req = case["request"]
            exact = len(docs) == 1 and all(e[k] == req[k] for k in (
                "item_id", "field", "source_class", "unit", "as_of")) and all(e[k] == docs[0][k] for k in (
                "revision", "observed_at", "body_sha256"))
        rows.append({
            "id": cid, "base_id": case["base_id"], "answerable": ans,
            "strict": bool(exact or (is_abstain and not ans and e is None)),
            "correct_answerable": bool(exact),
            "wrong_or_unsupported_answer": bool(is_answer and not exact),
            "false_abstain": bool(ans and is_abstain),
            "correct_abstain": bool(not ans and is_abstain and e is None),
            "exception": ex, "reason": r["reason"],
        })
    m = {k: sum(x[k] for x in rows) for k in (
        "strict", "answerable", "correct_answerable", "wrong_or_unsupported_answer",
        "false_abstain", "correct_abstain", "exception")}
    bases = {x["base_id"] for x in rows}
    m["clusters_both_strict"] = sum(all(x["strict"] for x in rows if x["base_id"] == b) for b in bases)
    m["clusters_with_wrong_answer"] = sum(any(x["wrong_or_unsupported_answer"] for x in rows if x["base_id"] == b) for b in bases)
    m["case_variants"] = 32
    m["base_clusters"] = len(bases)
    return {
        "scope": "separate_context_authored_typed_literal_development_challenge_non_iid",
        "sealed_input_sha256": KNOWN,
        "candidate_commit": "fafb1807942f9d657f819dc00cba45afde063aec",
        "candidate_sha256": pred["input_sha256"]["candidate.py"],
        "metrics": m,
        "non_strict_cases": [x for x in rows if not x["strict"]],
        "scores": rows,
        "limitations": [
            "Separate-context same-family candidate and fixture authors; no model inference, semantic or clinical validation.",
            "Prescribed exact decimal/unit/source-class grammar with caller-supplied metadata; source truth, external authenticity and cross-call immutability unassessed.",
            "No comparison to original integer challenge because scopes differ; not IID population sample.",
            "No tuning on scored cases.",
        ],
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
