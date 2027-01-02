"""Fabricated metadata semantics, not live coverage or ranking ground truth."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import unittest

from radar_next.hf_daily_papers import (
    MAX_BYTES, MAX_PAGES, arxiv_identity, assemble_day, parse_metadata_projection, parse_page, request_url,
)

DAY = "2027-01-01"
OBSERVED = "2027-01-02T11:06:23.403279+00:00"
PAST = "2026-12-31T00:00:00.000Z"
CURATED = "2027-01-01T00:00:00.000Z"


def row(id="2612.12345", published=PAST, curated=CURATED, **outer):
    return {"paper": {"id": id, "publishedAt": published, "submittedOnDailyAt": curated,
                      "title": "SECRET_TITLE_SENTINEL", "authors": [{"name": "SECRET_AUTHOR_SENTINEL"}],
                      "summary": "SECRET_ABSTRACT_SENTINEL"}, "submittedBy": {"user": "SECRET_USER_SENTINEL"},
            "publishedAt": "2026-12-30T19:00:00Z", **outer}


def page(rows, number=0, limit=100, link=False, observed=OBSERVED):
    return parse_page(json.dumps(rows).encode(), day=DAY, page=number, limit=limit,
                      observed_by=observed, link_header_present=link)


def assemble(pages, limit=100, prior=None, cutoff=OBSERVED):
    return assemble_day(pages, day=DAY, limit=limit, cutoff=cutoff, prior_ids=prior)


class HFDailyPaperTests(unittest.TestCase):
    def test_distinct_provider_dates_and_privacy(self):
        p = page([row()])
        observation = p.rows[0]
        self.assertEqual(observation.hf_paper_reported_day, "2026-12-31")
        self.assertEqual(observation.hf_curated_day, DAY)
        self.assertEqual(observation.top_published_day_uninterpreted, "2026-12-30")
        r = assemble([p])
        self.assertNotIn("SECRET_", json.dumps(r))
        self.assertEqual(r["confirmed_provider_day"], 1)
        self.assertEqual(r["records"][0]["new_publication"], "unestablished")
        self.assertFalse(r["records"][0]["promotion_eligible"])
        self.assertEqual(r["records"][0]["first_observed"], "unestablished")

    def test_version_bare_and_dedup_prior(self):
        r = assemble([page([row("2612.12345v1"), row("2612.12345v2"), row()]), page([], 1)],
                     prior=["arxiv:2612.12345v3"])
        self.assertEqual(r["unique_identities"], 1)
        self.assertEqual(r["records"][0]["versions"], [1, 2])
        self.assertTrue(r["records"][0]["version_unknown"])
        self.assertEqual(r["records"][0]["prior_lineage"], "seen_in_supplied_prior_ids")
        self.assertIn("repeated_canonical_identity", r["issues"])
        self.assertFalse(r["records"][0]["promotion_eligible"])
        r = assemble([page([row()])], prior=[])
        self.assertEqual(r["records"][0]["prior_lineage"], "not_in_supplied_prior_ids_not_first_seen_proof")

    def test_missing_and_mismatch_no_false_day_membership(self):
        for curated in (None, "2027-01-04", "2026-12-31", "bad:token", "2027-02-30", "2027-01-01T00:00:00"):
            p = page([row(curated=curated)])
            self.assertNotEqual(p.rows[0].requested_day_membership, "confirmed_provider_day")
            self.assertEqual(assemble([p])["confirmed_provider_day"], 0)
        p = page([row(curated=None, submittedOnDailyAt=CURATED)])
        self.assertEqual(p.rows[0].requested_day_membership, "unknown")
        p = page([row(submittedOnDailyAt=PAST)])
        self.assertEqual(p.rows[0].curated_date_status, "conflicting_curated_metadata")

    def test_published_metadata_unknown_never_substitute_top_date(self):
        for value in (None, "2027-01-03", "garbage", "2027-01-01T10:00:00-00:00", "2027-01-01T10:00:00+00:60"):
            p = page([row(published=value)])
            self.assertIsNone(p.rows[0].hf_paper_reported_day)
            self.assertEqual(p.rows[0].top_published_day_uninterpreted, "2026-12-30")
            self.assertEqual(assemble([p])["confirmed_provider_day"], 1)
            self.assertIn("unknown_or_inconsistent_paper_date", assemble([p])["issues"])

    def test_timestamp_day_conversion_and_future_bound(self):
        p = page([row(curated="2026-12-31T19:00:00-05:00")])
        self.assertEqual(p.rows[0].hf_curated_day, DAY)
        p = page([row(curated="2027-01-02T11:06:24Z")])
        self.assertEqual(p.rows[0].curated_date_status, "post_observation")
        self.assertIsNone(p.rows[0].hf_curated_day)
        p = page([row(published="2027-01-02")])
        self.assertEqual(p.rows[0].paper_date_status, "reported_day_after_curation_not_event_proof")

    def test_invalid_ids_and_conflicts(self):
        for bad in ("2613.55555", "2612.00000", "2612.1234", "2612.12345v0", "2712.12345", "https://example.com/token", "２６１２.１２３４５"):
            self.assertEqual(page([row(bad)]).rejected_rows, 1)
        self.assertEqual(arxiv_identity("0704.0001v3"), ("0704.0001", 3))
        self.assertEqual(page([row(id="2612.12345v1", arxivId="2612.12345v2")]).rejected_rows, 1)
        self.assertEqual(page([row(id="2612.12345", arxivId="2612.12346")]).rejected_rows, 1)
        self.assertEqual(page([row(id="2612.12345", arxivId="2612.12345v2")]).rows[0].version, None)

    def test_short_response_not_complete_and_explicit_empty_terminal(self):
        for link in (True, False, None):
            r = assemble([page([row()], link=link)])
            self.assertEqual(r["status"], "partial")
            self.assertIn("terminal_page_not_established", r["issues"])
        r = assemble([page([row()]), page([], 1)])
        self.assertEqual(r["status"], "bounded_page_traversal_exhausted_not_global_coverage")
        self.assertEqual(r["global_coverage"], "unassessed")
        self.assertEqual(r["source_authentication"], "unassessed")
        self.assertEqual(r["semantic_support"], "unassessed")
        self.assertEqual(assemble([page([], link=True)])["status"], "partial")

    def test_caps_gaps_and_repeated_ids(self):
        p = [page([row(f"2612.{i+1:05d}")], i, limit=1, link=True) for i in range(MAX_PAGES)]
        self.assertIn("page_cap_reached", assemble(p, limit=1)["issues"])
        with self.assertRaises(ValueError):
            assemble([page([], 1)])
        with self.assertRaises(ValueError):
            request_url(DAY, MAX_PAGES, 100)
        r = assemble([page([row()]), page([row()], 1), page([], 2)])
        self.assertEqual(r["unique_identities"], 1)
        self.assertIn("repeated_canonical_identity", r["issues"])
        self.assertEqual(r["status"], "partial")

    def test_observation_and_request_cutoff(self):
        with self.assertRaises(ValueError):
            assemble([page([row()])], cutoff="2027-01-02T11:06:23.403278Z")
        with self.assertRaises(ValueError):
            parse_page(b"[]", day="2027-01-03", page=0, limit=100, observed_by=OBSERVED)
        with self.assertRaises(ValueError):
            assemble([replace(page([]), requested_day="2026-12-30")])
        with self.assertRaises(ValueError):
            request_url("2027-02-30", 0, 1)

    def test_byte_bounds_duplicate_json_flat_shape_and_cap(self):
        for raw in (b"[" * 1000, b" " * (MAX_BYTES + 1), b'{"paper":[]}', b'[{"paper":{"id":"2612.12345","id":"2612.12346"}}]', b"[NaN]"):
            with self.assertRaises(ValueError):
                parse_page(raw, day=DAY, page=0, limit=100, observed_by=OBSERVED)
        self.assertEqual(page([{"id": "2612.12345", "publishedAt": PAST}]).rejected_rows, 1)
        with self.assertRaises(ValueError):
            page([row(), row()], limit=1)

    def test_forged_empty_page_observed_before_requested_day(self):
        p = replace(page([]), observed_by="2026-12-31T23:59:59Z")
        with self.assertRaisesRegex(ValueError, "requested day after observation bound"):
            assemble([p])

    def test_forged_page_fields_fail_closed(self):
        p = page([row()])
        for altered in (replace(p, url="https://example.com/unsafe"), replace(p, row_count=4),
                        replace(p, raw_response_sha256="secret"),
                        replace(p, rows=(replace(p.rows[0], hf_curated_day="SECRET"),)),
                        replace(p, rows=(replace(p.rows[0], requested_day_membership="unknown"),))):
            with self.assertRaises(ValueError):
                assemble([altered])

    def test_real_projection_pinned_and_expected_receipt(self):
        raw = (Path(__file__).resolve().parents[1] / "replays/hf-daily-papers-2027-01-01/metadata_projection.json").read_bytes()
        expected = "a7d516b95102861d1b7fbf7db75b3f3b2e23aaed47ebe268c544f7211cb30dcd"
        self.assertEqual(sha256(raw).hexdigest(), expected)
        p = parse_metadata_projection(raw, day=DAY, page=0, limit=100, expected_projection_sha256=expected)
        self.assertEqual(p.digest_status, "reported_raw_digest_not_recomputed")
        self.assertEqual(p.row_count, 21)
        r = assemble([p])
        self.assertEqual(r["confirmed_provider_day"], 21)
        self.assertEqual(r["status"], "partial")
        self.assertTrue(all(x["receipts"][0]["hf_paper_reported_day"] < DAY for x in r["records"]))
        with self.assertRaises(ValueError):
            parse_metadata_projection(raw+b"\n", day=DAY, page=0, limit=100, expected_projection_sha256=expected)
