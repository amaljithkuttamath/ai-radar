from __future__ import annotations

import json
import zipfile
import pytest

from radar_next.ledger import Ledger
from radar_next.evidence import Claim, Review, Span, evaluate, find_span, scorecard


def record(item="arxiv:example", when="2026-12-30T10:00:00Z", body="The authors report 62.34/100.", **fields):
    return {"id": item, "title": "Evidence testing", "source": "arXiv cs.AI", "category": "research",
            "url": "https://arxiv.org/abs/example", "fetched": when, "published": None,
            "raw_summary": body, **fields}


def archive(tmp_path, name, records, completed="2026-12-30T10:01:00Z", **manifest_overrides):
    path = tmp_path / (name + ".zip")
    manifest = {"version": 1, "finished_at": completed, "status": "degraded",
                "collectors": [{"collector": "lab_blogs", "sources": [{"source": "broken", "status": "failed"}]}],
                "item_count": len(records), "item_ids": [r["id"] for r in records], **manifest_overrides}
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("collection.json", json.dumps(manifest))
        for i, row in enumerate(records):
            z.writestr(f"raw/research/2026-12-30/{i}.json", json.dumps(row))
    return path


@pytest.fixture
def ledger(tmp_path):
    with Ledger(tmp_path / "ledger.db") as value:
        yield value


def ingest(ledger, tmp_path, name="first", records=None, **kwargs):
    result = ledger.import_archive(archive(tmp_path, name, records or [record()], **kwargs))
    return result["snapshot_id"]


def test_import_idempotent_and_partial_not_complete(ledger, tmp_path):
    path = archive(tmp_path, "first", [record()])
    one = ledger.import_archive(path)
    two = ledger.import_archive(path)
    assert one == two
    assert one["observation_count"] == 1
    assert one["manifest_status"] == "degraded"
    assert one["external_coverage"] == "unassessed"
    assert one["reported_source_issues"][0]["source"] == "broken"


@pytest.mark.parametrize("kwargs", [{"item_count": 2}, {"item_ids": ["arxiv:unrelated"]}, {"item_ids": ["arxiv:example"] * 2}])
def test_manifest_fails_closed(ledger, tmp_path, kwargs):
    with pytest.raises(ValueError):
        ingest(ledger, tmp_path, **kwargs)
    assert ledger.conn.execute("SELECT COUNT(*) FROM snapshot").fetchone()[0] == 0


def test_malformed_observation_no_partial_import(ledger, tmp_path):
    path = archive(tmp_path, "bad", [record(), record("hn:b", url="javascript:alert(1)")])
    with pytest.raises(ValueError):
        ledger.import_archive(path)
    assert ledger.conn.execute("SELECT COUNT(*) FROM observation").fetchone()[0] == 0


def test_reject_future_observation(ledger, tmp_path):
    with pytest.raises(ValueError, match="after its manifest"):
        ingest(ledger, tmp_path, records=[record(when="2026-12-31T10:00:00Z")])


def test_observations_are_versioned_and_history_temporally_scoped(ledger, tmp_path):
    first = ingest(ledger, tmp_path)
    second = ingest(ledger, tmp_path, "later", [record(when="2026-12-31T10:00:00Z", body="Revised results.")],
                    completed="2026-12-31T10:01:00Z")
    assert ledger.observations(first)[0]["body"] == "The authors report 62.34/100."
    assert ledger.observations(second)[0]["body"] == "Revised results."
    assert len(ledger.history("arxiv:example", "2026-12-31T10:00:30Z")) == 1
    assert len(ledger.history("arxiv:example", "2026-12-31T10:02:00Z")) == 2


def test_search_exact_snapshot_and_literal_percent(ledger, tmp_path):
    first = ingest(ledger, tmp_path, records=[record(body="Actual 47.2%")])
    second = ingest(ledger, tmp_path, "later", [record(when="2026-12-31T10:00:00Z", body="No matching value.")],
                    completed="2026-12-31T10:01:00Z")
    assert len(ledger.search(first, "47.2%")) == 1
    assert ledger.search(second, "47.2%") == []
    assert ledger.search(first, "_") == []


def test_exact_quote_does_not_establish_semantic_truth(ledger, tmp_path):
    snapshot = ingest(ledger, tmp_path)
    span = find_span(ledger.observations(snapshot)[0], "62.34/100")
    claim = Claim("The authors report 62.34/100.", (span,), "writer")
    result = evaluate(ledger, snapshot, claim)
    assert result["span_integrity"] == "pass"
    assert result["semantic_support"] == "unassessed"
    assert result["publication_eligible"] is False


@pytest.mark.parametrize("change", ["hash", "quote", "offset"])
def test_span_integrity_rejects_tampering(ledger, tmp_path, change):
    snapshot = ingest(ledger, tmp_path)
    span = find_span(ledger.observations(snapshot)[0], "62.34/100")
    data = vars(span).copy()
    data[{"hash": "body_sha", "quote": "quote", "offset": "end"}[change]] = {"hash": "bad", "quote": "99", "offset": 999}[change]
    result = evaluate(ledger, snapshot, Claim("claim", (Span(**data),), "writer"))
    assert result["span_integrity"] == "fail"
    assert result["publication_eligible"] is False


def test_cross_snapshot_citation_not_permitted(ledger, tmp_path):
    original = ingest(ledger, tmp_path)
    refresh = ingest(ledger, tmp_path, "later", [record(when="2026-12-31T10:00:00Z")],
                     completed="2026-12-31T10:01:00Z")
    span = find_span(ledger.observations(refresh)[0], "62.34/100")
    assert evaluate(ledger, original, Claim("claim", (span,), "writer"))["span_integrity"] == "fail"


def test_review_is_bound_and_does_not_authenticate_identity(ledger, tmp_path):
    snapshot = ingest(ledger, tmp_path)
    span = find_span(ledger.observations(snapshot)[0], "62.34/100")
    claim = Claim("The authors report 62.34/100.", (span,), "writer")
    same = Review(claim.id, "writer", "supported", "some rationale", (span.observation_id,))
    assert evaluate(ledger, snapshot, claim, same)["semantic_support"] == "unassessed"
    different = Review(claim.id, "reviewer", "supported", "The exact quantity appears.", (span.observation_id,))
    result = evaluate(ledger, snapshot, claim, different)
    assert result["semantic_support"] == "supported"
    assert not result["review_identity_verified"]
    assert not result["publication_eligible"]
    edited = Claim("The authors report 99/100.", (span,), "writer")
    assert evaluate(ledger, snapshot, edited, different)["semantic_support"] == "unassessed"


def test_community_is_not_primary_fact(ledger, tmp_path):
    observation = record("hn:example", source="Hacker News", body="Community title only.")
    snapshot = ingest(ledger, tmp_path, records=[observation])
    span = find_span(ledger.observations(snapshot)[0], "Community title only.")
    result = evaluate(ledger, snapshot, Claim("Unverified claim", (span,), "writer"))
    assert result["sources"][0]["kind"] == "community"
    assert result["semantic_support"] == "unassessed"


def test_scorecard_does_not_drop_missing_claims():
    results = [{"span_integrity": "pass", "semantic_support": "supported", "publication_eligible": False},
               {"span_integrity": "fail", "semantic_support": "unassessed", "publication_eligible": False}]
    assert scorecard(results)["support_rate"] == 0.5
    assert scorecard([])["support_rate"] is None
