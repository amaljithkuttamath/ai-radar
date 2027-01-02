from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from xml.sax.saxutils import escape

from radar_next.primary_releases import PYTORCH, MAX_BYTES, Capture, inspect_capture

START = datetime(2026, 12, 29, 18, 40, tzinfo=timezone.utc)
END = datetime(2026, 12, 31, 18, 40, tzinfo=timezone.utc)
OBS = datetime(2027, 1, 2, 6, 36, tzinfo=timezone.utc)
METADATA = json.loads((Path(__file__).parents[1] / "evals/primary_release_candidate/prior-public-probe-metadata.json").read_text())


def inspect(url, body, status=200, next_page=None):
    return inspect_capture(Capture(url, status, OBS, body, next_page), start=START, end=END)


def rss(rows):
    parts = ["<rss version='2.0'><channel><title>Fixture channel</title>"
             "<link>https://pytorch.org/blog/</link><description>Synthetic fixture</description>"]
    for e in rows:
        parts.append("<item>" + "".join(f"<{k}>{escape(v)}</{k}>" for k, v in e.items()) + "</item>")
    return ("".join(parts) + "</channel></rss>").encode()


def real_rss_metadata():
    p = next(r for r in METADATA if r["label"] == "PyTorch official")
    # Fabricated RSS envelope from prior captured public metadata, not original XML or body.
    return [{"title": r["title"], "link": r["link"], "pubDate": r["published"]} for r in p["newest"]]


def test_actual_metadata_replay_not_actual_xml():
    body = rss(real_rss_metadata())
    result = inspect(PYTORCH, body)
    assert result.status == "in_window_items"
    assert result.coverage == "rolling_feed_coverage_unassessed"
    assert result.observations[0].time_status == "in_window"
    assert result.observations[1].time_status == "older"
    assert result.observations[0].publication_kind == "publisher_blog"
    assert result.response_sha256 == sha256(body).hexdigest()
    assert result.observations[0].response_sha256 == result.response_sha256


def test_release_probe_samples_no_freshness_claim():
    for p in [r for r in METADATA if r["label"].endswith("releases")]:
        # Metadata subset, not actual response bytes; actual Link header not captured.
        result = inspect(p["url"], json.dumps(p["newest"]).encode())
        assert result.status == "no_in_window_items"
        assert result.coverage == "pagination_unassessed"
        assert all(r.time_status == "older" and r.publication_kind == "stable_release" for r in result.observations)


def test_rss_missing_future_dates_are_never_fresh():
    rows = real_rss_metadata()
    rows[0].pop("pubDate")
    rows[1]["pubDate"] = "Mon, 4 Jan 2027 17:55:00 +0000"
    result = inspect(PYTORCH, rss(rows))
    assert result.status == "partial_or_inconsistent"
    assert [r.time_status for r in result.observations] == ["publication_unknown", "future_publication"]


def test_draft_and_prerelease_not_stable():
    p = next(r for r in METADATA if r["label"] == "vLLM releases")
    rows = [dict(row) for row in p["newest"][:2]]
    rows[0]["draft"] = True
    rows[1]["prerelease"] = True
    rows[0]["published_at"] = rows[1]["published_at"] = "2026-12-30T10:00:00Z"
    result = inspect(p["url"], json.dumps(rows).encode(), next_page=True)
    assert result.status == "in_window_items"
    assert result.coverage == "page_truncated"
    assert [r.publication_kind for r in result.observations] == ["draft", "prerelease"]
    assert result.observations[0].created_at != result.observations[0].published_at


def test_errors_empty_and_304_distinct():
    assert inspect(PYTORCH, rss([])).status == "successful_empty"
    assert inspect(PYTORCH, b"<html/>").status == "failed"
    assert inspect(PYTORCH, b"", 403).status == "failed"
    assert inspect(PYTORCH, b"", 304).status == "needs_prior_capture"
    assert inspect(PYTORCH, b"0"*(MAX_BYTES+1)).raw_capture is None
    assert inspect(PYTORCH, b"<!DOCTYPE rss><rss/>").status == "failed"


def test_canonical_link_duplicates_not_silently_merged():
    rows = real_rss_metadata()
    rows[1]["link"] = rows[0]["link"] + "?campaign=test"
    result = inspect(PYTORCH, rss(rows))
    assert result.status == "partial_or_inconsistent"
    assert len(result.observations) == 2
    assert result.observations[0].canonical_id == result.observations[1].canonical_id


def test_wrong_host_refused():
    rows = real_rss_metadata()
    rows[0]["link"] = "https://pytorch.org.evil.example/blog/a"
    result = inspect(PYTORCH, rss(rows))
    assert result.status == "partial_or_inconsistent"
    assert result.rejected_rows == 1


def test_bounded_json_nesting_and_duplicate_keys():
    p = next(r for r in METADATA if r["label"] == "vLLM releases")
    for body in (b"["*10_000+b"]"*10_000, b'[{"id":1,"id":2}]', b'[{"x":NaN}]'):
        out = inspect(p["url"], body)
        assert out.status == "failed" and not out.observations


def test_url_traversal_and_url_tag_mismatch_fail():
    p = next(r for r in METADATA if r["label"] == "vLLM releases")
    for path in ("/vllm-project/vllm/releases/tag/../../issues",
                 "/vllm-project/vllm/releases/tag/%2e%2e/%2e%2e/issues",
                 "/vllm-project/vllm/releases/tag/%252e%252e/issues",
                 "/vllm-project/vllm/releases/tag/v999",
                 "/vllm-project/vllm/releases/tag/v0.36.0%5c..",
                 "/vllm-project/vllm/releases/tag/v0.36.0?foo=bar",
                 "/vllm-project/vllm/releases/tag/v0.36.0\n"):
        row = dict(p["newest"][0], html_url="https://github.com"+path)
        out = inspect(p["url"], json.dumps([row]).encode())
        assert out.status == "partial_or_inconsistent" and out.rejected_rows == 1 and not out.observations
    for path in ("/blog/../foo", "/blog/%2e%2e/foo", "/blog/%252e%252e/foo", "/blog/",
                 "/blog/a/b", "/blog/a%5c.."):
        row = dict(real_rss_metadata()[0], link="https://pytorch.org"+path)
        out = inspect(PYTORCH, rss([row]))
        assert out.status == "partial_or_inconsistent" and not out.observations


def test_tag_path_percent_encoded_and_slash_are_resolved_exactly():
    p = next(r for r in METADATA if r["label"] == "vLLM releases")
    row = dict(p["newest"][0], tag_name="release/v1.0",
               html_url="https://github.com/vllm-project/vllm/releases/tag/release%2Fv1.0")
    out = inspect(p["url"], json.dumps([row]).encode())
    assert out.status == "no_in_window_items"
    assert out.observations[0].version_tag == "release/v1.0"


def test_duplicate_release_tag_distinct_ids_and_rss_guid_conflict():
    p = next(r for r in METADATA if r["label"] == "vLLM releases")
    a = dict(p["newest"][0], published_at="2026-12-30T18:40:00Z")
    b = dict(a, id=a["id"]+1)
    out = inspect(p["url"], json.dumps([a,b]).encode())
    assert out.status == "partial_or_inconsistent"
    assert all(r.time_status == "identity_conflict" for r in out.observations)
    a, b = [dict(row, guid="contradictory publisher ID") for row in real_rss_metadata()]
    out = inspect(PYTORCH, rss([a,b]))
    assert out.status == "partial_or_inconsistent"
    assert all(r.time_status == "identity_conflict" for r in out.observations)
    assert len({r.canonical_id for r in out.observations}) == 2


def test_invalid_creation_chronology_not_fresh():
    p = next(r for r in METADATA if r["label"] == "vLLM releases")
    for created, expected in (("2027-01-04T00:00:00Z","chronology_inconsistent"),
                              ("2026-12-31T00:00:00Z","chronology_inconsistent"),
                              ("not a date","creation_unknown")):
        row = dict(p["newest"][0], published_at="2026-12-30T18:40:00Z", created_at=created)
        out = inspect(p["url"], json.dumps([row]).encode())
        assert out.status == "partial_or_inconsistent"
        assert out.observations[0].time_status == expected


def test_ambiguous_rss_fields_rejected():
    for tag, text in (("link", "https://pytorch.org/blog/other/"),
                      ("pubDate", "Tue, 29 Dec 2026 20:00:00 +0000"),
                      ("title", "conflicting title"), ("guid", "different native id")):
        row = dict(real_rss_metadata()[0], guid="original native id")
        body = rss([row]).replace(b"</item>", f"<{tag}>{text}</{tag}></item>".encode())
        out = inspect(PYTORCH, body)
        assert out.status == "partial_or_inconsistent" and out.rejected_rows == 1 and not out.observations


def test_nested_or_unexpected_rss_items_and_channel_fail():
    body = rss(real_rss_metadata()[:1])
    for malformed in (body.replace(b"<item>", b"<wrapper><item>").replace(b"</item>", b"</item></wrapper>"),
                      body.replace(b"<item>", b"<item><item>").replace(b"</item>", b"</item></item>"),
                      body.replace(b"</channel>", b"</channel><channel/>"),
                      body.replace(b"<channel>", b"<wrapper><channel>").replace(b"</channel>", b"</channel></wrapper>"),
                      b"<rss version='2.0'><channel/></rss>"):
        out = inspect(PYTORCH, malformed)
        assert out.status == "failed" and not out.observations


def test_github_strict_rfc3339():
    p = next(r for r in METADATA if r["label"] == "vLLM releases")
    for invalid in ("2026-12-30X10:00:00Z", "2026-12-30 10:00:00Z", "2026-12-30T10:00:00+0000",
                    "2026-12-30T10:00Z", "20261230T100000Z", "2026-12-30T10:00:00",
                    "2026-12-30T10:00:00+00:99", "2026-12-30T10:00:00+24:00"):
        row = dict(p["newest"][0], published_at=invalid, created_at="2026-12-29T10:00:00Z")
        out = inspect(p["url"], json.dumps([row]).encode())
        assert out.status == "partial_or_inconsistent"
        assert out.observations[0].time_status == "publication_unknown"
    row = dict(p["newest"][0], published_at="2026-12-30T10:00:00.123+00:00",
               created_at="2026-12-30X09:00:00Z")
    out = inspect(p["url"], json.dumps([row]).encode())
    assert out.status == "partial_or_inconsistent"
    assert out.observations[0].time_status == "creation_unknown"
    row["created_at"] = "2026-12-30T09:00:00Z"
    out = inspect(p["url"], json.dumps([row]).encode())
    assert out.observations[0].time_status == "in_window"


def test_rss_item_count_budget():
    out = inspect(PYTORCH, rss(real_rss_metadata() * 51))
    assert out.status == "failed" and not out.observations


def _actual_channel_shape(rows):
    # Shape only: actual accepted feed had a plain RSS link, the official namespaced
    # Atom self-link and a present empty description. Never copy real fulltext.
    return (rss(rows).replace(b"<rss version='2.0'>",
                              b'<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">')
            .replace(b"<link>https://pytorch.org/blog/</link>",
                     b'<atom:link href="https://pytorch.org/feed/" rel="self" type="application/rss+xml"/>'
                     b"<link>https://pytorch.org/blog/</link>", 1)
            .replace(b"<description>Synthetic fixture</description>", b"<description/>", 1))


def test_exact_vendor_channel_extension_shape_accepted():
    body = _actual_channel_shape(real_rss_metadata())
    out = inspect(PYTORCH, body)
    assert out.status == "in_window_items" and len(out.observations) == 2
    assert out.coverage == "rolling_feed_coverage_unassessed"
    assert inspect(PYTORCH, _actual_channel_shape([])).status == "successful_empty"


def test_channel_compatibility_exception_is_narrow():
    body = _actual_channel_shape(real_rss_metadata())
    actual = b'<atom:link href="https://pytorch.org/feed/" rel="self" type="application/rss+xml"/>'
    cases = [
        body.replace(actual, actual+actual),
        body.replace(actual, actual.replace(b"https://pytorch.org/feed/", b"https://evil.example/feed/")),
        body.replace(actual, actual.replace(b'rel="self"', b'rel="alternate"')),
        body.replace(actual, actual.replace(b'type="application/rss+xml"', b'type="text/html"')),
        body.replace(actual, actual.replace(b"/>", b">unexpected</atom:link>")),
        body.replace(b"<description/>", b"<description/><description/>", 1),
        body.replace(b"<description/>", b"", 1),
        body.replace(b"<description/>", b"<description><child/></description>", 1),
        body.replace(b"<link>https://pytorch.org/blog/</link>",
                     b"<link>https://pytorch.org/blog/</link><link>https://pytorch.org/also/</link>", 1),
        body.replace(actual, actual.replace(b"atom:link", b"bad:link")).replace(
            b"<rss version=", b'<rss xmlns:bad="https://example.org/other" version=', 1),
        body.replace(b"<item>", b"<wrapper><item>").replace(b"</item>", b"</item></wrapper>"),
    ]
    for malformed in cases:
        result = inspect(PYTORCH, malformed)
        assert result.status == "failed" and not result.observations


def test_item_cannot_use_channel_exception():
    body = _actual_channel_shape(real_rss_metadata()[:1]).replace(
        b"</item>", b'<atom:link href="https://pytorch.org/feed/" rel="self" type="application/rss+xml"/></item>')
    result = inspect(PYTORCH, body)
    assert result.status == "partial_or_inconsistent" and result.rejected_rows == 1
