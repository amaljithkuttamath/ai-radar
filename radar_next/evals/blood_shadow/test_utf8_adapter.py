import unittest
import traceback
from dataclasses import replace
from itertools import product
from utf8_adapter import AdapterError, MAX_U64, assess_budgets, classify_shadow, digest, map_span
from reference import classify


def mapped(text, start, end, proposed=None):
    source = text if isinstance(text, str) else text.decode("utf-8")
    excerpt = source[start:end]
    return map_span(
        text,
        start,
        end,
        digest(source.encode()),
        excerpt,
        digest(excerpt.encode()),
        proposed_byte_range=proposed,
    )


def budget(m, byte_cap=9, **kw):
    args = {
        "byte_used": 0,
        "byte_cap": byte_cap,
        "character_used": 0,
        "character_cap": 3,
        "token_used": 0,
        "token_cap": 2,
        "declared_token_count": 2,
    }
    return assess_budgets(m, **(args | kw))


class Tests(unittest.TestCase):
    def test_unicode_coordinate_example_and_budgets(self):
        m = mapped("Aé→🧪Z", 1, 4)
        self.assertEqual(m.codepoint_range, (1, 4))
        self.assertEqual(m.utf16_range_diagnostic_only, (1, 5))
        self.assertEqual(m.utf8_byte_range, (1, 10))
        self.assertEqual(m.source_bytes, 11)
        self.assertEqual(budget(m, 7)["byte_shadow_status"], 2)
        b = budget(m, 9)
        self.assertEqual(b["byte_kernel_args"], (11, 1, 10, 0, 9))
        self.assertEqual(b["byte_shadow_status"], 0)
        self.assertTrue(b["all_declared_budgets_admit"])
        self.assertFalse(b["blood_executed"])
        self.assertEqual(budget(m, 9, character_cap=2)["codepoint_budget_status"], 2)
        self.assertEqual(budget(m, 9, token_cap=1)["token_budget_status"], "budget_exceeded")
        self.assertFalse(budget(m, 9, declared_token_count=None)["all_declared_budgets_admit"])

    def test_split_boundary_and_utf16_confusion(self):
        for proposed in ((2, 10), (1, 3 + 1), (1, 9)):
            with self.assertRaisesRegex(AdapterError, "split_utf8_boundary"):
                mapped("Aé→🧪Z", 1, 4, proposed)
        # A byte-valid range from the wrong codepoint coordinates also fails.
        with self.assertRaisesRegex(AdapterError, "byte_range_not_codepoint_mapping"):
            mapped("Aé→🧪Z", 1, 4, (0, 10))
        # UTF16 end=5 happens to be within the UTF8 arrow, never a byte endpoint.
        with self.assertRaises(AdapterError):
            mapped("Aé→🧪Z", 1, 4, (1, 5))
        self.assertEqual(mapped("Aé→🧪Z", 1, 4, (1, 10)).utf8_byte_range, (1, 10))

    def test_hash_and_primitive_subclasses_refused(self):
        class ForgedHash(str):
            def __eq__(self, other):
                return True

        bogus = ForgedHash("0" * 64)
        h = digest(b"x")
        self.assertTrue(h == bogus)  # adversarial overloaded equality dispatch
        with self.assertRaisesRegex(AdapterError, "source_sha256_mismatch"):
            map_span("x", 0, 1, bogus, "x", h)
        with self.assertRaisesRegex(AdapterError, "reference_excerpt_sha256_mismatch"):
            map_span("x", 0, 1, h, "x", bogus)
        with self.assertRaisesRegex(AdapterError, "invalid_expected_excerpt"):
            map_span("x", 0, 1, h, ForgedHash("x"), h)

        class StrangeTuple(tuple):
            pass

        with self.assertRaisesRegex(AdapterError, "invalid_mapped_span_range"):
            budget(replace(mapped("x", 0, 1), utf8_byte_range=StrangeTuple((0, 1))))

    def test_public_unicode_errors_do_not_show_chained_traceback(self):
        for fn in (
            lambda: map_span(b"private\xff", 0, 1, "0" * 64, "x", "0" * 64),
            lambda: map_span("\ud800", 0, 1, "0" * 64, "x", "0" * 64),
            lambda: map_span("x", 0, 1, digest(b"x"), "\ud800", "0" * 64),
            lambda: mapped("Aé→🧪Z", 1, 4, (2, 10)),
        ):
            try:
                fn()
            except AdapterError as exc:
                self.assertTrue(exc.__suppress_context__)
                self.assertIsNone(exc.__cause__)
                formatted = "".join(traceback.format_exception_only(type(exc), exc))
                self.assertNotIn("private", formatted)
                self.assertNotIn("UnicodeDecodeError", formatted)
            else:
                self.fail("expected sanitized failure")

    def test_combining_and_zwj_not_grapheme_coordinates(self):
        m = mapped("Ae\u0301Z", 1, 3)
        self.assertEqual(m.utf8_byte_range, (1, 4))
        self.assertEqual(m.codepoint_range, (1, 3))
        combining = mapped("Ae\u0301Z", 2, 3)
        self.assertEqual(combining.utf8_byte_range, (2, 4))
        m = mapped("A👩\u200d🔬Z", 1, 4)
        self.assertEqual(m.utf8_byte_range, (1, 12))
        self.assertEqual(m.utf16_range_diagnostic_only, (1, 6))
        self.assertEqual(mapped("A👩\u200d🔬Z", 2, 3).utf8_byte_range, (5, 8))

    def test_invalid_input_surrogate_incomplete_empty_hash(self):
        h = digest(b"x")
        for src in ("\ud800", b"\xf0\x9f", b"\xc0\xaf", b"\xed\xa0\x80", 123):
            with self.assertRaises(AdapterError):
                map_span(src, 0, 1, h, "x", h)
        for start, end in ((0, 0), (2, 1), (-1, 1), (True, 1), (0, 1.0), (0, MAX_U64 + 1)):
            with self.assertRaises(AdapterError):
                map_span("x", start, end, h, "x", h)
        with self.assertRaisesRegex(AdapterError, "mapped_excerpt_mismatch"):
            map_span("x", 0, 1, h, "y", digest(b"y"))
        with self.assertRaisesRegex(AdapterError, "reference_excerpt_sha"):
            map_span("x", 0, 1, h, "x", "0" * 64)
        with self.assertRaisesRegex(AdapterError, "source_sha"):
            map_span("x", 0, 1, "0" * 64, "x", h)
        with self.assertRaises(AdapterError):
            mapped("", 0, 0)

    def test_u64_and_precedence(self):
        m = mapped("x", 0, 1)
        r = budget(
            m,
            MAX_U64,
            byte_used=MAX_U64 - 1,
            character_cap=MAX_U64,
            character_used=MAX_U64 - 1,
            token_cap=MAX_U64,
            token_used=MAX_U64 - 1,
            declared_token_count=1,
        )
        self.assertTrue(r["all_declared_budgets_admit"])
        self.assertEqual(budget(m, MAX_U64, byte_used=MAX_U64)["byte_shadow_status"], 2)
        self.assertEqual(budget(m, 0, byte_used=1)["byte_shadow_status"], 3)
        self.assertEqual(
            budget(m, 1, token_cap=0, token_used=1, declared_token_count=None)["token_budget_status"],
            "invalid_prior_budget",
        )
        for changes in (
            {"byte_used": -1},
            {"byte_cap": MAX_U64 + 1},
            {"token_cap": True},
            {"declared_token_count": 1.0},
        ):
            with self.assertRaises(AdapterError):
                budget(m, **changes)

    def test_exact_python_shadow_boundary_parity(self):
        for values in product((0, 1, MAX_U64 - 1, MAX_U64), repeat=5):
            self.assertEqual(classify_shadow(*values), classify(*values))
        for values in product(range(5), repeat=5):
            self.assertEqual(classify_shadow(*values), classify(*values))

    def test_strict_bytes_and_normalization_not_performed(self):
        x = mapped("Aé→🧪Z".encode(), 1, 4)
        self.assertEqual(x.utf8_byte_range, (1, 10))
        text = "e\u0301"
        with self.assertRaisesRegex(AdapterError, "mapped_excerpt_mismatch"):
            map_span(text, 0, 2, digest(text.encode()), "é", digest("é".encode()))
