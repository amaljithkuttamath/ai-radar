from pathlib import Path
import tempfile
import unittest
from html.parser import HTMLParser
from render import read, render, ROOT


class CheckHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.unsafe = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "iframe", "link", "a", "form"} or any(k in {"src", "href"} for k, v in attrs):
            self.unsafe.append(tag)


class Tests(unittest.TestCase):
    def test_frozen_aggregate_and_determinism(self):
        x = read()
        h = render(x)
        self.assertEqual(h, (ROOT / "section.html").read_text())
        self.assertIn("15,756", h)
        self.assertIn("17,672 (+12.16%)", h)
        self.assertIn("Strict local label + exact minimal proof", h)
        self.assertIn("8/12", h)
        self.assertIn("12/12", h)
        self.assertIn("13/18", h)
        self.assertIn("14/18", h)
        self.assertIn("18/18", h)

    def test_no_raw_or_external_links(self):
        x = read()
        h = render(x)
        parser = CheckHTML()
        parser.feed(h)
        self.assertEqual(parser.unsafe, [])
        for term in (
            "arxiv:",
            "https://",
            "/tmp/",
            "/workspace/",
            "claim_text",
            "target_family_id",
            "prediction_id",
        ):
            self.assertNotIn(term, h)
            self.assertNotIn(term, (ROOT / "aggregate.json").read_text())

    def test_modified_input_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "aggregate.json"
            p.write_bytes((ROOT / "aggregate.json").read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                read(p)

    def test_alternate_is_not_proof_rescore(self):
        x = read()
        for a in x["arms"].values():
            self.assertEqual(a["joint_exact"], 17)
            self.assertEqual(a["label_match_with_explicit_ambiguity_alternate"], 18)
        self.assertTrue(all(not a["alternate_proof_adjudicated"] for a in x["ambiguities"]))


if __name__ == "__main__":
    unittest.main()
