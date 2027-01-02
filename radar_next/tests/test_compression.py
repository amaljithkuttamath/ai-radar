import copy
import json
import zipfile

import pytest

from radar_next.compression import build_compact, render, verify_compact
from radar_next.ledger import Ledger
from radar_next.proposer import build_proposal


def fixture(tmp_path):
    rows = [
      ("a", "In summary, on an internal benchmark of 88 tasks, the model achieves 42.1%. "
             "The model will be available in approved services."),
      ("b", "The original approach may introduce redundant information. "
            "To address this limitation, we propose a new mechanism. "
            "On an internal benchmark of 95 tasks, we achieve 92%. "
            "This comes at the cost of 100 extra parameters."),
      ("c", "On an internal benchmark of 80 tasks, we achieve 91%. "
            "The model will be available in approved services.")
    ]
    archive = tmp_path / "fixture.zip"
    with zipfile.ZipFile(archive, "w") as z:
        for i, (item, body) in enumerate(rows):
            r = {"id": item, "title": "Paper " + item, "source": "arXiv cs.AI", "category": "research",
                 "url": f"https://example.org/{item}", "fetched": "2030-01-01T10:00:00Z",
                 "published": "2030-01-01T08:00:00Z", "raw_summary": body}
            z.writestr(f"raw/research/2030-01-01/{i}.json", json.dumps(r))
        z.writestr("collection.json", json.dumps({"version": 1, "finished_at": "2030-01-01T10:01:00Z",
                   "status": "degraded", "collectors": [], "item_count": len(rows),
                   "item_ids": [r[0] for r in rows]}))
    ledger = Ledger(tmp_path / "ledger.db")
    s = ledger.import_archive(archive)
    return ledger, build_proposal(ledger, s["snapshot_id"])


def test_preserve_full_quote_ids_and_antecedent(tmp_path):
    ledger, p = fixture(tmp_path)
    with ledger:
        result = build_compact(ledger, p, 1000)
        assert result["metrics"]["displayed_original_quotes"] == result["metrics"]["original_quotes"]
        assert result["metrics"]["displayed_context_quotes"] == 1
        assert result["metrics"]["displayed_prefix_removals"] == 1
        for c in result["cards"]:
            assert {q["original_quote_id"] for q in c["quotes"] if not q["contextual"]} == set(c["original_quote_ids"])
            row = ledger.observation(p["snapshot_id"], c["observation_id"])
            for q in c["quotes"]:
                orig = row["body"][q["original_start"]:q["original_end"]]
                dropped = q["omitted_prefix"]["text"] if q["omitted_prefix"] else ""
                assert orig == dropped + q["text"]
                assert q["semantic_support"] == "unassessed"
        assert result["material_completeness"] == "unassessed"
        assert result["publication_eligible"] is False
        verify_compact(ledger, p, result)


def test_budget_withholds_whole_cards(tmp_path):
    ledger, p = fixture(tmp_path)
    with ledger:
        result = build_compact(ledger, p, 130)
        assert len(render(result).split()) <= 130
        assert result["metrics"]["withheld_cards"] > 0
        for c in result["cards"]:
            if c["display_status"] == "withheld_budget":
                assert not c["quotes"]
                assert c["original_quote_ids"]
                assert "Details withheld" in render(result)
        with pytest.raises(ValueError, match="even the explicit abstentions"):
            build_compact(ledger, p, 50)


def test_edit_and_claim_completeness_forbidden(tmp_path):
    ledger, p = fixture(tmp_path)
    with ledger:
        result = build_compact(ledger, p, 1000)
        for field, val in (("publication_eligible", True), ("material_completeness", "verified")):
            changed = copy.deepcopy(result)
            changed[field] = val
            with pytest.raises(ValueError, match="deterministic"):
                verify_compact(ledger, p, changed)
        changed = copy.deepcopy(result)
        changed["cards"][0]["quotes"][0]["text"] = "Unsupported claim."
        with pytest.raises(ValueError, match="deterministic"):
            verify_compact(ledger, p, changed)


def test_no_uncertainty_prefix_removal():
    from radar_next.compression import protected_phrases
    card = {"observation_id": "x", "body_sha256": "y"}
    for text in ("Although weak, the effect was observed.", "We believe this is true.",
                 "Only in simulation, the result held.", "In our internal benchmark, the model won."):
        q = protected_phrases(card, {"text": text, "start": 0, "end": len(text)}, contextual=False)
        assert q["omitted_prefix"] is None
        assert q["text"] == text
