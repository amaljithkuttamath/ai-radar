import tempfile
import unittest
from pathlib import Path
from html.parser import HTMLParser
from render import read, render, ROOT


class HTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.external = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "iframe", "a", "link", "form"} or any(k in {"src", "href"} for k, v in attrs):
            self.external.append(tag)


class Tests(unittest.TestCase):
    def test_exact_content(self):
        text = render(read())
        self.assertEqual(text, (ROOT / "section.html").read_text())
        for field in (
            "17/18",
            "16/18",
            "13/18",
            "14/18",
            "18/18",
            "8/12",
            "10/12",
            "6/6",
            "5/6",
            "3/6",
            "15,756",
            "15,456",
            "−1.90%",
            "one gain, two losses, fifteen ties",
        ):
            self.assertIn(field, text)

    def test_safe_aggregate(self):
        text = render(read())
        p = HTML()
        p.feed(text)
        self.assertFalse(p.external)
        for token in (
            "arxiv:",
            "https://",
            "/tmp/",
            "/workspace/",
            "target_family_id",
            "query_id",
            "rationale",
        ):
            self.assertNotIn(token, text + (ROOT / "aggregate.json").read_text())

    def test_sensitivity_separate(self):
        x = read()["arms"]
        self.assertEqual(x["centered"]["explicit_alternate_adjudications"], 3)
        self.assertEqual(x["centered"]["joint_sensitivity_explicit_proof_only"], 18)
        self.assertEqual(x["centered"]["strict_joint"], 16)
        self.assertEqual(x["baseline"]["label_sensitivity"], 18)
        self.assertEqual(x["baseline"]["joint_sensitivity_explicit_proof_only"], 17)

    def test_pin(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "aggregate.json"
            p.write_bytes((ROOT / "aggregate.json").read_bytes() + b" ")
            with self.assertRaises(ValueError):
                read(p)


if __name__ == "__main__":
    unittest.main()
