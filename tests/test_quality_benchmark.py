import io
import json
import urllib.error
from pathlib import Path

from grader.benchmark import claim_gate, taste_preference
from grader.judge import rate_limit_details

FIXTURE = Path(__file__).parent / "fixtures/radar-quality-2026-12-31.json"
CASE = json.loads(FIXTURE.read_text())


def gate(claims):
    return claim_gate(claims, CASE["evidence"], CASE["required_context"])


def test_original_lead_fails_despite_real_source():
    result = gate(CASE["baseline_claims"])
    assert result["verdicts"]["skycua_kind"] == "contradicted"
    assert not result["passes"]
    assert result["missing_required_context"] == ["skycua_webgames_accuracy_delta_pp"]


def test_candidate_claims_pass_frozen_open_development_case():
    result = gate(CASE["candidate_claims"])
    assert result["supported"] == result["checked"] == 5
    assert result["passes"]


def test_wrong_number_and_omitted_tradeoff_fail():
    wrong = CASE["candidate_claims"] | {"skycua_osworld_accuracy_delta_pp": "18.00"}
    assert gate(wrong)["verdicts"]["skycua_osworld_accuracy_delta_pp"] == "contradicted"
    missing = CASE["candidate_claims"].copy()
    missing.pop("skycua_webgames_accuracy_delta_pp")
    assert not gate(missing)["passes"]
    unknown = CASE["candidate_claims"] | {"skycua_all_benchmarks_improved": "true"}
    assert gate(unknown)["verdicts"]["skycua_all_benchmarks_improved"] == "insufficient"
    assert not gate(unknown)["passes"]


def test_taste_reversal_and_quality_veto():
    def compare(a, b, baseline=True, candidate=True):
        return taste_preference(a, b, baseline_passes=baseline, candidate_passes=candidate)

    assert compare("B", "A") == "candidate"
    assert compare("A", "B") == "baseline"
    assert compare("A", "A") == "inconclusive"
    assert compare("tie", "tie") == "tie"
    assert compare("B", "A", candidate=False) == "candidate_vetoed"
    assert compare("B", "A", baseline=False) == "baseline_vetoed"
    assert compare("abstain", "tie") == "inconclusive"


def test_rate_limit_diagnostics_never_include_raw_error():
    body = {
        "error": {
            "message": "secret scratch",
            "metadata": {"limit_source": "openrouter_free_tier_per_minute"},
        }
    }
    err = urllib.error.HTTPError(
        "https://openrouter.ai",
        429,
        "too many",
        {"Retry-After": "30", "X-Should-Retry": "false"},
        io.BytesIO(json.dumps(body).encode()),
    )
    assert rate_limit_details(err) == {
        "limit_source": "openrouter_free_tier_per_minute",
        "retry_after": 30,
        "should_retry": False,
    }
    bad = urllib.error.HTTPError(
        "https://openrouter.ai",
        429,
        "too many",
        {"Retry-After": "not-a-number"},
        io.BytesIO(b'{"error":{"metadata":{"limit_source":"secret scratch"}}}'),
    )
    assert rate_limit_details(bad) == {
        "limit_source": "unknown",
        "retry_after": "present",
        "should_retry": None,
    }
