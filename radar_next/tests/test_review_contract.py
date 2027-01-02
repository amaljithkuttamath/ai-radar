import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from radar_next.ledger import canonical, sha
from radar_next.preview.packet import packet_digest
from radar_next.review_contract import check_report, make_manifest

ROOT = Path(__file__).resolve().parents[1] / "replays" / "2026-12-30"
OPTIONS = {"challenge_id": "synthetic-offline-test", "rubric_sha256": "a" * 64,
           "claimed_writer": "fixture-writer"}


@pytest.fixture
def bundle(tmp_path):
    dest = tmp_path / "bundle"
    shutil.copytree(ROOT, dest)
    return dest


def synthetic_report(manifest, **replacements):
    # These are deliberately fabricated local test values, NEVER model output.
    result = {key: manifest[key] for key in ("manifest_sha256", "challenge_id",
                                             "rubric_sha256", "packet_sha256", "snapshot_id")}
    result.update({"claimed_reviewer": "fixture-reviewer", "claimed_request_id": "fixture-request",
                   "verdicts": [{"unit_id": u["unit_id"], "verdict": "supported",
                                 "rationale": "SYNTHETIC STRUCTURE TEST, NOT A JUDGMENT",
                                 "evidence_ids": u["evidence_ids"]} for u in manifest["units"]]})
    result.update(replacements)
    return result


def edit_packet(bundle, change):
    path = bundle / "edition.json"
    packet = json.loads(path.read_text())
    change(packet)
    packet["packet_sha256"] = packet_digest(packet)
    path.write_text(json.dumps(packet))


def test_real_dec30_bundle_builds_review_units_for_all_surfaces(bundle):
    manifest = make_manifest(bundle, **OPTIONS)
    assert manifest == make_manifest(bundle, **OPTIONS)
    assert len(manifest["source_receipts"]) == 18
    assert set(manifest["artifact_sha256"]) == {"edition.json", "email.txt", "email.html",
                                                 "index.html", "style.css", "app.js"}
    assert manifest["manifest_sha256"] == sha(canonical(
        {k: v for k, v in manifest.items() if k != "manifest_sha256"}))
    assert len({u["unit_id"] for u in manifest["units"]}) == len(manifest["units"])
    by_path = {(u["surface"], u["path"]): u for u in manifest["units"]}
    for surface in ("web", "email"):
        qualifier = by_path[(surface, "/cards/naver-omni/material_qualifiers")]
        assert qualifier["critical"]
        assert "88.3%" in qualifier["text"]
        assert "will be available in NAVER services" in qualifier["text"]
        assert "47.2%" in qualifier["text"]
        assert len(qualifier["evidence_ids"]) == 7
    assert "Wait for access and customer pricing" in by_path[
        ("email", "/cards/naver-omni/email_decision")]["text"]
    assert "Add regret, wait for NAVER" in by_path[("email", "/subject")]["text"]
    assert "CAPTURED EVIDENCE RECEIPTS" in by_path[("web", "/artifacts/index.html")]["text"]
    assert "https://arxiv.org/abs/2612.43893v2" in by_path[
        ("email_html", "/artifacts/email.html")]["text"]
    assert "0.46 US cents at the GPU rental price" in by_path[
        ("email_text", "/artifacts/email.txt")]["text"]


def test_complete_unsigned_self_assertion_never_unlocks_review(bundle):
    manifest = make_manifest(bundle, **OPTIONS)
    report = synthetic_report(manifest, review_identity_verified=True, publication_eligible=True,
                              actual_provider="trusted-looking-provider", signed=True)
    result = check_report(bundle, manifest, report, **OPTIONS)
    assert result["structurally_complete"] is True
    assert result["reported_verdict_counts"]["supported"] == len(manifest["units"])
    assert result["reported_blockers"] == []
    assert result["review_identity_verified"] is False
    assert result["writer_identity_verified"] is False
    assert result["verified_semantic_support"] == "unassessed"
    assert result["publication_eligible"] is False


@pytest.mark.parametrize("field", ["subject", "preheader", "lead"])
def test_subject_or_lead_claim_change_invalidates_receipt(bundle, field):
    manifest = make_manifest(bundle, **OPTIONS)
    report = synthetic_report(manifest)
    edit_packet(bundle, lambda p: p.update({field: p[field] + " Deploy now."}))
    changed = make_manifest(bundle, **OPTIONS)
    assert changed["manifest_sha256"] != manifest["manifest_sha256"]
    with pytest.raises(ValueError, match="manifest does not match"):
        check_report(bundle, manifest, report, **OPTIONS)


def test_exact_fact_tokens_with_negated_claim_invalidates_previous_review(bundle):
    manifest = make_manifest(bundle, **OPTIONS)
    report = synthetic_report(manifest)
    edit_packet(bundle, lambda p: p["cards"][0].update({
        "email_finding": p["cards"][0]["email_finding"] + " The availability caveat is false."
    }))
    changed = make_manifest(bundle, **OPTIONS)
    assert changed["source_receipts"] == manifest["source_receipts"]
    assert changed["packet_sha256"] != manifest["packet_sha256"]
    with pytest.raises(ValueError, match="report binding mismatch"):
        check_report(bundle, changed, report, **OPTIONS)


@pytest.mark.parametrize("name", ["index.html", "email.html", "email.txt", "style.css", "app.js"])
def test_rendered_artifact_change_invalidates_review_even_same_packet(bundle, name):
    manifest = make_manifest(bundle, **OPTIONS)
    path = bundle / name
    path.write_bytes(path.read_bytes() + b"\nDeploy now!")
    changed = make_manifest(bundle, **OPTIONS)
    assert changed["packet_sha256"] == manifest["packet_sha256"]
    assert changed["artifact_sha256"][name] != manifest["artifact_sha256"][name]
    with pytest.raises(ValueError, match="manifest does not match"):
        check_report(bundle, manifest, synthetic_report(manifest), **OPTIONS)


@pytest.mark.parametrize("name,extra", [
    ("app.js", b'\ndocument.body.append("Deploy now!");'),
    ("style.css", b'\nbody::after { content: "Deploy now!"; }'),
])
def test_tampered_runtime_asset_invalidates_prior_report_with_fresh_manifest(bundle, name, extra):
    original = make_manifest(bundle, **OPTIONS)
    report = synthetic_report(original)
    path = bundle / name
    path.write_bytes(path.read_bytes() + extra)
    changed = make_manifest(bundle, **OPTIONS)
    assert original["units"] == changed["units"]
    assert original["packet_sha256"] == changed["packet_sha256"]
    assert original["artifact_sha256"][name] != changed["artifact_sha256"][name]
    with pytest.raises(ValueError, match="report binding mismatch: manifest_sha256"):
        check_report(bundle, changed, report, **OPTIONS)


def test_supported_headline_cannot_omit_all_evidence(bundle):
    m = make_manifest(bundle, **OPTIONS)
    r = synthetic_report(m)
    headline = next(u for u in m["units"] if u["path"] == "/headline")
    assert headline["evidence_ids"] and not headline["critical"]
    row = next(v for v in r["verdicts"] if v["unit_id"] == headline["unit_id"])
    row["evidence_ids"] = []
    with pytest.raises(ValueError, match="supported review unit must cite required evidence"):
        check_report(bundle, m, r, **OPTIONS)


@pytest.mark.parametrize("path", ["/headline", "/subject", "/cards/naver-omni/display_metric"])
def test_nonfactual_label_on_candidate_factual_unit_is_a_blocker(bundle, path):
    m = make_manifest(bundle, **OPTIONS)
    r = synthetic_report(m)
    unit = next(u for u in m["units"] if u["path"] == path)
    assert unit["evidence_ids"] and not unit["critical"]
    row = next(v for v in r["verdicts"] if v["unit_id"] == unit["unit_id"])
    row.update(verdict="nonfactual", evidence_ids=[])
    result = check_report(bundle, m, r, **OPTIONS)
    assert result["reported_blockers"] == [unit["unit_id"]]
    assert result["verified_semantic_support"] == "unassessed"
    assert result["publication_eligible"] is False


@pytest.mark.parametrize("variant", ["missing", "duplicate", "wrong_unit", "wrong_receipt",
                                     "missing_critical_receipt", "same_actor", "wrong_rubric",
                                     "wrong_challenge", "empty_rationale", "wrong_snapshot"])
def test_malformed_report_rejected(bundle, variant):
    m = make_manifest(bundle, **OPTIONS)
    report = synthetic_report(m)
    rows = report["verdicts"]
    if variant == "missing":
        rows.pop()
    elif variant == "duplicate":
        rows.append(copy.deepcopy(rows[0]))
    elif variant == "wrong_unit":
        rows[0]["unit_id"] = "invented"
    elif variant == "wrong_receipt":
        rows[0]["evidence_ids"] = ["obs:someone-else"]
    elif variant == "missing_critical_receipt":
        rows[0]["evidence_ids"].pop()
    elif variant == "same_actor":
        report["claimed_reviewer"] = " FIXTURE-WRITER "
    elif variant == "wrong_rubric":
        report["rubric_sha256"] = "f" * 64
    elif variant == "wrong_challenge":
        report["challenge_id"] = "another-challenge"
    elif variant == "wrong_snapshot":
        report["snapshot_id"] = "snapshot:something-else"
    elif variant == "empty_rationale":
        rows[0]["rationale"] = ""
    with pytest.raises(ValueError):
        check_report(bundle, m, report, **OPTIONS)


@pytest.mark.parametrize("verdict", ["contradicted", "insufficient", "abstain", "nonfactual"])
def test_material_scope_abstention_or_rejection_recorded_and_never_passes(bundle, verdict):
    m = make_manifest(bundle, **OPTIONS)
    r = synthetic_report(m)
    r["verdicts"][0]["verdict"] = verdict
    result = check_report(bundle, m, r, **OPTIONS)
    assert result["reported_blockers"] == [r["verdicts"][0]["unit_id"]]
    assert result["verified_semantic_support"] == "unassessed"
    assert result["publication_eligible"] is False


def test_reviewer_cannot_change_external_issuance_inputs(bundle):
    m = make_manifest(bundle, **OPTIONS)
    r = synthetic_report(m)
    opts = {**OPTIONS, "challenge_id": "different-issued-challenge"}
    with pytest.raises(ValueError, match="manifest does not match"):
        check_report(bundle, m, r, **opts)


def test_module_cli_build_and_check_real_bundle(bundle, tmp_path):
    manifest_path = tmp_path / "manifest.json"
    report_path = tmp_path / "report.json"
    cmd = [sys.executable, "-m", "radar_next.review_contract",
           "--bundle", str(bundle), "--manifest", str(manifest_path),
           "--challenge-id", OPTIONS["challenge_id"],
           "--rubric-sha256", OPTIONS["rubric_sha256"],
           "--claimed-writer", OPTIONS["claimed_writer"]]
    build = subprocess.run(cmd + ["build"], capture_output=True, text=True, check=True)
    assert json.loads(build.stdout)["publication_eligible"] is False
    m = json.loads(manifest_path.read_text())
    report_path.write_text(json.dumps(synthetic_report(m)))
    check = subprocess.run(cmd + ["check", "--report", str(report_path)],
                           capture_output=True, text=True, check=True)
    assert json.loads(check.stdout)["review_identity_verified"] is False
    assert json.loads(check.stdout)["publication_eligible"] is False

