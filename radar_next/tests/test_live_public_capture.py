"""Synthetic driver tests; never send a real request."""

import contextlib
from email.message import Message
from hashlib import sha256
import io
import json
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from radar_next import live_public_capture as d

START = "2000-01-01T00:00:00Z"
END = "2000-01-02T00:00:00Z"


class Response:
    def __init__(self, raw, status=200, rate="58", link=None):
        self.raw = raw
        self.status = status
        self.headers = Message()
        if rate is not None:
            self.headers["X-RateLimit-Remaining"] = rate
        if link is not None:
            self.headers["Link"] = link

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self, n):
        return self.raw[:n]


class FakeOpener:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.urls = []

    def open(self, req, timeout):
        self.urls.append(req.full_url)
        assert timeout == 12
        assert req.get_header("Authorization") is None
        return self.responses.pop(0)


class TestDriver(unittest.TestCase):
    def setUp(self):
        d.START, d.END = START, END
        d.requests = 0
        d.stop = False
        d.remaining = None
        d.driver_reasons = []
        d.TARGET_ISSUE = d.TARGET_COMMENT = None

    def url(self, lane="issues", page=1):
        return d.endpoint(d.REPO, lane, d.utc(START), page)

    def test_recursive_duplicate_and_nonfinite_stop_receipt(self):
        for raw in (
            b'[{"id":1,"id":2}]',
            b'[{"user":{"login":"one","login":"two"}}]',
            b'[{"x":NaN}]',
            b'[{"x":Infinity}]',
            b'[{"x":1e999}]',
        ):
            with self.subTest(raw=raw):
                self.setUp()
                fake = FakeOpener(Response(raw))
                with patch.object(d, "opener", fake):
                    cap = d.get(self.url(), "issues")
                    self.assertEqual(cap.metadata, b"")
                    self.assertEqual(cap.raw_api_sha256, sha256(raw).hexdigest())
                    self.assertTrue(d.stop)
                    self.assertIsNone(d.get(self.url("comments"), "comments"))
                    self.assertEqual(len(fake.urls), 1)
                    self.assertIn("projection_error", d.driver_reasons)

    def test_parent_number_canonical_and_no_request(self):
        prefix = d.root(d.REPO) + "/"
        for tail in (
            "²",
            "１２",
            "01",
            "0",
            "-1",
            "1/2",
            "9" * 5000,
            "9223372036854775808",
        ):
            with self.subTest(tail=tail[:20]):
                self.assertIsNone(d.parent_number(prefix + tail))
                fake = FakeOpener()
                with patch.object(d, "opener", fake), self.assertRaises(ValueError):
                    d.get(prefix + tail, "issues", True)
                self.assertFalse(fake.urls)
        self.assertEqual(d.parent_number(prefix + "9223372036854775807"), 2**63 - 1)

    def test_redirect_not_followed_and_http_stops(self):
        self.assertIsNone(
            d.NoRedirect().redirect_request(
                None, None, 302, "", {}, "https://invalid.example"
            )
        )
        fake = FakeOpener(Response(b"", status=302))
        with patch.object(d, "opener", fake):
            cap = d.get(self.url(), "issues")
            self.assertEqual(cap.status, 302)
            self.assertTrue(d.stop)
            self.assertIsNone(d.get(self.url("comments"), "comments"))
        self.assertEqual(len(fake.urls), 1)

    def test_rate_request_page_and_raw_bounds(self):
        for rate in ("14", "²", None):
            self.setUp()
            fake = FakeOpener(Response(b"[]", rate=rate))
            with patch.object(d, "opener", fake):
                d.get(self.url(), "issues")
                self.assertIsNone(d.get(self.url("comments"), "comments"))
                self.assertEqual(len(fake.urls), 1)
        self.setUp()
        fake = FakeOpener()
        d.requests = 8
        with patch.object(d, "opener", fake):
            self.assertIsNone(d.get(self.url(), "issues"))
        self.assertFalse(fake.urls)
        self.setUp()
        fake = FakeOpener(Response(b"x" * (d.MAX_RAW + 1)))
        with patch.object(d, "opener", fake):
            cap = d.get(self.url(), "issues")
        self.assertTrue(d.stop)
        self.assertIsNone(cap.raw_api_sha256)
        self.assertIn("raw_response_cap", d.driver_reasons)
        self.setUp()
        fake = FakeOpener(
            Response(b"[]", link=f'<{self.url(page=2)}>; rel="next"'),
            Response(b"[]", link=f'<{self.url(page=3)}>; rel="next"'),
        )
        with patch.object(d, "opener", fake):
            self.assertEqual(len(d.pages("issues")), 2)
        self.assertEqual(fake.urls, [self.url(), self.url(page=2)])

    def test_duplicate_or_malformed_parent_rate_headers_stop(self):
        for malformed in ("duplicate", "invalid", "duplicate_link"):
            self.setUp()
            resp = Response(b"{}", rate="58" if malformed != "invalid" else "²")
            if malformed == "duplicate":
                resp.headers["X-RateLimit-Remaining"] = "59"
            if malformed == "duplicate_link":
                resp.headers["Link"] = "x"
                resp.headers["Link"] = "y"
            fake = FakeOpener(resp)
            with patch.object(d, "opener", fake):
                cap = d.get(d.root(d.REPO) + "/1", "issues", True)
                self.assertIsNone(cap.headers)
                self.assertTrue(d.stop)
                self.assertIsNone(d.get(d.root(d.REPO) + "/2", "issues", True))
            self.assertEqual(len(fake.urls), 1)
            self.assertIn("invalid_or_ambiguous_headers", d.driver_reasons)

    def test_retry_after_on_success_stops_unless_exact_zero(self):
        for value in ("1", "60", "00", "Sat, 02 Jan 2027 12:00:00 GMT"):
            self.setUp()
            resp = Response(b"[]", status=200)
            resp.headers["Retry-After"] = value
            fake = FakeOpener(resp)
            with patch.object(d, "opener", fake):
                cap = d.get(self.url(), "issues")
                self.assertEqual(cap.status, 200)
                self.assertTrue(d.stop)
                self.assertIsNone(d.get(self.url("comments"), "comments"))
            self.assertEqual(len(fake.urls), 1)
        self.setUp()
        resp = Response(b"[]", status=200)
        resp.headers["Retry-After"] = "0"
        fake = FakeOpener(resp, Response(b"[]"))
        with patch.object(d, "opener", fake):
            d.get(self.url(), "issues")
            self.assertFalse(d.stop)
            self.assertIsNotNone(d.get(self.url("comments"), "comments"))
        self.assertEqual(len(fake.urls), 2)

    def test_private_output_and_parent_lookup_cap(self):
        raw = []
        for index in range(1, 8):
            raw.append(
                {
                    "id": index,
                    "created_at": END,
                    "updated_at": END,
                    "html_url": f"https://github.com/openai/codex/issues/{index}#issuecomment-{index}",
                    "issue_url": d.root(d.REPO) + f"/{index}",
                    "body": "DO NOT RETAIN",
                }
            )
        raw.append(
            {
                "id": 8,
                "created_at": END,
                "updated_at": END,
                "html_url": "https://github.com/openai/codex/issues/8#issuecomment-8",
                "issue_url": d.root(d.REPO) + "/²",
                "body": "DO NOT RETAIN",
            }
        )
        # Valid empty issue list, comment metadata list, four parent results.
        fake = FakeOpener(
            Response(b"[]"),
            Response(json.dumps(raw).encode()),
            *[Response(b"{}") for _ in range(4)],
        )
        with tempfile.TemporaryDirectory() as tmp:
            d.DIR = Path(tmp)
            with (
                patch.object(d, "opener", fake),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                d.main()
            self.assertEqual(len(fake.urls), 6)
            self.assertEqual(
                fake.urls[2:], [d.root(d.REPO) + f"/{n}" for n in range(1, 5)]
            )
            for name in ("input.json", "aggregate.json", "target.json"):
                p = d.DIR / name
                self.assertEqual(stat.S_IMODE(p.stat().st_mode), 0o400)
                self.assertNotIn("DO NOT RETAIN", p.read_text())
            with self.assertRaises(FileExistsError):
                d.write_private("input.json", {})


if __name__ == "__main__":
    unittest.main()
