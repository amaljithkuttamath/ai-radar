import unittest
import tempfile
from pathlib import Path
import render


class Test(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(render.render(render.read()), (render.ROOT / "section.html").read_text())

    def test_counts_and_harm(self):
        x = render.read()
        g = x["groups"]
        self.assertEqual(
            (x["selected_families"], x["planned_families"], x["completed_queries"], x["planned_queries"]),
            (8, 12, 24, 36),
        )
        self.assertEqual(g["all"]["ordinal"], {"wins": 19, "losses": 1, "ties": 4})
        self.assertEqual(g["scope_only"]["methods"]["sentence_matched"]["missing"], 2)
        self.assertEqual(g["proof_eligible"]["methods"]["sentence_matched"]["complete"], 16)
        self.assertIn("22.68%", render.render(x))

    def test_privacy(self):
        for text in ((render.ROOT / "aggregate.json").read_text(), render.render(render.read())):
            for marker in (
                "http://",
                "https://",
                "/tmp/",
                "arxiv:",
                "query_sha256",
                "span_ids",
                "item_id",
                "observation_id",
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
