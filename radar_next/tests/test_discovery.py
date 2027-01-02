import copy
import json
import zipfile

import pytest

from radar_next.discovery import build_discovery, canonical_url, render, verify_discovery
from radar_next.ledger import Ledger, sha


def fixture(tmp_path):
    def row(item_id, source, title, body, **kw):
        return {"id": item_id, "source": source, "title": title, "raw_summary": body,
                "category": "research", "url": "https://example.org/" + item_id,
                "fetched": "2030-01-01T10:00:00Z", "published": "2030-01-01T08:00:00Z"} | kw
    test = "We introduce a new evaluation benchmark with 100 multi-turn recorded scenarios under the defined protocol for realistic agent tasks."
    future = "We will release our code at a later date."
    records = [
        row("arxiv:a", "arXiv cs.AI", "Scenario evaluation", test),
        row("arxiv:b", "arXiv cs.AI", "Scenario evaluation two", test + " " + future),
        row("hn:a", "Hacker News", "Revolutionary AI is perfect", "Hacker News front page: 100 points, 23 comments."),
        row("blog:a", "Provider Blog", "Source project", test),
        row("blog:b", "Provider Blog", "Sponsored source", test, sponsored=True),
        row("arxiv:c", "arXiv cs.AI", "Scenario evaluation three", test, url="https://arxiv.org/abs/1234.56789v2"),
    ]
    archive = tmp_path / "fixture.zip"
    with zipfile.ZipFile(archive, "w") as z:
        for i, r in enumerate(records):
            z.writestr(f"raw/research/2030-01-01/{i}.json", json.dumps(r))
        z.writestr("collection.json", json.dumps({"version": 1, "finished_at":"2030-01-01T10:01:00Z",
                   "status":"degraded", "collectors":[], "item_count":len(records),
                   "item_ids":[r["id"] for r in records]}))
    ledger = Ledger(tmp_path / "ledger.db")
    s = ledger.import_archive(archive)
    plan = {"schema_version": 1, "snapshot_id": s["snapshot_id"], "edition": "2030-01-01", "items": []}
    exclusion = {"item_ids": [], "urls": [], "source_proposal_sha256": "a", "curated_packet_sha256": "b"}
    return ledger, plan, exclusion, records, test, future


def spec(row, quotes=None):
    return {"item_id": row["id"], "expected_body_sha256": sha(row["raw_summary"].encode()),
            "label": row["title"], "quotes": quotes if quotes is not None else [row["raw_summary"]]}


def test_exact_quote_and_unknown_class_label(tmp_path):
    ledger, plan, excludes, rows, text, _ = fixture(tmp_path)
    with ledger:
        plan["items"] = [spec(rows[0]), spec(rows[3])]
        result = build_discovery(ledger, plan, excludes)
        assert result["metrics"]["selected"] == 2
        assert result["metrics"]["unassessed_feed"] == 1
        assert result["publication_eligible"] is False
        assert result["model_calls"] == 0
        assert "Popularity excluded; sponsorship unassessed." in render(result)
        for i in result["items"]:
            assert 25 <= i["words"] <= 40
            q = i["quotes"][0]
            assert q["text"] == text
            assert q["span_sha256"] == sha(text.encode())
            assert i["semantic_support"] == "unassessed"
        verify_discovery(ledger, plan, excludes, result)
        altered = copy.deepcopy(result)
        altered["items"][0]["quotes"][0]["text"] += " Invented claim."
        with pytest.raises(ValueError):
            verify_discovery(ledger, plan, excludes, altered)


def test_abstains_community_sponsored_missing_future_and_duplicate_lead(tmp_path):
    ledger, plan, excludes, rows, text, _ = fixture(tmp_path)
    with ledger:
        excludes["urls"] = ["https://arxiv.org/abs/1234.56789"]
        plan["items"] = [spec(rows[1], [text]), spec(rows[2]), spec(rows[4]), spec(rows[5])]
        result = build_discovery(ledger, plan, excludes)
        assert result["metrics"]["selected"] == 0
        assert [a["reason"] for a in result["abstained"]] == [
            "future_access_qualifier_missing", "community_activity_not_claim_evidence",
            "explicit_promotion_marker", "selected_lead_duplicate"]


def test_no_invented_or_sliced_labels_unknown_source_partial(tmp_path):
    ledger, plan, excludes, rows, text, _ = fixture(tmp_path)
    with ledger:
        wrong = spec(rows[0])
        wrong["label"] = "Invented"
        plan["items"] = [wrong, spec(rows[0], [text[:30]]), spec(rows[3], [text[:30]])]
        result = build_discovery(ledger, plan, excludes)
        assert [a["reason"] for a in result["abstained"]] == [
            "label_not_exact_source_title_fragment", "paper_quote_not_full_source_sentence",
            "unassessed_source_requires_complete_short_statement"]


def test_arxiv_aliases_collapse():
    assert canonical_url("https://arxiv.org/pdf/1234.56789v2.pdf") == "https://arxiv.org/abs/1234.56789"
    assert canonical_url("https://arxiv.org/abs/1234.56789v2") == "https://arxiv.org/abs/1234.56789"
