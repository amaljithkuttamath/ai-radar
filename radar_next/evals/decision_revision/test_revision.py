import copy
import unittest
from replay import fixture, A, B, LATER
from revision import evaluate, human_record, digest

class Trial(unittest.TestCase):
    def setUp(self):
        self.d,self.a,self.bs=fixture()

    def evaluate(self,name):
        return evaluate(self.d,self.a,self.bs[name])

    def test_frozen_variants(self):
        expected={"threshold_crossed":"candidate_change","below_threshold_change":"unchanged",
                  "unchanged":"unchanged","missing":"unknown","wrong_unit":"unknown",
                  "wrong_source":"unknown","future":"unknown","conflict":"unknown","stale":"unknown"}
        for name,status in expected.items():
            with self.subTest(name=name):
                r=self.evaluate(name)
                self.assertEqual(r["status"],status)
                self.assertEqual(r["original_action"],"watch")
                self.assertIsNone(r["human_revision"])
                self.assertEqual(r["decision_state"],"awaiting_reader" if status=="candidate_change" else "not_revised")
        self.assertEqual(self.evaluate("below_threshold_change")["criteria"][0]["new_value"],"53")

    def test_tampered_span_or_body(self):
        for field in ("body_sha256","span_sha256"):
            b=copy.deepcopy(self.bs["threshold_crossed"])
            b["observations"][0][field]="0"*64
            self.assertEqual(evaluate(self.d,self.a,b)["status"],"unknown")

    def test_ambiguous_source_field(self):
        b=copy.deepcopy(self.bs["threshold_crossed"])
        o=b["observations"][0]
        o["body"]+="support: 20 pct\n"
        o["body_sha256"]=digest(o["body"])
        self.assertEqual(evaluate(self.d,self.a,b)["status"],"unknown")

    def test_pinned_ref_exact(self):
        self.d["criteria"][0]["pinned_ref"]["span_sha256"]="0"*64
        self.assertEqual(self.evaluate("threshold_crossed")["status"],"unknown")

    def test_wrong_operator_rejected(self):
        self.d["criteria"][0]["operator"]="pretend"
        with self.assertRaises(ValueError):
            self.evaluate("threshold_crossed")

    def test_action_requires_human(self):
        r=self.evaluate("threshold_crossed")
        keep=human_record(r,choice="keep",actor="fixture",note="Budget unknown",recorded_at=LATER)
        self.assertEqual(keep["resulting_action"],"watch")
        revise=human_record(r,choice="revise",actor="fixture",note="Run bounded test",recorded_at=LATER,revised_action="test")
        self.assertEqual(revise["resulting_action"],"test")
        self.assertEqual(r["original_action"],"watch")
        self.assertEqual(revise["receipt_sha256"],r["receipt_sha256"])
        with self.assertRaises(ValueError):
            human_record(r,choice="revise",actor="fixture",note="Run",recorded_at=LATER)
        with self.assertRaises(ValueError):
            human_record(r,choice="keep",actor="fixture",note="Run",recorded_at=A)

    def test_tampered_receipt(self):
        r=self.evaluate("threshold_crossed")
        r["original_action"]="adopt"
        with self.assertRaises(ValueError):
            human_record(r,choice="keep",actor="fixture",note="Hold",recorded_at=LATER)

    def test_snapshot_order(self):
        with self.assertRaises(ValueError):
            evaluate(self.d,self.a,self.a)

    def test_reused_observation_id_cannot_change(self):
        b=copy.deepcopy(self.bs["threshold_crossed"])
        b["observations"][0]["observation_id"]=self.a["observations"][0]["observation_id"]
        with self.assertRaisesRegex(ValueError,"reused with different immutable content"):
            evaluate(self.d,self.a,b)

    def test_reused_id_metadata_only_is_immutable(self):
        b=copy.deepcopy(self.bs["stale"])
        b["observations"][0]["observed_at"]=B
        with self.assertRaisesRegex(ValueError,"reused with different immutable content"):
            evaluate(self.d,self.a,b)

    def test_identical_recurrence_is_stale_not_rejected(self):
        self.assertEqual(self.evaluate("stale")["status"],"unknown")
        self.assertIn("no new eligible",self.evaluate("stale")["criteria"][0]["reason"])

    def test_conflicting_ids(self):
        b=copy.deepcopy(self.bs["threshold_crossed"])
        b["observations"].append(b["observations"][0])
        with self.assertRaises(ValueError):
            evaluate(self.d,self.a,b)

if __name__=="__main__":
    unittest.main()
