"""Synthetic tests only, without opening prospective source archives."""
import json

from radar_next.evals.prospective_sample import CONFIG, select_roster


def record(item, date, body, *, source="arXiv cs.AI", signals=None, links=None):
    return {
        "date": date, "item_id": item, "observation_id": f"obs:{item}-{date}",
        "snapshot_id": f"snapshot:{date}", "archive_sha256": date,
        "archive_member": f"raw/{item}.json", "record_sha256": f"{item}-{date}",
        "body_sha256": body, "observed_at": f"{date}T10:00:00+00:00", "published_at": None,
        "url": f"https://example.test/{item}", "source": source, "kind": "paper_metadata",
        "title": item, "body_characters": 200, "signals": signals or {}, "links": links or {},
    }


def test_fixed_roster_history_cutoff_shortfalls_and_unique_ids():
    config = json.loads(CONFIG.read_text())
    a = "2027-01-01"
    b = "2027-01-02"
    prior = {
        "changed": record("changed", a, "old"),
        "metric": record("metric", a, "same", signals={"x": 1}),
        "repeat": record("repeat", a, "same"),
    }
    current = {
        "changed": record("changed", b, "new"),
        "metric": record("metric", b, "same", signals={"x": 2}),
        "repeat": record("repeat", b, "same"),
        "new": record("new", b, "x"),
        **{f"paper{i}": record(f"paper{i}", b, f"p{i}") for i in range(4)},
        **{f"repo{i}": record(f"repo{i}", b, f"r{i}", links={"github": f"https://example.test/{i}"}) for i in range(3)},
    }
    receipts = {day: {"completed_at": f"{day}T12:00:00+00:00"} for day in (a, b)}
    rows, strata = select_roster(config, b, receipts, {a: prior, b: current}, set())
    assert len({row["item_id"] for row in rows}) == len(rows)
    assert rows[0]["item_id"] == "changed"
    assert rows[1]["item_id"] == "metric"
    assert rows[2]["item_id"] == "repeat"
    assert len(rows[0]["required_observation_ids"]) == 2
    future = next(row for row in rows if row["stratum"] == "future_relative_to_prior_cutoff")
    assert future["as_of"] == receipts[a]["completed_at"]
    assert future["required_observation_ids"] is None
    assert len(future["forbidden_observation_ids"]) == 1
    assert sum(s["shortfall"] for s in strata) > 0
    assert rows == select_roster(config, b, receipts, {b: dict(reversed(list(current.items()))), a: prior}, set())[0]
    excluded, _ = select_roster(config, b, receipts, {a: prior, b: current}, {"changed", "repeat"})
    assert "changed" not in {row["item_id"] for row in excluded}
    assert "repeat" not in {row["item_id"] for row in excluded}
