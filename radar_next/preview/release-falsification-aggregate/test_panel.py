import json
import unittest
from pathlib import Path
from project import project, SOURCE, canonical
from render import render

HERE = Path(__file__).resolve().parent


class TestPanel(unittest.TestCase):
    def test_exact_receipt_and_projection(self):
        a = project(SOURCE.read_bytes())
        self.assertEqual(canonical(a), (HERE / "aggregate.json").read_text())
        self.assertEqual(
            a["comparison"]["naive"],
            dict(expected_event_promotions=3, expected_non_event_promotions=12, abstentions=11),
        )
        self.assertEqual(
            a["comparison"]["strict"],
            dict(expected_event_promotions=3, expected_non_event_promotions=0, abstentions=23),
        )
        self.assertEqual((a["retained_rows"], a["rejected_rows"]), (25, 1))

    def test_tampered_report_fails(self):
        with self.assertRaises(ValueError):
            project(SOURCE.read_bytes() + b" ")

    def test_render_and_scope(self):
        a = json.loads((HERE / "aggregate.json").read_text())
        html = render(a)
        self.assertEqual(html, (HERE / "section.html").read_text())
        self.assertIn("deliberately constructed inputs", html)
        self.assertIn("neither live precision or recall nor any actual verified launch", html)
        self.assertNotIn("https://", html)
        self.assertNotIn("event_id", canonical(a))
        self.assertNotIn("capture_receipts", canonical(a))
        self.assertFalse(a["publication_eligible"])


if __name__ == "__main__":
    unittest.main()


def test_embedded_panel_matches_frozen_section():
    from pathlib import Path

    root = Path(__file__).resolve().parent
    section = (root / "section.html").read_text()
    wrapped = section.replace(
        "<table>",
        '<div class="scroll synthetic-scroll" role="region" aria-label="Synthetic release test comparison table; scroll horizontally if needed" tabindex="0"><table>',
        1,
    ).replace("</table>", "</table></div>", 1)
    assert wrapped in (root.parent / "release-inventory" / "index.html").read_text()
