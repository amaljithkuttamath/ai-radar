import copy
import json
import unittest

from trial import ROOT, run, score, verify, zero_event_upper


class TrialTests(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads((ROOT / "cases.json").read_text())
        self.gold = json.loads((ROOT / "gold.json").read_text())

    def case(self, case_id):
        return copy.deepcopy(next(c for c in self.cases if c["id"] == case_id))

    def test_four_controls_and_four_perturbations(self):
        for case in self.cases:
            with self.subTest(case=case["id"]):
                decision = verify(case)
                self.assertEqual(decision.disposition, "answer" if case["id"].endswith("control") else "abstain")
        self.assertEqual(verify(self.case("A-perturbed")).reason, "claim_span_mismatch")
        self.assertEqual(verify(self.case("B-perturbed")).reason, "not_full_field_line")
        self.assertEqual(verify(self.case("C-perturbed")).reason, "after_cutoff")
        self.assertEqual(verify(self.case("D-perturbed")).reason, "source_missing")

    def test_stale_even_when_literal_span_matches(self):
        case = self.case("C-perturbed")
        case["cutoff"] = "2027-01-01T00:00:00Z"
        doc = case["documents"][0]
        case["proposal"] = dict(document=doc["id"], value=17,
                                start=doc["text"].index("Z.BASELINE"), end=doc["text"].index("END"))
        self.assertEqual(verify(case).reason, "superseded_revision")

    def test_score_does_not_reward_false_abstain(self):
        case = self.case("A-perturbed")
        scores = score(verify(case), self.gold[case["id"]])
        self.assertTrue(scores["false_abstain"])
        self.assertFalse(scores["strict"])
        self.assertFalse(scores["wrong_or_unsupported_answer"])

    def test_negative_and_out_of_range_offsets(self):
        case = self.case("A-control")
        for offset in (-1, 999):
            case["proposal"]["start"] = offset
            self.assertEqual(verify(case).reason, "invalid_span")

    def test_paired_metrics_and_bound(self):
        result = run(self.cases, self.gold)
        self.assertEqual(result["unique_base_clusters"], 4)
        self.assertEqual(result["total_episodes"], 16)
        baseline = result["arms"]["pass_through"]
        verifier = result["arms"]["verifier"]
        self.assertEqual((baseline["strict"], verifier["strict"]), (4, 5))
        self.assertEqual((baseline["wrong_or_unsupported_answer"],
                          verifier["wrong_or_unsupported_answer"]), (4, 0))
        self.assertEqual(verifier["false_abstain"], 3)
        self.assertAlmostEqual(verifier["illustrative_zero_event_upper_95_if_iid_clusters"], .5271291955)
        self.assertAlmostEqual(zero_event_upper(40), .0721575, places=6)
        self.assertIsNone(zero_event_upper(0))
        self.assertEqual(len(result["paired_base_deltas"]), 4)

    def test_incomplete_pairs_fail_closed(self):
        cases = self.cases[:-1]
        gold = {c["id"]: self.gold[c["id"]] for c in cases}
        with self.assertRaises(ValueError):
            run(cases, gold)

    def test_missing_gold_fails_closed(self):
        with self.assertRaises(ValueError):
            run(self.cases, {})


if __name__ == "__main__":
    unittest.main()
