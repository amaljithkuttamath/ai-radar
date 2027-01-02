import tempfile
import unittest
from pathlib import Path
import render


class TestRender(unittest.TestCase):
    def test_frozen_html(self):
        self.assertEqual(render.render(render.read()), (render.ROOT / "section.html").read_text())

    def test_counts(self):
        x = render.read()
        arms = list(x["arms"].values())
        self.assertEqual([a["boundary_complete"] for a in arms], [3, 16, 18])
        self.assertEqual([a["strict_joint"] for a in arms], [17, 16, 18])
        self.assertEqual([a["intended_proof_target_and_local_joint"] for a in arms], [8, 10, 12])
        self.assertEqual([a["gaps"]["target_and_local_exact_joint"] for a in arms], [3, 5, 6])
        self.assertEqual([a["actual_chars"] for a in arms], [15756, 15456, 11911])

    def test_no_private_payload(self):
        for text in ((render.ROOT / "aggregate.json").read_text(), render.render(render.read())):
            for marker in ("http://", "https://", "/tmp/", "arxiv:", "query_sha256", "span_ids", "rationale"):
                self.assertNotIn(marker, text)

    def test_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "aggregate.json"
            path.write_bytes((render.ROOT / "aggregate.json").read_bytes() + b" ")
            with self.assertRaises(ValueError):
                render.read(path)


if __name__ == "__main__":
    unittest.main()
