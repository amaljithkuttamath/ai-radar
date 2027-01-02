"""Authored open-development counterexamples; not additional trial episodes."""
import copy
import json
import unittest

from trial import ROOT, verify


class AmbiguityFalsificationTests(unittest.TestCase):
    def setUp(self):
        cases = json.loads((ROOT / "cases.json").read_text())
        self.control = next(c for c in cases if c["id"] == "A-control")

    def test_equal_revision_conflicting_document_fails_closed_both_orders(self):
        case = copy.deepcopy(self.control)
        other = copy.deepcopy(case["documents"][0])
        other["id"] = "fictional-A-conflict"
        other["text"] = other["text"].replace("17", "99")
        for docs in ([case["documents"][0], other], [other, case["documents"][0]]):
            case["documents"] = docs
            self.assertEqual(verify(case).reason, "ambiguous_revision")
            self.assertEqual(verify(case).disposition, "abstain")

    def test_equal_revision_duplicate_value_is_still_ambiguous(self):
        case = copy.deepcopy(self.control)
        other = copy.deepcopy(case["documents"][0])
        other["id"] = "fictional-A-copy"
        case["documents"].append(other)
        self.assertEqual(verify(case).reason, "ambiguous_revision")

    def test_contradictory_duplicate_field_fails_closed(self):
        case = copy.deepcopy(self.control)
        case["documents"][0]["text"] += "Z.BASELINE: 99\n"
        self.assertEqual(verify(case).reason, "ambiguous_field")
        self.assertEqual(verify(case).disposition, "abstain")

    def test_even_equal_repeated_field_is_ambiguous(self):
        case = copy.deepcopy(self.control)
        case["documents"][0]["text"] += "Z.BASELINE: 17\n"
        self.assertEqual(verify(case).reason, "ambiguous_field")

    def test_duplicate_source_id_fails_closed(self):
        case = copy.deepcopy(self.control)
        case["documents"].append(copy.deepcopy(case["documents"][0]))
        self.assertEqual(verify(case).reason, "ambiguous_source_id")

    def test_future_equal_revision_does_not_pollute_cutoff(self):
        case = copy.deepcopy(self.control)
        future = copy.deepcopy(case["documents"][0])
        future["id"] = "fictional-A-future"
        future["available_at"] = "2027-01-02T00:00:00Z"
        future["text"] = future["text"].replace("17", "99")
        case["documents"].append(future)
        self.assertEqual(verify(case).reason, "verified")


if __name__ == "__main__":
    unittest.main()
