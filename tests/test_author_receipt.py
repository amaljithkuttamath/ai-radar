"""The independent reviewer must be tied to the actual, hash-verified edition."""

import hashlib
import json

import pytest

import llm
from distill import synthesize
from grader import author, run_judged


DIGEST = b"# AI Radar --- 2026-12-31\n\nA real edition.\n"


def write_receipt(root, **extra):
    reports = root / "reports"
    reports.mkdir(exist_ok=True)
    (reports / "latest.md").write_bytes(DIGEST)
    (reports / "2026-12-31-digest.md").write_bytes(DIGEST)
    (root / "data").mkdir(exist_ok=True)
    receipt = {
        "report": "reports/2026-12-31-digest.md",
        "sha256": hashlib.sha256(DIGEST).hexdigest(),
        **extra,
    }
    (root / "data/publication.json").write_text(json.dumps(receipt))
    return receipt


def test_verifies_provider_reported_model(tmp_path):
    write_receipt(tmp_path, synthesis_kind="model", synthesis_model="nvidia/real-model")
    assert author.author_for_publication(tmp_path) == "nvidia/real-model"
    # Irrelevant current synthesis config cannot replace the actual author.
    assert (
        author.author_for_publication(tmp_path, legacy_model="openai/other", legacy_sha="wrong")
        == "nvidia/real-model"
    )


def test_rejects_mismatched_latest(tmp_path):
    write_receipt(tmp_path, synthesis_kind="model", synthesis_model="nvidia/real")
    (tmp_path / "reports/latest.md").write_text("a newer publication")
    with pytest.raises(author.UnknownAuthor, match="SHA"):
        author.author_for_publication(tmp_path)


def test_unknown_author_and_legacy_hash(tmp_path):
    receipt = write_receipt(tmp_path)
    with pytest.raises(author.UnknownAuthor):
        author.author_for_publication(tmp_path)
    with pytest.raises(author.UnknownAuthor):
        author.author_for_publication(tmp_path, legacy_model="nvidia/old", legacy_sha="wrong")
    assert (
        author.author_for_publication(tmp_path, legacy_model="nvidia/old", legacy_sha=receipt["sha256"])
        == "nvidia/old"
    )
    write_receipt(tmp_path, synthesis_kind="model", synthesis_model=None)
    with pytest.raises(author.UnknownAuthor):
        author.author_for_publication(tmp_path, legacy_model="nvidia/old", legacy_sha=receipt["sha256"])


def test_deterministic_receipt_has_no_author(tmp_path):
    write_receipt(tmp_path, synthesis_kind="deterministic", synthesis_model=None)
    assert author.author_for_publication(tmp_path) is None


def test_degraded_synthesis_never_claims_a_model(monkeypatch):
    monkeypatch.setattr(synthesize, "BACKEND", "openai")
    monkeypatch.setattr(synthesize, "_LAST_AUTHOR", "nvidia/real")
    monkeypatch.setattr(synthesize, "_LAST_REQUESTED_MODEL", "nvidia/requested")
    assert synthesize.author_receipt("Degraded run — no model synthesis")["synthesis_model"] is None
    assert synthesize.author_receipt("A model digest")["synthesis_model"] == "nvidia/real"


def test_strict_free_never_uses_metered_or_unlabelled_routes(monkeypatch):
    monkeypatch.setattr(
        llm,
        "catalog",
        lambda *a, **kw: [
            {
                "id": "openai/gpt-priced",
                "pricing": {"prompt": "0", "completion": "0"},
                "context_length": 1000,
            },
            {
                "id": "meta-llama/paid:free",
                "pricing": {"prompt": "1", "completion": "0"},
                "context_length": 100,
            },
            {"id": "google/gemma:free", "pricing": {"prompt": "0", "completion": "0"}, "context_length": 100},
        ],
    )
    env = {
        "RADAR_LLM_API_KEY": "fixture",
        "RADAR_LLM_BASE_URL": "https://openrouter.ai/api/v1",
        "RADAR_SYNTHESIS_MODEL": "nvidia/actual",
        "RADAR_STRICT_FREE": "1",
    }
    assert llm.auto_candidates(llm.GRADER, env) == ["google/gemma:free"]


def test_runner_requires_key_before_grading(tmp_path, monkeypatch):
    write_receipt(tmp_path, synthesis_kind="model", synthesis_model="nvidia/actual")
    monkeypatch.setattr(run_judged, "ROOT", tmp_path)
    monkeypatch.setattr("sys.argv", ["run_judged", "--dry-run"])
    monkeypatch.setenv("RADAR_LLM_BASE_URL", "https://openrouter.ai/api/v1")
    monkeypatch.delenv("RADAR_LLM_API_KEY", raising=False)
    assert run_judged.main() == 1


def test_runner_rejects_requested_only_or_wrong_hash(tmp_path, monkeypatch):
    receipt = write_receipt(tmp_path, synthesis_kind="model", synthesis_model="nvidia/actual")
    monkeypatch.setattr(run_judged, "ROOT", tmp_path)
    monkeypatch.setattr("sys.argv", ["run_judged", "--dry-run"])
    monkeypatch.setenv("RADAR_LLM_BASE_URL", "https://openrouter.ai/api/v1")
    monkeypatch.setenv("RADAR_LLM_API_KEY", "fixture")
    ev = {
        "mode": "partial",
        "date": "2026-12-31",
        "grader_model": "google/gemma",
        "partial_judgment": {
            "digest_sha256": receipt["sha256"],
            "grader_identity": {"basis": "requested_only"},
        },
    }

    def fake_run(args):
        assert args == ["--dry-run"]
        import os

        assert os.environ["RADAR_SYNTHESIS_MODEL"] == "nvidia/actual"
        assert os.environ["RADAR_STRICT_FREE"] == "1"
        assert os.environ["RADAR_REQUIRE_REPORTED_MODEL"] == "1"
        print(json.dumps(ev))
        return 0

    monkeypatch.setattr(run_judged.cli, "run", fake_run)
    assert run_judged.main() == 1
    ev["partial_judgment"]["grader_identity"]["basis"] = "provider_response"
    ev["partial_judgment"]["digest_sha256"] = "wrong"
    assert run_judged.main() == 1
    ev["partial_judgment"]["digest_sha256"] = receipt["sha256"]
    assert run_judged.main() == 0


def test_live_catalog_glm_and_alternate_gemma_routes(monkeypatch):
    model_ids = [
        "nvidia/nemotron-3-ultra-550b-a55b:free",
        "~z-ai/glm-latest:free",
        "z-ai/glm-5.3:free",
        "google/gemma-4-26b-a4b-it:free",
        "google/gemma-4-31b-it:free",
    ]
    models = [
        {
            "id": name,
            "pricing": {"prompt": "0", "completion": "0"},
            "context_length": 100 if "gemma" in name else 1000,
        }
        for name in model_ids
    ]
    monkeypatch.setattr(llm, "catalog", lambda *a, **kw: models)
    env = {
        "RADAR_LLM_API_KEY": "fixture",
        "RADAR_LLM_BASE_URL": "https://openrouter.ai/api/v1",
        "RADAR_SYNTHESIS_MODEL": model_ids[0],
        "RADAR_STRICT_FREE": "1",
    }
    assert llm.family("z-ai/glm-5.3:free") == "zhipu"
    assert llm.auto_candidates(llm.GRADER, env) == model_ids[2:]
