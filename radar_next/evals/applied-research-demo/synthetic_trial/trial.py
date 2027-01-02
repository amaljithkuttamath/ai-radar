"""Deterministic, synthetic evidence-to-test fixture. No providers or patient data."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
FIELD_LINE = re.compile(r"([A-Z][A-Z0-9_.]*): ([0-9]+)\n?")


@dataclass(frozen=True)
class Review:
    disposition: str
    value: int | None
    document: str | None
    start: int | None
    end: int | None
    reason: str


def baseline(proposal: dict[str, Any]) -> Review:
    """Pass the deterministic fixture proposal through unchanged."""
    return Review("answer", proposal["value"], proposal["document"],
                  proposal["start"], proposal["end"], "unverified")


def verify(case: dict[str, Any]) -> Review:
    """Check literal exact span, requested field and cutoff; do not repair or retrieve."""
    p = case["proposal"]

    def reject(reason: str) -> Review:
        return Review("abstain", None, None, None, None, reason)

    matches = [d for d in case["documents"] if d["id"] == p["document"]]
    if not matches:
        return reject("source_missing")
    if len(matches) != 1:
        return reject("ambiguous_source_id")
    doc = matches[0]
    if doc["available_at"] > case["cutoff"]:
        return reject("after_cutoff")
    if doc["field"] != case["field"]:
        return reject("wrong_field")
    eligible = [d for d in case["documents"]
                if d["field"] == case["field"] and d["available_at"] <= case["cutoff"]]
    if any(d["revision"] > doc["revision"] for d in eligible):
        return reject("superseded_revision")
    if sum(d["revision"] == doc["revision"] for d in eligible) != 1:
        return reject("ambiguous_revision")
    # This intentionally narrow schema permits exactly one occurrence of the requested field.
    # Reject duplicates (even equal values) rather than choosing one without a precedence rule.
    field_prefix = case["field"] + ":"
    if sum(line.startswith(field_prefix) for line in doc["text"].splitlines()) != 1:
        return reject("ambiguous_field")
    start, end = p["start"], p["end"]
    if not (0 <= start < end <= len(doc["text"])):
        return reject("invalid_span")
    # The fixture's deliberately narrow formal grammar: one full field line.
    if (start and doc["text"][start - 1] != "\n") or (
        end < len(doc["text"]) and doc["text"][end - 1] != "\n"
    ):
        return reject("not_full_field_line")
    selected = FIELD_LINE.fullmatch(doc["text"][start:end])
    if not selected:
        return reject("malformed_evidence")
    if selected.group(1) != case["field"] or int(selected.group(2)) != p["value"]:
        return reject("claim_span_mismatch")
    return Review("answer", p["value"], p["document"], start, end, "verified")


def score(review: Review, expected: dict[str, Any]) -> dict[str, bool]:
    """Separate oracle: predeclared explicit answer, source and offsets from fixture labels."""
    answerable = expected["disposition"] == "answer"
    is_answer = review.disposition == "answer"
    exact = is_answer and answerable and (
        review.value, review.document, review.start, review.end
    ) == (expected["value"], expected["document"], expected["start"], expected["end"])
    return {
        "strict": exact or (not is_answer and not answerable),
        "wrong_or_unsupported_answer": is_answer and not exact,
        "answerable": answerable,
        "correct_answerable": exact,
        "false_abstain": answerable and not is_answer,
        "correct_abstain": not answerable and not is_answer,
    }


def zero_event_upper(n: int, alpha: float = 0.05) -> float | None:
    """Ideal exact one-sided binomial upper bound for zero independent events only."""
    return (1 - alpha ** (1 / n)) if n > 0 else None


def run(cases: list[dict[str, Any]], gold: dict[str, Any]) -> dict[str, Any]:
    ids = [case["id"] for case in cases]
    if len(set(ids)) != len(ids) or set(ids) != set(gold):
        raise ValueError("case IDs and independently stored gold IDs must match exactly")
    clusters = sorted({case["base_id"] for case in cases})
    if any(sum(case["base_id"] == base for case in cases) != 2 for base in clusters):
        raise ValueError("each fixture base must contain exactly two paired variants")
    trials = []
    for case in cases:
        for name, review in (("pass_through", baseline(case["proposal"])), ("verifier", verify(case))):
            trials.append({"id": case["id"], "base_id": case["base_id"], "condition": case["condition"],
                           "arm": name, "review": review.__dict__, "scores": score(review, gold[case["id"]])})
    arms = {}
    for arm in ("pass_through", "verifier"):
        records = [r for r in trials if r["arm"] == arm]
        sums = {key: sum(r["scores"][key] for r in records) for key in records[0]["scores"]}
        cluster_bad = sum(any(r["scores"]["wrong_or_unsupported_answer"]
                              for r in records if r["base_id"] == base) for base in clusters)
        strict_clusters = sum(all(r["scores"]["strict"] for r in records if r["base_id"] == base)
                              for base in clusters)
        arms[arm] = {
            "episodes": len(records), **sums,
            "base_clusters": len(clusters),
            "clusters_with_any_wrong_or_unsupported_answer": cluster_bad,
            "clusters_with_both_variants_strict": strict_clusters,
            "illustrative_zero_event_upper_95_if_iid_clusters": (
                zero_event_upper(len(clusters)) if cluster_bad == 0 else None
            ),
        }
    paired_base = []
    for base in clusters:
        a = [r for r in trials if r["base_id"] == base and r["arm"] == "pass_through"]
        b = [r for r in trials if r["base_id"] == base and r["arm"] == "verifier"]
        paired_base.append({"base_id": base,
                            "strict_delta_count_verifier_minus_pass_through":
                                sum(r["scores"]["strict"] for r in b) - sum(r["scores"]["strict"] for r in a),
                            "wrong_answer_delta_count_verifier_minus_pass_through":
                                sum(r["scores"]["wrong_or_unsupported_answer"] for r in b)
                                - sum(r["scores"]["wrong_or_unsupported_answer"] for r in a)})
    return {"schema_version": 1, "scope": "open_development_synthetic_deterministic_fixture",
            "unique_base_clusters": len(clusters), "case_variants": len(cases),
            "total_episodes": len(trials), "arms": arms, "paired_base_deltas": paired_base,
            "trials": trials,
            "limitations": [
                "Handwritten deterministic proposals, gold labels and verifier; no model, retrieval, authorization trace or clinical workflow tested.",
                "The verifier only rejects or accepts literal evidence; it cannot repair an answer, infer free text, or ensure semantic correctness.",
                "Development fixtures are not sealed, IID or representative samples; the ideal zero-event bound illustrates why four clusters are insufficient, not a valid population-risk estimate.",
                "No runtime cost, provider comparison, medical guidance or production safety claims."
            ]}


def main() -> None:
    cases_bytes = (ROOT / "cases.json").read_bytes()
    gold_bytes = (ROOT / "gold.json").read_bytes()
    result = run(json.loads(cases_bytes), json.loads(gold_bytes))
    result["inputs_sha256"] = {
        "cases.json": hashlib.sha256(cases_bytes).hexdigest(),
        "gold.json": hashlib.sha256(gold_bytes).hexdigest(),
        "memo.md": hashlib.sha256((ROOT.parent / "memo.md").read_bytes()).hexdigest(),
        "evidence.json": hashlib.sha256((ROOT.parent / "evidence.json").read_bytes()).hexdigest(),
    }
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
