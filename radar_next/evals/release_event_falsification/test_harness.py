import unittest

from harness import run


class Falsification(unittest.TestCase):
    def test_exact_frozen_report_without_integrated_code_pin(self):
        import json
        from harness import ROOT

        frozen = json.loads((ROOT / "report.json").read_text())
        replay = run()
        self.assertNotEqual(frozen.pop("input_pins"), replay.pop("input_pins"))
        self.assertEqual(frozen, replay)

    def test_predeclared_expected_shapes_and_promotion(self):
        report = run()
        self.assertEqual(report["shape_matches"], 26)
        self.assertEqual(report["naive"]["false_promotions"], 12)
        self.assertEqual(report["strict"]["false_promotions"], 0)
        self.assertEqual(report["strict"]["true_promotions"], 3)
        self.assertEqual(report["strict"]["all_abstentions"], 23)
        self.assertFalse(report["publication_eligible"])
        self.assertEqual(report["external_recall"], "unassessed")

    def test_coverage_and_ref_move(self):
        report = run()
        self.assertEqual(report["capture_receipts"]["github-malformed"]["rejected_rows"], 1)
        self.assertEqual(sum(r["retained_rows"] for r in report["capture_receipts"].values()), 25)
        self.assertTrue(report["hf_ref_comparison"]["target_changed"])
        self.assertFalse(report["hf_ref_comparison"]["release_event_inferred"])
        self.assertIsNone(report["hf_ref_comparison"]["event_date"])
        self.assertEqual(report["verified_launches"], "unassessed")


if __name__ == "__main__":
    unittest.main()
