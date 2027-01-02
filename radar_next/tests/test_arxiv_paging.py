from datetime import datetime, timezone
from hashlib import sha256

import pytest

from radar_next.arxiv_paging import EXISTING, EXPANSION, Pacer, collect

UTC = timezone.utc
START = datetime(2026, 12, 30, 18, 40, tzinfo=UTC)
END = datetime(2027, 1, 1, 18, 40, tzinfo=UTC)
OBSERVED = datetime(2027, 1, 2, 6, 38, tzinfo=UTC)


def atom(offset=0, total=0, size=0, ids=(), cat="cs.LG", primary="stat.ML", published="2026-12-31T18:53:58Z"):
    entries = "".join(f"""<entry><id>http://arxiv.org/abs/{paper}</id>
    <title>Test fixture, not actual article</title><summary>Fixture abstract.</summary>
    <published>{published}</published><updated>{published}</updated>
    <arxiv:primary_category term="{primary}"/><category term="{primary}"/><category term="{cat}"/>
    </entry>""" for paper in ids)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/"
    xmlns:arxiv="http://arxiv.org/schemas/atom">
    <opensearch:totalResults>{total}</opensearch:totalResults>
    <opensearch:startIndex>{offset}</opensearch:startIndex>
    <opensearch:itemsPerPage>{size}</opensearch:itemsPerPage>{entries}</feed>""".encode()


class Clock:
    now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def run(handler, **kwargs):
    c = Clock()
    calls = []

    def transport(req):
        calls.append((c.now, req))
        c.now += 0.5
        return handler(req)

    results = collect(START, END, fetch=transport, pacer=Pacer(c, c.sleep),
                      observed_at=lambda: OBSERVED, **kwargs)
    return results, calls


def test_gap_and_provenance():
    def fetch(req):
        if req.lane in ("cs.LG", "cs.IR"):
            # Metadata from prior Jan2 retrospective one-result cs.LG count probe:
            # 269 and 2612.51164v1; synthetic other pages/cross-lane hit, no source body claimed.
            return atom(req.offset, 269, 1, [f"2612.{51164 - req.offset}v1"], cat=req.lane)
        return atom(req.offset)

    result, calls = run(fetch, page_size=1, include_expansion=True)
    assert tuple(x.lane for x in result) == EXISTING + EXPANSION
    assert len(calls) == 10
    assert all(b[0] - a[0] >= 3.5 for a, b in zip(calls, calls[1:]))
    lg, ir = result[0], result[-1]
    assert lg.status == ir.status == "truncated"
    assert lg.reason == "page_cap"
    assert lg.next_offset == 2
    assert lg.pages[0].total_results == 269
    assert lg.fresh_observations == 2
    a, b = lg.pages[0].observations[0], ir.pages[0].observations[0]
    assert a.canonical_id == b.canonical_id == "arxiv:2612.51164"
    assert a.version_id == b.version_id == "2612.51164v1"
    assert a.primary_category == "stat.ML"
    assert a.lane != b.lane and a.query != b.query and a.categories != b.categories
    assert a.response_sha256 == sha256(lg.pages[0].raw_atom).hexdigest()
    assert a.response_sha256 != b.response_sha256
    assert all(x.status == "successful_empty" for x in result[1:-1])


def test_default_no_expansion_and_complete():
    result, calls = run(lambda r: atom(r.offset, 1, 1, ["2612.51164v1"], cat=r.lane))
    assert len(calls) == 5
    assert all(x.status == "complete" for x in result)
    assert "cat%3Acs.LG" in calls[0][1].url and "submittedDate" in calls[0][1].url


def test_duplicate_and_result_shift_are_inconsistent():
    result, _ = run(lambda r: atom(r.offset, 3, 1, ["2612.51164v1"], cat=r.lane), page_size=1)
    assert all(x.status == "inconsistent" and x.next_offset == 2 for x in result)
    result, _ = run(lambda r: atom(r.offset, 3 + r.offset, 1, [f"2612.{51164-r.offset}v1"], cat=r.lane),
                    page_size=1)
    assert all(x.status == "inconsistent" for x in result)


def test_budget_and_invalid_page_fail_closed():
    result, calls = run(lambda r: atom(r.offset), wall_seconds=3)
    assert len(calls) == 1
    assert result[0].status == "successful_empty"
    assert all(x.status == "failed" and "wall budget" in x.reason for x in result[1:])
    assert calls[0][1].timeout_seconds == 3
    for body in (b"not xml", b"<!DOCTYPE feed><feed/>", b"x"*101, atom(1)):
        result, _ = run(lambda r: body, max_bytes=100 if len(body) == 101 else 1000)
        assert all(x.status == "failed" for x in result)


def test_partial_failure_and_short_page():
    def transport(r):
        if r.offset:
            raise OSError("injected transport failure")
        return atom(0, 4, 1, ["2612.51164v1"], cat=r.lane)
    result, _ = run(transport, page_size=1)
    assert all(x.status == "partial_failure" and len(x.pages) == 1 for x in result)
    result, _ = run(lambda r: atom(0, 4, 1, (), cat=r.lane), page_size=1)
    assert all(x.status == "inconsistent" for x in result)


def test_out_of_window_not_fresh():
    result, _ = run(lambda r: atom(0, 1, 1, ["2612.51164v1"], cat=r.lane,
                                  published="2026-12-01T00:00:00Z"))
    assert all(x.status == "inconsistent" and x.fresh_observations == 0 and x.outside_window == 1
               for x in result)


@pytest.mark.parametrize("kwargs", [{"page_size": 201}, {"max_pages": 4}, {"wall_seconds": 301},
                                   {"max_bytes": 4_000_001}, {"request_seconds": 31}])
def test_budget_limits(kwargs):
    with pytest.raises(ValueError, match="budget"):
        run(lambda r: atom(), **kwargs)
