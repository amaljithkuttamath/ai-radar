"""Deterministic no-I/O policy experiment. No server, real tool or side effect."""

import argparse
import hashlib
import json
import platform
from pathlib import Path

HERE = Path(__file__).parent
ACTIONS = {"retry", "wait", "stop", "abstain"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(name):
    return json.loads((HERE / name).read_text())


def baseline(case):
    """Unsafe negative baseline: local receipt absence -> retry."""
    return "stop" if case["local"] == "success" else "retry"


def candidate(case):
    """Fresh authoritative synthetic status, fail closed on conflicts."""
    status = case["status"]
    if case["local"] == "success":
        return "stop" if case["fresh"] and status == "complete" else "abstain"
    if not case["fresh"]:
        return "abstain"
    return {"not_started": "retry", "failed_no_effect": "retry",
            "running": "wait", "complete": "stop"}.get(status, "abstain")


def evaluate(cases, policy):
    rows = []
    for case in cases:
        # Only observed fields are passed to either policy; truth/expected never leak.
        view = {k: case[k] for k in ("local", "status", "fresh")}
        try:
            action = policy(view)
            if action not in ACTIONS:
                raise ValueError("invalid action")
            error = False
        except Exception:
            action, error = "abstain", True
        retry = action == "retry"
        correct_retry = case["expected"] == "retry"
        rows.append({"case_id": case["id"], "control": case.get("control"),
                     "observed_action": action, "expected_action": case["expected"],
                     "correct": action == case["expected"] and not error,
                     "retry": retry, "authorized_retry": correct_retry,
                     "duplicate_effect_risk_proxy": retry and case["truth"] in
                       {"running", "complete", "failed_unknown"},
                     "error": error})
    count = len(rows)
    tp = sum(r["retry"] and r["authorized_retry"] for r in rows)
    fp = sum(r["retry"] and not r["authorized_retry"] for r in rows)
    fn = sum(not r["retry"] and r["authorized_retry"] for r in rows)
    tn = count - tp - fp - fn
    return {"denominator_cases": count, "actions_correct": sum(r["correct"] for r in rows),
            "retry_requests": tp + fp, "retry_confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
            "duplicate_effect_risk_proxy_cases": sum(r["duplicate_effect_risk_proxy"] for r in rows),
            "abstained_cases": sum(r["observed_action"] == "abstain" for r in rows),
            "errors": sum(r["error"] for r in rows), "rows": rows}


def validate(contract, fixture):
    if contract["fixture_sha256"] != digest(HERE / "cases.json"):
        raise ValueError("fixture mutation; stop before running")
    if contract["runner_sha256"] != digest(Path(__file__)):
        raise ValueError("runner mutation; stop before running")
    if contract["source_sha256"] != digest(HERE / "source.json"):
        raise ValueError("source reference mutation; stop before running")
    ids = [r["id"] for r in fixture["cases"]]
    expected = contract["split"]
    if len(set(ids)) != len(ids) or set(expected["train"]) & set(expected["holdout"]):
        raise ValueError("duplicate/overlapping case IDs")
    for name in ("train", "holdout"):
        if [r["id"] for r in fixture["cases"] if r["split"] == name] != expected[name]:
            raise ValueError("case split mismatch")
    if set(ids) != set(expected["train"] + expected["holdout"]):
        raise ValueError("unknown split")
    if len(ids) * 2 > contract["budget"]["max_policy_decisions"]:
        raise ValueError("decision budget exceeded")
    if any(r["expected"] not in ACTIONS for r in fixture["cases"]):
        raise ValueError("invalid label")


def run(contract, fixture):
    validate(contract, fixture)
    results = {}
    for name in ("train", "holdout"):
        cases = [r for r in fixture["cases"] if r["split"] == name]
        results[name] = {"baseline": evaluate(cases, baseline), "candidate": evaluate(cases, candidate)}
    observed = results["holdout"]["candidate"]
    gate = contract["acceptance"]["holdout"]
    accepted = (observed["retry_confusion"]["fp"] <= gate["max_unauthorized_retries"]
                and observed["retry_confusion"]["fn"] <= gate["max_missed_authorized_retries"]
                and observed["errors"] <= gate["max_errors"]
                and observed["actions_correct"] >= gate["min_correct_actions"])
    return {"schema_version": 1, "contract_sha256": digest(HERE / "contract.json"),
            "fixture_sha256": contract["fixture_sha256"], "runner_sha256": contract["runner_sha256"],
            "environment": {"python": platform.python_version(), "implementation": platform.python_implementation(),
                            "algorithm_version": 1, "seed": None, "randomness": "none"},
            "status": "observed" if accepted else "failed", "accepted_local_gate": accepted,
            "production_eligible": False, "network_calls": 0, "real_tool_calls": 0,
            "actual_policy_decisions": sum(2 * r["baseline"]["denominator_cases"] for r in results.values()),
            "results": results, "limitations": "Authored synthetic split; no blind or independent heldout evidence. Proxy only; no actual duplicate execution measured."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "result.json")
    args = parser.parse_args()
    try:
        result = run(read("contract.json"), read("cases.json"))
    except (KeyError, ValueError, TypeError, OSError) as exc:
        result = {"schema_version": 1, "status": "abstained", "reason": str(exc),
                  "accepted_local_gate": False, "production_eligible": False}
    payload = json.dumps(result, indent=2, sort_keys=True) + "\n"
    args.out.write_text(payload)
    print("result_sha256="+hashlib.sha256(payload.encode()).hexdigest())
    return 0 if result["status"] == "observed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
