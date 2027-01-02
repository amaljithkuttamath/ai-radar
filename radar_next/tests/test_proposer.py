import copy
import json
import zipfile

import pytest

from radar_next.ledger import Ledger
from radar_next.proposer import build_proposal, render_text, sentences, verify_proposal


def corpus(tmp_path):
    def row(item, body, source="arXiv cs.AI", published="2030-01-01T08:00:00Z"):
        return {"id": item, "title": f"Paper {item}", "source": source, "category": "research",
                "url": f"https://example.org/{item}", "fetched": "2030-01-01T10:00:00Z",
                "published": published, "raw_summary": body}
    rows = [
        row("arxiv:test", "On our internal benchmark of 88 tasks, the agent achieves 42.1%. "
            "Our policy control is not enough and achieves 34.4%. "
            "The model will be available in approved services."),
        row("arxiv:scope", "The proposed system achieves 91%. The model will be available soon."),
        row("arxiv:qualifier", "On 80 tasks, we achieve 92%. The system is called Super."),
        row("arxiv:result", "We collect a benchmark of 80 tasks. The code is available."),
        row("arxiv:future", "On an internal benchmark of 80 tasks, we achieve 92%.",
            published="2030-01-02T08:00:00Z"),
        row("hn:one", "On an internal benchmark of 80 tasks, we achieve 92%.", source="Hacker News"),
    ]
    archive = tmp_path / "fixture.zip"
    with zipfile.ZipFile(archive, "w") as z:
        for i, r in enumerate(rows):
            z.writestr(f"raw/research/2030-01-01/{i}.json", json.dumps(r))
        z.writestr("collection.json", json.dumps({"version": 1, "finished_at": "2030-01-01T10:01:00Z",
                   "status": "degraded", "collectors": [], "item_count": len(rows),
                   "item_ids": [r["id"] for r in rows]}))
    ledger = Ledger(tmp_path / "ledger.db")
    snapshot = ledger.import_archive(archive)
    return ledger, snapshot["snapshot_id"]


def test_auto_selection_and_full_excerpts(tmp_path):
    ledger, sid = corpus(tmp_path)
    with ledger:
        result = build_proposal(ledger, sid)
        assert result["eligibility_counts"] == {"after_cutoff": 1, "candidate": 1,
            "no_qualifier_or_access_marker": 1, "no_quantified_result_marker": 1,
            "no_quantified_scope_marker": 1, "not_paper_metadata": 1}
        card = result["cards"][0]
        assert card["item_id"] == "arxiv:test"
        assert len(card["excerpts"]) == 3
        assert card["excerpts"][0]["text"] == "On our internal benchmark of 88 tasks, the agent achieves 42.1%."
        text = render_text(result)
        assert "will be available" in text and "not enough" in text
        assert "NOT SENDABLE" in text
        assert result["publication_eligible"] is False
        assert result["review_identity_verified"] is False
        assert result["semantic_support"] == "unassessed"
        assert result["model_calls"] == 0
        verify_proposal(ledger, result)
        assert result == build_proposal(ledger, sid)


def test_decimal_offsets_exact():
    raw = "  Score improved from 3.5 to 6.1.  No claim is verified. "
    s = sentences(raw)
    assert len(s) == 2
    assert s[0].text == "Score improved from 3.5 to 6.1."
    assert all(raw[x.start:x.end] == x.text for x in s)


@pytest.mark.parametrize("field,value", [("publication_eligible", True), ("review_identity_verified", True),
                                           ("semantic_support", "supported")])
def test_proposal_gate_immutable(tmp_path, field, value):
    ledger, sid = corpus(tmp_path)
    with ledger:
        proposal = build_proposal(ledger, sid)
        forged = copy.deepcopy(proposal)
        forged[field] = value
        with pytest.raises(ValueError, match="deterministic replay"):
            verify_proposal(ledger, forged)


def test_edit_quote_or_reorder_forbidden(tmp_path):
    ledger, sid = corpus(tmp_path)
    with ledger:
        proposal = build_proposal(ledger, sid)
        forged = copy.deepcopy(proposal)
        forged["cards"][0]["excerpts"][0]["text"] += " A fabricated claim."
        with pytest.raises(ValueError):
            verify_proposal(ledger, forged)
        forged = copy.deepcopy(proposal)
        forged["cards"][0]["excerpts"].reverse()
        with pytest.raises(ValueError):
            verify_proposal(ledger, forged)
