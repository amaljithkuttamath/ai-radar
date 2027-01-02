"""Synthetic manifest red-team and previously published aggregate metadata only."""

from __future__ import annotations

import copy
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from radar_next import source_coverage

HERE = Path(__file__).resolve().parent
FIXTURE_SHA = "b70ee0d14b633595fc790915f6f69f9fc03924781d3566793753d2b6999d4da4"
BASE_SHA = "38768be80fc3f44edf1129131db47c47582e9656cb0ac6cfe1030626e3492c4b"
HIST_SHA = "cc6bc03be682a092867ca3469f8720dbf2b486520ba0abb001e95d1445d557fc"


def sha(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()


def load_pinned(path, pin):
    raw = path.read_bytes()
    assert sha(raw) == pin
    return json.loads(raw)


def mutate(manifest, mutations):
    value = copy.deepcopy(manifest)
    for mutation in mutations:
        parts = mutation["path"]
        target = value
        for part in parts[:-1]:
            target = target[part]
        key = parts[-1]
        action = mutation["op"]
        if action == "remove":
            del target[key]
        elif action == "replace":
            target[key] = copy.deepcopy(mutation["value"])
        elif action == "append":
            target[key].append(copy.deepcopy(mutation["value"]))
        else:
            raise ValueError("unknown synthetic mutation")
    return value


def decide(case, fixture):
    manifest = mutate(fixture["manifest"], case["mutations"])
    expected = case["expected"]
    try:
        result = source_coverage.analyze(manifest, fixture["rows"])
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
        actual = {"outcome": "reject", "exception": type(exc).__name__, "message": str(exc)}
        correct = (
            expected["outcome"] == "reject"
            and type(exc) is ValueError
            and expected["error_contains"] in str(exc)
        )
    else:
        actual = {
            "outcome": "accept",
            "item_count": result["item_count"],
            "external_coverage": result["external_coverage"],
            "result_sha256": sha(canonical(result)),
        }
        if "collector" in expected:
            collector = expected["collector"]
            counts = result["collector_counts"].get(collector, {})
            actual["reported_lane_items"] = counts.get("reported_lane_items")
            actual["collector_status"] = counts.get("status")
            if "lane" in expected:
                lane = next(
                    (
                        r
                        for r in result["source_lane_census"]
                        if r["collector"] == collector and r["lane"] == expected["lane"]
                    ),
                    None,
                )
                actual["eligible_items_reported"] = lane["eligible_items_reported"] if lane else "missing"
                actual["flags"] = lane["flags"] if lane else None
        correct = (
            expected["outcome"] == "accept"
            and actual["item_count"] == len(fixture["rows"])
            and actual["external_coverage"] == "unassessed"
            and all(
                actual.get(key) == expected[key]
                for key in ("reported_lane_items", "collector_status", "eligible_items_reported", "flags")
                if key in expected
            )
        )
    return {"id": case["id"], "expected": expected, "actual": actual, "correct": correct}


def decisions():
    fixture = load_pinned(HERE / "fixture.json", FIXTURE_SHA)
    return [decide(case, fixture) for case in fixture["cases"]]


def public_parity():
    public = load_pinned(HERE.parent / "source_coverage_audit" / "census.json", HIST_SHA)
    lanes, collectors, flags, unknown = 0, 0, Counter(), 0
    for day in public["days"]:
        by_collector = {}
        for row in day["source_lane_census"]:
            lanes += 1
            expected = source_coverage.lane_flags(
                row["collector"],
                row["status"],
                row["eligible_items_reported"],
                day["arxiv_default_cap_assumption"],
            )
            assert expected == row["flags"]
            flags.update(expected)
            lane_rows = by_collector.setdefault(row["collector"], [])
            assert all(old["lane"] != row["lane"] for old in lane_rows)
            lane_rows.append(row)
            unknown += row["eligible_items_reported"] is None
        recreated_collectors = []
        for name, counts in day["collector_counts"].items():
            # Reconstruct only metadata shapes present in the aggregate. No raw
            # collector manifest or omitted-list presence is inferred here.
            assert name in by_collector
            known = [
                r["eligible_items_reported"]
                for r in by_collector[name]
                if r["eligible_items_reported"] is not None
            ]
            assert all(type(n) is int and n >= 0 for n in known)
            assert known and sum(known) == counts["reported_lane_items"]
            recreated_collectors.append(
                {
                    "collector": name,
                    "status": counts["status"],
                    "written": counts["written"],
                    "sources": [
                        {
                            "source": row["lane"],
                            "status": row["status"],
                            "items": row["eligible_items_reported"],
                            "error": row["reported_error"],
                        }
                        for row in by_collector[name]
                    ],
                }
            )
            collectors += 1
        recreated_lanes, recreated_counts = source_coverage.collector_census(
            recreated_collectors, day["arxiv_default_cap_assumption"]
        )
        assert recreated_lanes == day["source_lane_census"]
        assert recreated_counts == day["collector_counts"]
    return {
        "aggregate_sha256": HIST_SHA,
        "metadata_only": True,
        "days": len(public["days"]),
        "item_counts": [d["item_count"] for d in public["days"]],
        "lane_rows": lanes,
        "collector_rows": collectors,
        "unknown_lane_item_counts": unknown,
        "historical_flags_and_known_sums_unchanged": True,
        "flag_counts": dict(flags),
        "raw_manifest_validation": "unassessed",
        "external_coverage": "unassessed",
    }
