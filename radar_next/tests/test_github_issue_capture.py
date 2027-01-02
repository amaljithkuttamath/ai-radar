"""Synthetic metadata-only test cases. No repository API or real rows."""

import json
import unittest
from dataclasses import asdict, replace
from hashlib import sha256

from radar_next.github_issue_capture import (
    Capture,
    collect,
    endpoint,
    root,
    utc,
    MAX_PAGE_BYTES,
    MAX_TOTAL_BYTES,
    MAX_CURSOR_LENGTH,
)

REPO = "openai/codex"
START = "2035-01-01T12:00:00Z"
END = "2035-01-02T12:00:00Z"
OBS = "2035-01-02T13:00:00Z"
OLD = "2035-01-01T11:00:00Z"
MID = "2035-01-02T00:00:00Z"
LATER = "2035-01-02T12:30:00Z"


def issue(n=1, ident=101, created=MID, updated=MID, pr=False):
    return dict(
        id=ident,
        number=n,
        created_at=created,
        updated_at=updated,
        html_url=f"https://github.com/{REPO}/{'pull' if pr else 'issues'}/{n}",
        has_pull_request=pr,
    )


def comment(n=1, ident=201, created=MID, updated=MID, pr=False):
    return dict(
        id=ident,
        issue_url=root(REPO) + f"/{n}",
        created_at=created,
        updated_at=updated,
        html_url=f"https://github.com/{REPO}/{'pull' if pr else 'issues'}/{n}#issuecomment-{ident}",
    )


def page(lane, rows, index=1, *, next_page=None, headers=(), status=200, observed=OBS, sort_rows=True):
    if sort_rows and isinstance(rows, list):
        rows = sorted(rows, key=lambda row: utc(row.get("updated_at", OLD)), reverse=True)
    if next_page is not None:
        headers = (("link", f'<{endpoint(REPO, lane, utc(START), next_page)}>; rel="next"'),)
    return Capture(
        endpoint(REPO, lane, utc(START), index),
        status,
        observed,
        headers,
        json.dumps(rows, separators=(",", ":")).encode(),
    )


def parent(row, *, status=200, headers=()):
    return Capture(
        root(REPO) + f"/{row['number']}",
        status,
        OBS,
        headers,
        json.dumps(row, separators=(",", ":")).encode(),
    )


def run(issues=(), comments=(), lookups=(), cap=10, start=START, end=END):
    return collect(
        REPO, start=start, end=end, issues=issues, comments=comments, parent_lookups=lookups, page_cap=cap
    )


class TestIssueCapture(unittest.TestCase):
    def test_new_old_activity_and_groups(self):
        i = page("issues", [issue(), issue(2, 102, OLD, MID), issue(3, 103, OLD, LATER)])
        c = page("comments", [comment(), comment(1, 202, OLD, MID), comment(2, 203, MID, MID)])
        # A comment cannot predate its parent, even when its update is in-window.
        rec = run((i,), (c,))
        self.assertEqual(rec.status, "partial_or_inconsistent")
        self.assertEqual(rec.counts["inconsistent_parent_comments"], 1)
        # Replace the historical comment with a logically valid one on old issue 2.
        c = page("comments", [comment(), comment(2, 202, OLD, MID), comment(2, 203)])
        rec = run((i,), (c,))
        self.assertEqual(rec.status, "bounded_pagination_traversed")
        self.assertEqual(rec.source_completeness, "unassessed")
        self.assertFalse(rec.publication_eligible)
        self.assertEqual(
            {
                k: rec.counts[k]
                for k in (
                    "new_issue",
                    "issue_activity_observed",
                    "issue_outside_window",
                    "new_comment",
                    "comment_update_observed",
                )
            },
            {
                "new_issue": 1,
                "issue_activity_observed": 1,
                "issue_outside_window": 1,
                "new_comment": 2,
                "comment_update_observed": 1,
            },
        )
        self.assertEqual(len({e.group_id for e in rec.events}), 2)
        self.assertEqual(len({e.event_id for e in rec.events}), 5)
        self.assertEqual({e.source_reported_field for e in rec.events}, {"created_at", "updated_at"})
        self.assertEqual(rec.captures[0].metadata_sha256, sha256(i.metadata).hexdigest())
        self.assertTrue(all(e.parent_locators for e in rec.events if "comment" in e.event_type))

    def test_window_boundaries_and_future(self):
        rows = [
            issue(1, 101, START, START),
            issue(2, 102, END, END),
            issue(3, 103, "2035-01-01T12:00:00.000001Z", MID),
            issue(4, 104, OLD, END),
            issue(5, 105, OLD, LATER),
            issue(6, 106, OBS, "2035-01-02T13:00:00.000001Z"),
        ]
        rec = run((page("issues", rows),), (page("comments", []),))
        self.assertEqual({e.issue_number for e in rec.events}, {2, 3, 4})
        self.assertEqual(rec.counts["issue_outside_window"], 1)
        self.assertIn("invalid_metadata_row", rec.reasons)
        self.assertEqual(rec.status, "partial_or_inconsistent")
        self.assertEqual(rec.events[0].issue_number, 3)

    def test_pr_and_explicit_parent_lookup(self):
        i = page("issues", [issue(1, 101, pr=True)])
        c = page("comments", [comment(1, 201, pr=True), comment(2, 202), comment(3, 203)])
        rec = run((i,), (c,), ((2, parent(issue(2, 102, OLD, MID))),))
        self.assertEqual(rec.counts["excluded_pr_issues"], 1)
        self.assertEqual(rec.counts["excluded_pr_comments"], 1)
        self.assertEqual(rec.counts["unknown_parent_comments"], 1)
        self.assertEqual(rec.events[0].issue_number, 2)
        self.assertEqual(rec.events[0].event_type, "new_comment")
        self.assertEqual(rec.events[0].parent_locators[0].url, root(REPO) + "/2")
        self.assertEqual(rec.comment_status, "partial_or_inconsistent")
        # Lookup of PR verifies exclusion even if not in current issue pages.
        rec = run(
            (page("issues", []),),
            (page("comments", [comment(2, 202, pr=True)]),),
            ((2, parent(issue(2, 102, OLD, MID, pr=True))),),
        )
        self.assertEqual(rec.status, "bounded_pagination_traversed")
        self.assertEqual(rec.counts["excluded_pr_comments"], 1)
        self.assertFalse(rec.events)

    def test_unknown_parent_and_wrong_lookup(self):
        c = (page("comments", [comment(7, 207)]),)
        for lookup in ((), ((7, parent(issue(8, 108))),), ((7, replace(parent(issue(7, 107)), status=429)),)):
            with self.subTest(lookup=bool(lookup)):
                rec = run((page("issues", []),), c, lookup)
                self.assertFalse(rec.events)
                self.assertEqual(rec.status, "partial_or_inconsistent")
                self.assertIn("unknown_comment_parent", rec.reasons)

    def test_pagination_sequential_and_actual_locators(self):
        i1 = page("issues", [issue()], next_page=2)
        i2 = page("issues", [issue(2, 102)], 2)
        # Preserve observed request URL order rather than reconstruct it.
        base, query = i2.url.split("?")
        i2 = replace(i2, url=base + "?" + "&".join(reversed(query.split("&"))))
        c1 = page("comments", [comment()], next_page=2)
        c2 = page("comments", [comment(2, 202)], 2)
        rec = run((i1, i2), (c1, c2))
        self.assertEqual(rec.status, "bounded_pagination_traversed")
        self.assertEqual(len(rec.events), 4)
        self.assertEqual(rec.captures[1].request_url, i2.url)
        self.assertTrue(any(loc.url == i2.url for e in rec.events for loc in e.source_locators))
        self.assertEqual(rec.captures[0].next_page, 2)

    def test_missing_cap_header_and_bad_next(self):
        i1 = page("issues", [issue()], next_page=2)
        cases = [
            ((i1,), 10, "missing_continuation_page"),
            ((i1,), 1, "page_cap_reached"),
            ((page("issues", [], next_page=3),), 10, "invalid_or_unavailable_continuation"),
            ((page("issues", [], headers=None),), 10, "invalid_or_unavailable_continuation"),
            (
                (page("issues", []), page("issues", [issue()], 2)),
                10,
                "unexpected_page_after_terminal_or_invalid_header",
            ),
            ((i1, page("issues", [issue(2, 102)], 3)), 10, "wrong_request_url"),
        ]
        for pages, cap, reason in cases:
            with self.subTest(reason=reason):
                rec = run(pages, (page("comments", []),), cap=cap)
                self.assertEqual(rec.status, "partial_or_inconsistent")
                self.assertIn(reason, rec.reasons)
        i1 = page(
            "issues", [], headers=(("link", f'<{endpoint(REPO, "issues", utc(START), 2)}>; rel="last"'),)
        )
        self.assertIn("invalid_or_unavailable_continuation", run((i1,), (page("comments", []),)).reasons)

    def test_429_and_missing_lane(self):
        c = page("comments", [], status=429, headers=(("retry-after", "60"), ("x-ratelimit-remaining", "0")))
        rec = run((page("issues", [issue()]),), (c,))
        self.assertEqual(rec.status, "partial_or_inconsistent")
        self.assertIn("rate_limited_429", rec.reasons)
        self.assertEqual(len(rec.events), 1)
        self.assertEqual(dict(rec.captures[-1].headers)["retry-after"], "60")
        rec = run((page("issues", []),), ())
        self.assertIn("missing_initial_page", rec.reasons)

    def test_duplicate_identical_retains_all_locators(self):
        i1, i2 = page("issues", [issue()], next_page=2), page("issues", [issue()], 2)
        c1, c2 = page("comments", [comment()], next_page=2), page("comments", [comment()], 2)
        rec = run((i1, i2), (c1, c2))
        self.assertEqual(rec.status, "partial_or_inconsistent")
        self.assertEqual(len(rec.events), 2)
        self.assertEqual([len(e.source_locators) for e in rec.events], [2, 2])
        self.assertIn("duplicate_issue_observation_overlap", rec.reasons)
        self.assertIn("duplicate_comment_observation_overlap", rec.reasons)

    def test_conflicting_duplicate_native_issue_and_comment(self):
        cases = [
            ([issue(), issue(2, 101)], [comment()], "conflicting_issue_identity"),
            ([issue(), issue(1, 102)], [comment()], "conflicting_issue_identity"),
            ([issue(), issue(updated=END)], [comment()], "conflicting_issue_identity"),
            ([issue()], [comment(), comment(1, 201, updated=END)], "conflicting_comment_identity"),
            ([issue(), issue(2, 102)], [comment(), comment(2, 201)], "conflicting_comment_identity"),
        ]
        for issues, comments, reason in cases:
            with self.subTest(reason=reason):
                rec = run((page("issues", issues),), (page("comments", comments),))
                self.assertFalse(rec.events)
                self.assertEqual(rec.status, "partial_or_inconsistent")
                self.assertIn(reason, rec.reasons)

    def test_invalid_url_or_private_fields_never_echoed(self):
        dangerous = "synthetic-invalid-private-field"
        raw = issue()
        raw["body"] = dangerous
        good = issue(2, 102)
        malformed = replace(page("issues", [raw, good]), raw_api_sha256="a" * 64)
        rec = run((malformed,), (page("comments", []),))
        self.assertEqual(len(rec.events), 1)
        self.assertEqual(rec.events[0].issue_number, 2)
        self.assertNotIn(dangerous, json.dumps(asdict(rec)))
        self.assertEqual(rec.captures[0].caller_raw_api_sha256_unverified, "a" * 64)
        wrong = replace(page("issues", [issue()]), url=f"https://invalid.example/{dangerous}")
        rec = run((wrong,), (page("comments", []),))
        self.assertFalse(rec.events)
        self.assertNotIn(dangerous, json.dumps(asdict(rec)))
        invalid_link = replace(
            page("issues", [issue()]),
            headers=(("link", f'<https://invalid.example/{dangerous}>; rel="next"'),),
        )
        rec = run((invalid_link,), (page("comments", []),))
        self.assertEqual(rec.status, "partial_or_inconsistent")
        self.assertNotIn(dangerous, json.dumps(asdict(rec)))

    def test_invalid_bounds_input_and_time(self):
        with self.assertRaises(ValueError):
            collect("other/repo", start=START, end=END, issues=(), comments=())
        for start, end in ((END, START), (START.replace("Z", ""), END), (START, END.replace("Z", "+01:00"))):
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                run(start=start, end=end)
        with self.assertRaises(ValueError):
            run(cap=True)
        with self.assertRaises(ValueError):
            run((page("issues", []), page("issues", [], 2)), cap=1)
        oversize = replace(page("issues", []), metadata=b"x" * (MAX_PAGE_BYTES + 1))
        rec = run((oversize,), (page("comments", []),))
        self.assertIsNone(rec.captures[0].metadata_sha256)
        self.assertIn("metadata_bound_exceeded_or_invalid", rec.reasons)
        rec = run((page("issues", [issue()], observed=START),), (page("comments", []),))
        self.assertFalse(rec.events)
        self.assertIn("invalid_observation_time", rec.reasons)

    def test_malformed_nested_rows_and_bool_ids(self):
        a = issue()
        a["id"] = True
        b = issue(2, 102)
        b.pop("has_pull_request")
        for data in (json.dumps([a, b]).encode(), b'[{"id":1,"id":1}]', b"[[[[]]]]", b"[NaN]", b"\xff"):
            with self.subTest(data=data):
                rec = run((replace(page("issues", []), metadata=data),), (page("comments", []),))
                self.assertFalse(rec.events)
                self.assertEqual(rec.status, "partial_or_inconsistent")

    def test_observation_sequence_and_parent_metadata_consistency(self):
        i1 = page("issues", [issue()], next_page=2)
        i2 = page("issues", [issue(2, 102)], 2, observed="2035-01-02T12:59:59Z")
        rec = run((i1, i2), (page("comments", []),))
        self.assertIn("page_observation_order_regressed", rec.reasons)
        self.assertEqual([e.issue_number for e in rec.events], [1])
        c = page("comments", [comment(pr=True)])
        rec = run((page("issues", [issue()]),), (c,))
        self.assertIn("inconsistent_comment_parent", rec.reasons)
        self.assertEqual(len(rec.events), 1)

    def test_event_identity_canonical_utc_and_after_end_activity(self):
        a = issue(updated=END)
        b = issue(updated=END.replace("Z", "+00:00"))
        x = run((page("issues", [a]),), (page("comments", []),))
        y = run((page("issues", [b]),), (page("comments", []),))
        self.assertEqual(x.events[0].event_id, y.events[0].event_id)
        self.assertNotEqual(x.captures[0].metadata_sha256, y.captures[0].metadata_sha256)
        row = issue(created=MID, updated=LATER)
        rec = run((page("issues", [row]),), (page("comments", []),))
        self.assertEqual(rec.events[0].event_type, "new_issue")

    def test_comment_boundary_future_and_old_activity(self):
        i = page("issues", [issue(created=OLD, updated=END)])
        rows = [
            comment(1, 201, START, START),
            comment(1, 202, END, END),
            comment(1, 203, OLD, END),
            comment(1, 204, OLD, LATER),
            comment(1, 205, MID, "2035-01-02T13:00:01Z"),
        ]
        rec = run((i,), (page("comments", rows),))
        cev = [e for e in rec.events if "comment" in e.event_type]
        self.assertEqual({e.native_id for e in cev}, {202, 203})
        self.assertEqual(rec.counts["comment_outside_window"], 1)
        self.assertEqual(rec.captures[1].rejected_row_count, 2)
        self.assertEqual(rec.status, "partial_or_inconsistent")

    def test_total_byte_bound_and_unverified_raw_assertion(self):
        huge = replace(page("issues", []), metadata=b"x" * MAX_PAGE_BYTES)
        # 21 individually bounded captures exceed the total byte limit.
        self.assertGreater(21 * MAX_PAGE_BYTES, MAX_TOTAL_BYTES)
        with self.assertRaises(ValueError):
            run((huge,) * 10, (huge,) * 10, ((8, huge),))
        invalid = replace(page("issues", [issue()]), raw_api_sha256="not-a-hash")
        rec = run((invalid,), (page("comments", []),))
        self.assertFalse(rec.events)
        self.assertIsNone(rec.captures[0].caller_raw_api_sha256_unverified)
        self.assertIn("invalid_raw_hash_assertion", rec.reasons)

    def test_terminal_link_retained_for_valid_header_with_bad_row(self):
        i1 = page("issues", [issue()], next_page=2)
        i2 = page(
            "issues",
            [{"id": 999}],
            2,
            headers=(("link", f'<{endpoint(REPO, "issues", utc(START), 1)}>; rel="prev"'),),
        )
        rec = run((i1, i2), (page("comments", []),))
        self.assertEqual(rec.status, "partial_or_inconsistent")
        self.assertEqual(dict(rec.captures[1].headers)["link"], dict(i2.headers)["link"])
        self.assertEqual(rec.captures[1].rejected_row_count, 1)

    def test_request_since_strict_and_fractional_start_floor(self):
        i = page("issues", [issue(created=OLD, updated=OLD), issue(2, 102, START, START)])
        rec = run((i,), (page("comments", []),))
        self.assertEqual(rec.status, "partial_or_inconsistent")
        self.assertIn("row_not_after_requested_since", rec.reasons)
        self.assertFalse(rec.events)
        self.assertEqual(rec.captures[0].rejected_row_count, 2)
        start = "2035-01-01T12:00:00.000005Z"
        i = page("issues", [issue(created=OLD, updated="2035-01-01T12:00:00.000001Z")])
        rec = run((i,), (page("comments", []),), start=start)
        self.assertEqual(rec.status, "bounded_pagination_traversed")
        self.assertEqual(rec.counts["issue_outside_window"], 1)

    def test_order_contradictions_within_and_across_pages(self):
        i1 = page("issues", [issue(updated=MID), issue(2, 102, updated=END)], sort_rows=False)
        rec = run((i1,), (page("comments", []),))
        self.assertIn("updated_descending_order_contradiction", rec.reasons)
        self.assertFalse(rec.events)
        i1 = page("issues", [issue(updated=MID)], next_page=2)
        i2 = page("issues", [issue(2, 102, updated=END)], 2)
        rec = run((i1, i2), (page("comments", []),))
        self.assertIn("updated_descending_order_contradiction", rec.reasons)
        self.assertFalse(rec.events)
        # Exact update ties are allowed.
        i2 = page("issues", [issue(2, 102, updated=MID)], 2)
        self.assertEqual(run((i1, i2), (page("comments", []),)).status, "bounded_pagination_traversed")
        c1 = page("comments", [comment(updated=MID), comment(1, 202, updated=END)], sort_rows=False)
        rec = run((page("issues", [issue()]),), (c1,))
        self.assertIn("updated_descending_order_contradiction", rec.reasons)
        self.assertEqual(len(rec.events), 1)

    def test_observation_high_watermark(self):
        i1 = page("issues", [issue()], next_page=2, observed="2035-01-02T14:00:00Z")
        i2 = page("issues", [issue(2, 102)], 2, next_page=3, observed="2035-01-02T13:30:00Z")
        i3 = page("issues", [issue(3, 103)], 3, next_page=4, observed="2035-01-02T13:45:00Z")
        i4 = page("issues", [issue(4, 104)], 4, observed="2035-01-02T14:00:00Z")
        rec = run((i1, i2, i3, i4), (page("comments", []),))
        self.assertEqual(rec.status, "partial_or_inconsistent")
        self.assertIn("page_observation_order_regressed", rec.reasons)
        self.assertEqual({e.issue_number for e in rec.events}, {1, 4})

    @staticmethod
    def alias(lane, page_number, cursor=None):
        url = endpoint(REPO, lane, utc(START), page_number).replace(
            "/repos/openai/codex/", "/repositories/965415649/"
        )
        if cursor is not None:
            url += "&after=" + cursor
        return url

    @staticmethod
    def next_link(capture, url):
        return replace(capture, headers=(("link", f'<{url}>; rel="next"'),))

    def test_exact_alias_cursor_chain_and_binding(self):
        u2, u3 = self.alias("issues", 2, "opaque_A%3D%3D"), self.alias("issues", 3, "opaque_B")
        i1 = self.next_link(page("issues", [issue()]), u2)
        path, query = u2.split("?")
        # Canonically equivalent query order/encoding; same exact pinned alias path and cursor.
        actual2 = path + "?" + "&".join(reversed(query.split("&"))).replace("%3D", "%3d")
        i2 = self.next_link(replace(page("issues", [issue(2, 102)], 2), url=actual2), u3)
        i3 = replace(page("issues", [issue(3, 103)], 3), url=u3)
        c2 = self.alias("comments", 2)
        c1 = self.next_link(page("comments", [comment()]), c2)
        c2cap = replace(page("comments", [comment(2, 202)], 2), url=c2)
        rec = run((i1, i2, i3), (c1, c2cap))
        self.assertEqual(rec.status, "bounded_pagination_traversed")
        self.assertEqual(len(rec.events), 5)
        self.assertEqual(rec.captures[0].next_url, u2)
        self.assertEqual(rec.captures[1].request_url, actual2)
        self.assertEqual(rec.captures[2].request_url, u3)

    def test_wrong_alias_host_lane_query_and_cursor(self):
        valid = self.alias("issues", 2, "opaque_A")
        bad = (
            valid.replace("965415649", "965415650"),
            valid.replace("api.github.com", "invalid.example"),
            valid.replace("/issues?", "/issues/comments?"),
            valid.replace("sort=updated", "sort=created"),
            valid.replace("direction=desc", "direction=asc"),
            valid.replace("state=all", "state=open"),
            valid.replace("per_page=100", "per_page=99"),
            valid.replace("page=2", "page=3"),
            valid + "&after=opaque_B",
            valid.replace("opaque_A", "a" * (MAX_CURSOR_LENGTH + 1)),
            valid.replace("opaque_A", "unsafe%0A"),
            valid + "&secret=opaque",
        )
        for url in bad:
            with self.subTest(url=url):
                rec = run((self.next_link(page("issues", [issue()]), url),), (page("comments", []),))
                self.assertEqual(rec.status, "partial_or_inconsistent")
                self.assertIn("invalid_or_unavailable_continuation", rec.reasons)
                self.assertIsNone(rec.captures[0].next_url)

    def test_prior_link_required_not_fabricated(self):
        u2 = self.alias("issues", 2, "opaque_A")
        i1 = self.next_link(page("issues", [issue()]), u2)
        for altered in (
            u2.replace("opaque_A", "opaque_B"),
            u2.replace("/repositories/965415649/", "/repos/openai/codex/"),
            u2.replace("&after=opaque_A", ""),
            u2.replace("since=", "since=2030-01-01T00%3A00%3A00Z&original="),
        ):
            with self.subTest(altered=altered):
                i2 = replace(page("issues", [issue(2, 102)], 2), url=altered)
                rec = run((i1, i2), (page("comments", []),))
                self.assertIn("wrong_request_url", rec.reasons)
                self.assertEqual({e.issue_number for e in rec.events}, {1})
        rec = run((i1,), (page("comments", []),))
        self.assertIn("missing_continuation_page", rec.reasons)
        rec = run((i1,), (page("comments", []),), cap=1)
        self.assertIn("page_cap_reached", rec.reasons)
        bad_initial = replace(page("issues", [issue()]), url=self.alias("issues", 1, "opaque_A"))
        self.assertFalse(run((bad_initial,), (page("comments", []),)).events)

    def test_cursor_reuse_loop_duplicate_relation_and_mode_loss(self):
        u2 = self.alias("issues", 2, "opaque_A")
        u3 = self.alias("issues", 3, "opaque_B")
        i1 = self.next_link(page("issues", [issue()]), u2)
        i2 = self.next_link(replace(page("issues", [issue(2, 102)], 2), url=u2), u3)
        for u4 in (
            self.alias("issues", 4, "opaque_A"),
            self.alias("issues", 4, "opaque_B"),
            self.alias("issues", 4),
        ):
            i3 = self.next_link(replace(page("issues", [issue(3, 103)], 3), url=u3), u4)
            rec = run((i1, i2, i3), (page("comments", []),))
            self.assertIn("invalid_or_unavailable_continuation", rec.reasons)
            self.assertIsNone(rec.captures[2].next_url)
        dup = replace(i1, headers=(("link", f'<{u2}>; rel="next", <{u2}>; rel="next"'),))
        self.assertIn("invalid_or_unavailable_continuation", run((dup,), (page("comments", []),)).reasons)
        other_rel = replace(i1, headers=(("link", f'<{u2}>; rel="last"'),))
        self.assertIn(
            "invalid_or_unavailable_continuation", run((other_rel,), (page("comments", []),)).reasons
        )

    def test_backward_cursor_only_valid_prev_never_returned(self):
        u2 = self.alias("issues", 2, "forward_A")
        u3 = self.alias("issues", 3, "forward_B")
        prev = self.alias("issues", 1) + "&before=backward_A%3D"
        i1 = self.next_link(page("issues", [issue()]), u2)
        i2 = replace(
            page("issues", [issue(2, 102)], 2),
            url=u2,
            headers=(("link", f'<{u3}>; rel="next", <{prev}>; rel="prev"'),),
        )
        rec = run((i1, i2), (), cap=2)
        self.assertEqual(rec.issue_status, "partial_or_inconsistent")
        self.assertIn("page_cap_reached", rec.reasons)
        self.assertIn("missing_initial_page", rec.reasons)
        self.assertEqual(rec.captures[1].next_url, u3)
        self.assertEqual(rec.captures[1].next_page, 3)
        self.assertEqual(len(rec.events), 2)
        i3 = replace(page("issues", [issue(3, 103)], 3), url=u3)
        rec = run((i1, i2, i3), (page("comments", []),))
        self.assertEqual(rec.status, "bounded_pagination_traversed")
        self.assertEqual(len(rec.events), 3)
        # A backward Link is never a valid requested forward page.
        i3 = replace(i3, url=prev)
        rec = run((i1, i2, i3), (page("comments", []),))
        self.assertIn("wrong_request_url", rec.reasons)
        self.assertEqual(len(rec.events), 2)

    def test_bad_backward_link_directions_queries_and_bounds(self):
        u2 = self.alias("issues", 2, "forward_A")
        u3 = self.alias("issues", 3, "forward_B")
        prev = self.alias("issues", 1) + "&before=backward_A"
        i1 = self.next_link(page("issues", [issue()]), u2)
        bad_prev = [
            prev.replace("page=1", "page=2"),
            prev.replace("965415649", "965415650"),
            prev.replace("api.github.com", "invalid.example"),
            prev.replace("/issues?", "/issues/comments?"),
            prev.replace("sort=updated", "sort=created"),
            prev + "&before=duplicate",
            prev + "&after=conflicting",
            prev.replace("backward_A", "x" * (MAX_CURSOR_LENGTH + 1)),
            prev.replace("backward_A", "unsafe%0A"),
        ]
        for bad in bad_prev:
            i2 = replace(
                page("issues", [issue(2, 102)], 2),
                url=u2,
                headers=(("link", f'<{u3}>; rel="next", <{bad}>; rel="prev"'),),
            )
            rec = run((i1, i2), (page("comments", []),))
            with self.subTest(bad=bad):
                self.assertIn("invalid_or_unavailable_continuation", rec.reasons)
                self.assertIsNone(rec.captures[1].next_url)
        for rel, index in (("next", 3), ("last", 3), ("first", 1)):
            bad = self.alias("issues", index) + "&before=backward_A"
            i2 = replace(
                page("issues", [issue(2, 102)], 2), url=u2, headers=(("link", f'<{bad}>; rel="{rel}"'),)
            )
            rec = run((i1, i2), (page("comments", []),))
            self.assertIn("invalid_or_unavailable_continuation", rec.reasons)


if __name__ == "__main__":
    unittest.main()
