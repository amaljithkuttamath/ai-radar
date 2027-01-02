import copy
import hashlib
import json
import zipfile

import pytest

from radar_next.ledger import Ledger, canonical, sha
from radar_next.preview.packet import packet_digest, validate
from radar_next.reader import build_packet, render_template, verify_against_plan, verify_packet


def fixture(tmp_path, *, kind="arXiv cs.AI"):
    raw = {
        "id": "arxiv:0000.12345", "title": "Synthetic paper", "source": kind,
        "category": "research", "url": "https://arxiv.org/abs/0000.12345",
        "fetched": "2030-01-01T10:00:00Z", "published": "2030-01-01T08:00:00Z",
        "raw_summary": "A synthetic benchmark of 88 tasks achieved 42%. The authors caution: synthetic only."
    }
    archive = tmp_path / "synthetic.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("raw/research/2030-01-01/example.json", json.dumps(raw))
        z.writestr("collection.json", json.dumps({"version": 1, "finished_at": "2030-01-01T10:01:00Z",
            "status": "degraded", "collectors": [{"collector": "blog", "sources": [{"source": "missing",
            "status": "failed"}]}], "item_count": 1, "item_ids": [raw["id"]]}))
    ledger = Ledger(tmp_path / "ledger.db")
    snapshot = ledger.import_archive(archive)
    plan = {"schema_version": 1, "edition": "2030-01-01", "snapshot_id": snapshot["snapshot_id"],
            "subject": "Synthetic preview", "preheader": "Synthetic only", "headline": "Fixture",
            "lead": "Synthetic source-ledger example", "email_lead": "Synthetic example",
            "reader_trail": "Synthetic, not actual research.",
            "edition_links": [{"label": "Original", "url": "https://example.org/edition/2030-01-01"}],
            "cards": [{"id": "fixture", "item_id": raw["id"],
                "expected_body_sha256": hashlib.sha256(raw["raw_summary"].encode()).hexdigest(),
                "source_version": {"url": "https://arxiv.org/abs/0000.12345v1", "version_at": "2030-01-01T08:00:00Z"},
                "action": "TEST", "topic": "Synthetic", "title": "Test", "name": "Synthetic",
                "metric_label": "Reported result", "metric_template": "{result}",
                "finding_template": "Scope: {scope}; result {result}.",
                "caveat_template": "Limit: {limit}.", "decision": "Test it.",
                "email_role": "primary", "email_title": "Test", "email_finding_template": "{scope} {result} {limit}",
                "email_decision": "Evaluate fixture.",
                "facts": [
                    {"id": "scope", "role": "scope", "critical": True, "anchor": "benchmark of 88 tasks", "value": "88 tasks"},
                    {"id": "result", "role": "result", "critical": True, "anchor": "achieved 42%", "value": "42%"},
                    {"id": "limit", "role": "limit", "critical": True, "anchor": "caution: synthetic only", "value": "synthetic only"}
                ]}]}
    return ledger, plan


def test_real_packet_flow_keeps_source_claims_unassessed(tmp_path):
    ledger, plan = fixture(tmp_path)
    with ledger:
        packet = build_packet(ledger, plan["snapshot_id"], plan)
        assert packet["collection"]["observations"] == 1
        assert packet["collection"]["issues"] == ["missing: failed"]
        assert packet["collection"]["status"] == "partial"
        assert packet["provenance"]["publication_eligible"] is False
        assert packet["provenance"]["semantic_support"] == "unassessed"
        assert packet["packet_sha256"] == packet_digest(packet)
        card = packet["cards"][0]
        assert card["metric"] == "42%"
        assert "88 tasks" in card["email_finding"]
        assert "synthetic only" in card["email_finding"]
        assert len(card["receipts"]) == 3
        verify_packet(ledger, packet)
        verify_against_plan(ledger, packet, plan)
        assert build_packet(ledger, plan["snapshot_id"], plan) == packet


@pytest.mark.parametrize("variant", ["wrong_body", "wrong_anchor", "wrong_value", "future_version", "cross_source",
                                      "missing_email_limit", "literal_number", "missing_role", "wrong_edition"])
def test_invalid_evidence_plan_fails_closed(tmp_path, variant):
    ledger, plan = fixture(tmp_path)
    card = plan["cards"][0]
    if variant == "wrong_body":
        card["expected_body_sha256"] = "wrong"
    elif variant == "wrong_anchor":
        card["facts"][0]["anchor"] = "something from a different observation"
    elif variant == "wrong_value":
        card["facts"][0]["value"] = "89 tasks"
    elif variant == "future_version":
        card["source_version"]["version_at"] = "2030-01-02T10:00:00Z"
    elif variant == "cross_source":
        card["source_version"]["url"] = "https://arxiv.org/abs/0000.99999v1"
    elif variant == "missing_email_limit":
        card["email_finding_template"] = "{scope} {result}"
    elif variant == "literal_number":
        card["finding_template"] = "99 tasks {scope} {result}"
    elif variant == "missing_role":
        card["facts"][2]["role"] = "method"
    elif variant == "wrong_edition":
        plan["edition"] = "2030-01-02"
    with ledger, pytest.raises(ValueError):
        build_packet(ledger, plan["snapshot_id"], plan)


def test_reject_unverified_community_result_evidence(tmp_path):
    ledger, plan = fixture(tmp_path, kind="Hacker News")
    with ledger, pytest.raises(ValueError, match="community headlines"):
        build_packet(ledger, plan["snapshot_id"], plan)


def test_packet_mutation_and_receipt_tampering_are_detected(tmp_path):
    ledger, plan = fixture(tmp_path)
    with ledger:
        packet = build_packet(ledger, plan["snapshot_id"], plan)
        changed = copy.deepcopy(packet)
        changed["cards"][0]["finding"] = "Modified source claim."
        with pytest.raises(ValueError, match="modified"):
            validate(changed)
        # Rehashing the presentation cannot change a separately pinned plan.
        changed["packet_sha256"] = packet_digest(changed)
        with pytest.raises(ValueError, match="differs"):
            verify_against_plan(ledger, changed, plan)
        altered = copy.deepcopy(packet)
        receipt = altered["cards"][0]["receipts"][0]
        receipt["end"] -= 1
        receipt["receipt_id"] = "fact:" + sha(canonical({k: v for k, v in receipt.items() if k != "receipt_id"}))
        altered["packet_sha256"] = packet_digest(altered)
        with pytest.raises(ValueError, match="span receipt mismatch"):
            verify_packet(ledger, altered)


def test_no_template_attribute_execution():
    with pytest.raises(ValueError):
        render_template("{scope.__class__}", {"scope": "fixture"})
    with pytest.raises(ValueError):
        render_template("{scope!r}", {"scope":"fixture"})


def test_origin_cannot_claim_publication(tmp_path):
    ledger, plan = fixture(tmp_path)
    with ledger:
        packet = build_packet(ledger, plan["snapshot_id"], plan)
    packet["provenance"]["publication_eligible"] = True
    packet["packet_sha256"] = packet_digest(packet)
    with pytest.raises(ValueError):
        validate(packet)


def test_committed_dec30_replay_preserves_decisive_qualifiers_in_both_artifacts():
    from pathlib import Path
    from html import escape
    root = Path(__file__).resolve().parents[1] / "replays" / "2026-12-30"
    packet = json.loads((root / "edition.json").read_text())
    validate(packet)
    assert packet["collection"]["observations"] == 572
    assert packet["collection"]["status"] == "partial"
    assert packet["provenance"]["publication_eligible"] is False
    assert len(packet["cards"]) == 3
    assert sum(len(c["receipts"]) for c in packet["cards"]) == 18
    for card in packet["cards"]:
        for r in card["receipts"]:
            for name in ("index.html", "email.html", "email.txt"):
                output = (root / name).read_text()
                if r["critical"]:
                    assert (r["value"] if name.endswith(".txt") else escape(r["value"])) in output, (r["fact_id"],name)
                assert r["version_url"] in output
    for name in ("index.html", "email.html", "email.txt"):
        output = (root / name).read_text()
        assert "DEC 30, 2026" in output
        assert "572 observations" in output
        assert "590 observations" not in output
        assert "62.34/100" not in output
    assert "CAPTURED EVIDENCE RECEIPTS" in (root / "index.html").read_text()

    assert [c["action"] for c in packet["cards"]] == ["ADOPT", "WATCH", "TEST"]
    assert packet["cards"][1]["metric"] == "47.2%"
    assert packet["cards"][2]["metric"] == "training-free"
    for name in ("index.html", "email.html", "email.txt"):
        output = (root / name).read_text()
        assert "Abstain" in output
        assert "policy requirements fail" in output or "breach policy" in output
        assert "diffusion baseline" in output
        assert "compute budget fails" in output
        assert "https://spherelab.ai/PixelWorld/" in output
        assert "https://github.com/Sphere-AI-Lab/PixelWorld" in output
        assert "https://github.com/dongdongbh/selection-regret" in output
        assert "https://clova.ai/en/tech-blog/hyperclova-x-omni-from-ai-that-works-alone-to-ai-that-leads-a-team" in output
        assert "blocked release" not in output
