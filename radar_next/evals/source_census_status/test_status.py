"""Previously frozen synthetic labels and public metadata-only historical parity."""

import copy
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

import pytest

from radar_next import source_coverage

HERE = Path(__file__).resolve().parent
HISTORICAL = HERE.parent / "source_coverage_audit" / "census.json"
PINS = {
    "fixture": "5c3989a5984fe94a7bd33b17b656155241c1ba940eb8d2a997d84921207e604d",
    "receipt": "5e5002fbbc0b85fdeaf16b95f6fd5512b73e6c3ad928feea0195e3f41bf81154",
    "baseline_nonflag": "11899c3ce390063ff4bba8367c1574507210963ee9453507db257b0dffeb7580",
    "historical": "cc6bc03be682a092867ca3469f8720dbf2b486520ba0abb001e95d1445d557fc",
    "baseline_source": "ec0bf5d172bf86c83624e89fe26e6d14e3f582a3e1bed6bf8c38218a8155e48a",
    "candidate_source": "38768be80fc3f44edf1129131db47c47582e9656cb0ac6cfe1030626e3492c4b",
}


def pinned_json(path, digest):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == digest
    return json.loads(raw)


def fixture():
    contract = pinned_json(HERE / "fixture.json", PINS["fixture"])
    rows = [
        {
            "id": "arxiv:synthetic",
            "url": "https://example.invalid/a",
            "source": "arXiv fixture",
            "category": "research",
            "published": "2026-01-01T12:00:00Z",
            "raw_summary": "Synthetic",
        }
    ]
    manifest = {
        "status": "degraded",
        "started_at": "2026-01-01T13:00:00Z",
        "finished_at": "2026-01-01T13:01:00Z",
        "window": "48h",
        "item_ids": ["arxiv:synthetic"],
        "item_count": 1,
        "collectors": [
            {
                "collector": "arxiv",
                "status": "degraded",
                "written": 1,
                "sources": [
                    {"source": f"fixture-{i}", **{k: v for k, v in lane.items() if k != "gold"}}
                    for i, lane in enumerate(contract["lanes"])
                ],
            }
        ],
    }
    return contract, manifest, rows


def historical_parity():
    public = pinned_json(HISTORICAL, PINS["historical"])
    projected = copy.deepcopy(public)
    counts = Counter()
    for day in projected["days"]:
        for row in day["source_lane_census"]:
            flags = source_coverage.lane_flags(
                row["collector"],
                row["status"],
                row["eligible_items_reported"],
                day["arxiv_default_cap_assumption"],
            )
            row["flags"] = flags
            counts.update(flags)
    return {
        "aggregate_sha256": PINS["historical"],
        "all_rows_and_flags_unchanged": public == projected,
        "capture_count": len(projected["days"]),
        "captured_item_counts": [day["item_count"] for day in projected["days"]],
        "reported_lane_count": sum(len(day["source_lane_census"]) for day in projected["days"]),
        "flag_counts": dict(counts),
    }


def test_exact_frozen_receipt_and_nonflag_metadata():
    # This receipt pins the historical status candidate, not every successor.
    # Independently replay all labels and nonflag metadata below; the successor
    # source byte pin lives in the manifest-validation regression suite.
    contract, manifest, rows = fixture()
    frozen = pinned_json(HERE / "receipt.json", PINS["receipt"])
    assert frozen["candidate_sha256"] == PINS["candidate_source"]
    baseline_nonflag = pinned_json(HERE / "baseline-nonflag.json", PINS["baseline_nonflag"])
    actual = source_coverage.analyze(manifest, rows)
    decisions = []
    for label, baseline, row in zip(
        contract["lanes"], frozen["decisions"], actual["source_lane_census"], strict=True
    ):
        assert (label["status"], label.get("items"), label["gold"]) == (
            baseline["status"],
            baseline["items"],
            baseline["gold"],
        )
        decisions.append(
            {
                "gold": label["gold"],
                "status": label["status"],
                "items": label.get("items"),
                "baseline": baseline["baseline"],
                "candidate": row.pop("flags"),
            }
        )
    replay = {
        "scope": contract["scope"],
        "fixture_sha256": PINS["fixture"],
        "baseline_sha256": PINS["baseline_source"],
        "candidate_sha256": PINS["candidate_source"],
        "case_count": len(decisions),
        "baseline_matches": sum(d["baseline"] == d["gold"] for d in decisions),
        "candidate_matches": sum(d["candidate"] == d["gold"] for d in decisions),
        "same_inventory_and_all_nonflag_metadata": actual == baseline_nonflag,
        "historical_metadata_only_parity": historical_parity(),
        "decisions": decisions,
    }
    assert replay == frozen
    assert replay["case_count"] == 17
    assert replay["baseline_matches"] == 6
    assert replay["candidate_matches"] == 17
    assert replay["same_inventory_and_all_nonflag_metadata"]


def test_status_classes_and_cap_suspicion_separate():
    contract, manifest, rows = fixture()
    result = source_coverage.analyze(manifest, rows)
    for expected, actual in zip(contract["lanes"], result["source_lane_census"], strict=True):
        assert actual["status"] == expected["status"]
        assert actual["eligible_items_reported"] == expected.get("items")
        assert actual["flags"] == expected["gold"]


def test_item_membership_fail_closed():
    _, manifest, rows = fixture()
    for bad_manifest, bad_rows in (
        (manifest | {"item_ids": ["arxiv:other"]}, rows),
        (manifest, rows + rows),
        (manifest | {"item_ids": manifest["item_ids"] * 2}, rows),
        (manifest | {"item_count": 2}, rows),
    ):
        with pytest.raises(ValueError, match="membership"):
            source_coverage.analyze(bad_manifest, bad_rows)


def test_historical_public_metadata_only_parity():
    historical = historical_parity()
    assert historical["all_rows_and_flags_unchanged"]
    assert historical["capture_count"] == 5
    assert historical["captured_item_counts"] == [132, 555, 572, 595, 590]
    assert historical["reported_lane_count"] == 235
    assert historical["flag_counts"] == {
        "source_count_at_or_above_configured_default_cap": 14,
        "source_failed_or_degraded": 5,
        "successful_empty": 111,
    }
