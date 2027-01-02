import json
import unittest
from dataclasses import replace

from consumer_projection import ROOT, exact_receipt, _is_admissible_recomputed_receipt_only, iso, project, run


class Tests(unittest.TestCase):
    def test_exact_frozen_projection_without_integrated_code_pin(self):
        frozen = json.loads((ROOT / "projection-report.json").read_text())
        replay = json.loads(json.dumps(run()))
        self.assertNotEqual(frozen.pop("pins"), replay.pop("pins"))
        self.assertEqual(frozen, replay)

    def setUp(self):
        self.fixture = json.loads((ROOT / "fixture.json").read_text())
        self.start, self.end, self.obs = map(
            iso, (self.fixture["start"], self.fixture["end"], self.fixture["observed_at"])
        )

    def test_frozen_expectations(self):
        r = run()
        self.assertEqual(r["row_count"], 26)
        self.assertEqual(r["candidate_count"], 3)
        self.assertEqual(r["matched_frozen_predictions"], 26)
        self.assertEqual(r["matched_frozen_expectations"], 26)

    def test_type_only_consumer_separation(self):
        all_records = []
        for p in run()["projections"]:
            all_records.extend(p["publication_candidates"] + p["source_observations"])
        naive = [
            r
            for r in all_records
            if r.get("candidate_kind") in ("github_release_published", "vendor_release_note_published")
        ]
        self.assertEqual(len(naive), 3)
        for row in all_records:
            if row["record_type"] == "source_observation_only":
                self.assertNotIn("candidate_kind", row)
                self.assertNotIn("event_type", row)
                self.assertFalse(row["publication_candidate"])
        conflict = [r for r in all_records if r.get("reported_time_state") == "identity_conflict"]
        self.assertTrue(conflict)
        self.assertTrue(all(r["record_type"] == "source_observation_only" for r in conflict))

    def test_timestamp_reason_distinct(self):
        p = next(c for c in run()["projections"] if c["case"] == "github-malformed")
        reasons = {r["provenance"]["entry_index"]: r["time_field_state"] for r in p["source_observations"]}
        self.assertEqual(reasons[1], "publication_field_explicit_null")
        self.assertEqual(reasons[2], "publication_field_invalid")
        # Absent field, not explicit null, and no silent inference.
        case = json.loads(json.dumps(self.fixture["cases"][0]))
        del case["payload"][0]["published_at"]
        p = project(case, self.start, self.end, self.obs)
        row = next(r for r in p["source_observations"] if r["provenance"]["entry_index"] == 0)
        self.assertEqual(row["time_field_state"], "publication_field_absent")

    def test_forged_flags_and_conflicting_state_fail(self):
        case = self.fixture["cases"][0]
        _, r = exact_receipt(case, self.start, self.end, self.obs)
        event = r.events[0]
        for changes in (
            {"time_status": "identity_conflict"},
            {"primary_release_event_candidate": False},
            {"event_type": "github_draft_observed"},
            {"source_schema": "hf_sdk_gitrefs_projection_v1"},
            {"claimed_stability": None},
            {"event_date": None},
            {"event_date": "not-a-date"},
        ):
            changed = replace(event, **changes)
            self.assertFalse(_is_admissible_recomputed_receipt_only("github", changed, "reported_timestamp"))
            forged = replace(r, events=(changed, *r.events[1:]))
            with self.assertRaisesRegex(ValueError, "receipt drift"):
                project(case, self.start, self.end, self.obs, claimed_receipt=forged)


if __name__ == "__main__":
    unittest.main()
