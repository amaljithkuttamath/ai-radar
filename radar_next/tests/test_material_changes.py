import copy
import json
import subprocess
import sys
import zipfile

import pytest

from radar_next.ledger import Ledger, canonical, sha
from radar_next.material_changes import (
    build_material_changes, summarize_changes, triage_transition, verify_transition,
)


def record(item, day, body="Old study, 62% in GPU time.", **changes):
    return {"id": item, "title": "Example research", "source": "arXiv cs.AI",
            "url": "https://arxiv.org/abs/3001.12345",
            "fetched": day + "T12:00:00Z", "published": "2029-12-31T12:00:00Z",
            "raw_summary": body, **changes}


def archive(path, day, records):
    collection = {"version": 1, "status": "degraded", "collectors": [],
                  "finished_at": day + "T12:30:00Z", "item_ids": [r["id"] for r in records],
                  "item_count": len(records)}
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("collection.json", json.dumps(collection))
        for i, row in enumerate(records):
            z.writestr(f"raw/research/{day}/{i}.json", json.dumps(row))
    return path


@pytest.fixture
def scenario(tmp_path):
    a, b, c = "2030-01-01", "2030-01-02", "2030-01-03"
    missing = record("arxiv:missing", a)
    missing.pop("raw_summary")
    archives = [
        archive(tmp_path / "a.zip", a, [
            record("arxiv:word", a, "We suggest saving 62% in GPU time compared to NPO at loop 32."),
            record("arxiv:num", a, "v4.2.0 passes 100% of tasks."),
            record("arxiv:html", a, '<p>Reported 62%.</p><img src="https://example.org/x?width=2000">'),
            record("arxiv:empty", a, ""),
            missing,
            record("arxiv:null", a, None),
            record("arxiv:same", a, "unchanged"),
            record("arxiv:whitespace", a, "a b"),
            record("arxiv:gap", a),
        ]),
        archive(tmp_path / "b.zip", b, [
            record("arxiv:word", b, "We recommend saving 62% in GPU time compared to NPO at loop 32.",
                   source="arXiv cs.CL"),
            record("arxiv:num", b, "v4 has 360 tasks."),
            record("arxiv:html", b, '<p>Reported 62%.</p><img src="https://example.org/x?width=700">'),
            record("arxiv:empty", b, ""),
            record("arxiv:missing", b, ""),
            record("arxiv:null", b, "   "),
            record("arxiv:same", b, "unchanged"),
            record("arxiv:whitespace", b, "a  b"),
        ]),
        archive(tmp_path / "c.zip", c, [
            record("arxiv:gap", c, "New value 63% in GPU time."),
            record("arxiv:word", c, "We withdraw the recommendation."),
            record("arxiv:future", c),
        ]),
    ]
    with Ledger(tmp_path / "db.sqlite") as ledger:
        ids = [ledger.import_archive(p)["snapshot_id"] for p in archives]
        yield ledger, ids, archives


def test_lexical_states_changed_quantities_markup_wording_and_empty(scenario):
    ledger, ids, _ = scenario
    anchor = "saving 62% in GPU time compared to NPO at loop 32"
    g = build_material_changes(ledger, ids, anchors={"arxiv:word": [anchor]})
    assert g == build_material_changes(ledger, list(reversed(ids)), anchors={"arxiv:word": [anchor]})
    assert g["counts"]["memberships"] == 20
    assert g["counts"]["consecutive_observed_transitions"] == 10
    assert g["counts"]["body_hash_changed_transitions"] == 7
    assert g["body_state_membership_counts"] == {
        "empty_body": 3, "missing_body_field": 1, "null_body_field": 1,
        "nonempty_body": 14, "whitespace_only_body": 1,
    }
    second = {t["item_id"]: t for t in g["transitions"] if t["new"]["snapshot_id"] == ids[1]}
    word = second["arxiv:word"]
    assert word["triage"] == "wording_or_structure_change_candidate"
    assert word["lexical_numeric_token_delta"]["same_ordered_sequence"]
    assert word["exact_retained_anchors"][0]["status"] == "exact_literal_retained_once_each"
    assert word["source_label_changed"] is True
    assert word["source_revision_or_content_date"] == word["source_authority"] == "unassessed"
    assert word["materiality"] == "unassessed"
    assert word["whitespace_token_diff"]["changes"][0]["old"]["text"] == "suggest"
    assert word["whitespace_token_diff"]["changes"][0]["new"]["text"] == "recommend"
    num = second["arxiv:num"]
    assert num["triage"] == "numeric_or_unit_token_change_candidate"
    assert num["lexical_numeric_token_delta"]["removed"] == {"100%": 1, "v4.2.0": 1}
    assert "v4" in num["lexical_numeric_token_delta"]["added"]
    assert "360 tasks" in num["lexical_numeric_token_delta"]["added"]
    html = second["arxiv:html"]
    assert html["triage"] == "html_parser_text_unchanged_markup_change_candidate"
    assert html["raw_numeric_token_delta"]["sequence_changed"]
    assert not html["lexical_numeric_token_delta"]["sequence_changed"]
    assert second["arxiv:empty"]["triage"] == "body_unavailable_in_one_or_both_observations"
    assert second["arxiv:empty"]["captured_body_hash_changed"] is False
    assert second["arxiv:missing"]["old"]["body_state"] == "missing_body_field"
    assert second["arxiv:null"]["old"]["body_state"] == "null_body_field"
    assert second["arxiv:null"]["new"]["body_state"] == "whitespace_only_body"
    assert second["arxiv:same"]["triage"] == "identical_nonempty_captured_body"
    assert second["arxiv:whitespace"]["triage"] == "whitespace_only_change_candidate"
    assert second["arxiv:whitespace"]["whitespace_token_diff"]["changed_opcodes"] == 0
    assert second["arxiv:whitespace"]["character_diff"]["changed_opcodes"] > 0
    for t in g["transitions"]:
        verify_transition(ledger, t, ids)


def test_as_of_cutoff_and_gap_no_deletion_or_future_novelty(scenario):
    ledger, ids, _ = scenario
    cutoff = "2030-01-02T12:30:00Z"
    g = build_material_changes(ledger, ids, as_of=cutoff)
    assert g == build_material_changes(ledger, ids[:2], as_of=cutoff)
    assert g["counts"]["consecutive_observed_transitions"] == 8
    assert g["snapshots"][1]["triage_counts"]["previously_seen_not_observed_existence_unknown"] == 1
    all_rows = build_material_changes(ledger, ids)["transitions"]
    gap = next(t for t in all_rows if t["item_id"] == "arxiv:gap")
    assert gap["gap_snapshot_count"] == 1
    assert gap["triage"] == "numeric_or_unit_token_change_candidate"
    assert gap["materiality"] == "unassessed"
    verify_transition(ledger, gap, ids)


def test_unchanged_number_changed_unit_or_negation_remains_candidate(tmp_path):
    a, b = "2030-01-01", "2030-01-02"
    with Ledger(tmp_path / "db") as ledger:
        s1 = ledger.import_archive(archive(tmp_path / "a.zip", a, [
            record("arxiv:unit", a, "62% GPU time improvement."),
            record("arxiv:negation", a, "The method uses 62% of GPU time."),
        ]))["snapshot_id"]
        s2 = ledger.import_archive(archive(tmp_path / "b.zip", b, [
            record("arxiv:unit", b, "62% wall-clock time improvement."),
            record("arxiv:negation", b, "The method does not use 62% of GPU time."),
        ]))["snapshot_id"]
        g = build_material_changes(ledger, [s1, s2])
        by_id = {t["item_id"]: t for t in g["transitions"]}
        assert by_id["arxiv:unit"]["triage"] == "numeric_or_unit_token_change_candidate"
        assert by_id["arxiv:unit"]["lexical_numeric_token_delta"]["same_ordered_sequence"]
        assert by_id["arxiv:unit"]["lexical_standalone_unit_delta"]["sequence_changed"]
        assert by_id["arxiv:negation"]["triage"] == "wording_or_structure_change_candidate"
        assert by_id["arxiv:negation"]["semantic_support"] == "unassessed"


def test_tampered_diff_and_gap_and_skipped_prior_rejected(scenario):
    ledger, ids, _ = scenario
    g = build_material_changes(ledger, ids)
    t = next(t for t in g["transitions"] if t["item_id"] == "arxiv:word")
    bad = copy.deepcopy(t)
    bad["character_diff"]["changes"][0]["old"]["text"] = "fake"
    bad["transition_sha256"] = sha(canonical({k: v for k, v in bad.items() if k != "transition_sha256"}))
    with pytest.raises(ValueError, match="differs from captured"):
        verify_transition(ledger, bad, ids)
    bad = copy.deepcopy(t)
    bad["gap_snapshot_count"] = 99
    with pytest.raises(ValueError, match="differs from captured"):
        verify_transition(ledger, bad, ids)
    old = ledger.observations(ids[0], "arxiv:word")[0]
    new = ledger.observations(ids[2], "arxiv:word")[0]
    skipped = triage_transition(old, new, ids[0], ids[2], gap_snapshot_count=1)
    with pytest.raises(ValueError, match="skips intermediate"):
        verify_transition(ledger, skipped, ids)
    with pytest.raises(ValueError, match="different exact"):
        triage_transition(old, ledger.observations(ids[2], "arxiv:future")[0], ids[0], ids[2])


def test_duplicate_snapshot_and_tampered_body_fail_closed(scenario):
    ledger, ids, _ = scenario
    with pytest.raises(ValueError, match="explicit unique"):
        build_material_changes(ledger, [ids[0], ids[0]])
    with ledger.conn:
        ledger.conn.execute("UPDATE observation SET body='tampered' WHERE item_id='arxiv:word'")
    with pytest.raises(ValueError, match="hash mismatch"):
        build_material_changes(ledger, ids)


def test_summary_and_cli(scenario, tmp_path):
    ledger, ids, archives = scenario
    graph = build_material_changes(ledger, ids)
    summary = summarize_changes(graph)
    assert "transitions" not in summary
    assert summary["graph_sha256"] == graph["graph_sha256"]
    assert len(summary["changed_or_unavailable_transitions"]) == 9
    assert summary["summary_sha256"] == sha(canonical(
        {k: v for k, v in summary.items() if k != "summary_sha256"}))
    cmd = [sys.executable, "-m", "radar_next.material_changes", "--db", str(tmp_path / "cli.sqlite"),
           "--out", str(tmp_path / "summary.json"), "--summary"]
    for path in archives:
        cmd += ["--archive", str(path)]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    assert json.loads(result.stdout)["graph_sha256"] == graph["graph_sha256"]
    assert json.loads((tmp_path / "summary.json").read_text()) == summary

