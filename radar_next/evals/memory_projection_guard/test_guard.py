import copy
import unittest
from radar_next.evals.memory_projection_guard.memory_projection_guard import (
    MAX_DEPTH,
    MAX_INVENTORY_UTF8_BYTES,
    MAX_NODES,
    MAX_RECORDS,
    MAX_RECORD_UTF8_BYTES,
    digest,
    validate,
)

C = "2026-12-31T12:00:00Z"


def row(id="r1", note="café"):
    r = {
        "record_id": id,
        "artifact": "a",
        "environment": "e",
        "field": "approval",
        "value": "yes",
        "revision": 1,
        "observed_at": "2026-12-30T12:00:00Z",
        "source_class": "authoritative",
        "note": note,
        "extra_field": "retain me",
    }
    return {"record": r, "record_sha256": digest(r)}


def rehash(w):
    w["record_sha256"] = digest(w["record"])
    return w


class Tests(unittest.TestCase):
    def run_guard(self, s, c, cutoff=C, pin=None):
        return validate(
            s,
            c,
            source_cutoff=C,
            candidate_cutoff=cutoff,
            expected_source_inventory_sha256=pin if pin is not None else digest(s),
            expected_source_cutoff=C,
        )

    def test_exact(self):
        s = [row(), row("r2")]
        v = self.run_guard(s, copy.deepcopy(s))
        self.assertEqual(v["status"], "exact_local_structure")
        self.assertEqual(v["decision"], "not_assessed")
        self.assertFalse(v["eligible_for_automatic_action"])

    def test_note_removed_rehashed(self):
        s = [row()]
        c = copy.deepcopy(s)
        del c[0]["record"]["note"]
        rehash(c[0])
        v = self.run_guard(s, c)
        self.assertEqual(v["status"], "invalid")
        self.assertEqual(v["counts"]["notes_omitted"], 1)

    def test_note_changed_normalization(self):
        s = [row()]
        c = copy.deepcopy(s)
        c[0]["record"]["note"] = "cafe\u0301"
        rehash(c[0])
        v = self.run_guard(s, c)
        self.assertEqual(v["counts"]["notes_changed"], 1)
        self.assertIn("source_note_bytes_changed", v["violations"])

    def test_note_changed_codepoint_same_length(self):
        s = [row(note="a\nβ")]
        c = copy.deepcopy(s)
        c[0]["record"]["note"] = "a β"
        rehash(c[0])
        self.assertEqual(self.run_guard(s, c)["status"], "invalid")

    def test_missing_record(self):
        s = [row(), row("r2")]
        v = self.run_guard(s, s[:1])
        self.assertIn("source_record_id_omitted", v["violations"])
        self.assertEqual(v["counts"]["source_records_omitted"], 1)

    def test_duplicate_and_order(self):
        s = [row(), row("r2")]
        self.assertIn(
            "candidate_record_id_duplicate",
            self.run_guard(s, [s[0], s[0]])["violations"],
        )
        self.assertIn(
            "candidate_record_order_or_identity_changed",
            self.run_guard(s, s[::-1])["violations"],
        )

    def test_stale_cutoff(self):
        self.assertEqual(
            self.run_guard([row()], [row()], "2026-12-30T12:00:00Z")["status"],
            "invalid",
        )

    def test_changed_scope_revision_value_authority(self):
        for k, v in [
            ("environment", "other"),
            ("revision", 0),
            ("value", "no"),
            ("source_class", "unknown"),
            ("observed_at", "2026-12-31T12:00:00Z"),
        ]:
            with self.subTest(k=k):
                s = [row()]
                c = copy.deepcopy(s)
                c[0]["record"][k] = v
                rehash(c[0])
                self.assertIn("source_field_changed", self.run_guard(s, c)["violations"])

    def test_omitting_or_adding_unknown_field(self):
        s = [row()]
        c = copy.deepcopy(s)
        del c[0]["record"]["extra_field"]
        rehash(c[0])
        self.assertIn("source_field_omitted", self.run_guard(s, c)["violations"])
        c = copy.deepcopy(s)
        c[0]["record"]["new_key"] = "made up"
        rehash(c[0])
        self.assertIn("candidate_field_unseen", self.run_guard(s, c)["violations"])

    def test_source_bad_hash_or_missing(self):
        self.assertEqual(self.run_guard(None, [row()])["status"], "unknown")
        s = [row()]
        s[0]["record_sha256"] = "0" * 64
        self.assertEqual(self.run_guard(s, s)["status"], "unknown")

    def test_invalid_source_precedes_invalid_candidate(self):
        original = [row()]
        wrong_schema = copy.deepcopy(original)
        wrong_schema[0]["record"]["revision"] = True
        rehash(wrong_schema[0])
        wrong_hash = copy.deepcopy(original)
        wrong_hash[0]["record_sha256"] = "0" * 64
        wrong_wrapper = [{"record": original[0]["record"]}]
        duplicate_ids = [row(), row()]
        for source, reason in (
            (wrong_schema, "source_gate_schema_unknown_or_invalid"),
            (wrong_hash, "source_record_hash_mismatch"),
            (wrong_wrapper, "source_wrapper_malformed"),
            (duplicate_ids, "source_record_id_missing_or_duplicate"),
        ):
            pin = digest(source)
            for candidate, cutoff in (
                (None, C),
                (original, "2026-12-30T12:00:00Z"),
                ([object()], C),
                ([row()] * (MAX_RECORDS + 1), C),
            ):
                with self.subTest(reason=reason, cutoff=cutoff):
                    v = self.run_guard(source, candidate, cutoff, pin=pin)
                    self.assertEqual(v["status"], "unknown")
                    self.assertIn(reason, v["violations"])
                    self.assertFalse(v["eligible_for_automatic_action"])

    def test_wrong_independent_pin_precedes_candidate_errors(self):
        source = [row()]
        pinned = digest(source)
        different = [row("different")]
        for candidate, cutoff in (
            (None, C), ([object()], C), (different, "2026-12-30T12:00:00Z")
        ):
            v = self.run_guard(different, candidate, cutoff, pin=pinned)
            self.assertEqual(v["status"], "unknown")
            self.assertIn("source_inventory_digest_mismatch", v["violations"])
        v = self.run_guard(source, None, pin=pinned)
        self.assertEqual(v["status"], "invalid")
        self.assertIn("candidate_records_not_list", v["violations"])

    def test_candidate_hash_tamper(self):
        s = [row()]
        c = copy.deepcopy(s)
        c[0]["record_sha256"] = "0" * 64
        self.assertIn("candidate_record_hash_mismatch", self.run_guard(s, c)["violations"])

    def test_future_record_preservation_not_semantic_approval(self):
        s = [row()]
        s[0]["record"]["observed_at"] = "2027-01-01T12:00:00Z"
        rehash(s[0])
        v = self.run_guard(s, s)
        self.assertEqual(v["status"], "exact_local_structure")
        self.assertFalse(v["eligible_for_automatic_action"])

    def test_note_absent_source_allowed_only_exact(self):
        s = [row()]
        del s[0]["record"]["note"]
        rehash(s[0])
        self.assertTrue(self.run_guard(s, s)["structural_match"])
        c = copy.deepcopy(s)
        c[0]["record"]["note"] = "invented"
        rehash(c[0])
        self.assertEqual(self.run_guard(s, c)["status"], "invalid")

    def test_invalid_unicode(self):
        s = [row()]
        c = copy.deepcopy(s)
        c[0]["record"]["note"] = "\ud800"
        self.assertEqual(self.run_guard(s, c)["status"], "invalid")

    def test_joint_source_candidate_tamper_rehashed(self):
        s = [row()]
        pin = digest(s)
        c = copy.deepcopy(s)
        c[0]["record"]["note"] = "forged"
        rehash(c[0])
        v = self.run_guard(c, c, pin=pin)
        self.assertEqual(v["status"], "unknown")
        self.assertIn("source_inventory_digest_mismatch", v["violations"])

    def test_distinct_inventory_replay(self):
        s = [row()]
        t = [row("r2")]
        self.assertEqual(self.run_guard(t, t, pin=digest(s))["status"], "unknown")

    def test_independent_pin_missing_or_malformed(self):
        s = [row()]
        for pin in (None, "invalid", "A" * 64):
            v = validate(
                s,
                s,
                source_cutoff=C,
                candidate_cutoff=C,
                expected_source_inventory_sha256=pin,
                expected_source_cutoff=C,
            )
            self.assertEqual(v["status"], "unknown")

    def test_joint_cutoff_changed(self):
        s = [row()]
        old = "2026-12-30T12:00:00Z"
        v = validate(
            s,
            s,
            source_cutoff=old,
            candidate_cutoff=old,
            expected_source_inventory_sha256=digest(s),
            expected_source_cutoff=C,
        )
        self.assertEqual(v["status"], "unknown")

    def test_malformed_known_fields_even_if_pinned(self):
        for k, v in [
            ("artifact", None),
            ("environment", []),
            ("revision", True),
            ("revision", "1"),
            ("source_class", "fictional"),
            ("observed_at", 7),
            ("value", True),
            ("value", "pending"),
            ("field", "other"),
        ]:
            with self.subTest(k=k, v=v):
                s = [row()]
                s[0]["record"][k] = v
                rehash(s[0])
                self.assertEqual(self.run_guard(s, s)["status"], "unknown")

    def test_score_str_or_bool_not_numeric(self):
        for val in ("80", True):
            s = [row()]
            s[0]["record"].update(field="score", value=val)
            rehash(s[0])
            self.assertEqual(self.run_guard(s, s)["status"], "unknown")

    def test_unknown_fields_exact_json_not_coercion(self):
        s = [row()]
        s[0]["record"]["extra_field"] = {1: "bad key"}
        v = validate(
            s,
            s,
            source_cutoff=C,
            candidate_cutoff=C,
            expected_source_inventory_sha256="0" * 64,
            expected_source_cutoff=C,
        )
        self.assertEqual(v["status"], "unknown")

    def test_v2_normal_digest_and_output_remain_exact(self):
        # Frozen v2 output on the same fabricated one-record unit example.
        s = [row()]
        self.assertEqual(digest(s), "a082b4d7514cf7b2c90dd14a2d3787c96670a530b729ba70626b740e50768e22")
        self.assertEqual(
            self.run_guard(s, s),
            {
                "status": "exact_local_structure",
                "structural_match": True,
                "decision": "not_assessed",
                "eligible_for_automatic_action": False,
                "requires_reader_scope_review": True,
                "violations": [],
                "counts": {
                    "source_records": 1,
                    "candidate_records": 1,
                    "source_records_omitted": 0,
                    "notes_omitted": 0,
                    "notes_changed": 0,
                    "records_with_other_fields_omitted": 0,
                    "records_with_other_fields_changed": 0,
                },
            },
        )

    def test_deep_and_cyclic_python_inputs(self):
        s = [row()]
        pin = digest(s)
        deep = []
        current = deep
        for _ in range(MAX_DEPTH + 2):
            child = []
            current.append(child)
            current = child
        for v in (deep,):
            c = copy.deepcopy(s)
            c[0]["record"]["extra_field"] = v
            self.assertEqual(self.run_guard(s, c)["status"], "invalid")
            self.assertEqual(self.run_guard(c, c, pin=pin)["status"], "unknown")
        cyclic = []
        cyclic.append(cyclic)
        c = copy.deepcopy(s)
        c[0]["record"]["extra_field"] = cyclic
        self.assertEqual(self.run_guard(s, c)["status"], "invalid")
        self.assertEqual(self.run_guard(c, c, pin=pin)["status"], "unknown")

    def test_subclasses_and_arbitrary_methods_not_called(self):
        class HostileList(list):
            def __len__(self):
                raise AssertionError("method invoked")

            def __iter__(self):
                raise AssertionError("method invoked")

        class HostileStr(str):
            def replace(self, *args):
                raise AssertionError("method invoked")

            def encode(self, *args, **kwargs):
                raise AssertionError("method invoked")

        s = [row()]
        pin = digest(s)
        c = copy.deepcopy(s)
        c[0]["record"]["extra_field"] = HostileList()
        self.assertEqual(self.run_guard(s, c)["status"], "invalid")
        self.assertEqual(self.run_guard(HostileList(), c, pin=pin)["status"], "unknown")
        self.assertEqual(
            validate(
                s,
                s,
                source_cutoff=C,
                candidate_cutoff=HostileStr(C),
                expected_source_inventory_sha256=pin,
                expected_source_cutoff=C,
            )["status"],
            "invalid",
        )

    def test_resource_limits(self):
        s = [row()]
        pin = digest(s)
        for v in (
            [None] * (MAX_NODES + 1),
            "x" * (MAX_RECORD_UTF8_BYTES + 1),
            ["🦊" * 8000] * ((MAX_INVENTORY_UTF8_BYTES // 32000) + 2),
            1 << 1000,
        ):
            with self.subTest(type=type(v)):
                c = copy.deepcopy(s)
                c[0]["record"]["extra_field"] = v
                self.assertEqual(self.run_guard(s, c)["status"], "invalid")
                self.assertEqual(self.run_guard(c, c, pin=pin)["status"], "unknown")
        self.assertEqual(self.run_guard(s, s * (MAX_RECORDS + 1))["status"], "invalid")
        self.assertEqual(self.run_guard(s * (MAX_RECORDS + 1), s, pin=pin)["status"], "unknown")

    def test_record_total_byte_limit(self):
        s = [row()]
        c = copy.deepcopy(s)
        c[0]["record"]["extra_field"] = ["x" * 40000, "y" * 40000]
        rehash(c[0])
        self.assertEqual(self.run_guard(s, c)["status"], "invalid")
        self.assertEqual(self.run_guard(c, c, pin=digest(c))["status"], "unknown")

    def test_shared_noncircular_json_allowed(self):
        s = [row()]
        value = ["shared"]
        s[0]["record"]["extra_field"] = [value, value]
        rehash(s[0])
        self.assertEqual(self.run_guard(s, s)["status"], "exact_local_structure")


if __name__ == "__main__":
    unittest.main()
