import copy
import unittest
from html.parser import HTMLParser
from pathlib import Path

from format_preview import (read_rewrite, render, SUBJECT, LABEL, safe_link)


class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.answers = []
        self.answer = False
        self.hrefs = []
        self.tags = []
        self.attrs = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attrs.extend(attrs)
        attrs = dict(attrs)
        if tag == "p" and attrs.get("class") == "answer":
            self.answer = True
            self.answers.append("")
        if tag == "a":
            self.hrefs.append(attrs["href"])

    def handle_data(self, data):
        if self.answer:
            self.answers[-1] += data

    def handle_endtag(self, tag):
        if tag == "p":
            self.answer = False


class FormatTest(unittest.TestCase):
    def setUp(self):
        self.fixture = read_rewrite(Path(__file__).resolve().parents[2] / "evals" / "reader-post-diagnostic-2026-12-30" / "rewrite.json")

    def test_exact_cards_and_links(self):
        view = "https://example.com/reader-diagnostic/"
        plain, markup = render(self.fixture, web_url=view)
        parser = Parser()
        parser.feed(markup)
        self.assertEqual(parser.answers, [c["answer"] for c in self.fixture["cards"]])
        self.assertEqual(parser.hrefs, [view] + [c["source"]["url"] for c in self.fixture["cards"]])
        for card in self.fixture["cards"]:
            self.assertIn(card["answer"], plain)
            self.assertEqual(plain.count(card["source"]["url"]), 1)
        self.assertEqual(sum(len(a.split()) for a in parser.answers), 445)
        self.assertIn(LABEL, SUBJECT)
        self.assertIn(LABEL, markup)
        self.assertIn("Not sent", plain)
        self.assertIn("Not sent", markup)

    def test_no_remote_resources_and_mobile_structure(self):
        plain, markup = render(self.fixture)
        parser = Parser()
        parser.feed(markup)
        forbidden = {"script", "img", "iframe", "form", "link", "object", "video", "audio", "embed"}
        self.assertFalse(set(parser.tags) & forbidden)
        self.assertFalse(any(n.startswith("on") or n in ("src", "srcset") for n, _ in parser.attrs))
        self.assertNotRegex(markup, r"url\s*\(")
        self.assertEqual(len(parser.hrefs), 6)
        self.assertIn('width="100%"', markup)
        self.assertIn("max-width:640px", markup)
        self.assertIn("font-size:16px;line-height:1.65", markup)
        self.assertIn('name="viewport"', markup)
        self.assertEqual(plain.count("Source (2026-12-30 captured):"), 6)

    def test_escaping(self):
        fixture = copy.deepcopy(self.fixture)
        fixture["cards"][0]["title"] = '<svg onload="alert(1)">'
        original = fixture["cards"][0]["answer"]
        fixture["cards"][0]["answer"] = original.replace("Keep", "<svg>", 1)
        url = "https://example.com/reader-diagnostic/?a=1&b=2"
        plain, markup = render(fixture, web_url=url, source_health='<img onerror="bad">')
        self.assertNotIn("<svg", markup)
        self.assertNotIn("<img", markup)
        self.assertIn("&lt;svg", markup)
        self.assertIn("&amp;b=2", markup)
        parser = Parser()
        parser.feed(markup)
        self.assertEqual(parser.hrefs[0], url)
        self.assertEqual(parser.answers[0], fixture["cards"][0]["answer"])
        self.assertIn('<img onerror="bad">', plain)

    def test_rejects_unsafe_links(self):
        for link in ("javascript:alert(1)", "http://host/path", "https://user:pass@host/path",
                     "https://host/path\n", "//host/path"):
            with self.assertRaises(ValueError):
                safe_link(link)


if __name__ == "__main__":
    unittest.main()
