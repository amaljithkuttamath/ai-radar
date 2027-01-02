import json
import unittest
from datetime import datetime, timezone
from urllib.parse import quote

from radar_next.primary_releases import MAX_BYTES, Capture
from radar_next.release_events import (
    VendorSchema,
    activities,
    compare_ref_observations,
    export_metadata,
    github,
    hf_refs,
    safe_github_tag,
    vendor_notes,
)

UTC = timezone.utc
OBS = datetime(2030, 1, 4, 12, tzinfo=UTC)
START = datetime(2030, 1, 2, 12, tzinfo=UTC)
END = OBS
GH = "https://api.github.com/repos/vllm-project/vllm/releases?per_page=5"


def raw(value):
    return json.dumps(value).encode()


def release(**kw):
    return dict(
        {
            "id": 1,
            "tag_name": "v1.0",
            "html_url": "https://github.com/vllm-project/vllm/releases/tag/v1.0",
            "draft": False,
            "prerelease": False,
            "created_at": "2029-12-01T00:00:00Z",
            "published_at": "2030-01-03T10:00:00Z",
            "pushed_at": "2030-01-04T10:00:00Z",
        },
        **kw,
    )


class Tests(unittest.TestCase):
    def test_github_event_not_activity(self):
        out = github(Capture(GH, 200, OBS, raw([release()]), False), start=START, end=END)
        self.assertEqual(out.stable_in_window_candidates, 1)
        e = out.events[0]
        self.assertEqual(e.event_date, "2030-01-03T10:00:00+00:00")
        self.assertEqual(e.event_date_field, "published_at")
        self.assertEqual(e.version, "v1.0")
        self.assertIsNone(e.version_commit)
        self.assertFalse(out.publication_eligible)
        self.assertEqual(out.verified_launches, "unassessed")

    def test_draft_prerelease_missing_date_and_duplicate(self):
        rows = [
            release(draft=True),
            release(
                id=2,
                tag_name="v2",
                html_url="https://github.com/vllm-project/vllm/releases/tag/v2",
                prerelease=True,
            ),
            release(
                id=3,
                tag_name="v3",
                html_url="https://github.com/vllm-project/vllm/releases/tag/v3",
                published_at=None,
            ),
        ]
        out = github(Capture(GH, 200, OBS, raw(rows), True), start=START, end=END)
        self.assertEqual(out.stable_in_window_candidates, 0)
        self.assertEqual(out.prerelease_in_window_candidates, 1)
        self.assertIsNone(out.events[0].event_date)
        self.assertFalse(out.events[2].primary_release_event_candidate)
        conflict = github(Capture(GH, 200, OBS, raw([release(), release()]), False), start=START, end=END)
        self.assertEqual(conflict.stable_in_window_candidates, 0)
        self.assertEqual(conflict.status, "partial_or_inconsistent")
        oversized = github(Capture(GH, 200, OBS, b"0" * (MAX_BYTES + 1), False), start=START, end=END)
        self.assertIsNone(oversized.capture_digest)

    def test_github_tag_ref_grammar(self):
        prefix = "https://github.com/vllm-project/vllm/releases/tag/"
        rejected = (
            "bad..tag",
            "bad.lock",
            "nested/foo.lock/bar",
            "a@{b",
            "/leading",
            "trailing/",
            "a//b",
            ".hidden",
            "release/.hidden",
            "release/x.",
            "a b",
            "a\\b",
            "a~b",
            "a^b",
            "a:b",
            "a?b",
            "a*b",
            "a[b",
            "@",
            "a\x01b",
            "a\x7fb",
            "a\u200bb",
        )
        for tag in rejected:
            with self.subTest(tag=tag):
                self.assertFalse(safe_github_tag(tag))
                row = release(tag_name=tag, html_url=prefix + quote(tag, safe="/"))
                out = github(Capture(GH, 200, OBS, raw([row]), False), start=START, end=END)
                self.assertEqual(out.status, "partial_or_inconsistent")
                self.assertEqual(out.rejected_rows, 1)
                self.assertEqual(out.stable_in_window_candidates, 0)
                self.assertFalse(out.events)
        for tag in ("v1.2.3", "release/v1.0", "release/β.2", "版本/模型"):
            with self.subTest(tag=tag):
                self.assertTrue(safe_github_tag(tag))
                row = release(tag_name=tag, html_url=prefix + quote(tag, safe=""))
                out = github(Capture(GH, 200, OBS, raw([row]), False), start=START, end=END)
                self.assertEqual(out.stable_in_window_candidates, 1)
                self.assertEqual(out.events[0].version, tag)

    def test_hf_refs_are_observations_not_releases(self):
        def proj(commit):
            return raw(
                {
                    "schema_version": 1,
                    "repo_id": "synthetic/model",
                    "repo_type": "model",
                    "tags": [{"name": "v1", "ref": "refs/tags/v1", "target_commit": commit}],
                    "branches": [{"name": "main", "ref": "refs/heads/main", "target_commit": "c" * 40}],
                }
            )

        out = hf_refs("synthetic/model", proj("a" * 40), OBS)
        self.assertEqual(len(out.events), 2)
        self.assertTrue(
            all(not e.primary_release_event_candidate and e.event_date is None for e in out.events)
        )
        later = hf_refs("synthetic/model", proj("b" * 40), datetime(2030, 1, 5, tzinfo=UTC))
        move = compare_ref_observations(out.events[0], later.events[0])
        self.assertTrue(move["target_changed"])
        self.assertFalse(move["release_event_inferred"])
        self.assertEqual(out.events[0].event_id, later.events[0].event_id)

    def test_hf_rejects_wrong_identity_and_ambiguous_refs(self):
        row = {"name": "v1", "ref": "refs/tags/v1", "target_commit": "a" * 40}
        p = {
            "schema_version": 1,
            "repo_id": "synthetic/model",
            "repo_type": "model",
            "tags": [
                row,
                row | {"target_commit": "b" * 40},
                row | {"name": "../bad", "ref": "refs/tags/../bad"},
            ],
            "branches": [],
        }
        out = hf_refs("synthetic/model", raw(p), OBS)
        self.assertEqual(out.rejected_rows, 1)
        self.assertTrue(all(e.time_status == "identity_conflict" for e in out.events))
        with self.assertRaises(ValueError):
            hf_refs("other/model", raw(p), OBS)

    def test_vendor_explicit_version_date_and_precision(self):
        spec = VendorSchema("fixture", "https://docs.example.invalid/releases.json", "/releases/")

        def row(**kw):
            return dict(
                {
                    "event_type": "release_note_published",
                    "product": "tool",
                    "native_note_id": "note1",
                    "version": "v1",
                    "publication_date": "2030-01-03",
                    "date_basis": "UTC_calendar_date",
                    "note_url": "https://docs.example.invalid/releases/note1",
                },
                **kw,
            )

        p = {
            "schema_version": 1,
            "publisher": "fixture",
            "records": [
                row(),
                row(
                    native_note_id="note2",
                    publication_date="2030-01-02",
                    note_url="https://docs.example.invalid/releases/note2",
                ),
                row(native_note_id="note3", publication_date=None),
                row(native_note_id="note6", date_basis="local_calendar_date_unknown_timezone"),
                row(native_note_id="note4", event_type="article"),
                row(native_note_id="note5", note_url="https://evil.invalid/releases/a"),
            ],
        }
        out = vendor_notes(spec, raw(p), OBS, start=START, end=END)
        self.assertEqual(out.release_note_in_window_candidates, 1)
        self.assertEqual(out.events[0].event_date, "2030-01-03")
        self.assertEqual(out.events[0].event_date_precision, "date")
        self.assertEqual(out.events[1].time_status, "date_precision_boundary_unknown")
        self.assertFalse(out.events[2].primary_release_event_candidate)
        self.assertEqual(out.events[3].time_status, "date_timezone_unknown")
        self.assertEqual(out.rejected_rows, 2)

    def test_activity_signals_separate(self):
        out = activities(
            "github_repository_search",
            raw(
                [
                    {
                        "full_name": "synthetic/tool",
                        "pushed_at": "2030-01-03T11:00:00Z",
                        "created_at": "2020-01-01T00:00:00Z",
                        "stargazers_count": 123,
                        "published_at": "2030-01-03T11:00:00Z",
                        "tag_name": "v1",
                    }
                ]
            ),
            OBS,
        )
        e = out.events[0]
        self.assertIsNone(e.event_date)
        self.assertIsNone(e.version)
        self.assertFalse(e.primary_release_event_candidate)
        self.assertEqual(e.activity_fields[0]["field"], "pushed_at")
        self.assertEqual(e.activity_fields[2]["value"], 123)
        hf = activities(
            "hf_model_trending",
            raw([{"id": "synthetic/model", "lastModified": "2030-01-03T11:00:00Z", "likes": 50}]),
            OBS,
        )
        self.assertEqual(hf.events[0].activity_fields[0]["field"], "lastModified")
        self.assertFalse(hf.events[0].primary_release_event_candidate)
        self.assertNotIn("raw_capture", export_metadata(out))


if __name__ == "__main__":
    unittest.main()
