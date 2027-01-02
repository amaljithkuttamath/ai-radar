"""Portable Python-only tests; these do not compile or exercise Blood."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import unittest


spec = spec_from_file_location("blood_shadow_reference", Path(__file__).with_name("reference.py"))
assert spec is not None and spec.loader is not None
reference = module_from_spec(spec)
spec.loader.exec_module(reference)


class SyntheticReferenceTests(unittest.TestCase):
    def test_fixed_statuses_and_precedence(self):
        classify = reference.classify
        cases = [
            ((10, 0, 10, 0, 10), 0),
            ((10, 0, 11, 0, 10), 1),
            ((10, 1, 1, 0, 10), 1),
            ((10, 5, 4, 0, 10), 1),
            ((10, 0, 10, 1, 10), 2),
            ((10, 0, 0, 11, 10), 3),
            ((reference.MAX, 0, reference.MAX, 0, reference.MAX), 0),
            ((reference.MAX, 0, reference.MAX, 1, reference.MAX), 2),
        ]
        for args, expected in cases:
            with self.subTest(args=args):
                self.assertEqual(classify(*args), expected)

    def test_exhaustive_reference_oracle(self):
        self.assertEqual(reference.run_tests(), 60_073)

    def test_fixed_million_record_workload_checksum(self):
        self.assertEqual(reference.workload(), 2_000_476)


if __name__ == "__main__":
    unittest.main()
