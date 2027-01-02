"""Exact-linkage regression tests; never semantic or publication proof."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import unittest

from radar_next.source_editorial_linkage import hf_context, link_event, pinned_json, target_events

REPLAY = Path(__file__).resolve().parents[1] / "replays/source-editorial-linkage-2027-01-02"
DEMO = runpy.run_path(str(REPLAY / "build.py"))


class LinkageTests(unittest.TestCase):
    def setUp(self):
        self.projection = DEMO["load"]("target_projection.json")
        self.agg = DEMO["load"](DEMO["AGGREGATE"])
        self.sha = DEMO["PINS"][DEMO["AGGREGATE"]]
        self.source = target_events(self.projection, self.agg, aggregate_sha=self.sha)
        self.edition = DEMO["load"]("editorial-2027-01-02/result.json")["candidate"]
        self.major = deepcopy(self.edition["major"][0])
        self.claim = {"receipt_id": "codex-windows-followup", "mode": "collector_required", "source_event_id": next(iter(self.source))}

    def link(self, claims, audit=None):
        return link_event(self.major, claims=claims, source_events=self.source, edition_cutoff=self.edition["cutoff"],
                          audit_cutoff=audit or DEMO["AUDIT"])

    def status(self, claims, audit=None):
        return next(r["status"] for r in self.link(claims, audit)["receipts"] if r["receipt_id"] == "codex-windows-followup")

    def test_actual_exact_replay_and_manual_vs_collector(self):
        result = DEMO["build"]()
        self.assertEqual(result, json.loads((REPLAY / "result.json").read_bytes()))
        arms = result["codex"]
        self.assertEqual(arms["collector_only_counterfactual"]["anchor_status"], "collector_anchor_unproven_hold")
        self.assertEqual(arms["actual_mixed_source_provenance"]["anchor_status"], "manual_anchor_declared_not_collector_linked")
        self.assertFalse(result["publication_eligible"])
        for arm in arms.values():
            self.assertFalse(arm["collector_anchor_linked_by_edition"])
            self.assertEqual(arm["semantic_support"], "unassessed")

    def test_later_exact_link_cannot_backdate(self):
        self.assertEqual(self.status([self.claim]), "exact_metadata_link_later_observation_not_backdated")
        self.assertEqual(self.status([self.claim], self.edition["cutoff"]), "held_source_observation_after_audit")
        self.assertFalse(self.link([self.claim])["collector_anchor_linked_by_edition"])

    def test_missing_wrong_url_wrong_time_wrong_field_all_hold(self):
        claim = {**self.claim, "source_event_id": "not-captured"}
        self.assertEqual(self.status([claim]), "held_source_event_not_in_selected_projection")
        for field, val in (("url", "https://github.com/openai/codex/issues/71902"),
                           ("source_time", "2027-01-02T04:02:00Z"), ("time_field", "updated")):
            original = deepcopy(self.major)
            next(r for r in self.major["receipts"] if r["receipt_id"] == self.claim["receipt_id"])[field] = val
            self.assertEqual(self.status([self.claim]), "held_exact_url_time_or_occurrence_mismatch")
            self.major = original

    def test_related_cannot_substitute_anchor(self):
        result = self.link([{**self.claim, "receipt_id": "codex-comment"}])
        self.assertEqual(result["anchor_status"], "collector_anchor_unproven_hold")
        self.assertFalse(result["collector_anchor_linked_by_edition"])

    def test_metadata_hash_time_and_native_id_conflict_fail(self):
        for field, value in (("event_id", "made-up"), ("source_reported_field", "updated_at"),
                             ("native_id", 1), ("source_url", "https://github.com/openai/codex/issues/71902")):
            p = deepcopy(self.projection)
            p["events"][0][field] = value
            with self.assertRaises(ValueError):
                target_events(p, self.agg, aggregate_sha=self.sha)
        for field, value in (("metadata_sha256", "0" * 64), ("observed_at", "2027-01-02T11:09:43Z")):
            p = deepcopy(self.projection)
            p["events"][0]["observation_receipts"][0][field] = value
            with self.assertRaises(ValueError):
                target_events(p, self.agg, aggregate_sha=self.sha)

    def test_exact_projection_pin_rejects_changed_bytes(self):
        raw = (REPLAY / "target_projection.json").read_bytes()
        with self.assertRaises(ValueError):
            pinned_json(raw + b"\n", DEMO["PINS"]["target_projection.json"])

    def test_hf_curation_context_not_publication(self):
        hf = [DEMO["load"](f"hf-daily-papers-2027-01-0{day}/result.json")["adapter_result"] for day in (1, 2)]
        result = hf_context(self.edition["worth_reading"][0], hf, edition_cutoff=self.edition["cutoff"], audit_cutoff=DEMO["AUDIT"])
        self.assertEqual([r["canonical_matches"] for r in result["context"]], [1, 0])
        self.assertTrue(all(r["observed_after_edition"] for r in result["context"]))
        self.assertTrue(all(r["publication_occurrence_link"] == "unestablished" for r in result["context"]))
        self.assertFalse(result["publication_eligible"])
