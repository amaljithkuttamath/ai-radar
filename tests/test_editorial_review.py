"""Evidence scope and actual earlier-edition comparator for independent editorial review."""

import hashlib
import json
from datetime import datetime, timezone

import pytest

from grader import artifacts, cli, judge


DIGEST = "# AI Radar — 2026-12-31\n\nResearchers introduce a clinical AI benchmark."
PREVIOUS = "# AI Radar — 2026-12-30\n\nYesterday's research."
PROFILE = "topics: [clinical AI]"
QUOTE = "Researchers introduce a clinical AI benchmark."


def verdict(profile=PROFILE):
    dims = judge.EDITORIAL_DIMS if profile else ("A1", "A2", "A4")
    return {d: {"score": 3, "why": "Concrete research item is presented.", "evidence": QUOTE} for d in dims}


def test_previous_latest_does_not_compare_against_itself(tmp_path):
    (tmp_path / "latest.md").write_text(DIGEST)
    (tmp_path / "2026-12-31-digest.md").write_text(DIGEST)
    (tmp_path / "2026-12-30-digest.md").write_text(PREVIOUS)
    (tmp_path / "2027-01-01-digest.md").write_text("# AI Radar — 2027-01-01\n\nFuture.")
    assert cli.previous_digest(tmp_path, tmp_path / "latest.md") == PREVIOUS


def test_previous_missing_or_invalid_is_unknown(tmp_path):
    current = tmp_path / "latest.md"
    current.write_text(DIGEST)
    (tmp_path / "2026-12-31-digest.md").write_text(DIGEST)
    (tmp_path / "2026-12-30-digest.md").write_text("malformed")
    assert cli.previous_digest(tmp_path, current) is None


def test_editorial_prompt_explicitly_scopes_untrusted_inputs():
    system, body = judge.editorial_prompt(DIGEST, "rubric", 2, [], PREVIOUS, PROFILE)
    assert "UNTRUSTED DATA" in system
    assert "Do NOT score A5 or X1-X5" in system
    parsed = json.loads(body)
    assert parsed["previous_digest"] == PREVIOUS
    assert parsed["current_profile"] == PROFILE
    assert parsed["current_digest"] == DIGEST


def test_editorial_verdict_requires_literal_receipts_and_omits_unknowns():
    reviewed = judge.parse_editorial_verdict(json.dumps(verdict()), DIGEST, profile=PROFILE)
    assert set(reviewed) == set(judge.EDITORIAL_DIMS)
    assert judge.parse_editorial_verdict(json.dumps(verdict(None)), DIGEST, profile=None)
    for unexpected in ("A5", "X4", "missed_stories"):
        with pytest.raises(judge.JudgeError, match="exactly"):
            judge.parse_editorial_verdict(json.dumps({**verdict(), unexpected: []}), DIGEST, profile=PROFILE)


@pytest.mark.parametrize("score", [True, 3.1, "3", 6])
def test_editorial_rejects_noninteger_scores(score):
    v = verdict()
    v["A1"]["score"] = score
    with pytest.raises(judge.JudgeError, match="integer"):
        judge.parse_editorial_verdict(json.dumps(v), DIGEST, profile=PROFILE)


def test_editorial_rejects_invented_quote():
    v = verdict()
    v["A1"]["evidence"] = "An imaginary model release."
    with pytest.raises(judge.JudgeError, match="verbatim"):
        judge.parse_editorial_verdict(json.dumps(v), DIGEST, profile=PROFILE)


def _partial():
    return artifacts.assemble_partial(
        date="2026-12-31",
        grader_model="openai/test",
        digest_commit_time=datetime(2026, 12, 31, 18, tzinfo=timezone.utc),
        age_h=2,
        verdict=verdict(),
        receipt=judge.editorial_receipt(DIGEST, PREVIOUS, PROFILE),
        a2_ceiling=2,
        broken=[{"url": "https://example.com", "status": 404}],
        tier0={"module_hash": "abcdef", "failed": []},
        unassessed=judge.UNASSESSED,
    )


def test_partial_eval_remains_out_of_full_trend_and_preserves_receipts():
    ev = _partial()
    artifacts.validate(ev)
    assert ev["mode"] == "partial"
    assert not artifacts.is_judged(ev)
    assert artifacts.review_rank(ev) == 1
    assert not any(k in ev for k in ("quality", "experience", "overall"))
    assert ev["partial_judgment"]["scores"]["A2"]["score"] == 2
    assert ev["partial_judgment"]["digest_sha256"] == hashlib.sha256(DIGEST.encode()).hexdigest()
    assert "editorial-only" in artifacts.render_readme([ev])
    assert ev["missed_stories"] == []


def test_partial_cannot_be_overwritten_by_tier0(tmp_path):
    ev = _partial()
    artifacts.write_eval(ev, tmp_path)
    fallback = {**ev, "mode": "deterministic", "grader_model": ""}
    del fallback["partial_judgment"]
    with pytest.raises(artifacts.Downgrade):
        artifacts.write_eval(fallback, tmp_path)


def test_legacy_verdict_rejects_score_coercion():
    for score in (True, "3", 3.9):
        v = {d: {"score": score, "why": "No fabricated or coerced scores."} for d in judge.JUDGED_DIMS}
        with pytest.raises(judge.JudgeError, match="integer"):
            judge.parse_verdict(json.dumps(v))


def test_editorial_refuses_actual_model_from_synthesis_family(monkeypatch):
    monkeypatch.setattr(judge, "candidate_models", lambda env: ["openai/test"])
    monkeypatch.setattr(judge.llm, "chat", lambda *args: json.dumps(verdict()))
    monkeypatch.setattr(judge.llm, "last_response_model", lambda: "nvidia/actual-synth", raising=False)
    env = {"RADAR_SYNTHESIS_MODEL": "nvidia/synth"}
    with pytest.raises(judge.SeparationViolation):
        judge.judge(DIGEST, "rubric", 2, [], PREVIOUS, env, editorial=True, profile=PROFILE)


def test_editorial_records_requested_only_if_no_actual_response(monkeypatch):
    monkeypatch.setattr(judge, "candidate_models", lambda env: ["openai/test"])
    monkeypatch.setattr(judge.llm, "chat", lambda *args: json.dumps(verdict()))
    monkeypatch.setattr(judge.llm, "last_response_model", lambda: None, raising=False)
    _, model = judge.judge(
        DIGEST,
        "rubric",
        2,
        [],
        PREVIOUS,
        {"RADAR_SYNTHESIS_MODEL": "nvidia/synth"},
        editorial=True,
        profile=PROFILE,
    )
    assert model == "openai/test"
    assert judge.last_model_identity() == {
        "requested": "openai/test",
        "provider_reported": None,
        "basis": "requested_only",
    }


def test_partial_low_score_produces_manual_feedback_not_auto_issue(tmp_path):
    ev = _partial()
    lines = artifacts.backlog_items(ev, ev["date"])
    assert len(lines) == 1
    assert "[manual]" in lines[0] and "A2 (2/5)" in lines[0]
    assert "reserved corpus" in lines[0]
    assert artifacts.should_file_issue(ev, []) is None
    p = tmp_path / "backlog.md"
    p.write_text("# Backlog\n\n## Open — pipeline (ai-radar)\n")
    assert artifacts.append_backlog(lines, p)
    assert not artifacts.append_backlog(lines, p)
