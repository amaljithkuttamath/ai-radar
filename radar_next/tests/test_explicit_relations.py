import copy
import json
import subprocess
import sys
import zipfile

import pytest

from radar_next.explicit_relations import (
    _locator, build_explicit_relations, summarize_relations, verify_field_receipt,
)
from radar_next.ledger import Ledger, canonical, sha


def record(item_id, source, url, day, *, links=None):
    return {"id": item_id, "source": source, "url": url, "title": "Same example title",
            "fetched": day + "T12:00:00Z", "published": day + "T10:00:00Z",
            "raw_summary": "Identical example text", "links": links or {}}


def paper(day, links=None):
    return record("arxiv:3001.00001", "arXiv cs.AI", "https://arxiv.org/abs/3001.00001",
                  day, links=links)


def archive(path, day, records):
    manifest = {"version": 1, "finished_at": day + "T12:30:00Z", "status": "degraded",
                "collectors": [], "item_count": len(records), "item_ids": [r["id"] for r in records]}
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("collection.json", json.dumps(manifest))
        for i, row in enumerate(records):
            z.writestr(f"raw/research/{day}/{i}.json", json.dumps(row))
    return path


@pytest.fixture
def scenario(tmp_path):
    ledger = Ledger(tmp_path / "data.db")
    links = {"github": "https://github.com/Owner/Repo", "project": "https://huggingface.co/Org/Model"}
    day1, day2, day3 = ("2030-01-01", "2030-01-02", "2030-01-03")
    archives = [
        archive(tmp_path / "a.zip", day1, [
            paper(day1, links),
            record("hn:42", "Hacker News", "https://github.com/owner/repo", day1,
                   links={"discussion": "https://news.ycombinator.com/item?id=42"}),
        ]),
        archive(tmp_path / "b.zip", day2, [
            paper(day2, links),
            record("ghrepo:owner/repo", "GitHub Search", "https://github.com/owner/repo", day2),
            record("hfmodel:Org/Model", "HF Trending Models", "https://huggingface.co/Org/Model", day2),
        ]),
        archive(tmp_path / "c.zip", day3, [
            paper(day3, links),
            record("ghrepo:OWNER/Repo", "GitHub Search", "https://github.com/OWNER/Repo", day3),
        ]),
    ]
    ids = [ledger.import_archive(path)["snapshot_id"] for path in archives]
    yield ledger, ids, archives
    ledger.close()


def test_typed_relations_require_explicit_fields_and_no_future_resolution(scenario):
    ledger, ids, _ = scenario
    graph = build_explicit_relations(ledger, ids)
    assert graph == build_explicit_relations(ledger, ids[::-1])
    assert graph["counts"]["memberships"] == 7
    assert graph["counts"]["unique_relation_edges"] == 3
    assert graph["counts"]["relation_occurrences"] == 7
    assert graph["counts"]["distinct_admitted_item_ids"] == 5
    edges = {e["relation"]: e for e in graph["relation_edges"]}
    gh = edges["captured_paper_github_link"]["occurrences"]
    assert gh[0]["target_resolution_as_of"] == "not_observed_by_selected_snapshots_yet"
    assert gh[0]["target_candidate_item_ids_as_of"] == []
    assert gh[1]["target_resolution_as_of"] == "one_exact_observed_locator_candidate"
    assert gh[1]["target_candidate_item_ids_as_of"] == ["ghrepo:owner/repo"]
    assert gh[2]["target_resolution_as_of"] == "ambiguous_multiple_observed_ids"
    assert gh[2]["target_candidate_item_ids_as_of"] == ["ghrepo:OWNER/Repo", "ghrepo:owner/repo"]
    assert gh[0]["field_attribution"] == "merged_collected_metadata_origin_unassessed"
    assert gh[0]["official_or_author_provided_verified"] is False
    assert not any(o["target_existence_verified"] for o in gh)
    # Same paper and GitHub title/body do not create additional relationships.
    assert graph["locator_collisions"] == [{"locator_id": "github_repo:owner/repo",
                                             "item_ids": ["ghrepo:OWNER/Repo", "ghrepo:owner/repo"]}]
    assert "citation" in graph["unassessed_relations"] and "semantic" in graph["unassessed_relations"]
    assert graph["graph_sha256"] == sha(canonical({k: v for k, v in graph.items() if k != "graph_sha256"}))
    for edge in graph["relation_edges"]:
        for occurrence in edge["occurrences"]:
            verify_field_receipt(ledger, occurrence["receipt"])
    for identity in graph["identities"]:
        verify_field_receipt(ledger, identity["receipt"])


def test_as_of_window_excludes_future_edges_and_candidate_ids(scenario):
    ledger, ids, _ = scenario
    cutoff = "2030-01-01T12:30:00Z"
    g = build_explicit_relations(ledger, ids, as_of=cutoff)
    assert g == build_explicit_relations(ledger, ids[:1], as_of=cutoff)
    assert g["snapshot_ids"] == ids[:1]
    assert g["locator_collisions"] == []
    assert g["counts"]["distinct_admitted_item_ids"] == 2


@pytest.mark.parametrize("url", ["https://github.com.evil.example/owner/repo",
                                  "https://github.com/owner/repo/tree/main",
                                  "https://github.com/owner/repo?redirect=evil",
                                  "https://github.com/owner/%2e%2e",
                                  "https://github.com/topics/agents",
                                  "https://github.com/owner/repo.git"])
def test_spoofed_or_deep_github_links_never_become_typed_repo_edges(tmp_path, url):
    with Ledger(tmp_path / "data.db") as ledger:
        snap = ledger.import_archive(archive(tmp_path / "a.zip", "2030-01-01", [
            paper("2030-01-01", {"github": url, "project": url})]))["snapshot_id"]
        graph = build_explicit_relations(ledger, [snap])
        assert graph["counts"]["unique_relation_edges"] == 1
        assert graph["rejected"][0]["field_path"] == "/links/github"
        edge = graph["relation_edges"][0]
        assert edge["relation"] == "captured_paper_project_link"
        assert edge["occurrences"][0]["target"]["kind"] == "external_url_locator"
        assert edge["occurrences"][0]["official_or_author_provided_verified"] is False


@pytest.mark.parametrize("url", [
    "https://github.com@evil.example/owner/repo", "https://evil.example@github.com/owner/repo",
    "https://github.com:443/owner/repo", "https://127.0.0.1/owner/repo",
    "https://localhost/owner/repo", "https://svc.internal/owner/repo",
    "https://github.com\\evil.example/owner/repo", "http://github.com/owner/repo",
    "https://%67ithub.com/owner/repo", "https://xn--example.com/owner/repo",
])
def test_unsafe_url_rejected_for_any_locator(url):
    with pytest.raises(ValueError):
        _locator(url)


def test_literal_project_queries_and_paper_versions_not_conflated():
    q1 = _locator("https://project.example/?technology=alpha")
    q2 = _locator("https://project.example/?technology=beta")
    assert q1["kind"] == q2["kind"] == "external_url_locator"
    assert q1["locator_id"] != q2["locator_id"]
    assert _locator("https://project.example/path?")["locator_id"] != _locator(
        "https://project.example/path")["locator_id"]
    assert _locator("https://arxiv.org/abs/3001.00001v1")["locator_id"] != _locator(
        "https://arxiv.org/abs/3001.00001v2")["locator_id"]
    assert _locator("https://huggingface.co/Org/Model")["locator_id"] != _locator(
        "https://huggingface.co/org/model")["locator_id"]


def test_conflicting_observed_opaque_id_not_treated_as_verified_identity(tmp_path):
    with Ledger(tmp_path / "data.db") as ledger:
        day1, day2 = "2030-01-01", "2030-01-02"
        s1 = ledger.import_archive(archive(tmp_path / "a.zip", day1, [
            record("blog:native", "Blog", "https://blog.example/old", day1)]))["snapshot_id"]
        s2 = ledger.import_archive(archive(tmp_path / "b.zip", day2, [
            record("blog:native", "Blog", "https://blog.example/new", day2),
            paper(day2, {"project": "https://blog.example/old"})]))["snapshot_id"]
        g = build_explicit_relations(ledger, [s1, s2])
        assert g["counts"]["identity_conflicts"] == 1
        edge = g["relation_edges"][0]["occurrences"][0]
        assert edge["target_resolution_as_of"] == "ambiguous_observed_id_locator_conflict"


def test_wrong_source_and_wrong_platform_identity_are_rejected(tmp_path):
    with Ledger(tmp_path / "data.db") as ledger:
        day = "2030-01-01"
        invalid = [
            record("ghrepo:owner/repo", "GitHub Search", "https://github.com/owner/other", day),
            record("arxiv:3001.00002", "arXiv cs.AI", "https://arxiv.org/abs/3001.00001", day),
            record("hn:43", "Hacker News", "https://github.com/owner/repo", day,
                   links={"discussion": "https://news.ycombinator.com/item?id=44"}),
            record("arxiv:3001.00003", "Hacker News", "https://arxiv.org/abs/3001.00003", day,
                   links={"github": "https://github.com/owner/repo"}),
        ]
        snap = ledger.import_archive(archive(tmp_path / "a.zip", day, invalid))["snapshot_id"]
        g = build_explicit_relations(ledger, [snap])
        assert g["counts"]["rejected_items_or_fields"] == 4
        assert g["counts"]["identity_occurrences"] == 0
        assert g["counts"]["relation_occurrences"] == 0


def test_duplicate_exact_id_and_duplicate_selected_snapshot_rejected(tmp_path):
    day = "2030-01-01"
    with Ledger(tmp_path / "data.db") as ledger:
        p = paper(day)
        with pytest.raises(ValueError, match="duplicate"):
            ledger.import_archive(archive(tmp_path / "dup.zip", day, [p, p]))
        snap = ledger.import_archive(archive(tmp_path / "ok.zip", day, [p]))["snapshot_id"]
        with pytest.raises(ValueError, match="explicit unique"):
            build_explicit_relations(ledger, [snap, snap])


def test_receipt_tamper_with_recomputed_hash_still_rejected(scenario):
    ledger, ids, _ = scenario
    graph = build_explicit_relations(ledger, ids)
    original = graph["relation_edges"][0]["occurrences"][0]["receipt"]
    receipt = copy.deepcopy(original)
    receipt["captured_value"] = "https://github.com/attacker/repo"
    receipt["field_sha256"] = sha(canonical({"path": receipt["field_path"],
                                              "value": receipt["captured_value"]}))
    receipt.pop("receipt_id")
    receipt["receipt_id"] = "field:" + sha(canonical(receipt))
    with pytest.raises(ValueError, match="differs from frozen raw"):
        verify_field_receipt(ledger, receipt)
    with ledger.conn:
        ledger.conn.execute("UPDATE observation SET raw_json='{}' WHERE id=?",
                            (original["observation_id"],))
    with pytest.raises(ValueError, match="digest mismatch"):
        build_explicit_relations(ledger, ids)


def test_duplicate_json_field_in_raw_links_rejected(tmp_path):
    day = "2030-01-01"
    p = paper(day, {"github": "https://github.com/owner/repo"})
    path = tmp_path / "duplicate-field.zip"
    manifest = {"version": 1, "finished_at": day + "T12:30:00Z", "status": "degraded",
                "collectors": [], "item_count": 1, "item_ids": [p["id"]]}
    raw = json.dumps(p).replace('"github": "https://github.com/owner/repo"',
                                 '"github": "https://github.com/attacker/repo", '
                                 '"github": "https://github.com/owner/repo"')
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("collection.json", json.dumps(manifest))
        z.writestr(f"raw/research/{day}/record.json", raw)
    with Ledger(tmp_path / "data.db") as ledger:
        sid = ledger.import_archive(path)["snapshot_id"]
        with pytest.raises(ValueError, match="duplicate JSON field"):
            build_explicit_relations(ledger, [sid])


def test_compact_cli_real_entry(scenario, tmp_path):
    ledger, ids, archives = scenario
    full = build_explicit_relations(ledger, ids)
    summary = summarize_relations(full)
    assert "identities" not in summary and "relation_edges" not in summary
    assert summary["graph_sha256"] == full["graph_sha256"]
    out = tmp_path / "summary.json"
    cmd = [sys.executable, "-m", "radar_next.explicit_relations", "--db", str(tmp_path / "cli.db"),
           "--out", str(out), "--summary"]
    for path in archives:
        cmd += ["--archive", str(path)]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    assert json.loads(result.stdout)["graph_sha256"] == full["graph_sha256"]
    assert json.loads(out.read_text()) == summary

