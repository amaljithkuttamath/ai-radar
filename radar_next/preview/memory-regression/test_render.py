import unittest
import tempfile
from pathlib import Path
import render


class Tests(unittest.TestCase):
    def test_determinism(self):
        self.assertEqual(render.render(render.read()), (render.ROOT / "section.html").read_text())

    def test_metrics(self):
        x = render.read()
        self.assertEqual([x["arms"][k]["both_correct"] for k in ("A1", "A2", "B")], [15, 15, 12])
        self.assertEqual(x["arms"]["B"]["false_support"], 3)
        self.assertEqual(x["pairs"]["A1_A2"]["decision_disagreements"], 0)
        self.assertIn("24.78%", render.render(x))
        self.assertIn("20 percentage points", render.render(x))

    def test_conservative_identity(self):
        x = render.read()
        c = x["conservative_followup"]
        self.assertEqual(
            (c["nonempty_notes_preserved"], c["record_count"], c["characters_saved"], c["records_changed"]),
            (47, 47, 0, 0),
        )
        self.assertEqual(c["original_characters"], c["projected_characters"])
        self.assertFalse(c["semantic_rerun"])
        self.assertIn("three false SUPPORT decisions", render.render(x))
        self.assertIn("zero characters saved", render.render(x))

    def test_privacy(self):
        for raw in (render.render(render.read()), (render.ROOT / "aggregate.json").read_text()):
            for forbidden in (
                "/tmp/",
                "http://",
                "https://",
                "task_id",
                "record_id",
                "rationale",
                "record_sha256",
            ):
                self.assertNotIn(forbidden, raw)

    def test_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "aggregate.json"
            p.write_bytes((render.ROOT / "aggregate.json").read_bytes() + b" ")
            with self.assertRaises(ValueError):
                render.read(p)

    def test_standalone(self):
        self.assertIn(render.render(render.read()), (render.ROOT / "index.html").read_text())


if __name__ == "__main__":
    unittest.main()
