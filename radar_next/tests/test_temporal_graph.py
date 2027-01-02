import json
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest

from radar_next.ledger import Ledger, canonical, sha
from radar_next.temporal_graph import (
    COMPLETE_MISSING, FIRST, PARTIAL_MISSING, REDISCOVERED, REOBSERVED,
    build_temporal_graph, summarize,
)


def _record(item, date, body="Original study", **changes):
    return {"id": item, "title": "Example research", "source": "arXiv cs.AI",
            "category": "research", "url": "https://arxiv.org/abs/example",
            "fetched": date + "T12:00:00Z", "published": "2020-01-01T12:00:00Z",
            "raw_summary": body, **changes}


def _archive(path, day, records, *, partial=True, source_issue=None):
    collectors = [{"collector": "research", "sources": [{"source": "arXiv",
                  "status": source_issue or ("failed" if partial else "ok")}]}]
    manifest = {"version": 1, "finished_at": day + "T12:30:00Z",
                "status": "degraded" if partial else "ok", "item_count": len(records),
                "item_ids": [r["id"] for r in records], "collectors": collectors}
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("collection.json", json.dumps(manifest))
        for i, record in enumerate(records):
            z.writestr(f"raw/research/{day}/{i}.json", json.dumps(record))
    return path


@pytest.fixture
def scenario(tmp_path):
    ledger = Ledger(tmp_path / "fixture.db")
    days = [f"2030-01-{i:02}" for i in range(1, 6)]
    body_a = _record("arxiv:a", days[0])
    archives = [
        _archive(tmp_path / "a.zip", days[0], [body_a, _record("arxiv:b", days[0])]),
        _archive(tmp_path / "b.zip", days[1], [body_a, _record("arxiv:c", days[1])]),
        _archive(tmp_path / "c.zip", days[2], [_record("arxiv:d", days[2])], partial=False),
        _archive(tmp_path / "d.zip", days[3], [
            _record("arxiv:a", days[3], "Revised study"),
            _record("arxiv:b", days[3]),
            _record("hn:a", days[3], "Revised study", source="Hacker News"),
        ]),
        _archive(tmp_path / "e.zip", days[4], [
            _record("arxiv:a", days[4], "Revised study", title="New title"),
            _record("arxiv:d", days[4]),
        ]),
    ]
    ids = [ledger.import_archive(p)["snapshot_id"] for p in archives]
    yield ledger, ids, archives
    ledger.close()


def test_exact_identity_temporal_graph_counts_and_no_speculative_edges(scenario):
    ledger, ids, _ = scenario
    g = build_temporal_graph(ledger, ids)
    assert g == build_temporal_graph(ledger, list(reversed(ids)))
    assert g["graph_sha256"] == sha(canonical({k: v for k, v in g.items() if k != "graph_sha256"}))
    assert g["counts"] == {
        "snapshot_count": 5, "memberships": 10, "distinct_item_ids": 5, "repeated_item_ids": 3,
        "present_in_all_selected_snapshots": 0, "rediscovered_item_ids": 3,
        "captured_body_changed_item_ids": 1, "unknown_not_observed_latest": 3,
    }
    assert g["citation_edges"] == g["semantic_edges"] == []
    assert g["relationship_coverage"] == {"citation": "unassessed", "semantic": "unassessed"}
    by_id = {e["entity_id"]: e for e in g["entities"]}
    a = by_id["arxiv:a"]
    assert [t["state"] for t in a["timeline"]] == [FIRST, REOBSERVED, COMPLETE_MISSING,
                                                   REDISCOVERED, REOBSERVED]
    assert a["timeline"][0]["body_change"] == "no_prior_observation"
    assert a["timeline"][1]["observation_id_reused"] is True
    assert a["timeline"][1]["body_change"] == "same_body"
    assert a["timeline"][3]["body_change"] == "captured_body_changed"
    assert a["timeline"][3]["gap_snapshot_count"] == 1
    assert a["timeline"][4]["body_change"] == "same_body"
    assert a["timeline"][4]["metadata_change"] == "changed"
    assert a["first_seen_snapshot_id"] == ids[0] and a["last_seen_snapshot_id"] == ids[-1]
    assert a["external_novelty"] == "unassessed"
    # Distinct exact IDs stay separate despite same title/URL/body.
    assert by_id["hn:a"]["identity_basis"] == "exact_canonical_item_id"
    assert by_id["hn:a"]["external_novelty"] == "unassessed"
    assert a["timeline"][3]["body_sha256"] == by_id["hn:a"]["timeline"][0]["body_sha256"]


def test_missing_never_deleted_or_global_new(scenario):
    ledger, ids, _ = scenario
    graph = build_temporal_graph(ledger, ids)
    by_id = {e["entity_id"]: e for e in graph["entities"]}
    b = by_id["arxiv:b"]
    assert [t["state"] for t in b["timeline"]] == [FIRST, PARTIAL_MISSING,
        COMPLETE_MISSING, REDISCOVERED, PARTIAL_MISSING]
    assert b["timeline"][3]["gap_snapshot_count"] == 2
    assert b["timeline"][3]["body_change"] == "same_body"
    assert b["timeline"][4]["source_observation_id"] is None
    assert b["timeline"][4]["body_change"] == "unassessed"
    assert b["external_existence"] == "unassessed"
    assert b["last_seen_snapshot_id"] == ids[3]
    assert by_id["arxiv:c"]["timeline"][0]["snapshot_id"] == ids[1]


def test_as_of_replay_excludes_later_membership_and_novelty(scenario):
    ledger, ids, _ = scenario
    cutoff = "2030-01-02T12:30:00Z"
    g = build_temporal_graph(ledger, ids, as_of=cutoff)
    assert g == build_temporal_graph(ledger, ids[:2], as_of=cutoff)
    assert {e["entity_id"] for e in g["entities"]} == {"arxiv:a", "arxiv:b", "arxiv:c"}
    assert g["counts"]["memberships"] == 4
    assert g["counts"]["snapshot_count"] == 2
    assert g["counts"]["present_in_all_selected_snapshots"] == 1
    with pytest.raises(ValueError, match="no selected completed"):
        build_temporal_graph(ledger, ids, as_of="2029-12-31T00:00:00Z")


def test_missing_when_collector_reports_ok_but_source_issue_present(tmp_path):
    with Ledger(tmp_path / "own.db") as ledger:
        s1 = ledger.import_archive(_archive(tmp_path / "a.zip", "2030-01-01", [
            _record("arxiv:a", "2030-01-01")]))["snapshot_id"]
        s2 = ledger.import_archive(_archive(tmp_path / "b.zip", "2030-01-02", [],
            partial=False, source_issue="failed"))["snapshot_id"]
        g = build_temporal_graph(ledger, [s1, s2])
        assert g["entities"][0]["timeline"][-1]["state"] == PARTIAL_MISSING


def test_duplicate_snapshot_ambiguous_timestamp_and_body_tampering_fail_closed(scenario, tmp_path):
    ledger, ids, _ = scenario
    with pytest.raises(ValueError, match="explicit unique"):
        build_temporal_graph(ledger, [ids[0], ids[0]])
    conflict = ledger.import_archive(_archive(tmp_path / "conflict.zip", "2030-01-01", [
        _record("arxiv:conflict", "2030-01-01")]))["snapshot_id"]
    with pytest.raises(ValueError, match="ambiguous ordering"):
        build_temporal_graph(ledger, [ids[0], conflict])
    with ledger.conn:
        ledger.conn.execute("UPDATE observation SET body='tampered' WHERE item_id='arxiv:a'")
    with pytest.raises(ValueError, match="body hash mismatch"):
        build_temporal_graph(ledger, ids)


def test_summary_retains_count_and_reproducible_graph_digest(scenario):
    ledger, ids, _ = scenario
    graph = build_temporal_graph(ledger, ids)
    s = summarize(graph, examples_per_kind=1)
    assert "entities" not in s
    assert s["graph_sha256"] == graph["graph_sha256"]
    assert s["counts"] == graph["counts"]
    assert s["summary_sha256"] == sha(canonical({k: v for k, v in s.items() if k != "summary_sha256"}))
    assert s["examples"]["captured_body_changed"][0]["entity_id"] == "arxiv:a"
    assert len(s["examples"]["unknown_not_observed_latest"]) == 1


def test_cli_actual_entry_point_ingests_synthetic_archives(scenario, tmp_path):
    _, _, archives = scenario
    out = tmp_path / "timeline.json"
    cmd = [sys.executable, "-m", "radar_next.temporal_graph", "--db",
           str(tmp_path / "cli.db"), "--out", str(out), "--summary"]
    for archive in archives:
        cmd.extend(["--archive", str(archive)])
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    assert json.loads(result.stdout)["memberships"] == 10
    output = json.loads(Path(out).read_text())
    assert output["counts"]["distinct_item_ids"] == 5
    assert output["relationship_coverage"]["citation"] == "unassessed"

