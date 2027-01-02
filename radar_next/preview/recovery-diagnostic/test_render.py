import importlib.util
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("recovery_build", HERE / "build.py")
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)


class AggregateRender(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((HERE / "aggregate.json").read_text())
        self.html = (HERE / "index.html").read_text()

    def test_exact_aggregate_and_tradeoff(self):
        d = self.data
        self.assertEqual(d["scope"]["distinct_queries"], 18)
        self.assertEqual(d["scope"]["cases"], 24)
        self.assertEqual(d["scope"]["engineered_gaps"], 6)
        r = d["rankers"]["rows"]
        p = d["passage_variants"]["rows"]
        self.assertEqual([x["target_rank1"] for x in r], [18, 18])
        self.assertEqual([x["complete_boundary"] for x in r], [3, 3])
        self.assertEqual([x["covered_boundary_chars"] for x in r], [3005, 2911])
        self.assertEqual(d["rankers"]["rare_numeric_vs_bm25"]["boundary_char_coverage_regressed"], 2)
        self.assertEqual(d["rankers"]["rare_numeric_vs_bm25"]["boundary_char_coverage_improved"], 0)
        self.assertEqual([x["complete_boundary"] for x in p], [3, 18, 3])
        self.assertEqual([x["engineered_gap_complete"] for x in p], [1, 6, 1])
        self.assertEqual([x["proof_eligible_complete_boundary"] for x in p], [2, 12, 2])
        self.assertEqual([x["actual_selected_chars_all_documents"] for x in p], [15756, 17672, 15993])
        a = d["passage_variants"]["paired_distinct_vs_baseline"]["adjacent_merge_360"]
        self.assertEqual(
            [
                a[k]
                for k in (
                    "complete_boundary_win",
                    "complete_boundary_loss",
                    "complete_boundary_tie",
                    "actual_chars_up",
                    "boundary_gain_at_no_greater_actual_cost",
                )
            ],
            [15, 0, 3, 18, 0],
        )
        for phrase in [
            "+12.16%",
            "+1.50%",
            "18/18",
            "3/18",
            "15,756",
            "17,672",
            "15,993",
            "0 boundary-character gains at no greater actual character count",
            "Promising, not promoted.",
        ]:
            self.assertIn(phrase, self.html)

    def test_decision_leads_and_preserves_anchor_targets(self):
        self.assertLess(self.html.index('id="action-title"'), self.html.index('id="rank-title"'))
        self.assertIn("TEST sentence-aware passages, not a promotion", self.html)
        self.assertIn("18/18 strict packet-local verdict + exact-span agreements (baseline 17/18)", self.html)
        self.assertIn("24.4% fewer actual selected characters, not tokens or cost", self.html)
        self.assertIn("HOLD rare/numeric rank boost", self.html)
        self.assertIn("DISCOVERY: generic intent ranked a direct excerpt first for 4/8 queries", self.html)
        for dest in ("rank-title", "sentence-semantic-grade", "generic-intent"):
            self.assertIn(f'href="#{dest}"', self.html)
            self.assertEqual(self.html.count(f'id="{dest}"'), 1)
        self.assertIn('role="region" aria-label="Rank comparison table; scroll horizontally if needed" tabindex="0"', self.html)

    def test_aggregate_only_portable_render(self):
        self.assertEqual(b.render(self.data), self.html)
        self.assertEqual(self.data["receipt_sha256"], b.PINS)
        self.assertEqual(
            set(self.data),
            {
                "schema_version",
                "mode",
                "scope",
                "rankers",
                "passage_variants",
                "receipt_sha256",
                "input_sha256",
                "interpretation",
            },
        )

        def inspect(obj):
            if isinstance(obj, dict):
                self.assertTrue(
                    all(
                        k
                        not in {
                            "query",
                            "query_id",
                            "claim",
                            "item_id",
                            "body",
                            "source_url",
                            "excerpt",
                            "passage_receipts",
                        }
                        for k in obj
                    )
                )
                for v in obj.values():
                    inspect(v)
            elif isinstance(obj, list):
                for v in obj:
                    inspect(v)
            elif isinstance(obj, str):
                self.assertNotIn("https://", obj)
                self.assertNotIn("/tmp/", obj)

        inspect(self.data)
        self.assertNotIn("<script", self.html)
        self.assertNotIn("fetch(", self.html)
        self.assertIn('href="../packet-diagnostic/"', self.html)
        self.assertNotIn("https://", self.html)
        self.assertIn("not semantic proof", self.html)
        self.assertIn(
            "No equal-consumed-budget, token, dollar-cost, semantic, held-out or end-to-end success claim.",
            self.html,
        )
        self.assertEqual(self.html.count('class="bar-row"'), 3)

    def test_wrong_pin_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "Pinned"):
            b.read(HERE / "aggregate.json", "rank_receipt")


if __name__ == "__main__":
    unittest.main()
