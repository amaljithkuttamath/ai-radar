"""Frozen synthetic malformed-manifest cases; only public aggregate parity."""

from pathlib import Path

import pytest

from radar_next import source_coverage
from radar_next.evals.source_census_manifest_validation import replay
from radar_next.evals.source_census_status import test_status as prior

BASE_RECEIPT_SHA = "02159f2c2443b8b992f72cb654c15ae86e40316c0504e9595de558ddba3aa15b"
CANDIDATE_RECEIPT_SHA = "4ac98f7843518290a18a07187f5ffe968c67542ce6bc8eb36f2c6d284f021cd7"
CANDIDATE_SOURCE_SHA = "04d017af5137766c0327d96805f923379c3be36b1793d4ca0f329f3a10c7e641"


def test_frozen_42_case_replay():
    assert replay.sha(Path(source_coverage.__file__).read_bytes()) == CANDIDATE_SOURCE_SHA
    baseline = replay.load_pinned(replay.HERE / "baseline-receipt.json", BASE_RECEIPT_SHA)
    frozen = replay.load_pinned(replay.HERE / "candidate-receipt.json", CANDIDATE_RECEIPT_SHA)
    actual = replay.decisions()
    assert len(baseline["decisions"]) == len(actual) == 42
    assert baseline["fixture_sha256"] == frozen["fixture_sha256"] == replay.FIXTURE_SHA
    assert baseline["baseline_source_sha256"] == frozen["baseline_source_sha256"] == replay.BASE_SHA
    assert frozen["candidate_source_sha256"] == CANDIDATE_SOURCE_SHA
    assert frozen["baseline_receipt_sha256"] == BASE_RECEIPT_SHA
    assert [(r["id"], r["expected"]) for r in baseline["decisions"]] == [
        (r["id"], r["expected"]) for r in actual
    ]
    assert sum(r["correct"] for r in baseline["decisions"]) == frozen["baseline_matches"] == 9
    assert sum(r["correct"] for r in actual) == frozen["candidate_matches"] == 42
    assert actual == frozen["candidate_decisions"]


def test_missing_unknown_and_known_zero_not_conflated():
    actual = {row["id"]: row["actual"] for row in replay.decisions()}
    assert actual["missing-success-count-unknown"]["reported_lane_items"] is None
    assert actual["missing-success-count-unknown"]["flags"] == ["source_status_or_count_unknown"]
    assert actual["null-success-count-unknown"]["reported_lane_items"] == 0  # other lane's explicit zero
    assert actual["null-success-count-unknown"]["eligible_items_reported"] is None
    assert actual["null-success-count-unknown"]["flags"] == ["source_status_or_count_unknown"]
    assert actual["failed-null-count-retained"]["flags"] == ["source_failed_or_degraded"]
    assert actual["failed-collector-no-source-list"]["reported_lane_items"] is None
    assert actual["null-source-list-unavailable"]["reported_lane_items"] is None
    assert actual["explicit-empty-disabled-list"]["reported_lane_items"] is None
    assert actual["unrecognized-lane-status-explicit"]["flags"] == ["source_status_or_count_unknown"]


def test_malformed_later_collector_rejected_before_any_sums(monkeypatch):
    fixture = replay.load_pinned(replay.HERE / "fixture.json", replay.FIXTURE_SHA)
    manifest = fixture["manifest"]
    manifest["collectors"][1]["sources"][1]["items"] = True

    def no_sum(*args, **kwargs):
        raise AssertionError("arithmetic before collector validation")

    monkeypatch.setattr(source_coverage, "sum", no_sum, raising=False)
    with pytest.raises(ValueError, match="collector metadata lane items"):
        source_coverage.analyze(manifest, fixture["rows"])


def test_public_historical_metadata_projection_only():
    frozen = replay.load_pinned(replay.HERE / "candidate-receipt.json", CANDIDATE_RECEIPT_SHA)
    result = replay.public_parity()
    assert result == frozen["historical_metadata_only_parity"]
    assert result["lane_rows"] == 235 and result["collector_rows"] == 35
    assert result["unknown_lane_item_counts"] == 5
    assert result["item_counts"] == [132, 555, 572, 595, 590]
    assert result["raw_manifest_validation"] == "unassessed"
    assert result["external_coverage"] == "unassessed"


def test_prior_frozen_taxonomy_behavior_and_nonflag_metadata_unchanged():
    # The previous historical receipt still pins its own older source bytes.
    # Reuse its unchanged labeled fixture and baseline metadata, not its
    # intentionally strict whole-file historical SHA assertion.
    contract, manifest, rows = prior.fixture()
    frozen = prior.pinned_json(prior.HERE / "receipt.json", prior.PINS["receipt"])
    baseline_nonflag = prior.pinned_json(prior.HERE / "baseline-nonflag.json", prior.PINS["baseline_nonflag"])
    actual = source_coverage.analyze(manifest, rows)
    for expected, earlier, lane in zip(
        contract["lanes"], frozen["decisions"], actual["source_lane_census"], strict=True
    ):
        assert lane.pop("flags") == expected["gold"] == earlier["candidate"]
    assert actual == baseline_nonflag
