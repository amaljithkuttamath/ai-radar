import tempfile
import unittest
from pathlib import Path
import render


class Tests(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(render.render(render.read()), (render.ROOT / "section.html").read_text())

    def test_counts(self):
        x = render.read()
        b, s = (x["arms"][k] for k in ("X", "Y"))
        self.assertEqual([b["all"]["strict_joint"], s["all"]["strict_joint"]], [24, 24])
        self.assertEqual([b["proof_eligible"]["target_joint"], s["proof_eligible"]["target_joint"]], [14, 15])
        self.assertEqual(x["target_pairs"]["queries"], {"win": 2, "loss": 1, "tie": 21})
        self.assertEqual(s["all"]["unavailable"], 1)
        self.assertIn("24.26%", render.render(x))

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
