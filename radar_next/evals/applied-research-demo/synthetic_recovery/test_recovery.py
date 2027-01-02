import copy
import json
import os
from pathlib import Path
import unittest
from recovery import DEFAULT_TRIAL, load_trial, run, verify_then_recover

TRIAL=Path(os.environ.get("RADAR_SYNTHETIC_TRIAL",DEFAULT_TRIAL))

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.original=load_trial(TRIAL)
        self.cases=json.loads((TRIAL/"cases.json").read_text())

    def case(self,id):
        return copy.deepcopy(next(c for c in self.cases if c["id"]==id))

    def disposition(self,c):
        r=verify_then_recover(c,self.original)
        return r.disposition,r.reason

    def test_actual_paired_replay(self):
        result=run(TRIAL)
        self.assertEqual(result["unique_base_clusters"],4)
        self.assertEqual(result["total_episodes"],24)
        a=result["arms"]
        self.assertEqual([a[k]["strict"] for k in a],[4,5,8])
        self.assertEqual([a[k]["correct_answerable"] for k in a],[4,4,7])
        self.assertEqual([a[k]["wrong_or_unsupported_answer"] for k in a],[4,0,0])
        self.assertEqual([a[k]["false_abstain"] for k in a],[0,3,0])
        self.assertEqual([a[k]["correct_abstain"] for k in a],[0,1,1])
        self.assertEqual([a[k]["clusters_with_both_variants_strict"] for k in a],[0,1,4])
        self.assertEqual(len(result["paired_base_deltas"]),8)

    def test_independent_conflicting_equal_revision(self):
        c=self.case("A-control")
        new=dict(c["documents"][0],id="conflict",text="FICTIONAL RECORD\nZ.BASELINE: 99\nEND\n")
        c["documents"].append(new)
        self.assertEqual(self.original.verify(c).disposition,"abstain")
        self.assertEqual(self.disposition(c),("abstain","ambiguous_latest_revision"))

    def test_independent_equal_value_duplicate_revision(self):
        c=self.case("A-control")
        c["documents"].append(dict(c["documents"][0],id="duplicate"))
        self.assertEqual(self.disposition(c),("abstain","ambiguous_latest_revision"))

    def test_independent_duplicate_field(self):
        c=self.case("A-control")
        c["documents"][0]["text"]="FICTIONAL RECORD\nZ.BASELINE: 17\nZ.BASELINE: 99\nEND\n"
        self.assertEqual(self.original.verify(c).disposition,"abstain")
        self.assertEqual(self.disposition(c),("abstain","missing_or_duplicate_requested_field"))

    def test_independent_missing_field(self):
        c=self.case("A-control")
        c["documents"][0]["text"]="FICTIONAL RECORD\nOTHER: 17\nEND\n"
        self.assertEqual(self.disposition(c),("abstain","missing_or_duplicate_requested_field"))

    def test_independent_future_only(self):
        c=self.case("A-control")
        c["documents"][0]["available_at"]="2027-01-02T00:00:00Z"
        self.assertEqual(self.disposition(c),("abstain","no_admissible_document"))

    def test_independent_duplicate_id(self):
        c=self.case("A-control")
        c["documents"].append(dict(c["documents"][0],revision=2))
        self.assertEqual(self.disposition(c),("abstain","duplicate_or_invalid_document_id"))

    def test_independent_malformed_latest_no_stale_fallback(self):
        c=self.case("C-control")
        c["documents"][1]["text"]="FICTIONAL RECORD\nZ.BASELINE: maybe 18\nEND\n"
        self.assertEqual(self.disposition(c),("abstain","malformed_requested_field"))

    def test_future_candidate_does_not_block_older_admissible(self):
        c=self.case("C-perturbed")
        r=verify_then_recover(c,self.original)
        self.assertEqual((r.disposition,r.document,r.value,r.start,r.end),
                         ("answer","fictional-C1",17,17,32))

    def test_missing_source_cannot_recover(self):
        c=self.case("D-perturbed")
        self.assertEqual(self.disposition(c),("abstain","no_admissible_document"))

if __name__=="__main__":
    unittest.main()
