"""Replay predeclared synthetic membership diagnostic cases; no source fetch."""
import json
from hashlib import sha256
from pathlib import Path

from prioritize import report

HERE = Path(__file__).resolve().parent
FIXTURE_SHA = "fddc76dcbfad9c5d2706f9e56695ee8cc14c0f707aa11d85f017685611688b9f"


def replay():
    raw = (HERE / "overlap-guard-v2-fixture.json").read_bytes()
    assert sha256(raw).hexdigest() == FIXTURE_SHA
    fixture = json.loads(raw)
    rows = []
    for case in fixture["cases"]:
        result = report(case["census"])
        m = result["membership_diagnostics"]
        eligible = {
            k: sum(k in r for r in m["per_capture"])
            for k in m["collector_totals"]
        }
        actual = {
            "eligible_by_collector": eligible,
            "inferred_overlap_sum": m["hf_arxiv_inferred_overlap_sum"],
            "qualified_exclusions": "Eligible collector-day counts" in m["meaning"],
        }
        rows.append({
            "id": case["id"],
            "expected": case["expected"],
            "actual": actual,
            "correct": actual == case["expected"],
            "captured_day_denominator": len(result["capture_dates"]),
            "collector_totals": m["collector_totals"],
            "external_coverage": result["external_coverage"],
        })
    return {
        "scope": fixture["scope"], "fixture_sha256": FIXTURE_SHA,
        "implementation_sha256": sha256((HERE / "prioritize.py").read_bytes()).hexdigest(),
        "matches": sum(row["correct"] for row in rows), "rows": rows,
    }


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, indent=2))
