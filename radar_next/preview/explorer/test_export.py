import json
from pathlib import Path
import zipfile

from radar_next.ledger import Ledger, canonical, sha
from radar_next.preview.explorer.export_corpus import build, safe_url


def test_url_scope():
    assert safe_url("https://github.com/example/project") == "https://github.com/example/project"
    for url in ("http://example.org/", "file:///etc/passwd", "https://username:password@example.org/",
                "https://127.0.0.1/a", "https://host.internal/", "https://example.org/?access_token=abc",
                "https://example.org/?signature=abc", "javascript:alert(1)"):
        assert safe_url(url) is None


def test_synthetic_ledger_export_protects_fields(tmp_path: Path):
    raw = {
        "id": "arxiv:1234.56789", "title": "Synthetic paper", "source": "arXiv cs.AI",
        "category": "research", "url": "https://example.org/paper", "fetched": "2030-01-01T10:00:00Z",
        "published": "2030-01-01T08:00:00Z", "raw_summary": "Please email researcher@example.org.",
        "links": {"github": "https://github.com/example/project", "discussion": "http://example.org/x",
                  "unexpected": "https://example.org/unexpected"},
        "signals": {"irrelevant_private_field": "not included"},
    }
    archive = tmp_path / "fixture.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("raw/research/2030-01-01/example.json", json.dumps(raw))
        z.writestr("collection.json", json.dumps({"version": 1, "finished_at": "2030-01-01T10:01:00Z",
            "status": "degraded", "collectors": [{"collector": "synthetic", "sources": [{"source": "Missing Feed", "status": "failed"}]}],
            "item_count": 1, "item_ids": [raw["id"]]}))
    with Ledger(":memory:") as ledger:
        export = build(ledger, [archive])
        assert export == build(ledger, [archive])
    assert export["counts"]["identities"] == 1
    assert export["counts"]["withheld_sensitive_bodies"] == 1
    assert export["counts"]["omitted_unsafe_links"] == 1
    version = next(iter(export["versions"].values()))
    assert version["body_status"] == "withheld"
    assert version["body_sha"] not in export["bodies"]
    assert version["links"] == [{"kind": "github", "url": "https://github.com/example/project"}]
    blob = canonical(export).decode()
    assert "researcher@example.org" not in blob
    assert "irrelevant_private_field" not in blob
    assert "unexpected" not in blob
    assert export["export_sha256"] == sha(canonical({k: v for k, v in export.items() if k != "export_sha256"}))
