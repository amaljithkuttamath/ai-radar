"""Static daily-first editorial and email parity checks. No browser/network."""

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
        self.assertEqual(self.section.strip(), daily.render(self.data))
        email = (HERE / "daily-preview-email.txt").read_text()
        email_html = (HERE / "daily-preview-email.html").read_text()
        page_text = VisibleText(self.section).text
        email_visible = VisibleText(email_html).text
        for key in ("title", "preview_status", "archive_status", "lead", "coverage", "archive_context"):
            for text in (page_text, email, email_visible):
                self.assertIn(self.data[key], text)
        previous = -1
        for item in self.data["research"] + self.data["items"]:
            for key in ("title", "event", "finding", "why", "limit"):
                for text in (page_text, email, email_visible):
                    self.assertIn(item[key], text)
            pos = email.index(item["title"])
            self.assertGreater(pos, previous)
            previous = pos
            for source in item["sources"]:
                self.assertIn(source["url"], self.section)
                self.assertIn(source["url"], email)
                self.assertIn(source["url"], email_html)
        self.assertEqual(self.section.count('class="daily-item"'), 4)
        self.assertNotIn("<script", email_html)
        self.assertNotIn("<iframe", self.section)
        self.assertNotIn("<img", self.section)

    def test_daily_first_hierarchy_and_routes(self):
        prior = json.loads((HERE / "daily_prior_hierarchy.json").read_text())
        self.assertEqual(prior["commit"], "a7532aa48cd7613b959c74f57ed51edb51d2e1c2")
        self.assertTrue(prior["briefs_after_build"])
        self.assertEqual(self.html.split("<main>", 1)[1].lstrip().split("\n", 1)[0], daily.START)
        self.assertEqual(self.html.count("<h1"), 1)
        self.assertLess(self.html.index('id="daily-title"'), self.html.index('id="daily-magi2"'))
        self.assertLess(self.html.index('id="daily-llamacpp"'), self.html.index('id="daily-coverage"'))
        self.assertLess(self.html.index('id="daily-coverage"'), self.html.index('id="daily-archive-context"'))
        self.assertLess(
            self.html.index('href="/research/jan1-brief/"'), self.html.index('class="tools-intro"')
        )
        self.assertLess(self.html.index('class="tools-intro"'), self.html.index('action="explorer/"'))
        old = set(prior["destinations"])
        new = {e["attrs"]["href"] for e in self.page.links} | {e["attrs"]["action"] for e in self.page.forms}
        self.assertEqual(new - old, set(daily.PUBLIC_LINKS) | {"/research/jan1-brief/", "#daily-title", "#daily-research", "#daily-engineering"})
        self.assertTrue(old <= new)
        links = [e for e in self.page.links if ancestor(e, "daily-preview")]
        self.assertTrue(all(not closed_disclosures(e) for e in links))

    def test_status_and_scope(self):
        self.assertIn("Jan 2 ordinary capture is pending", self.section)
        self.assertIn("Engineering scan · Jan 1 ~18:40 to Jan 2 ~10:18 UTC", self.section)
        self.assertIn("Research notes rechecked ~10:35 UTC", self.section)
        self.assertIn("between the Dec 31 and Jan 1 capture cutoffs", self.section)
        for scoped in ("separate from the daily archive", "No major new paper or model launch was verified in this scan",
                       "not a census of all new research", "A first capture is not a publication or launch date",
                       "not measured generation speed", "only when the compacted request fits",
                       "bundled server 2.7.0", "no general speedup established"):
            self.assertIn(scoped, self.section)
        self.assertNotIn("TODAY’S", self.section)
        self.assertEqual(
            {s["url"] for i in self.data["research"] + self.data["items"] for s in i["sources"]}
            | {self.data["coverage_source"]["url"]},
            daily.PUBLIC_LINKS,
        )
        self.assertNotIn("obs:", self.section)
        self.assertNotIn("PRIVATE", self.section)

    def test_visible_research_order_and_measured_chart(self):
        self.assertLess(self.section.index('id="daily-research"'), self.section.index('id="daily-engineering"'))
        for item in self.data["research"]:
            self.assertFalse(closed_disclosures(self.page.ids["daily-" + item["id"]]))
            for text in (self.section, daily.email_text(self.data), VisibleText(daily.email_html(self.data)).text):
                self.assertIn(item["resources"], text)
        bench = self.data["research"][0]["benchmark"]
        self.assertEqual((bench["total"], [r["passed"] for r in bench["rows"]]), (164, [20, 46]))
        self.assertEqual(self.section.count('class="bar-track"'), 2)
        for val in (20, 46):
            pct = f"{val / 164:.2%}"
            self.assertIn('width:' + pct, self.section)
            for text in (self.section, daily.email_text(self.data), daily.email_html(self.data)):
                self.assertIn(f"{val}/164", text)
                self.assertIn(pct, text)
        self.assertIn("different training stages", self.section)
        self.assertIn("six zero-shot tasks", self.section)
        selected = self.data["research"][1]["selection"]["rows"]
        self.assertEqual([(r["name"], r["loss"]) for r in selected], [("Checkpoint 7", "2.6784"), ("Checkpoint 8", "2.6628")])
        for r in selected:
            for text in (self.section, daily.email_text(self.data), daily.email_html(self.data)):
                for key in ("name", "loss", "verdict"):
                    self.assertIn(r[key], text)
        self.assertNotIn("bar-track", daily.email_html(self.data))
        self.assertFalse(any(closed_disclosures(self.page.ids["daily-" + item["id"]]) for item in self.data["items"]))


if __name__ == "__main__":
    unittest.main()
