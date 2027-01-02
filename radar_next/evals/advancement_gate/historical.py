"""Metadata-only replay of actual existing Dec31 open-development receipt."""

import argparse
import json
from collections import Counter
from pathlib import Path

from gate import HOLD, sha, strict_json


def replay(eval_root):
    base = eval_root / "reader_equal_budget_dec31_0732"
    scores = strict_json((base / "blind-scores.json").read_bytes())
    origin = strict_json((base / "arm-origins-after-score.json").read_bytes())
    manifest = strict_json((base / "manifest.json").read_bytes())
    hashes = {
        name: sha((base / name).read_bytes())
        for name in (
            "questions.json",
            "gold.json",
            "manifest.json",
            "R-blind.json",
            "S-blind.json",
            "blind-scores.json",
            "arm-origins-after-score.json",
        )
    }
    for k in (
        "questions.json",
        "gold.json",
        "manifest.json",
        "R-blind.json",
        "S-blind.json",
    ):
        if hashes[k] != scores["input_hashes"][k]:
            raise ValueError("historical input artifact mismatch")
    if manifest["sha256"] != {k: hashes[k] for k in manifest["sha256"]}:
        raise ValueError("manifest digest mismatch")
    if scores["input_hashes"]["source_packet"] != manifest["source_packet_sha256"]:
        raise ValueError("declared source packet digest mismatch")
    if (
        origin["R"]["origin"] != "A"
        or origin["S"]["origin"] != "B"
        or origin["R"]["sha256"] != hashes["R-blind.json"]
        or origin["S"]["sha256"] != hashes["S-blind.json"]
    ):
        raise ValueError("historical origin receipt mismatch")
    rows = scores["rows"]
    if [r["id"] for r in rows] != manifest["question_ids"]:
        raise ValueError("historical paired IDs mismatch")
    counts = {arm: dict(Counter(r[arm]["grade"] for r in rows)) for arm in ("R", "S")}
    pref = dict(Counter(r["usefulness_preference"] for r in rows))
    if any(
        any(counts[arm].get(k, 0) != v for k, v in scores["counts"][arm].items())
        for arm in counts
    ):
        raise ValueError("historical grade counts mismatch")
    if any(pref.get(k, 0) != v for k, v in scores["preference_counts"].items()):
        raise ValueError("historical preference counts mismatch")
    return {
        "scope": "historical_open_development_metadata_replay_not_advancement",
        "dec31": {
            "status": HOLD,
            "local_metric_disposition": "exploratory_positive_observation_not_formal_gate",
            "actual_arms": {
                "baseline": "R ordinary concise",
                "candidate": "S decision-first",
            },
            "artifact_sha256": hashes,
            "source_packet_sha256_reported_not_reopened": manifest[
                "source_packet_sha256"
            ],
            "paired_ids": manifest["question_ids"],
            "denominator": len(rows),
            "strict_full": {arm: counts[arm].get("full", 0) for arm in counts},
            "usefulness_preference": scores["preference_counts"],
            "material_unsupported_claims_reported": scores["unsupported_claims_counts"],
            "answer_words_actual": scores["observed_answer_words"],
            "cost_runtime": "unmeasured",
            "reasons": [
                "Historical open-development prompts, one same-family author pair and one same-family blinded grader.",
                "Prompt variants, not verified baseline/candidate commits with authenticated preregistration/evaluation timestamps.",
                "Source packet hash is retained in receipt, not verified against raw packet here. Corpus coverage and user outcomes unassessed.",
                "Observed strict result 4/6 to 5/6, preference 2 versus 3 with one tie, no generalized superiority or advancement.",
            ],
        },
        "grammar_diagnostic": {
            "status": HOLD,
            "comparison": "noncomparable",
            "literal_fixture_readme_sha256": sha(
                (
                    eval_root / "applied-research-demo/synthetic_trial/README.md"
                ).read_bytes()
            ),
            "typed_candidate_readme_sha256": sha(
                (eval_root / "typed_evidence_candidate/README.md").read_bytes()
            ),
            "reasons": [
                "Original narrow integer-only fixture and broader typed decimal/unit candidate have different declared admissible grammars.",
                "Separate open-development examples, not same-input sealed paired comparison; do not compare pass counts or tune against sealed cases.",
            ],
        },
        "publication_eligible": False,
        "automatic_merge": False,
        "authorization_verified": False,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("eval_root", type=Path)
    a = p.parse_args()
    print(json.dumps(replay(a.eval_root), sort_keys=True, indent=2))
