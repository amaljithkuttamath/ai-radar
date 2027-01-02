"""Pinned issue, attribution boundaries, exact render and preserved routes."""
import json
from html.parser import HTMLParser
from pathlib import Path
import unittest

import daily_source_preview as daily
from test_start import Structure, ancestor, closed_disclosures

HERE = Path(__file__).resolve().parent


class VisibleText(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.parts = []
        self.feed(page)

    def handle_data(self, data):
        self.parts.append(data)

    @property
    def text(self):
        return " ".join(" ".join(self.parts).split())


class DailySourcePreview(unittest.TestCase):
    def setUp(self):
        self.data = daily.manifest()
        self.html = (HERE / "index.html").read_text()
        self.page = Structure(self.html)
        self.section = self.html.split(daily.START, 1)[1].split(daily.END, 1)[0]

    def test_exact_render_and_email_mirror(self):
        for name, value in daily.outputs().items():
            self.assertEqual((HERE / name).read_text(), value, name)
        email = daily.email_text(self.data)
        email_html = daily.email_html(self.data)
        full = VisibleText(self.section).text
        mail = VisibleText(email_html).text
        for r in self.data["current"] + self.data["research"] + self.data["items"] + self.data["field_notes"]:
            for key in ("finding", "limit"):
                self.assertIn(r[key], full)
            for source in r["sources"]:
                self.assertIn(source["url"], self.section)
        for r in self.data["current"] + self.data["research"]:
            for key in ("finding", "limit", "why"):
                for text in (full, email, mail):
                    self.assertIn(r[key], text)
                self.assertEqual(mail.count(r[key]), 1)
            for text in (email, email_html):
                self.assertIn(r["sources"][0]["url"], text)
        self.assertIn(self.data["current"][0]["sources"][1]["url"], email)
        for r in self.data["items"]:
            for text in (full, email, mail):
                self.assertIn(r["brief"], text)
                self.assertIn(r["project"], text)
            for src in r["sources"]:
                self.assertIn(src["url"], email)
                self.assertIn(src["url"], email_html)
            self.assertNotIn(r["finding"], mail)
        self.assertIn(self.data["preview_status"], mail)
        self.assertIn(daily.ISSUE_URL, email)
        self.assertIn(daily.ISSUE_URL, email_html)
        self.assertNotIn("Confrac", mail)
        self.assertNotIn("TOTS-97M", mail)
        self.assertNotIn("Two reports, in sequence", mail)
        self.assertGreaterEqual(len(mail.split()), 250)
        self.assertLessEqual(len(mail.split()), 400)
        self.assertNotIn("<script", email_html)
        self.assertNotIn("<details", email_html)
        self.assertNotIn("bar-track", self.section)
        self.assertNotIn("<iframe", self.section)

    def test_dated_editorial_sequence(self):
        self.assertEqual(self.html.count("<h1"), 1)
        ids = ["daily-title", "daily-today", "daily-codex-analytics", "daily-research", "daily-abforge",
               "daily-webprogrambench", "daily-engineering", "daily-magi2", "daily-llamacpp",
               "daily-confrac", "daily-tots", "daily-coverage", "daily-archive-context"]
        self.assertEqual([self.section.index(f'id="{i}"') for i in ids],
                         sorted(self.section.index(f'id="{i}"') for i in ids))
        self.assertLess(self.html.index('id="daily-coverage"'), self.html.index('class="tools-intro"'))
        self.assertIn("follow-ups to Dec 31", self.section)
        self.assertIn("No major new paper verified in this scan.", self.section)
        for claim in ("not a new incident", "opt-out gating", "62% of ABForge-8B", "versus 40% for base Qwen3-8B", "38% still failed", "not executed experiments", "not executed experiments or independent replication",
                      "Dec 29 revision", "Earlier papers", "none of five coding agents reached 95% pass",
                      "40 real web apps and 14,302 tests", "Jan 2 capture pending"):
            self.assertIn(claim.lower(), VisibleText(self.section).text.lower())

    def test_routes_and_disclosures(self):
        prior = json.loads((HERE / "daily_prior_hierarchy.json").read_text())
        old = set(prior["destinations"])
        new = {e["attrs"]["href"] for e in self.page.links} | {e["attrs"]["action"] for e in self.page.forms}
        self.assertEqual(new - old, set(daily.PUBLIC_LINKS) |
                         {"/research/jan1-brief/", "#daily-title", "#daily-research", "#daily-engineering"})
        self.assertTrue(old <= new)
        for r in self.data["current"] + self.data["research"]:
            self.assertFalse(closed_disclosures(self.page.ids["daily-" + r["id"]]))
            for s in r["sources"]:
                matching = [entry for entry in self.page.links if ancestor(entry, "daily-" + r["id"])
                            and entry["attrs"]["href"] == s["url"]]
                self.assertTrue(any(not closed_disclosures(entry) for entry in matching))


if __name__ == "__main__":
    unittest.main()
