import unittest
from candidate import resolve, validate_proposal, sha

A="2030-02-01T00:00:00Z"
B="2030-02-02T00:00:00Z"
C="2030-02-03T00:00:00Z"
REQ=dict(item_id="fictional-series",field="metric.delta",unit="pp",source_class="synthetic",as_of=B)

def doc(ident="a", revision=1, date=A, value="-12.50", unit="pp", source="synthetic", body=None):
    if body is None:
        body=f"Fictional 🧪 record\nmetric.delta: {value} {unit}\n"
    return dict(observation_id=ident,item_id=REQ["item_id"],field=REQ["field"],unit=unit,
                source_class=source,revision=revision,observed_at=date,body=body,body_sha256=sha(body))

class TypedCandidate(unittest.TestCase):
    def assert_abstain(self,docs,reason,req=REQ):
        result=resolve(req,docs)
        self.assertEqual(result["disposition"],"abstain")
        self.assertEqual(result["reason"],reason)
        self.assertIsNone(result["evidence"])

    def test_negative_decimal_exact_unicode_span(self):
        d=doc()
        r=resolve(REQ,[d])
        self.assertEqual(r["disposition"],"answer")
        e=r["evidence"]
        self.assertEqual(e["value"],"-12.50")
        self.assertEqual(d["body"][e["start"]:e["end"]],"metric.delta: -12.50 pp\n")
        self.assertEqual(sha(e["span"]),e["span_sha256"])
        self.assertEqual(validate_proposal(REQ,[d],e),r)

    def test_positive_decimal_and_zero(self):
        for value in ("12.50","0","-0.25","0.0"):
            self.assertEqual(resolve(REQ,[doc(value=value)])["evidence"]["value"],value)

    def test_malformed_number(self):
        for value in ("NaN","Infinity","1e3","1,000","+.5","+12.50","-.5","01.5","1.","1 2"):
            self.assert_abstain([doc(value=value)],"malformed_field_line")

    def test_latest_observation(self):
        r=resolve(REQ,[doc(),doc("b",2,B,"-13.25")])
        self.assertEqual(r["evidence"]["value"],"-13.25")
        self.assertEqual(r["evidence"]["revision"],2)

    def test_future_only_and_admissible_older(self):
        future=doc("b",2,C,"-13.25")
        self.assert_abstain([future],"no_admissible_observation")
        self.assertEqual(resolve(REQ,[doc(),future])["evidence"]["observation_id"],"a")

    def test_conflicting_duplicate_revision(self):
        self.assert_abstain([doc(),doc("b",1,B,"1.0")],"ambiguous_latest_revision")
        self.assert_abstain([doc(),doc("b",1,B)],"ambiguous_latest_revision")

    def test_duplicate_source_id(self):
        self.assert_abstain([doc(),doc("a",2,B)],"duplicate_or_invalid_observation_id")

    def test_duplicate_field_including_malformed(self):
        for line in ("metric.delta: 8 pp\n","metric.delta : 8 pp\n","metric.delta: ambiguous\n","  metric.delta: 8 pp\n"):
            self.assert_abstain([doc(body=doc()["body"]+line)],"ambiguous_field")

    def test_unicode_duplicate_name_is_not_admitted(self):
        for line in ("\u00a0metric.delta: 8 pp\n","metric.delta\u00a0: 8 pp\n",
                     "\u200bmetric.delta: 8 pp\n","metric.del\u200bta: 8 pp\n",
                     "ｍｅｔｒｉｃ．ｄｅｌｔａ： 8 pp\n","metric.delta\u202f: 8 pp\n"):
            with self.subTest(line=line):
                self.assert_abstain([doc(body=doc()["body"]+line)],"ambiguous_field")
                self.assert_abstain([doc(body=line)],"malformed_field_line")

    def test_revision_observation_time_contradiction(self):
        self.assert_abstain([doc(date=B),doc("b",2,A)],"revision_time_contradiction")
        # Equal observation time can be a simultaneous snapshot.
        self.assertEqual(resolve(REQ,[doc(date=B),doc("b",2,B)])["evidence"]["revision"],2)

    def test_incompatible_unit_and_source_no_stale_fallback(self):
        self.assert_abstain([doc(),doc("b",2,B,unit="%")],"incompatible_declared_unit")
        self.assert_abstain([doc(),doc("b",2,B,source="author_report")],"incompatible_source_class")
        self.assert_abstain([doc(body="metric.delta: -12.50 %\n")],"incompatible_literal_unit")

    def test_missing_or_malformed_latest_no_fallback(self):
        self.assert_abstain([doc(),doc("b",2,B,body="metric.other: -12.50 pp\n")],"missing_field")
        self.assert_abstain([doc(),doc("b",2,B,body="metric.delta: approximately -12 pp\n")],"malformed_field_line")

    def test_tampered_body(self):
        d=doc()
        d["body"]+="other: 1 pp\n"
        self.assert_abstain([d],"body_hash_mismatch")

    def test_tampered_proof(self):
        d=doc()
        original=resolve(REQ,[d])["evidence"]
        for k,v in (("start",0),("span_sha256","0"*64),("body_sha256","0"*64),("value","-12.5"),
                    ("source_class","official_release"),("unit","%"),("revision",True),("as_of",C)):
            with self.subTest(k=k):
                p=dict(original,**{k:v})
                self.assertEqual(validate_proposal(REQ,[d],p)["reason"],"proposal_exact_evidence_mismatch")

    def test_bad_revision_or_time(self):
        d=doc()
        d["revision"]=True
        self.assert_abstain([d],"invalid_revision")
        d=doc()
        d["observed_at"]="2030-02-01"
        self.assert_abstain([d],"invalid_input:bad_utc_timestamp")

    def test_no_semantic_inference(self):
        self.assert_abstain([doc(body="The change was negative twelve and a half percentage points.\n")],"missing_field")

if __name__=="__main__":
    unittest.main()
