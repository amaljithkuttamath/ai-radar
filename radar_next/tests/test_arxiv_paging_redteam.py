import json

from hashlib import sha256

from radar_next.evals.arxiv_paging_redteam.replay import HERE, report


def test_predeclared_statuses_and_frozen_receipt():
    actual = report()
    pins = {
        "fixture.json": "c5439486049f6e81c4b6d434e1dad1212f60c069ad73c45f3903665743d58d0f",
        "baseline-receipt.json": "ddba4a8b8ae8c8a19bdcc869e456744a538009c3ee4f9cb7d0bf791b1c3681ab",
        "frozen-candidate-receipt.json": "111c5b2c494006cbf7ebea37534e8218cde67233d9c77c8fd82ec5d8268654d5",
    }
    for name, digest in pins.items():
        assert sha256((HERE / name).read_bytes()).hexdigest() == digest
    frozen = json.loads((HERE / "frozen-candidate-receipt.json").read_bytes())
    assert {k: v for k, v in actual.items() if k != "candidate_sha256"} == {
        k: v for k, v in frozen.items() if k != "candidate_sha256"
    }
    assert actual["candidate_sha256"] != frozen["candidate_sha256"]
    assert actual["case_count"] == 12
    assert actual["baseline_matches"] == 10
    assert actual["candidate_matches"] == 12
    assert actual["baseline_false_complete"] == 2
    assert actual["candidate_false_complete"] == 0


def test_only_order_violations_change_status_and_no_membership_is_dropped():
    changed = []
    for row in report()["rows"]:
        b, c = row["baseline"], row["candidate"]
        assert {k: v for k, v in b.items() if k not in {"status", "reason"}} == {
            k: v for k, v in c.items() if k not in {"status", "reason"}
        }
        if b["status"] != c["status"]:
            changed.append(row["id"])
            assert c["status"] == "inconsistent"
            assert "descending order" in c["reason"]
    assert changed == ["ascending_inside_page", "ascending_cross_page"]


def test_cap_empty_duplicates_and_failure_are_distinct():
    c = {r["id"]: r["candidate"] for r in report()["rows"]}
    assert c["complete_at_cap"]["status"] == "complete"
    assert c["reported_remaining_at_cap"]["status"] == "truncated"
    assert c["empty_zero"]["status"] == "successful_empty"
    assert c["empty_nonzero"]["status"] == "inconsistent"
    assert c["first_transport_error"]["status"] == "failed"
    assert c["transport_error_after_page"]["accepted_pages"] == 1
    assert c["canonical_repeat_version"]["accepted_observation_count"] == 4
    assert c["canonical_repeat_version"]["distinct_canonical_ids"] == 3
    assert c["canonical_repeat_version"]["duplicate_canonical_observations"] == 1
