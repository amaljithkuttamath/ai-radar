import json
import subprocess
import sys
import zipfile

import pytest

from radar_next.ledger import Ledger, canonical, sha
from radar_next.theme_graph import (
    _mutual_edges, _source_body, build_theme_graph, compact_theme_graph,
)


def row(item, day, title, body, source="arXiv cs.AI"):
    return {"id": item, "title": title, "source": source,
            "url": "https://arxiv.org/abs/" + item.split(":")[-1].replace("/", "-"),
            "published": day + "T10:00:00Z", "fetched": day + "T12:00:00Z", "raw_summary": body}


def archive(path, day, records):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("collection.json", json.dumps({"version": 1, "finished_at": day + "T12:30:00Z",
            "status": "degraded", "collectors": [], "item_count": len(records),
            "item_ids": [r["id"] for r in records]}))
        for i, r in enumerate(records):
            z.writestr(f"raw/research/{day}/{i}.json", json.dumps(r))
    return path


@pytest.fixture
def scenario(tmp_path):
    a, b = "2030-01-01", "2030-01-02"
    first = archive(tmp_path / "first.zip", a, [
        row("arxiv:a", a, "Speculative decoding with sparse attention",
            "Parallel speculative decoding sparse attention accelerates token retrieval."),
        row("arxiv:b", a, "Parallel speculative decoding and token retrieval",
            "Sparse attention speculative decoding with parallel token retrieval."),
        row("arxiv:c", a, "Plant photosynthesis under sunlight",
            "Chlorophyll photons sunlight plant growth carbon dioxide."),
        row("arxiv:empty", a, "Old item", "old research text about photons"),
        row("hn:1", a, "Interesting title", "Hacker News front page: 100 points, 5 comments.", "Hacker News"),
        row("hfdataset:org/a", a, "Topic A (HF Dataset)",
            "· tags: license:mit, size_categories:10K, format:json, modality:audio", "HF Trending Datasets"),
        row("hfdataset:org/b", a, "Topic B (HF Dataset)",
            "· tags: license:mit, size_categories:10K, format:json, modality:image", "HF Trending Datasets"),
    ])
    second = archive(tmp_path / "second.zip", b, [
        row("arxiv:empty", b, "Empty now", ""),
        row("arxiv:future", b, "New future work", "Unrelated future material, something else."),
    ])
    with Ledger(tmp_path / "test.db") as ledger:
        ids = [ledger.import_archive(p)["snapshot_id"] for p in (first, second)]
        yield ledger, ids, (first, second)


def test_related_pair_distractor_and_nonhidden_isolates(scenario):
    ledger, ids, _ = scenario
    g = build_theme_graph(ledger, ids)
    assert g == build_theme_graph(ledger, ids[::-1])
    assert g["counts"]["memberships"] == 9
    assert g["counts"]["distinct_exact_ids"] == 8
    assert g["counts"]["duplicate_memberships"] == 1
    assert g["counts"]["excluded_nodes"] == 2
    by_id = {n["id"]: n for n in g["nodes"]}
    assert by_id["arxiv:c"]["community_id"] is None
    assert by_id["arxiv:a"]["community_id"] == by_id["arxiv:b"]["community_id"] is not None
    edge = next(e for e in g["edges"] if {e["source"], e["target"]} == {"arxiv:a", "arxiv:b"})
    assert edge["relationship_basis"] == "mutual_knn_sparse_tfidf_lexical_similarity_only"
    assert edge["shared_term_count"] >= 4
    assert edge["cosine"] >= 0.25
    assert "semantic_coherence" in g["communities"][0]
    exclusions = {n["item_id"]: n for n in g["excluded"]}
    assert exclusions["arxiv:empty"]["reason"] == "empty_or_missing_clean_body"
    assert exclusions["hn:1"]["reason"] == "community_engagement_body_not_substantive_evidence"
    assert len(by_id) + len(exclusions) == g["counts"]["distinct_exact_ids"]
    assert sum(c["admitted_nodes"] + c["excluded_nodes"] for c in g["source_coverage"].values()) == 8


def test_hf_admin_scaffold_removed_without_claiming_semantics(scenario):
    ledger, ids, _ = scenario
    raw = build_theme_graph(ledger, ids, filter_hf_metadata=False)
    clean = build_theme_graph(ledger, ids)
    assert clean["counts"]["hf_administrative_tags_removed"] == 6
    assert raw["counts"]["hf_administrative_tags_removed"] == 0
    nodes = {n["id"]: n for n in clean["nodes"]}
    assert nodes["hfdataset:org/a"]["document_kind"] == "hf_dataset_metadata"
    assert "license" not in nodes["hfdataset:org/a"]["lexical_top_terms"]
    assert "format" not in nodes["hfdataset:org/a"]["lexical_top_terms"]
    # The raw baseline can connect unrelated metadata via license/format/size.
    assert any({e["source"], e["target"]} == {"hfdataset:org/a", "hfdataset:org/b"} for e in raw["edges"])
    assert not any({e["source"], e["target"]} == {"hfdataset:org/a", "hfdataset:org/b"} for e in clean["edges"])
    body, kind, removed = _source_body({"source": "HF Trending Models"}, 
        "text-generation · tags: format:json, license:mit, task_categories:question-answering", True)
    assert body == "text-generation question-answering"
    assert kind == "hf_model_metadata" and removed == 2


def test_cutoff_no_future_identity_or_new_empty_state(scenario):
    ledger, ids, _ = scenario
    cutoff = "2030-01-01T12:30:00Z"
    g = build_theme_graph(ledger, ids, as_of=cutoff)
    assert g == build_theme_graph(ledger, ids[:1], as_of=cutoff)
    assert "arxiv:future" not in {n["id"] for n in g["nodes"]}
    assert "arxiv:empty" in {n["id"] for n in g["nodes"]}


def test_mutual_top_neighbor_reciprocity():
    nearest = {"a": {"b": .9}, "b": {"c": .95}, "c": {"b": .95}}
    vectors = {item: {"topic": 1.0} for item in nearest}
    edges, adjacency = _mutual_edges(nearest, vectors, .25)
    assert [(e["source"], e["target"]) for e in edges] == [("b", "c")]
    assert "a" not in adjacency


def test_threshold_edges_monotonic_and_compact_join_preserves_every_id(scenario):
    ledger, ids, _ = scenario
    g = build_theme_graph(ledger, ids)
    counts = [t["edges"] for t in g["threshold_sensitivity"]]
    assert counts == sorted(counts, reverse=True)
    assert len(g["exploration_edges"]) >= len(g["edges"])
    default_edges = {(e["source"], e["target"]) for e in g["edges"]}
    assert default_edges == {(e["source"], e["target"]) for e in g["exploration_edges"]
                             if e["default_community_edge"]}
    c = compact_theme_graph(g)
    assert c["graph_sha256"] == g["graph_sha256"]
    assert c["compact_sha256"] == sha(canonical({k: v for k, v in c.items() if k != "compact_sha256"}))
    assert len(c["nodes"]) + len(c["excluded"]) == g["counts"]["distinct_exact_ids"]
    assert all("raw_summary" not in n and "title" not in n for n in c["nodes"])


def test_duplicate_snapshot_and_tampered_body_fail(scenario):
    ledger, ids, _ = scenario
    with pytest.raises(ValueError, match="explicit unique"):
        build_theme_graph(ledger, [ids[0], ids[0]])
    with ledger.conn:
        ledger.conn.execute("UPDATE observation SET body='tampered' WHERE item_id='arxiv:a'")
    with pytest.raises(ValueError, match="hash mismatch"):
        build_theme_graph(ledger, ids)


def test_cli_compact_entrypoint(scenario, tmp_path):
    ledger, ids, archives = scenario
    g = build_theme_graph(ledger, ids)
    path = tmp_path / "compact.json"
    cmd = [sys.executable, "-m", "radar_next.theme_graph", "--db", str(tmp_path / "cli.db"),
           "--out", str(path), "--compact"]
    for archive_path in archives:
        cmd += ["--archive", str(archive_path)]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    assert json.loads(result.stdout)["graph_sha256"] == g["graph_sha256"]
    assert json.loads(path.read_text()) == compact_theme_graph(g)

