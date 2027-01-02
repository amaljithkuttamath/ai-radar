import unittest
from prioritize import classify, report


class LaneTests(unittest.TestCase):
    def lane(self, **kwargs):
        return dict(collector="arxiv", lane="cs.TEST", status="ok", eligible_items_reported=120, **kwargs)

    def test_failure_empty_positive_unknown_distinct(self):
        for status, n, expected in [
            ("failed", 0, "failed_or_degraded"),
            ("ok", 0, "ok_empty"),
            ("ok", None, "unknown"),
            ("ok", True, "unknown"),
            ("unknown", 5, "unknown"),
        ]:
            r = self.lane()
            r.update(status=status, eligible_items_reported=n)
            self.assertEqual(classify(r, 120), expected)

    def test_default_cap_not_actual(self):
        self.assertEqual(classify(self.lane(), 120), "default_cap_candidate")
        r = self.lane(configured_runtime_cap=120)
        self.assertEqual(classify(r, 120), "default_cap_candidate")
        self.assertEqual(classify(r), "ok_nonempty_cap_unknown")

    def test_explicit_cap_receipt(self):
        self.assertEqual(
            classify(self.lane(configured_runtime_cap=120, runtime_cap_receipt="fixture config")),
            "known_runtime_cap_reached",
        )
        self.assertEqual(
            classify(self.lane(configured_runtime_cap=150, runtime_cap_receipt="fixture config"), 120),
            "ok_nonempty_below_runtime_cap",
        )

    def test_uncapped_and_conflicting_cap(self):
        self.assertEqual(
            classify(self.lane(runtime_uncapped=True, runtime_cap_receipt="fixture")),
            "ok_nonempty_explicit_uncapped",
        )
        self.assertEqual(
            classify(
                self.lane(runtime_uncapped=True, configured_runtime_cap=120, runtime_cap_receipt="fixture")
            ),
            "unknown",
        )

    def test_repeated_empty_not_failure_and_missing_not_empty(self):
        r = self.lane()
        r["eligible_items_reported"] = 0
        days = [{"date": f"2025-01-0{i}", "source_lane_census": [r] if i != 2 else []} for i in range(1, 5)]
        out = report({"days": days})
        self.assertEqual(out["lane_histories"][0]["missing_capture_dates"], ["2025-01-02"])
        self.assertEqual(out["lane_histories"][0]["states"], {"ok_empty": 3})
        self.assertEqual(out["prioritized_diagnostics"][0]["diagnostic"], "repeated_successful_empty")

    def test_no_arbitrary_lane_cap(self):
        rows = [
            dict(collector="synthetic", lane=f"lane-{i}", status="ok", eligible_items_reported=1)
            for i in range(150)
        ]
        out = report({"days": [{"date": "2025-01-01", "source_lane_census": rows}]})
        self.assertEqual(out["lane_count"], 150)
        self.assertEqual(len(out["lane_histories"]), 150)

    def test_duplicate_lane_rejected(self):
        r = self.lane()
        with self.assertRaisesRegex(ValueError, "duplicate lane"):
            report({"days": [{"date": "2025-01-01", "source_lane_census": [r, r]}]})

    def test_overlap_not_recall(self):
        out = report(
            {
                "days": [
                    {
                        "date": "2025-01-01",
                        "source_lane_census": [
                            {"collector": "arxiv", "lane": "cs.TEST", "status": "ok",
                             "eligible_items_reported": 7},
                        ],
                        "collector_counts": {"arxiv": {"status": "ok", "reported_lane_items": 7, "written": 4}},
                    }
                ]
            }
        )
        self.assertEqual(out["membership_diagnostics"]["collector_totals"]["arxiv"]["hit_minus_written"], 3)
        self.assertEqual(out["external_coverage"], "unassessed")
        self.assertIsNone(out["prioritized_diagnostics"][-1]["evidence"]["external_denominator"])


if __name__ == "__main__":
    unittest.main()
