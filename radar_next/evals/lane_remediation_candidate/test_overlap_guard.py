"""Verify synthetic guard and unchanged pinned public metadata output."""
import copy
import json
from hashlib import sha256

from prioritize import report
from replay_overlap_guard import HERE, replay
from replay_overlap_guard_v2 import replay as replay_v2

BASE = "21d833fc11ddcce4984532dac236c75e0be31df623b8ee6918b4aeef0f8a489c"
CANDIDATE = "3af978df754e9cf4695572543f88988e57458a0ca552551a7f773a6acb83c939"
V2_BASE = "e04908735cdfbe767f5914920499bc8ee10a6fd17ef4fd093b311b57006d4500"
V2_CANDIDATE = "f6465312fa9578e5c04e51f15248b943d9bb30fe1f80a36f49e068e81cd99770"
V2_PRIOR = "814fc5863edb92ebc3b292f47ab8bbc7e01838be6ba960b677a74a76a4773a1e"
HIST_SOURCE = "cc6bc03be682a092867ca3469f8720dbf2b486520ba0abb001e95d1445d557fc"
HIST_OUTPUT = "ed0e8825abde5ac95460c629cf8d0655f47eb24c580d72904f6932f1f223b180"


def pinned(path, digest):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == digest
    return json.loads(raw)


def test_frozen_synthetic_replay():
    baseline = pinned(HERE / "overlap-guard-baseline-receipt.json", BASE)
    candidate = pinned(HERE / "overlap-guard-candidate-receipt.json", CANDIDATE)
    assert baseline["matches"] == 2 and len(baseline["rows"]) == 10
    assert candidate["matches"] == 10 and len(candidate["rows"]) == 10
    # Keep the original receipt and labels frozen. The stricter v2 omits
    # overlap when the old fixtures omit arithmetic operands.
    current = pinned(HERE / "overlap-guard-v2-prior-fixture-receipt.json", V2_PRIOR)
    assert current == replay() and current["matches"] == 8
    changed = []
    for old, new in zip(candidate["rows"], current["rows"], strict=True):
        assert old["id"] == new["id"] and old["expected"] == new["expected"]
        assert old["collector_totals"] == new["collector_totals"]
        assert old["actual"]["eligible_by_collector"] == new["actual"]["eligible_by_collector"]
        if old != new:
            changed.append(new["id"])
            assert old["actual"]["inferred_overlap_sum"] == 1
            assert new["actual"]["inferred_overlap_sum"] is None
            assert new["actual"]["qualified_exclusions"] is True
    assert changed == ["complete_reported_counts", "mixed_days_denominator"]
    assert [(r["id"], r["expected"]) for r in candidate["rows"]] == [
        (r["id"], r["expected"]) for r in baseline["rows"]
    ]
    assert all(r["external_coverage"] == "unassessed" for r in candidate["rows"])


def test_denominator_and_mixed_counts():
    fixture = json.loads((HERE / "overlap-guard-fixture.json").read_bytes())
    case = next(c for c in fixture["cases"] if c["id"] == "mixed_days_denominator")
    m = report(case["census"])["membership_diagnostics"]
    assert m["collector_totals"]["arxiv"] == {"reported_lane_hits": 7, "written": 4, "hit_minus_written": 3}
    assert "arxiv 1/2, hf_papers 2/2" in m["meaning"]
    assert "Inferred HF/arXiv overlap eligible days: 0/2" in m["meaning"]
    assert "arxiv" not in m["per_capture"][1] and "hf_arxiv_inferred_overlap" not in m["per_capture"][1]
    # Additional post-freeze check: completely absent collector-day is also a denominator exclusion.
    absent = copy.deepcopy(case["census"])
    del absent["days"][1]["collector_counts"]["arxiv"]
    absent["days"][1]["source_lane_census"] = [
        r for r in absent["days"][1]["source_lane_census"] if r["collector"] != "arxiv"
    ]
    assert "arxiv 1/2" in report(absent)["membership_diagnostics"]["meaning"]


def test_public_historical_output_exact():
    source = pinned(HERE.parent / "source_coverage_audit" / "census.json", HIST_SOURCE)
    historical = pinned(HERE / "historical.json", HIST_OUTPUT)
    regenerated = report(source) | {"input_census_sha256": HIST_SOURCE}
    assert regenerated == historical
    raw = (json.dumps(regenerated, sort_keys=True, indent=2) + "\n").encode()
    assert raw == (HERE / "historical.json").read_bytes()


def test_v2_frozen_counterexamples():
    baseline = pinned(HERE / "overlap-guard-v2-baseline-receipt.json", V2_BASE)
    candidate = pinned(HERE / "overlap-guard-v2-candidate-receipt.json", V2_CANDIDATE)
    assert baseline["matches"] == 2 and len(baseline["rows"]) == 14
    assert candidate["matches"] == 14 and len(candidate["rows"]) == 14
    assert candidate == replay_v2()
    assert [(r["id"], r["expected"]) for r in baseline["rows"]] == [
        (r["id"], r["expected"]) for r in candidate["rows"]
    ]
    assert all(r["external_coverage"] == "unassessed" for r in candidate["rows"])
