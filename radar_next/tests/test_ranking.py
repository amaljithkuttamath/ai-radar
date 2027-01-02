import copy
import json
import zipfile

import pytest

from radar_next.ledger import Ledger
from radar_next.ranking import compare, cosine, greedy, profile_topics, verify_comparison
from radar_next.proposer import build_proposal

PROFILE = """
topics:
  - name: agents
    aliases: [agentic, planning, tool use]
  - name: efficient inference
    aliases: [quantization, cost, throughput]
"""


def archive(tmp_path, day, bodies):
    rows = []
    for i, (item, body, title) in enumerate(bodies):
        rows.append({"id": item, "title": title, "source": "arXiv cs.AI", "category": "research",
                     "url": f"https://example.org/{item}", "fetched": f"2030-01-{day:02}T10:00:00Z",
                     "published": "2030-01-01T08:00:00Z", "raw_summary": body})
    path = tmp_path / f"{day}.zip"
    with zipfile.ZipFile(path, "w") as z:
        for i, row in enumerate(rows):
            z.writestr(f"raw/research/2030-01-{day:02}/{i}.json", json.dumps(row))
        z.writestr("collection.json", json.dumps({"version": 1, "finished_at": f"2030-01-{day:02}T10:01:00Z",
                  "status": "degraded", "collectors": [], "item_count": len(rows), "item_ids": [r["id"] for r in rows]}))
    return path


def snapshots(tmp_path):
    same = "On our internal benchmark of 88 tasks, the agents achieve 42.1%."
    changed = "On our internal benchmark of 80 tasks, the inference system achieves 94%."
    past = archive(tmp_path, 1, [("a", same, "Agents"), ("b", changed, "Inference")])
    today = archive(tmp_path, 2, [("a", same, "Agents"),
            ("b", changed.replace("94%", "95%"), "Efficient inference"),
            ("c", same.replace("agents", "robots"), "Robots")])
    future = archive(tmp_path, 3, [("c", same, "Future model")])
    ledger = Ledger(tmp_path / "db")
    ids = [ledger.import_archive(path)["snapshot_id"] for path in (past, today, future)]
    return ledger, ids


def test_fixed_eligibility_and_temporal_exactness(tmp_path):
    ledger, (past, today, _) = snapshots(tmp_path)
    with ledger:
        baseline = build_proposal(ledger, today)
        report = compare(ledger, today, [past], PROFILE)
        assert report["all_candidate_count"] == 3
        assert report["all_candidate_novelty"] == {"changed_body": 1,
                 "not_in_available_prior_snapshots": 1, "unchanged_body": 1}
        assert report["fixed_eligibility_counts"] == baseline["eligibility_counts"]
        assert [c["item_id"] for c in report["methods"]["fixed_marker_baseline"]["cards"]] == [
            c["item_id"] for c in baseline["cards"]]
        assert report["publication_eligible"] is False
        assert report["model_calls"] == 0
        verify_comparison(ledger, report, PROFILE)
        altered = copy.deepcopy(report)
        altered["methods"]["profile_bm25"]["cards"][0]["title"] = "invented"
        with pytest.raises(ValueError, match="reproducible"):
            verify_comparison(ledger, altered, PROFILE)


def test_future_prior_rejected_and_no_prior_explicit(tmp_path):
    ledger, (_, today, future) = snapshots(tmp_path)
    with ledger:
        for bad in (today, future):
            with pytest.raises(ValueError, match="strictly before"):
                compare(ledger, today, [bad], PROFILE)
        report = compare(ledger, today, [], PROFILE)
        assert report["all_candidate_novelty"] == {"no_prior_snapshot": 3}


def test_mmr_prefers_distinct_vector_and_rejects_duplicate_url():
    cards = [{"item_id": i, "observation_id": i, "url": u, "utility": v} for i, u, v in (
        ("a", "a", 1.), ("b", "b", .99), ("c", "c", .88), ("d", "a", .95))]
    vec = {"a": {"x": 1.}, "b": {"x": 1.}, "c": {"y": 1.}, "d": {"z": 1.}}
    assert cosine(vec["a"], vec["b"]) == 1.
    assert cosine(vec["a"], vec["c"]) == 0.
    plain = greedy(cards, "utility", vec, mmr=False)
    mmr = greedy(cards, "utility", vec, mmr=True)
    assert [c["item_id"] for c in plain] == ["a", "b", "c"]
    assert [c["item_id"] for c in mmr] == ["a", "c", "b"]


def test_profile_uses_fixed_topic_vocabulary():
    value = profile_topics(PROFILE)
    assert "planning" in value["agents"]
    assert "throughput" in value["efficient inference"]
    with pytest.raises(ValueError, match="duplicate"):
        profile_topics("topics: [{name: agents}, {name: agents}]")
