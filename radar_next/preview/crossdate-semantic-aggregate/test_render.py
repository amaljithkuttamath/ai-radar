import tempfile
import unittest
from pathlib import Path
import render


class Tests(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(render.render(render.read()), (render.ROOT / "section.html").read_text())

    def test_exact_and_negative_counts(self):
        x = render.read()
        b, s = (x["arms"][k] for k in ("X", "Y"))
        self.assertEqual([b["all"]["strict_joint"], s["all"]["strict_joint"]], [24, 24])
        self.assertEqual([b["proof_eligible"]["target_joint"], s["proof_eligible"]["target_joint"]], [14, 16])
        self.assertEqual(
            [
                b["scope_only"]["local_empty_abstention_joint"],
                s["scope_only"]["local_empty_abstention_joint"],
            ],
            [8, 8],
        )
        self.assertEqual(x["scope_boundary_pairs"]["losses"], 1)
        self.assertEqual(s["all"]["unavailable"], 8)
        self.assertIn("22.68%", render.render(x))

    def test_no_raw(self):
        for text in ((render.ROOT / "aggregate.json").read_text(), render.render(render.read())):
            for marker in (
                "http://",
                "https://",
                "/tmp/",
                "arxiv:",
                "item_id",
                "observation_id",
                "query_sha256",
                "span_ids",
                "rationale",
            ):
                self.assertNotIn(marker, text)

    def test_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "aggregate.json"
            p.write_bytes((render.ROOT / "aggregate.json").read_bytes() + b" ")
            with self.assertRaises(ValueError):
                render.read(p)


if __name__ == "__main__":
    unittest.main()
