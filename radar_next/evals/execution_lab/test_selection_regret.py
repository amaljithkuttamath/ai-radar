import copy
import json
from pathlib import Path
import unittest

from selection_regret import calculate

HERE = Path(__file__).parent


class SelectionRegretTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((HERE / "recorded_counts.json").read_text())

    def test_result_reproduces(self):
        result = calculate(self.data)
        self.assertEqual(result, json.loads((HERE / "selection_regret_results.json").read_text()))
        self.assertFalse(result["promotion_eligible"])

    def test_original_pick_transfer_and_alternative_rules(self):
        r = calculate(self.data)["cross_suite"]["10"]
        self.assertEqual(r["original_only_pick_or_ties"], ["v1"])
        self.assertEqual(r["original_pick_regret_by_suite"]["v1"],
                         {"original": 0, "descriptive": 3, "named_formatting": 2})
        self.assertEqual(r["maximin_hits_best"], ["BM25"])
        self.assertEqual(r["minimax_regret_best"], ["v1"])
        self.assertEqual(r["min_range_best"], ["v2"])

    def test_ties_preserved(self):
        d = copy.deepcopy(self.data)
        for q in d["rows"]["original"]:
            q["BM25"] = copy.deepcopy(q["v1"])
        r = calculate(d)
        self.assertEqual(r["cross_suite"]["10"]["original_only_pick_or_ties"], ["BM25", "v1"])
        self.assertEqual(r["cross_suite"]["10"]["original_pick_regret_by_suite"]["BM25"]["descriptive"], 2)

    def test_mismatched_denominators_rejected(self):
        self.data["rows"]["original"][0]["v1"]["10"]["gold_total"] += 1
        with self.assertRaises(ValueError):
            calculate(self.data)

    def test_incomplete_suite_rejected(self):
        self.data["rows"]["descriptive"].pop()
        with self.assertRaises(ValueError):
            calculate(self.data)


if __name__ == "__main__":
    unittest.main()
