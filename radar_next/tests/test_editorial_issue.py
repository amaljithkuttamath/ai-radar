"""Fabricated contract cases; no claim to editorial or semantic accuracy."""
import unittest
from copy import deepcopy

from radar_next.editorial_issue import assemble_issue, digest, group_events

START = "2027-01-01T18:40:36Z"
END = "2027-01-02T10:53:00Z"
FRESH = "2027-01-02T00:36:48Z"
OLD = "2026-12-31T07:26:24Z"


def event(key="a", event_time=FRESH, precision="timestamp", event_type="followup"):
    return {"event_id": key, "topic": "Agents", "title": "Synthetic event",
            "previous_state": "Previously only a proposed transition", "new_state": "A scoped transition reported",
            "consequence": "Changes one test decision", "scope": "Fabricated scoped workload",
            "limitations": "Not independently measured", "anchor_occurrence_id": key + ":anchor", "event_type": event_type,
            "event_time": event_time, "precision": precision,
            "receipts": [{"receipt_id": key + ":1", "url": "https://example.com/primary#evidence",
                          "role": "primary", "support_role": "occurrence", "occurrence_id": key + ":anchor", "time_field": event_type, "source_time": event_time,
                          "precision": precision, "observed_by": END, "observation_precision": "upper_bound",
                          "support": "Fabricated source-specific summary", "source_status": "public_source_read"}]}


def review(row, tier="major", **overrides):
    return {"event_id": row["event_id"], "event_sha256": digest(row), "reviewer": "editor-b", "tier": tier,
            "review_origin": "detached_candidate_review", "reason": "Fabricated reviewer decision", "supports_delta": True, "supports_scope": True,
            "material_consequence": True, "primary_occurrence_reviewed": True, "dedup_reviewed": True,
            **overrides}


def run(rows, tiers=None, reviews=None):
    if reviews is None:
        reviews = [review(row, tier) for row, tier in zip(group_events(rows), tiers or [])]
    return assemble_issue(window_start=START, cutoff=END, candidates=rows, reviews=reviews,
                          claimed_writer="writer-a", coverage={"status": "selective", "checked": ["Example"],
                                                              "gaps": ["Not exhaustive"]})


class EditorialIssue(unittest.TestCase):
    def test_quiet_zero_and_no_quota(self):
        result = run([])
        self.assertEqual(result["major_status"], "no_major_eligible_in_reviewed_input")
        self.assertFalse(result["publication_eligible"])
        self.assertEqual(result["semantic_support"], "unassessed")
        rows = [event(str(i)) for i in range(7)]
        self.assertEqual(len(run(rows, ["major"] * 7)["major"]), 7)

    def test_group_exact_event_and_dedup_receipt(self):
        a = event()
        b = deepcopy(a)
        b["receipts"][0]["receipt_id"] = "a:2"
        b["receipts"][0]["url"] = "https://example.org/secondary"
        r = run([a, b, a], ["major"])
        self.assertEqual(len(r["major"]), 1)
        self.assertEqual(r["major"][0]["matching_occurrence_receipt_ids"], ["a:1", "a:2"])
        self.assertEqual(r["review_authentication"], "unassessed")

    def test_same_event_conflicting_description_and_receipt(self):
        a = event()
        b = deepcopy(a)
        b["title"] = "Conflicting event"
        with self.assertRaises(ValueError):
            run([a, b])
        b = deepcopy(a)
        b["receipts"][0]["support"] = "Contradictory receipt"
        with self.assertRaises(ValueError):
            run([a, b])

    def test_stale_paper_cannot_be_today_but_worth_reading(self):
        old = event(event_time=OLD, event_type="submitted")
        for tier in ("major", "tape"):
            with self.subTest(tier=tier):
                self.assertEqual(len(run([old], [tier])["held"]), 1)
        result = run([old], ["worth_reading"])
        self.assertEqual(result["worth_reading"][0]["temporal_label"], "dated_context_not_strictly_fresh")
        self.assertFalse(result["major"])

    def test_unknown_or_day_precision_not_fresh(self):
        for value, precision in ((None, "unknown"), ("2027-01-02", "day")):
            self.assertEqual(len(run([event(event_time=value, precision=precision)], ["major"])["held"]), 1)
        self.assertEqual(len(run([event(event_time=None, precision="unknown")], ["tape"])["held"]), 1)
        tape = run([event(event_time="2027-01-02", precision="day")], ["tape"])
        self.assertFalse(tape["tape"])
        self.assertEqual(tape["dated_tape"][0]["temporal_label"], "dated_context_not_strictly_fresh")
        result = run([event(event_time="2027-01-02", precision="day")], ["worth_reading"])
        self.assertEqual(result["worth_reading"][0]["temporal_label"], "dated_context_not_strictly_fresh")
        self.assertEqual(len(run([event(event_time=None, precision="unknown")], ["worth_reading"])["held"]), 1)

    def test_update_and_observed_are_not_occurrence(self):
        for field in ("updated", "observed"):
            a = event()
            a["receipts"][0].update(time_field=field, support_role="context", occurrence_id=None)
            self.assertEqual(len(run([a], ["major"])["held"]), 1)

    def test_secondary_metadata_or_unavailable_not_eligible(self):
        for key, value in (("role", "secondary"), ("source_status", "metadata_only"),
                           ("source_status", "unavailable")):
            a = event()
            a["receipts"][0][key] = value
            self.assertEqual(len(run([a], ["major"])["held"]), 1)

    def test_review_required_exact_and_distinct(self):
        a = event()
        self.assertEqual(len(run([a], reviews=[])["held"]), 1)
        r = review(a)
        a["scope"] = "changed after review"
        with self.assertRaises(ValueError):
            run([a], reviews=[r])
        with self.assertRaises(ValueError):
            run([a], reviews=[review(a, reviewer="WRITER-A")])

    def test_review_materiality_is_not_deterministic_keywords(self):
        a = event()
        r = review(a, material_consequence=False)
        self.assertEqual(len(run([a], reviews=[r])["held"]), 1)
        result = run([a], reviews=[review(a, "tape", material_consequence=False)])
        self.assertEqual(len(result["tape"]), 1)
        for field in ("supports_delta", "supports_scope", "primary_occurrence_reviewed", "dedup_reviewed"):
            self.assertEqual(len(run([a], reviews=[review(a, **{field: False})])["held"]), 1)

    def test_timestamp_comparison_real_offsets_and_boundaries(self):
        a = event(event_time="2027-01-01T13:40:36-05:00")  # same instant as START
        self.assertFalse(run([a], ["major"])["major"])
        a = event(event_time="2027-01-01T13:40:36.000001-05:00")
        self.assertEqual(len(run([a], ["major"])["major"]), 1)
        a = event(event_time=END)
        self.assertEqual(len(run([a], ["major"])["major"]), 1)
        for bad in ("2027-01-02T10:53:00", "2027-01-02T10:53:00-00:00", "2027-01-02T10:53:00+00:60",
                    "2027-02-30T10:53:00Z"):
            with self.assertRaises(ValueError):
                run([event(event_time=bad)], ["major"])

    def test_postcutoff_and_observed_before_source_reject(self):
        a = event(event_time="2027-01-02T10:53:01Z")
        with self.assertRaises(ValueError):
            run([a], ["major"])
        a["receipts"][0]["observed_by"] = "2027-01-02T10:53:02Z"
        with self.assertRaises(ValueError):
            run([a], ["major"])

    def test_direct_source_link_and_same_state(self):
        for url in ("http://example.com/info", "https://u:p@example.com/info", "https://example.com/?token=x",
                    "javascript:evil", "https://127.0.0.1/private", "https://example.local/secret"):
            a = event()
            a["receipts"][0]["url"] = url
            with self.assertRaises(ValueError):
                run([a], ["major"])
        a = event()
        a["new_state"] = a["previous_state"]
        with self.assertRaises(ValueError):
            run([a], ["major"])

    def test_conflicting_same_occurrence_rejected_but_related_accepted(self):
        a = event()
        b = deepcopy(a)
        b["receipts"][0].update(receipt_id="a:2", source_time="2027-01-02T04:01:59Z")
        with self.assertRaisesRegex(ValueError, "conflicting occurrence"):
            run([a, b], ["major"])
        b["receipts"][0]["occurrence_id"] = "a:related"
        result = run([a, b], ["major"])
        self.assertEqual(len(result["major"]), 1)
        self.assertEqual(result["major"][0]["matching_occurrence_receipt_ids"], ["a:1"])
        self.assertEqual(len(result["major"][0]["receipts"]), 2)

    def test_equivalent_offset_and_conflicting_precision_or_type(self):
        a = event()
        b = deepcopy(a)
        b["receipts"][0].update(receipt_id="a:2", source_time="2027-01-01T19:36:48-05:00")
        self.assertEqual(len(run([a, b], ["major"])["major"]), 1)
        b["receipts"][0].update(source_time="2027-01-02", precision="day")
        with self.assertRaisesRegex(ValueError, "conflicting occurrence"):
            run([a, b], ["major"])
        b["receipts"][0].update(source_time=FRESH, precision="timestamp", time_field="merged")
        with self.assertRaisesRegex(ValueError, "conflicting occurrence"):
            run([a, b], ["major"])

    def test_related_fresh_occurrence_cannot_promote_stale_anchor(self):
        a = event(event_time=OLD)
        related = deepcopy(a["receipts"][0])
        related.update(receipt_id="a:related", occurrence_id="a:related", source_time=FRESH)
        a["receipts"].append(related)
        self.assertFalse(run([a], ["major"])["major"])
        self.assertEqual(len(run([a], ["worth_reading"])["worth_reading"]), 1)
        a["receipts"] = [related]
        self.assertFalse(run([a], ["worth_reading"])["worth_reading"])

    def test_context_role_cannot_assert_occurrence_identity(self):
        a = event()
        a["receipts"][0]["support_role"] = "context"
        with self.assertRaisesRegex(ValueError, "context receipt"):
            run([a], ["major"])
        a["receipts"][0]["occurrence_id"] = None
        self.assertFalse(run([a], ["major"])["major"])

    def test_occurrence_reuse_between_editorial_events_rejected(self):
        a, b = event("a"), event("b")
        b["receipts"][0]["occurrence_id"] = a["anchor_occurrence_id"]
        with self.assertRaisesRegex(ValueError, "occurrence reused"):
            run([a, b], ["major", "major"])

    def test_no_receipt_reuse_across_events(self):
        a, b = event("a"), event("b")
        b["receipts"] = a["receipts"]
        with self.assertRaises(ValueError):
            run([a, b])


if __name__ == "__main__":
    unittest.main()
