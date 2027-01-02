from copy import deepcopy

import pytest

from radar_next.ledger import canonical, sha
from radar_next.preview.themes.title_map import build


def resign(obj, key):
    obj[key] = sha(canonical({k: v for k, v in obj.items() if k != key}))


def fixture():
    graph = {"snapshot_ids": ["snap:x"], "nodes": [{"id": "paper:a", "source": "Papers", "observation_id": "o:a", "snapshot_id": "snap:x"}],
             "excluded": [{"item_id": "paper:b", "source": "Other", "observation_id": "o:b", "snapshot_id": "snap:x"}]}
    catalog = {"snapshots": [{"id": "snap:x", "date": "2030-01-01"}],
               "entities": {"paper:a": ["o:a"], "paper:b": ["o:b"]},
               "versions": {"o:a": {"id": "o:a", "item_id": "paper:a", "title": "Synthetic title", "source": "Papers",
                                    "kind": "paper_metadata", "captures": [0], "body_sha": "x"},
                            "o:b": {"id": "o:b", "item_id": "paper:b", "title": "Synthetic excluded", "source": "Other",
                                    "kind": "unassessed", "captures": [0], "body_sha": "y"}},
               "bodies": {"x": "Unserialized source body", "y": "Excluded body"}}
    resign(graph, "compact_sha256")
    resign(catalog, "export_sha256")
    return graph, catalog


def test_title_only_exact_join():
    graph, catalog = fixture()
    out = build(graph, catalog)
    assert out["identities"] == 2
    assert out["titles"]["paper:a"]["title"] == "Synthetic title"
    assert out["titles"]["paper:b"]["title"] == "Synthetic excluded"
    assert "Unserialized source body" not in canonical(out).decode()
    assert out["title_map_sha256"] == sha(canonical({k: v for k, v in out.items() if k != "title_map_sha256"}))


@pytest.mark.parametrize("variant", ["digest", "item", "snapshot", "source"])
def test_tampered_or_unmatched_exact_join_rejected(variant):
    graph, catalog = fixture()
    bad = deepcopy(graph)
    if variant == "digest":
        bad["nodes"][0]["source"] = "Tampered"
    elif variant == "item":
        bad["nodes"][0]["observation_id"] = "o:b"
        resign(bad, "compact_sha256")
    elif variant == "snapshot":
        bad["snapshot_ids"] = ["snap:future"]
        resign(bad, "compact_sha256")
    else:
        bad["nodes"][0]["source"] = "Other"
        resign(bad, "compact_sha256")
    with pytest.raises(ValueError):
        build(bad, catalog)
