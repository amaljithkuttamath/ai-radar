import copy
import json
import unittest

from gate import (
    ADVANCE,
    HOLD,
    METRICS,
    REJECT,
    canonical,
    decide,
    digest,
    execution_identity,
    journal_event,
    sha,
    verify_journal,
)


def fixture():
    a = {"input": b"fictional shared evaluation inputs"}
    p = {
        "baseline_commit": "a" * 40,
        "candidate_commit": "b" * 40,
        "registered_at": "2030-01-01T00:00:00Z",
        "scope": "synthetic_fixture",
        "metric_contract": METRICS,
        "pair_ids": ["p1", "p2"],
        "denominator": 2,
        "input_artifact_sha256": {"input": sha(a["input"])},
        "require_measured_cost_runtime": False,
        "pair_evidence_refs": {pid: {"input": sha(a["input"])} for pid in ("p1", "p2")},
    }

    def result(success, covered=True, severe=False):
        return {"strict_success": success, "covered": covered, "severe_error": severe}

    e = {
        "baseline_commit": p["baseline_commit"],
        "candidate_commit": p["candidate_commit"],
        "scope": p["scope"],
        "metric_contract": METRICS,
        "prereg_sha256": digest(p),
        "started_at": "2030-01-02T00:00:00Z",
        "finished_at": "2030-01-02T00:01:00Z",
        "scores_frozen_at": "2030-01-02T00:02:00Z",
        "execution_times": {
            arm: {
                "started_at": "2030-01-02T00:00:00Z",
                "finished_at": "2030-01-02T00:01:00Z",
            }
            for arm in ("baseline", "candidate")
        },
        "baseline_input_sha256": p["input_artifact_sha256"],
        "candidate_input_sha256": p["input_artifact_sha256"],
        "denominator": 2,
        "rows": [
            {"pair_id": "p1", "baseline": result(False), "candidate": result(True)},
            {"pair_id": "p2", "baseline": result(True), "candidate": result(True)},
        ],
    }
    rebind(p, e, a)
    r = {
        "evaluation_sha256": digest(e),
        "reviewed_at": "2030-01-02T00:03:00Z",
        "baseline_commit": p["baseline_commit"],
        "candidate_commit": p["candidate_commit"],
        "reviewer_id": "fictional-reviewer",
        "family_relation": "same_family",
        "verdict": "supports_progression",
    }
    return p, e, a, r


def rebind(p, e, a):
    e["prereg_sha256"] = digest(p)
    for row in e["rows"]:
        pid = row["pair_id"]
        row["evidence_refs"] = p["pair_evidence_refs"].get(pid, {})
        row["answer_sha256"] = {
            arm: sha((arm + " synthetic answer " + pid).encode())
            for arm in ("baseline", "candidate")
        }
    for arm in ("baseline", "candidate"):
        a[arm + "_output"] = canonical(
            {
                "commit": e[arm + "_commit"],
                "input_artifact_sha256": e[arm + "_input_sha256"],
                "pair_ids": [r["pair_id"] for r in e["rows"]],
                "execution_times": e["execution_times"][arm],
                "answers": [
                    {
                        "pair_id": r["pair_id"],
                        "answer_text": arm + " synthetic answer " + r["pair_id"],
                        "answer_sha256": r["answer_sha256"][arm],
                        "evidence_refs": r["evidence_refs"],
                    }
                    for r in e["rows"]
                ],
            }
        )
    rebind_scores(e, a)


def rebind_scores(e, a):
    outputs = {k: sha(a[k]) for k in ("baseline_output", "candidate_output")}
    a["paired_scores"] = canonical(
        {"rows": e["rows"], "output_artifact_sha256": outputs}
    )
    e["output_artifact_sha256"] = dict(outputs, paired_scores=sha(a["paired_scores"]))


def resources(p, e, a):
    e["measured_resources"] = {}
    for arm, cost in (("baseline", 1), ("candidate", 2)):
        name = arm + "_resource"
        a[name] = canonical(
            {
                "arm": arm,
                "commit": p[arm + "_commit"],
                "elapsed_ms": 5,
                "cost_microusd": cost,
                "execution_identity": execution_identity(e),
                "input_artifact_sha256": p["input_artifact_sha256"],
                "output_artifact_sha256": e["output_artifact_sha256"][arm + "_output"],
                "execution_times": e["execution_times"][arm],
            }
        )
        e["measured_resources"][arm] = {
            "receipt_artifact": name,
            "receipt_sha256": sha(a[name]),
            "elapsed_ms": 5,
            "cost_microusd": cost,
        }


class GateTest(unittest.TestCase):
    def test_local_shape_but_no_auth(self):
        p, e, a, r = fixture()
        d = decide(p, e, a, r)
        self.assertEqual(d["status"], HOLD)
        self.assertEqual(d["local_metric_disposition"], ADVANCE)
        self.assertEqual(
            d["metric_counts"]["strict_success"], {"baseline": 1, "candidate": 2}
        )
        self.assertFalse(d["publication_eligible"])

    def test_coherent_wrong_candidate(self):
        p, e, a, r = fixture()
        e["candidate_commit"] = "c" * 40
        rebind(p, e, a)
        self.assertEqual(decide(p, e, a, r)["status"], HOLD)
        self.assertIsNone(decide(p, e, a, r)["metric_counts"])

    def test_order_and_denominator_and_ids_fail(self):
        for k, v in (("started_at", "2029-01-01T00:00:00Z"), ("denominator", 3)):
            p, e, a, r = fixture()
            e[k] = v
            rebind(p, e, a)
            self.assertIsNone(decide(p, e, a, r)["metric_counts"])
        p, e, a, r = fixture()
        e["rows"][1]["pair_id"] = "substitute"
        rebind(p, e, a)
        self.assertIsNone(decide(p, e, a, r)["metric_counts"])

    def test_input_drift(self):
        p, e, a, r = fixture()
        e["candidate_input_sha256"] = {"input": "0" * 64}
        rebind(p, e, a)
        self.assertIsNone(decide(p, e, a, r)["metric_counts"])

    def test_metric_direction_swap(self):
        p, e, a, r = fixture()
        e["metric_contract"] = copy.deepcopy(METRICS)
        e["metric_contract"]["strict_success"]["direction"] = "lower"
        rebind(p, e, a)
        self.assertIsNone(decide(p, e, a, r)["metric_counts"])

    def test_missing_artifact(self):
        p, e, a, r = fixture()
        del a["paired_scores"]
        self.assertIsNone(decide(p, e, a, r)["metric_counts"])

    def test_harm_not_offset_by_gain(self):
        p, e, a, r = fixture()
        e["rows"][1]["candidate"] = {
            "strict_success": False,
            "covered": True,
            "severe_error": True,
        }
        rebind(p, e, a)
        self.assertEqual(decide(p, e, a, r)["status"], REJECT)

    def test_lost_coverage(self):
        p, e, a, r = fixture()
        e["rows"][1]["candidate"] = {
            "strict_success": False,
            "covered": False,
            "severe_error": False,
        }
        rebind(p, e, a)
        self.assertEqual(decide(p, e, a, r)["status"], REJECT)

    def test_false_auth_not_advance(self):
        p, e, a, r = fixture()
        p["scope"] = "sealed_prospective"
        e["scope"] = p["scope"]
        rebind(p, e, a)
        r.update(
            evaluation_sha256=digest(e),
            family_relation="independent_external",
            authenticated=True,
            owner_approved=True,
        )
        self.assertEqual(decide(p, e, a, r)["status"], HOLD)

    def test_review_artifact_and_temporal_mismatch(self):
        p, e, a, r = fixture()
        a["independent_review"] = canonical(dict(r, reviewer_id="other"))
        self.assertEqual(decide(p, e, a, r)["status"], HOLD)
        a["independent_review"] = canonical(r)
        d = decide(p, e, a, r)
        self.assertEqual(d["review_artifact_sha256"], sha(a["independent_review"]))
        r["reviewed_at"] = "2029-01-01T00:00:00Z"
        a["independent_review"] = canonical(r)
        self.assertEqual(decide(p, e, a, r)["status"], HOLD)

    def test_missing_required_actual_cost(self):
        p, e, a, r = fixture()
        p["require_measured_cost_runtime"] = True
        rebind(p, e, a)
        r["evaluation_sha256"] = digest(e)
        d = decide(p, e, a, r)
        self.assertEqual(d["local_metric_disposition"], HOLD)
        self.assertIn("cost/runtime not measured", d["reasons"])

    def test_cost_receipt_harm(self):
        p, e, a, r = fixture()
        resources(p, e, a)
        self.assertEqual(decide(p, e, a, r)["status"], REJECT)

    def test_malformed_resource_does_not_erase_severe_harm(self):
        p, e, a, r = fixture()
        e["rows"][1]["candidate"] = {
            "strict_success": False,
            "covered": True,
            "severe_error": True,
        }
        rebind(p, e, a)
        e["measured_resources"] = {"baseline": "malformed"}
        d = decide(p, e, a, r)
        self.assertEqual(d["status"], REJECT)
        self.assertIn("cost/runtime receipt invalid or unavailable", d["reasons"])

    def test_coherent_output_order_rehash(self):
        p, e, a, r = fixture()
        payload = json.loads(a["candidate_output"])
        payload["pair_ids"].reverse()
        payload["answers"].reverse()
        a["candidate_output"] = canonical(payload)
        rebind_scores(e, a)
        self.assertIsNone(decide(p, e, a, r)["metric_counts"])

    def test_duplicate_json_keys_even_rehashed(self):
        p, e, a, r = fixture()
        a["candidate_output"] = (
            a["candidate_output"][:-1]
            + b',"commit":"'
            + p["candidate_commit"].encode()
            + b'"}'
        )
        rebind_scores(e, a)
        self.assertIsNone(decide(p, e, a, r)["metric_counts"])

    def test_denominator_bool_or_float(self):
        for value in (True, 2.0):
            p, e, a, r = fixture()
            p["denominator"] = e["denominator"] = value
            rebind(p, e, a)
            self.assertIsNone(decide(p, e, a, r)["metric_counts"])

    def test_coherent_changed_answer_rehash_stale_score(self):
        p, e, a, r = fixture()
        payload = json.loads(a["candidate_output"])
        payload["answers"][0]["answer_text"] = "changed output"
        payload["answers"][0]["answer_sha256"] = sha(b"changed output")
        a["candidate_output"] = canonical(payload)
        rebind_scores(e, a)
        self.assertIsNone(decide(p, e, a, r)["metric_counts"])

    def test_coherent_score_evidence_ref_drift(self):
        p, e, a, r = fixture()
        e["rows"][0]["evidence_refs"] = {"input": "0" * 64}
        rebind_scores(e, a)
        self.assertIsNone(decide(p, e, a, r)["metric_counts"])

    def test_score_bool_numeric_alias_rejected(self):
        p, e, a, r = fixture()
        score = json.loads(a["paired_scores"])
        score["rows"][0]["candidate"]["strict_success"] = 1
        a["paired_scores"] = canonical(score)
        e["output_artifact_sha256"]["paired_scores"] = sha(a["paired_scores"])
        self.assertIsNone(decide(p, e, a, r)["metric_counts"])

    def test_unknown_evidence_reference_not_valid_even_null(self):
        p, e, a, r = fixture()
        p["pair_evidence_refs"]["p1"] = {"not_input": None}
        rebind(p, e, a)
        self.assertIsNone(decide(p, e, a, r)["metric_counts"])

    def test_stale_resource_receipt_same_commits(self):
        p, e, a, r = fixture()
        resources(p, e, a)
        e["started_at"] = "2030-01-02T00:00:01Z"
        for arm in ("baseline", "candidate"):
            e["execution_times"][arm]["started_at"] = e["started_at"]
        rebind(p, e, a)
        d = decide(p, e, a, r)
        self.assertEqual(d["status"], HOLD)
        self.assertEqual(d["local_metric_disposition"], HOLD)
        self.assertEqual(d["metric_counts"]["strict_success"]["candidate"], 2)

    def test_forged_actual_advancement_rejected(self):
        p, e, a, r = fixture()
        d = decide(p, e, a, r)
        with self.assertRaisesRegex(ValueError, "unsafe decision"):
            journal_event(None, p, e, dict(d, status=ADVANCE))
        event = journal_event(None, p, e, d)
        event["decision"] = dict(d, status=ADVANCE)
        event["event_sha256"] = digest(
            {k: v for k, v in event.items() if k != "event_sha256"}
        )
        with self.assertRaisesRegex(ValueError, "unsafe decision"):
            verify_journal([event], event["event_sha256"])

    def test_journal_rehash_and_tamper(self):
        p, e, a, r = fixture()
        d = decide(p, e, a, r)
        first = journal_event(None, p, e, d)
        second = journal_event(first["event_sha256"], p, e, d)
        self.assertEqual(
            verify_journal([first, second], second["event_sha256"])["events"], 2
        )
        second["decision"] = dict(d, authorization_verified=True)
        second["event_sha256"] = digest(
            {k: v for k, v in second.items() if k != "event_sha256"}
        )
        with self.assertRaisesRegex(ValueError, "unsafe decision"):
            verify_journal([first, second], second["event_sha256"])


if __name__ == "__main__":
    unittest.main()
