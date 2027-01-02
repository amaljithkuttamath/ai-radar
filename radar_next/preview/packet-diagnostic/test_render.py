import json
from html.parser import HTMLParser
from pathlib import Path
import unittest
import tempfile
from unittest.mock import patch
import render as renderer
from verify_scores import verify
from render import data, render, sha

ROOT = Path(__file__).parent
GRADE = ROOT / "fixtures" / "grade.json"


class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.details = 0
        self.fetched = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "details":
            self.details += 1
        if tag == "a":
            self.links.append(a.get("href"))
        if "src" in a or tag in {"script", "iframe", "link", "form"}:
            self.fetched.append((tag, a))


class RenderTest(unittest.TestCase):
    def test_pending_no_scores(self):
        x = data()
        self.assertIsNone(x["grading"]["scores"])
        text = render(x)
        self.assertIn("Independent grade pending", text)
        self.assertNotIn("24/24", text)

    def test_frozen_grade_and_pairs(self):
        x = data(GRADE)
        self.assertEqual(len(x["rows"]), 24)
        self.assertEqual(sum(r["target_entailed_but_local_insufficient"] for r in x["rows"]), 6)
        self.assertEqual(x["grading"]["scores"]["overall"]["local_label_and_minimal_set_exact"], 24)
        self.assertEqual(x["grading"]["scores"]["overall"]["target_label_agreement_descriptive_only"], 18)
        for r in x["rows"]:
            for s in r["local_packet"] + [r["target_excerpt"]]:
                self.assertLessEqual(len(s["text"]), 250)
                self.assertEqual(sha(s["text"].encode()), s["sha256"])
                self.assertNotIn("body", s)
        self.assertFalse(x["publication_eligible"])

    def test_independent_grade_arithmetic_portable(self):
        o = verify(ROOT / "fixtures")
        self.assertEqual(o["local_label_and_minimal_set_exact"], 24)
        self.assertEqual(o["target_label_agreement_descriptive_only"], 18)

    def test_pin_prediction_before_use(self):
        with tempfile.TemporaryDirectory() as folder:
            tampered = Path(folder) / "predict.json"
            tampered.write_bytes((ROOT / "fixtures" / "predictions.json").read_bytes() + b" ")
            with patch.object(renderer, "PRED", tampered):
                with self.assertRaisesRegex(ValueError, "prediction digest mismatch"):
                    data()

    def test_pin_grade_before_use(self):
        with tempfile.TemporaryDirectory() as folder:
            tampered = Path(folder) / "grade.json"
            tampered.write_bytes(GRADE.read_bytes() + b" ")
            with self.assertRaises(ValueError):
                data(tampered)

    def test_static_output_and_receipts(self):
        x = data(GRADE)
        text = render(x) + "\n"
        parser = Parser()
        parser.feed(text)
        self.assertEqual(parser.details, 25)  # repeated example plus full set
        self.assertFalse(parser.fetched)
        self.assertTrue(
            all(
                s in {"./evaluation.json", "../recovery-diagnostic/"}
                or s.startswith("https://arxiv.org/abs/")
                for s in parser.links
            )
        )
        self.assertEqual((ROOT / "index.html").read_text(), text)
        self.assertEqual(json.loads((ROOT / "evaluation.json").read_text()), x)
        self.assertIn("18/24 intended-target label agreement (descriptive only)", text)
        self.assertIn("no end-to-end proof recovered", text)


if __name__ == "__main__":
    unittest.main()
