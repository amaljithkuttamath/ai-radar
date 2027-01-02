import tempfile
import unittest
from pathlib import Path
import render


class Tests(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(render.render(render.read()), (render.ROOT / "section.html").read_text())

    def test_regressions_and_counts(self):
        x = render.read()
        g = x["groups"]
        self.assertEqual(g["all"]["ordinal"], {"wins": 18, "losses": 2, "ties": 4})
        self.assertEqual(g["proof_eligible"]["methods"]["sentence_matched"]["complete"], 15)
        self.assertEqual(g["proof_eligible"]["methods"]["sentence_matched"]["small_complete"], 16)
        self.assertEqual(g["scope_only"]["methods"]["sentence_matched"]["missing"], 2)
        self.assertIn("24.3%", render.render(x))

    def test_privacy(self):
        for raw in (render.render(render.read()), (render.ROOT / "aggregate.json").read_text()):
            for k in (
                "/tmp/",
                "http://",
                "https://",
                "arxiv:",
                "item_id",
                "observation_id",
                "span_ids",
                "query_sha256",
            ):
                self.assertNotIn(k, raw)

    def test_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "aggregate.json"
            p.write_bytes((render.ROOT / "aggregate.json").read_bytes() + b" ")
            with self.assertRaises(ValueError):
                render.read(p)


if __name__ == "__main__":
    unittest.main()
