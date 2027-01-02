"""Offline candidate progression checks; never publish/merge/authenticate."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime

HASH = re.compile(r"[a-f0-9]{64}")
COMMIT = re.compile(r"[a-f0-9]{40}")
UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
ADVANCE = "ADVANCE_TO_HUMAN_REVIEW"
HOLD = "HOLD_ON_MISSING_OR_UNAUTH"
REJECT = "REJECT_ON_HARM"
METRICS = {
    "strict_success": {
        "direction": "higher",
        "denominator": "preregistered_paired_cases",
    },
    "covered": {"direction": "higher", "denominator": "preregistered_paired_cases"},
    "severe_error": {"direction": "lower", "denominator": "preregistered_paired_cases"},
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(
        obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()


def digest(obj):
    return sha(canonical(obj))


def strict_json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result

    def invalid_constant(_):
        raise ValueError("nonfinite JSON constant")

    return json.loads(data, object_pairs_hook=pairs, parse_constant=invalid_constant)


def execution_identity(evaluation):
    """Run binding excludes resource receipts to avoid circular hash dependencies."""
    return digest(
        {
            k: evaluation[k]
            for k in (
                "prereg_sha256",
                "baseline_commit",
                "candidate_commit",
                "baseline_input_sha256",
                "candidate_input_sha256",
                "output_artifact_sha256",
                "started_at",
                "finished_at",
                "scores_frozen_at",
                "execution_times",
            )
        }
    )


def require(cond, why):
    if not cond:
        raise ValueError(why)


def timestamp(s):
    require(isinstance(s, str) and UTC.fullmatch(s), "timestamp must be UTC")
    return datetime.fromisoformat(s.removesuffix("Z") + "+00:00")


def verify_hash(v, pattern=HASH):
    return isinstance(v, str) and bool(pattern.fullmatch(v))


def verify_bindings(prereg, evaluation, artifacts):
    for name in ("baseline_commit", "candidate_commit"):
        require(verify_hash(prereg.get(name), COMMIT), f"missing exact {name}")
        require(evaluation.get(name) == prereg[name], f"{name} mismatch")
    require(
        prereg["baseline_commit"] != prereg["candidate_commit"],
        "same candidate and baseline",
    )
    require(evaluation["prereg_sha256"] == digest(prereg), "prereg mismatch")
    require(
        prereg["metric_contract"] == METRICS, "metric direction or denominator changed"
    )
    require(
        evaluation["metric_contract"] == METRICS, "evaluation metric contract changed"
    )
    require(
        prereg["scope"]
        in {"sealed_prospective", "open_development", "synthetic_fixture"},
        "scope unknown",
    )
    require(evaluation["scope"] == prereg["scope"], "scope mismatch")
    prereg_time = timestamp(prereg["registered_at"])
    start = timestamp(evaluation["started_at"])
    end = timestamp(evaluation["finished_at"])
    scored = timestamp(evaluation["scores_frozen_at"])
    require(
        prereg_time < start <= end <= scored,
        "preregistration/evaluation/score ordering",
    )
    input_hashes = prereg["input_artifact_sha256"]
    require(
        isinstance(input_hashes, dict) and bool(input_hashes),
        "missing same-input artifacts",
    )
    require(
        evaluation["baseline_input_sha256"]
        == input_hashes
        == evaluation["candidate_input_sha256"],
        "same input hashes required",
    )
    output_hashes = evaluation["output_artifact_sha256"]
    require(
        set(output_hashes) == {"baseline_output", "candidate_output", "paired_scores"},
        "output artifacts missing",
    )
    require(not (set(input_hashes) & set(output_hashes)), "input-output names overlap")
    for name, h in {**input_hashes, **output_hashes}.items():
        require(
            verify_hash(h) and name in artifacts and sha(artifacts[name]) == h,
            "artifact bytes mismatch",
        )
    ids = prereg["pair_ids"]
    require(
        isinstance(ids, list)
        and ids
        and all(isinstance(v, str) and v.strip() for v in ids)
        and len(ids) == len(set(ids)),
        "preregistered paired IDs invalid",
    )
    require(
        type(prereg["denominator"]) is int
        and type(evaluation["denominator"]) is int
        and prereg["denominator"] == len(ids) == evaluation["denominator"],
        "paired denominator mismatch",
    )
    rows = evaluation["rows"]
    require([r["pair_id"] for r in rows] == ids, "paired IDs/order or count mismatch")
    refs = prereg["pair_evidence_refs"]
    require(set(refs) == set(ids), "pair evidence membership mismatch")
    for pid in ids:
        require(
            isinstance(refs[pid], dict)
            and refs[pid]
            and all(
                k in input_hashes and verify_hash(v) and input_hashes[k] == v
                for k, v in refs[pid].items()
            ),
            "pair evidence reference not bound to shared inputs",
        )
    times = evaluation["execution_times"]
    require(set(times) == {"baseline", "candidate"}, "execution times missing")
    answers = {}
    for arm in ("baseline", "candidate"):
        key = arm + "_output"
        payload = strict_json(artifacts[key])
        require(
            payload["commit"] == prereg[arm + "_commit"]
            and payload["input_artifact_sha256"] == input_hashes,
            "output commit/input receipt mismatch",
        )
        require(payload["pair_ids"] == ids, "output pair order or membership mismatch")
        require(
            payload["execution_times"] == times[arm], "output execution time mismatch"
        )
        arm_start, arm_end = (
            timestamp(times[arm]["started_at"]),
            timestamp(times[arm]["finished_at"]),
        )
        require(
            start <= arm_start <= arm_end <= end,
            "arm execution outside declared evaluation",
        )
        require(
            [r["pair_id"] for r in payload["answers"]] == ids,
            "output answer order or membership mismatch",
        )
        answers[arm] = {}
        for answer in payload["answers"]:
            require(
                isinstance(answer["answer_text"], str)
                and sha(answer["answer_text"].encode()) == answer["answer_sha256"],
                "actual answer digest mismatch",
            )
            require(
                answer["evidence_refs"] == refs[answer["pair_id"]],
                "output pair evidence mismatch",
            )
            answers[arm][answer["pair_id"]] = answer["answer_sha256"]
    score_receipt = strict_json(artifacts["paired_scores"])
    require(
        score_receipt["output_artifact_sha256"]
        == {k: output_hashes[k] for k in ("baseline_output", "candidate_output")}
        and canonical(score_receipt["rows"]) == canonical(rows),
        "paired score bytes/output binding mismatch",
    )
    for r in rows:
        require(
            r["evidence_refs"] == refs[r["pair_id"]], "score pair evidence mismatch"
        )
        require(
            r["answer_sha256"] == {arm: answers[arm][r["pair_id"]] for arm in answers},
            "score answer receipt mismatch",
        )
    for r in rows:
        for arm in ("baseline", "candidate"):
            require(set(r[arm]) == set(METRICS), "unknown/missing paired metric")
            require(
                all(type(r[arm][m]) is bool for m in METRICS),
                "paired metric must be boolean",
            )
            require(
                not r[arm]["strict_success"]
                or (r[arm]["covered"] and not r[arm]["severe_error"]),
                "strict success incompatible with missing coverage or severe error",
            )
    require(
        type(prereg["require_measured_cost_runtime"]) is bool,
        "cost/runtime rule missing",
    )
    return rows


def measured_resources(prereg, evaluation, artifacts):
    resources = evaluation.get("measured_resources")
    if resources is None:
        return None, ["cost/runtime not measured"] if prereg[
            "require_measured_cost_runtime"
        ] else []
    require(set(resources) == {"baseline", "candidate"}, "resource arm mismatch")
    for arm, r in resources.items():
        require(type(r["elapsed_ms"]) is int and r["elapsed_ms"] > 0, "invalid runtime")
        require(
            type(r["cost_microusd"]) is int and r["cost_microusd"] >= 0, "invalid cost"
        )
        require(
            r["receipt_artifact"] in artifacts
            and verify_hash(r["receipt_sha256"])
            and sha(artifacts[r["receipt_artifact"]]) == r["receipt_sha256"],
            "resource receipt missing/mismatch",
        )
        receipt = strict_json(artifacts[r["receipt_artifact"]])
        require(
            receipt
            == {
                "arm": arm,
                "commit": prereg[arm + "_commit"],
                "elapsed_ms": r["elapsed_ms"],
                "cost_microusd": r["cost_microusd"],
                "execution_identity": execution_identity(evaluation),
                "input_artifact_sha256": prereg["input_artifact_sha256"],
                "output_artifact_sha256": evaluation["output_artifact_sha256"][
                    arm + "_output"
                ],
                "execution_times": evaluation["execution_times"][arm],
            },
            "resource receipt does not bind measured values",
        )
    return resources, []


def decide(prereg, evaluation, artifacts, review):
    """Return actual safe recommendation and separate local metric disposition."""
    base = {
        "status": HOLD,
        "local_metric_disposition": HOLD,
        "publication_eligible": False,
        "automatic_merge": False,
        "authorization_verified": False,
        "metric_counts": None,
        "reasons": [],
    }
    try:
        rows = verify_bindings(prereg, evaluation, artifacts)
        counts = {
            m: {arm: sum(r[arm][m] for r in rows) for arm in ("baseline", "candidate")}
            for m in METRICS
        }
        base["metric_counts"] = counts
        base["denominator"] = len(rows)
        base["paired_deltas"] = {
            m: counts[m]["candidate"] - counts[m]["baseline"] for m in METRICS
        }
        base["paired_case_deltas"] = [
            {
                "pair_id": r["pair_id"],
                "deltas": {
                    m: int(r["candidate"][m]) - int(r["baseline"][m]) for m in METRICS
                },
            }
            for r in rows
        ]
        harms = []
        if counts["severe_error"]["candidate"] > counts["severe_error"][
            "baseline"
        ] or any(
            r["candidate"]["severe_error"] and not r["baseline"]["severe_error"]
            for r in rows
        ):
            harms.append("candidate introduced severe error on a paired case")
        if counts["covered"]["candidate"] < counts["covered"]["baseline"] or any(
            r["baseline"]["covered"] and not r["candidate"]["covered"] for r in rows
        ):
            harms.append("candidate lost previously covered paired case")
        if counts["strict_success"]["candidate"] < counts["strict_success"]["baseline"]:
            harms.append("strict success count regressed")
        # Preserve independently bound harm even if optional resource receipts
        # are malformed or absent; unavailable evidence cannot erase harm.
        try:
            resources, missing = measured_resources(prereg, evaluation, artifacts)
        except (KeyError, ValueError, TypeError, OverflowError, AttributeError):
            resources = None
            missing = ["cost/runtime receipt invalid or unavailable"]
        base["measured_resources"] = resources
        if resources and (
            resources["candidate"]["elapsed_ms"] > resources["baseline"]["elapsed_ms"]
            or resources["candidate"]["cost_microusd"]
            > resources["baseline"]["cost_microusd"]
        ):
            harms.append(
                "measured cost or runtime regressed under preregistered no-regression gate"
            )
        if harms:
            base.update(
                status=REJECT, local_metric_disposition=REJECT, reasons=harms + missing
            )
            return base
        reasons = missing[:]
        if (
            counts["strict_success"]["candidate"]
            <= counts["strict_success"]["baseline"]
        ):
            reasons.append("no strict improvement")
        if not reasons:
            base["local_metric_disposition"] = ADVANCE
        if prereg["scope"] != "sealed_prospective":
            reasons.append("open development or synthetic observations only")
        if not isinstance(review, dict):
            reasons.append("independent review missing")
        else:
            review_bytes = artifacts.get("independent_review")
            if review_bytes is None:
                reasons.append("review artifact receipt missing")
            else:
                require(strict_json(review_bytes) == review, "review artifact mismatch")
                base["review_artifact_sha256"] = sha(review_bytes)
            require(
                review.get("evaluation_sha256") == digest(evaluation),
                "review evaluation digest mismatch",
            )
            require(
                timestamp(review["reviewed_at"])
                >= timestamp(evaluation["scores_frozen_at"]),
                "review predates frozen scores",
            )
            require(
                review.get("baseline_commit") == prereg["baseline_commit"]
                and review.get("candidate_commit") == prereg["candidate_commit"],
                "review commit mismatch",
            )
            require(
                isinstance(review.get("reviewer_id"), str)
                and bool(review["reviewer_id"].strip()),
                "review actor missing",
            )
            reviewer_family = review.get("reviewer_family")
            author_families = prereg.get("author_families")
            if (
                not isinstance(author_families, list)
                or len(author_families) != 2
                or not all(isinstance(v, str) and v.strip() for v in author_families)
                or not isinstance(reviewer_family, str)
                or not reviewer_family.strip()
            ):
                reasons.append("review/author family provenance missing")
            elif reviewer_family in author_families:
                reasons.append("reviewer family overlaps author family")
            if (
                review.get("family_relation") != "independent_external"
                or review.get("verdict") != "supports_progression"
            ):
                reasons.append("same-family/unverified or nonapproving review")
            # This prototype cannot authenticate a human/provider, consent, or
            # an attestation. Never elevate a caller's boolean or digest.
        reasons.append(
            "external authorization and independent reviewer identity not authenticated"
        )
        base["reasons"] = reasons
        return base
    except (KeyError, ValueError, TypeError, OverflowError, AttributeError):
        base["reasons"] = [
            "missing, invalid or inconsistent bound evidence; fail closed"
        ]
        return base


def journal_event(previous, prereg, evaluation, decision):
    """Pure append-only candidate event, not filesystem writes or workflow actions."""
    require(previous is None or verify_hash(previous), "invalid previous digest")
    require(
        decision.get("status") in {HOLD, REJECT}
        and decision.get("authorization_verified") is False
        and decision.get("publication_eligible") is False
        and decision.get("automatic_merge") is False,
        "unsafe decision status or flags",
    )
    event = {
        "previous_sha256": previous,
        "prereg_sha256": digest(prereg),
        "evaluation_sha256": digest(evaluation),
        "decision": decision,
        "publication_eligible": False,
        "automatic_merge": False,
    }
    return dict(event, event_sha256=digest(event))


def verify_journal(events, expected_head):
    previous = None
    for event in events:
        require(event["previous_sha256"] == previous, "journal parent mismatch")
        require(
            event["publication_eligible"] is False
            and event["automatic_merge"] is False,
            "unsafe journal flag",
        )
        require(
            event["decision"]["status"] in {HOLD, REJECT}
            and event["decision"]["publication_eligible"] is False
            and event["decision"]["automatic_merge"] is False
            and event["decision"]["authorization_verified"] is False,
            "unsafe decision",
        )
        require(
            event["event_sha256"]
            == digest({k: v for k, v in event.items() if k != "event_sha256"}),
            "journal digest mismatch",
        )
        previous = event["event_sha256"]
    require(previous == expected_head, "journal head mismatch")
    return {"head": previous, "events": len(events), "authenticated": False}
