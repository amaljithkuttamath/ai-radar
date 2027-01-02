import json
import unittest
from copy import deepcopy
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory

from generate import HERE, INPUT, PINS, compile_graph, load, render


class Probe(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.links = []
        self.tags = []
    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        self.tags.append(tag)
        if "id" in values:
            self.ids.append(values["id"])
        if tag == "a" and "href" in values:
            self.links.append(values["href"])


class MapTests(unittest.TestCase):
    def setUp(self):
        self.data = load()
        self.graph = compile_graph(self.data)
    def test_graph_counts_and_edges(self):
        self.assertEqual(len(self.graph["nodes"]), 54)
        self.assertEqual(len(self.graph["edges"]), 142)
        nodes = {n["id"]: n for n in self.graph["nodes"]}
        edge_types = {
            "source_supplied_for_claim": ("captured_source_receipt", "authored_claim"),
            "source_record_supplies_excerpt": ("captured_source_receipt", "supplied_exact_excerpt_receipt"),
            "claim_supplied_excerpt": ("authored_claim", "supplied_exact_excerpt_receipt"),
            "reviewer_declared_verdict_for_claim": ("authored_claim", "reviewer_declared_verdict"),
            "diagnostic_gold_label_for_claim": ("authored_claim", "author_diagnostic_gold_label"),
            "reviewer_declared_minimum_excerpt": ("reviewer_declared_verdict", "supplied_exact_excerpt_receipt"),
            "reviewer_declared_contradicting_excerpt": ("reviewer_declared_verdict", "supplied_exact_excerpt_receipt"),
            "gold_declared_minimum_excerpt": ("author_diagnostic_gold_label", "supplied_exact_excerpt_receipt"),
            "gold_declared_context_excerpt": ("author_diagnostic_gold_label", "supplied_exact_excerpt_receipt"),
            "author_defined_wording_pair": ("authored_claim", "authored_claim"),
        }
        for edge in self.graph["edges"]:
            self.assertEqual((nodes[edge["from"]]["type"], nodes[edge["to"]]["type"]), edge_types[edge["type"]])
            self.assertIn(".json:", edge["record"])
        self.assertFalse(self.graph["publication_eligible"])
    def test_label_and_minimum_sets(self):
        labels = [n["verdict"] for n in self.graph["nodes"] if n["type"] == "reviewer_declared_verdict"]
        self.assertEqual((labels.count("entailed"), labels.count("contradicted"), labels.count("insufficient")),
                         (6,4,2))
        self.assertEqual(self.graph["scores"]["clusters_both_label_and_evidence"], 6)
    def test_pinned_files(self):
        with TemporaryDirectory() as tmp:
            for name, sha in PINS.items():
                raw = (INPUT/name).read_bytes()
                self.assertEqual(sha256(raw).hexdigest(), sha)
                (Path(tmp)/name).write_bytes(raw)
            (Path(tmp)/"gold.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "input hash"):
                load(Path(tmp))
    def test_span_tamper_and_foreign_refs(self):
        for kind in ("text", "start"):
            d = deepcopy(self.data)
            s = d["challenges.json"]["challenges"][0]["source"]["spans"][0]
            s[kind] = "tampered" if kind == "text" else s[kind]+1
            with self.assertRaisesRegex(ValueError, "span receipt mismatch"):
                compile_graph(d)
        d = deepcopy(self.data)
        d["predictions.json"]["predictions"][0]["minimal_span_ids"] = ["unknown"]
        with self.assertRaisesRegex(ValueError, "foreign"):
            compile_graph(d)
    def test_reject_link_and_pair_mutation(self):
        d = deepcopy(self.data)
        d["challenges.json"]["challenges"][0]["source"]["url"] = "javascript:alert(1)"
        with self.assertRaisesRegex(ValueError, "unexpected source link"):
            compile_graph(d)
        d = deepcopy(self.data)
        d["gold.json"]["pairs"]["E01"]["claim_ids"] = d["gold.json"]["pairs"]["E02"]["claim_ids"]
        with self.assertRaises(ValueError):
            compile_graph(d)
    def test_html_escape_and_links(self):
        d = deepcopy(self.data)
        d["challenges.json"]["challenges"][0]["claim"] = '<script>alert("no")</script><img onerror=x>'
        html = render(compile_graph(d))
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)
        self.assertNotIn("<img", html)
        h = Probe()
        h.feed(render(self.graph))
        self.assertEqual(len(h.ids), len(set(h.ids)))
        for link in h.links:
            if link.startswith("#"):
                self.assertIn(link[1:], h.ids)
            elif not link.startswith("https://arxiv.org/abs/"):
                self.assertTrue((HERE/link).is_file(), link)
        self.assertNotIn("script", h.tags)
        self.assertEqual(len([link for link in h.links if link.startswith("https://arxiv.org/abs/")]), 6)
    def test_stored_bytes_reproducible(self):
        self.assertEqual((HERE/"index.html").read_text(), render(self.graph)+"\n")
        self.assertEqual(json.loads((HERE/"graph.json").read_text()), self.graph)
        self.assertIn("@media(max-width:640px)", (HERE/"style.css").read_text())


if __name__ == "__main__":
    unittest.main()
