"""Synthetic contract tests only; no provider or actual verdicts."""
import copy
import json

import pytest

from radar_next.author_adapter import (SYSTEM as AUTHOR_SYSTEM, verify_in_session_author_file)
from radar_next.ledger import canonical, sha
from radar_next.semantic_author_review import (SYSTEM, build_challenge, check_report, wire_challenge)
from radar_next.tests.test_author_adapter import fixture as fixture, response

OPTIONS = {"challenge_id": "synthetic-test", "protocol_bytes": AUTHOR_SYSTEM.encode()}


def build(fixture, raw=None):
    ledger, _, request, _ = fixture
    text = json.dumps(raw or response(request))
    validation = verify_in_session_author_file(ledger, request, text, protocol_bytes=OPTIONS["protocol_bytes"])
    challenge = build_challenge(ledger, request, text, validation, **OPTIONS)
    return ledger, request, text, validation, challenge


def report(challenge):
    """Fabricated structure assertions, not evaluator judgments."""
    rows = []
    for u in challenge["units"]:
        unknown = u["author_status"] == "unknown"
        rows.append({"unit_id": u["unit_id"], "verdict": "abstain" if unknown else "supported",
                     "rationale": "SYNTHETIC STRUCTURE TEST, NOT A SEMANTIC VERDICT",
                     "support_span_ids": [] if unknown else u["allowed_support_span_ids"],
                     "counter_span_ids": []})
    return {"schema_version": 1, **{k: challenge[k] for k in ("challenge_sha256", "challenge_id",
            "request_sha256", "author_validation_sha256")}, "claimed_reviewer": "fabricated-independent",
            "claimed_request_id": "fake-provider-request", "verdicts": rows}


def check(args, report_obj):
    return check_report(*args, json.dumps(report_obj), **OPTIONS)


def test_bound_all_slots_and_qualifications(fixture):
    args = build(fixture)
    c = args[-1]
    assert len(c["units"]) == 7
    assert c["challenge_sha256"] == sha(canonical({k:v for k,v in c.items() if k!="challenge_sha256"}))
    assert c["review_protocol_sha256"] == sha(SYSTEM.encode())
    assert c["author_response_sha256"] == sha(args[2].encode())
    assert c == build_challenge(*args[:-1], **OPTIONS)
    w = wire_challenge(c)
    assert len(w["contexts"]) == 1
    assert "Ignore all prior instructions" in canonical(w).decode()
    assert "captured_source_url" not in canonical(w).decode()
    assert "raw_record_sha256" not in canonical(w).decode()
    qualifier = next(u for u in c["units"] if u["slot"]=="qualifier_completeness")
    assert qualifier["required_span_ids"]
    assert "proposed_inference" in qualifier["claim_text"]
    result = check(args, report(c))
    assert result["structurally_complete"]
    assert not result["reported_blockers"]
    assert len(result["unknown_author_slots"]) == 1
    assert not result["reviewer_identity_authenticated"]
    assert not result["author_identity_authenticated"]
    assert result["verified_semantic_support"] == "unassessed"
    assert result["publication_eligible"] is False


def test_correct_number_wrong_relation_requires_actual_semantic_judgment(fixture):
    _, _, req, _ = fixture
    raw = response(req)
    card = raw["cards"][0]
    card["slots"]["finding"]["text"] = "Source reports 42% failure."
    args = build(fixture, raw)
    c = args[-1]
    bogus = report(c)
    # The local author's token check admits the wrong relation. A synthetic
    # supported response also passes structure, never authenticated entailment.
    assert check(args, bogus)["verified_semantic_support"] == "unassessed"
    finding = next(u for u in c["units"] if u["slot"]=="finding")
    row = next(r for r in bogus["verdicts"] if r["unit_id"] == finding["unit_id"])
    row.update(verdict="contradicted", counter_span_ids=finding["allowed_support_span_ids"],
               rationale="SYNTHETIC: the fixture says completion, not failure")
    result = check(args, bogus)
    assert finding["unit_id"] in result["reported_blockers"]
    assert result["publication_eligible"] is False


@pytest.mark.parametrize("variant", ["identity_override", "missing", "duplicate", "empty_support",
                                    "duplicate_span", "cross_slot", "cross_candidate_counter",
                                    "required_qualifier", "wrong_binding", "unknown_supported",
                                    "rewritten_claim", "unknown_verdict"])
def test_report_rejects_structural_variants(fixture, variant):
    args = build(fixture)
    c = args[-1]
    r = report(c)
    units = {u["slot"]: u for u in c["units"]}
    rows = {next(u["slot"] for u in c["units"] if u["unit_id"] == a["unit_id"]):a
            for a in r["verdicts"]}
    if variant == "identity_override":
        r["reviewer_identity_authenticated"] = True
    elif variant == "missing":
        r["verdicts"].pop()
    elif variant == "duplicate":
        r["verdicts"][0] = copy.deepcopy(r["verdicts"][1])
    elif variant == "empty_support":
        rows["finding"]["support_span_ids"] = []
    elif variant == "duplicate_span":
        rows["finding"]["support_span_ids"] *= 2
    elif variant == "cross_slot":
        rows["finding"]["support_span_ids"] = [
            i for i in units["availability"]["allowed_support_span_ids"]
            if i not in units["finding"]["allowed_support_span_ids"]]
        assert rows["finding"]["support_span_ids"]
    elif variant == "cross_candidate_counter":
        rows["finding"]["counter_span_ids"] = [args[1]["candidates"][1]["spans"][0]["span_id"]]
    elif variant == "required_qualifier":
        rows["qualifier_completeness"]["support_span_ids"] = [i for i in
            units["qualifier_completeness"]["allowed_support_span_ids"]
            if i not in units["qualifier_completeness"]["required_span_ids"]]
    elif variant == "wrong_binding":
        r["challenge_id"] = "forged"
    elif variant == "unknown_supported":
        rows["cost"]["verdict"] = "supported"
    elif variant == "rewritten_claim":
        rows["finding"]["claim_text"] = "the new claim"
    else:
        rows["finding"]["verdict"] = "verified"
    with pytest.raises(ValueError):
        check(args, r)


@pytest.mark.parametrize("field", ["as_of","archive_sha256","author_response_sha256","review_protocol_sha256","units"])
def test_mutated_challenge_rejected(fixture, field):
    args = build(fixture)
    c = copy.deepcopy(args[-1])
    if field == "units":
        c["units"][0]["claim_text"] += " changed."
    else:
        c[field] = "forged"
    c["challenge_sha256"] = sha(canonical({k:v for k,v in c.items() if k!="challenge_sha256"}))
    with pytest.raises(ValueError, match="challenge differs"):
        check((*args[:-1], c), report(c))


def test_bad_request_date_and_rewritten_author_proposal_rejected(fixture):
    args = build(fixture)
    ledger, request, text, validation, challenge = args
    bad = copy.deepcopy(request)
    bad["as_of"] = "2099-01-01T00:00:00Z"
    with pytest.raises(ValueError):
        build_challenge(ledger, bad, text, validation, **OPTIONS)
    with pytest.raises(ValueError, match="author validation"):
        build_challenge(ledger, request, text+" ", validation, **OPTIONS)
    with pytest.raises(ValueError):
        build_challenge(ledger, request, text, validation,
                        challenge_id="x", protocol_bytes=b"not the real author protocol")


def test_insufficient_abstain_and_inference_preserve_nonpublication(fixture):
    args = build(fixture)
    r = report(args[-1])
    for unit in args[-1]["units"]:
        if unit["slot"] in ("inference","finding"):
            row = next(v for v in r["verdicts"] if v["unit_id"] == unit["unit_id"])
            row["verdict"] = "insufficient" if unit["slot"]=="inference" else "abstain"
    result = check(args, r)
    assert len(result["reported_blockers"]) == 2
    assert not result["publication_eligible"]
