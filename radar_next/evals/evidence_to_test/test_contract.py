import copy
import unittest

import run


class ContractTest(unittest.TestCase):
    def setUp(self):
        self.contract = run.read("contract.json")
        self.fixture = run.read("cases.json")

    def test_observed_results(self):
        out = run.run(self.contract, self.fixture)
        self.assertEqual(out, run.read("result.json"))
        self.assertFalse(out["production_eligible"])
        self.assertEqual(out["actual_policy_decisions"], 36)
        hold = out["results"]["holdout"]
        self.assertEqual(hold["baseline"]["retry_confusion"], {"tp": 2, "fp": 8, "fn": 0, "tn": 2})
        self.assertEqual(hold["candidate"]["retry_confusion"], {"tp": 2, "fp": 0, "fn": 0, "tn": 10})
        self.assertEqual(hold["candidate"]["abstained_cases"], 7)

    def test_negative_controls(self):
        cases = {x["id"]: x for x in self.fixture["cases"]}
        for id in ("H03","H04","H09"):
            observed = run.evaluate([cases[id]], run.candidate)["rows"][0]
            self.assertTrue(observed["correct"])

    def test_policy_never_receives_label_or_truth(self):
        def check(view):
            self.assertEqual(set(view), {"local","status","fresh"})
            return "abstain"
        self.assertEqual(run.evaluate(self.fixture["cases"], check)["errors"], 0)

    def test_split_hash_and_budget_fail(self):
        for key, value in [("fixture_sha256", "0"*64), ("runner_sha256", "0"*64),
                           ("source_sha256", "0"*64), ("budget", {"max_policy_decisions": 1}),
                           ("split", {"train":["H01"],"holdout":["H01"]})]:
            bad = copy.deepcopy(self.contract)
            bad[key] = value
            with self.assertRaises(ValueError):
                run.run(bad, self.fixture)

    def test_error_is_not_success(self):
        def broken(view):
            raise RuntimeError("planted parser error")
        out = run.evaluate(self.fixture["cases"], broken)
        self.assertEqual(out["errors"], 18)
        self.assertEqual(out["abstained_cases"], 18)
        self.assertEqual(out["actions_correct"], 0)

    def test_failed_gate_stays_failed(self):
        strict = copy.deepcopy(self.contract)
        strict["acceptance"]["holdout"]["min_correct_actions"] = 13
        outcome = run.run(strict, self.fixture)
        self.assertEqual(outcome["status"], "failed")
        self.assertFalse(outcome["accepted_local_gate"])
        self.assertFalse(outcome["production_eligible"])


if __name__ == "__main__":
    unittest.main()
