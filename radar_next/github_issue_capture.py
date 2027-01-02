"""Offline exact-repository issue/comment metadata projection and traversal receipts.

No HTTP, bodies, credentials, configuration activation, semantic inference, or
source authentication. Caller supplies bounded response metadata projections.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from urllib.parse import parse_qsl, urlencode, urlsplit

SCHEMA = "radar-next-github-issue-capture-v4"
NATIVE_REPOSITORY_ID = {"openai/codex": 965415649}
MAX_CURSOR_LENGTH = 256
CURSOR = re.compile(r"[A-Za-z0-9._~+/-]+={0,2}")
ALLOWLIST = frozenset({"openai/codex"})
UTC = timezone.utc
MAX_PAGES = 10
MAX_LOOKUPS = 20
PAGE_SIZE = 100
MAX_PAGE_BYTES = 256_000
MAX_TOTAL_BYTES = 5_120_000
MAX_HEADER_BYTES = 4096
MAX_ID = 2**63 - 1
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|\+00:00)")
HEX = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class Capture:
    url: str
    status: int
    observed_at: str
    # None means header collection unavailable; empty tuple means observed absent.
    headers: tuple[tuple[str, str], ...] | None
    metadata: bytes
    # Optional caller assertion; raw API response bytes are not present or verified.
    raw_api_sha256: str | None = None


@dataclass(frozen=True)
class CaptureReceipt:
    lane: str
    expected_url: str
    request_url: str | None
    response_status: int | None
    observed_at: str | None
    headers: tuple[tuple[str, str], ...] | None
    metadata_sha256: str | None
    metadata_bytes: int | None
    caller_raw_api_sha256_unverified: str | None
    row_count: int | None
    rejected_row_count: int | None
    next_page: int | None
    next_url: str | None
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class Locator:
    url: str
    observed_at: str
    metadata_sha256: str
    row_index: int


@dataclass(frozen=True)
class Event:
    group_id: str
    event_id: str
    event_type: str
    native_id: int
    issue_number: int
    source_reported_at: str
    source_reported_field: str
    source_url: str
    source_locators: tuple[Locator, ...]
    parent_locators: tuple[Locator, ...] = ()


@dataclass(frozen=True)
class Receipt:
    schema: str
    repo: str
    start_exclusive: str
    end_inclusive: str
    page_cap_per_lane: int
    page_size: int
    lookup_cap: int
    total_supplied_metadata_bytes: int
    issue_status: str
    comment_status: str
    status: str
    captures: tuple[CaptureReceipt, ...]
    events: tuple[Event, ...]
    counts: dict[str, int]
    reasons: tuple[str, ...]
    # Traversal is not an inventory/completeness or authenticated source claim.
    source_completeness: str = "unassessed"
    source_authentication: str = "unassessed"
    semantic_support: str = "unassessed"
    publication_eligible: bool = False


@dataclass(frozen=True)
class Row:
    kind: str
    native_id: int
    number: int
    created: datetime
    updated: datetime
    is_pr: bool | None
    html_url: str


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def utc(value):
    require(isinstance(value, str) and STAMP.fullmatch(value), "invalid UTC timestamp")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def iso(value):
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def native_id(value):
    require(type(value) is int and 0 < value <= MAX_ID, "invalid native id")
    return value


def root(repo):
    require(repo in ALLOWLIST if isinstance(repo, str) else False, "repository not allowlisted")
    return f"https://api.github.com/repos/{repo}/issues"


def endpoint(repo, lane, start, page):
    base = root(repo)
    require(lane in ("issues", "comments"), "invalid lane")
    if lane == "comments":
        base += "/comments"
    params = {
        "sort": "updated",
        "direction": "desc",
        "since": iso(start.replace(microsecond=0)),
        "per_page": str(PAGE_SIZE),
        "page": str(page),
    }
    if lane == "issues":
        params["state"] = "all"
    return base + "?" + urlencode(params)


@dataclass(frozen=True)
class PageKey:
    path: str
    page: int
    after: str | None
    before: str | None


def equivalent_page(url, repo, lane, start):
    require(
        isinstance(url, str)
        and 0 < len(url) <= MAX_HEADER_BYTES
        and url.isascii()
        and not any(ord(c) <= 32 or ord(c) == 127 for c in url),
        "invalid page URL",
    )
    parts = urlsplit(url)
    expected = urlsplit(endpoint(repo, lane, start, 1))
    require(
        (parts.scheme, parts.netloc, parts.fragment) == (expected.scheme, expected.netloc, "")
        and parts.path
        in {
            expected.path,
            f"/repositories/{NATIVE_REPOSITORY_ID[repo]}/issues"
            + ("/comments" if lane == "comments" else ""),
        },
        "wrong endpoint",
    )
    fields = parse_qsl(parts.query, strict_parsing=True, keep_blank_values=True, max_num_fields=8)
    values = dict(fields)
    require(len(values) == len(fields), "duplicate query parameter")
    page = values.pop("page", "")
    require(re.fullmatch(r"[1-9][0-9]{0,8}", page) is not None, "invalid page index")
    after = values.pop("after", None)
    before = values.pop("before", None)
    require(after is None or before is None, "conflicting cursor directions")
    for cursor in (after, before):
        if cursor is not None:
            require(
                1 <= len(cursor) <= MAX_CURSOR_LENGTH and CURSOR.fullmatch(cursor), "invalid opaque cursor"
            )
    desired = dict(parse_qsl(expected.query))
    desired.pop("page")
    # GitHub Link may spell the UTC seconds using an explicit zero offset.
    require("since" in values and utc(values["since"]) == utc(desired["since"]), "wrong since")
    values.pop("since")
    desired.pop("since")
    require(values == desired, "wrong paginated query")
    return PageKey(parts.path, int(page), after, before)


def headers_for(value):
    if value is None:
        return None
    require(type(value) is tuple and len(value) <= 4, "invalid captured headers")
    result = {}
    for pair in value:
        require(type(pair) is tuple and len(pair) == 2, "invalid captured header")
        key, val = pair
        require(
            key in ("link", "x-ratelimit-remaining", "retry-after", "date") and key not in result,
            "unsupported/duplicate captured header",
        )
        require(
            isinstance(val, str)
            and len(val) <= MAX_HEADER_BYTES
            and val.isascii()
            and not any(ord(c) < 32 or ord(c) == 127 for c in val),
            "invalid captured header value",
        )
        if key == "x-ratelimit-remaining":
            require(re.fullmatch(r"[0-9]{1,10}", val) is not None, "invalid rate remaining")
        if key == "retry-after":
            require(re.fullmatch(r"[0-9]{1,10}", val) is not None, "invalid retry-after")
        if key == "date":
            # Preserve HTTP-date only. Arbitrary header prose or credentials forbidden.
            require(
                re.fullmatch(
                    r"[A-Z][a-z]{2}, [0-9]{2} [A-Z][a-z]{2} [0-9]{4} [0-9]{2}:[0-9]{2}:[0-9]{2} GMT", val
                ),
                "invalid HTTP date header",
            )
        result[key] = val
    return tuple(sorted(result.items()))


def continuation(headers, repo, lane, start, page, *, current_url, seen_cursors=()):
    """Validate server-issued Link and return exact next URL, never fabricate cursor."""
    if headers is None:
        raise ValueError("headers_unavailable")
    raw = dict(headers).get("link")
    if raw is None:
        return None
    current = equivalent_page(current_url, repo, lane, start)
    require(current.before is None, "backward cursor cannot be requested")
    links = {}
    urls = {}
    for segment in raw.split(","):
        match = re.fullmatch(r'\s*<([^<>]+)>;\s*rel="(next|prev|first|last)"\s*', segment)
        require(match is not None, "invalid Link relation")
        url, rel = match.groups()
        require(rel not in links, "duplicate Link relation")
        key = equivalent_page(url, repo, lane, start)
        require(rel == "next" or key.after is None, "after cursor only allowed on next Link")
        require(rel == "prev" or key.before is None, "before cursor only allowed on prev Link")
        links[rel] = key
        urls[rel] = url
    require("prev" not in links or links["prev"].page == page - 1, "wrong previous page")
    require("first" not in links or links["first"].page == 1, "wrong first page")
    next_key = links.get("next")
    require(next_key is None or next_key.page == page + 1, "nonsequential next page")
    if next_key is not None:
        require(current.after is None or next_key.after is not None, "cursor continuation lost")
        require(
            next_key.after is None
            or (next_key.after != current.after and next_key.after not in seen_cursors),
            "cursor loop or reuse",
        )
    last = links.get("last")
    require(last is None or last.page >= page, "invalid last page")
    require(last is None or (last.page > page) == (next_key is not None), "inconsistent next/last")
    return urls.get("next")


def decode(data):
    require(type(data) is bytes and 0 < len(data) <= MAX_PAGE_BYTES, "invalid bounded metadata bytes")

    def object_pairs(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "duplicate JSON property")
            result[key] = value
        return result

    # Reject nested content before decoding; metadata-only projection has list
    # plus flat objects (or one flat parent object). No raw bodies are accepted.
    depth = 0
    quoted = escaped = False
    for ch in data:
        if quoted:
            if escaped:
                escaped = False
            elif ch == 92:
                escaped = True
            elif ch == 34:
                quoted = False
        elif ch == 34:
            quoted = True
        elif ch in (91, 123):
            depth += 1
            require(depth <= 2, "nested metadata forbidden")
        elif ch in (93, 125):
            depth -= 1

    def invalid_constant(_):
        raise ValueError("unsupported JSON numeric value")

    def bounded_integer(value):
        require(len(value) <= 20, "oversized JSON integer")
        return int(value)

    return json.loads(
        data.decode("utf-8"),
        object_pairs_hook=object_pairs,
        parse_constant=invalid_constant,
        parse_int=bounded_integer,
        parse_float=invalid_constant,
    )


def row_from(value, repo, lane, observed, parent_number=None):
    common = {"id", "created_at", "updated_at", "html_url"}
    require(type(value) is dict, "invalid metadata row")
    if lane == "comments":
        require(set(value) == common | {"issue_url"}, "comment metadata fields invalid")
        url = value["issue_url"]
        prefix = root(repo) + "/"
        require(isinstance(url, str) and url.startswith(prefix), "wrong comment parent URL")
        tail = url[len(prefix) :]
        require(re.fullmatch(r"[1-9][0-9]{0,18}", tail), "invalid issue number URL")
        number = native_id(int(tail))
        is_pr = None
    else:
        require(set(value) == common | {"number", "has_pull_request"}, "issue metadata fields invalid")
        number = native_id(value["number"])
        is_pr = value["has_pull_request"]
        require(type(is_pr) is bool, "missing exact PR marker")
        require(parent_number is None or parent_number == number, "parent number mismatch")
    ident = native_id(value["id"])
    html = f"https://github.com/{repo}/{'pull' if is_pr else 'issues'}/{number}"
    if lane == "comments":
        # Comments on PRs may carry /pull/N; parent type is resolved separately.
        expected = {
            f"https://github.com/{repo}/{kind}/{number}#issuecomment-{ident}" for kind in ("issues", "pull")
        }
    else:
        expected = {html}
    require(isinstance(value["html_url"], str) and value["html_url"] in expected, "wrong HTML locator")
    created, updated = utc(value["created_at"]), utc(value["updated_at"])
    require(created <= updated <= observed, "future or inconsistent row timestamp")
    return Row(
        "comment" if lane == "comments" else "issue",
        ident,
        number,
        created,
        updated,
        is_pr,
        value["html_url"],
    )


def parse_capture(
    capture, repo, lane, start, end, page=None, parent_number=None, *, prior_next=None, seen_cursors=()
):
    expected = (
        root(repo) + f"/{parent_number}"
        if parent_number is not None
        else (prior_next or endpoint(repo, lane, start, page))
    )
    expected_lane = "parent_lookup" if parent_number is not None else lane
    reasons = []
    rows = []
    link_validated = False
    status = observed = headers = digest = size = raw_sha = count = next_page = next_url = request_url = None
    if type(capture) is not Capture:
        reasons.append("invalid_capture")
    else:
        metadata = capture.metadata
        if type(metadata) is bytes and len(metadata) <= MAX_PAGE_BYTES:
            size, digest = len(metadata), sha256(metadata).hexdigest()
        else:
            reasons.append("metadata_bound_exceeded_or_invalid")
        if capture.raw_api_sha256 is not None:
            if isinstance(capture.raw_api_sha256, str) and HEX.fullmatch(capture.raw_api_sha256):
                raw_sha = capture.raw_api_sha256
            else:
                reasons.append("invalid_raw_hash_assertion")
        if type(capture.status) is int and 100 <= capture.status <= 599:
            status = capture.status
        else:
            reasons.append("invalid_http_status")
        try:
            observed = utc(capture.observed_at)
            require(observed >= end, "capture_before_window_end")
        except (ValueError, OverflowError):
            observed = None
            reasons.append("invalid_observation_time")
        try:
            headers = headers_for(capture.headers)
        except (ValueError, TypeError):
            reasons.append("malformed_headers")
        try:
            if parent_number is not None:
                require(capture.url == expected, "wrong parent lookup endpoint")
            else:
                key = equivalent_page(capture.url, repo, lane, start)
                expected_key = equivalent_page(expected, repo, lane, start)
                require(
                    key.before is None and key.page == page and key == expected_key,
                    "wrong request page or prior Link",
                )
                require(
                    (page == 1 and prior_next is None) or (page > 1 and prior_next is not None),
                    "missing prior Link",
                )
            request_url = capture.url
        except (ValueError, TypeError, OverflowError):
            reasons.append("wrong_request_url")
        if status != 200:
            reasons.append("rate_limited_429" if status == 429 else "http_failure")
        if not reasons:
            try:
                if parent_number is None:
                    next_url = continuation(
                        headers, repo, lane, start, page, current_url=request_url, seen_cursors=seen_cursors
                    )
                    next_page = (
                        equivalent_page(next_url, repo, lane, start).page if next_url is not None else None
                    )
                    link_validated = True
                else:
                    require(
                        headers is not None and "link" not in dict(headers), "invalid parent lookup headers"
                    )
            except (ValueError, TypeError):
                reasons.append("invalid_or_unavailable_continuation")
            # Even when continuation is unknown, valid rows on current exact page
            # are usable as observed candidates, not full coverage.
            try:
                payload = decode(metadata)
                if parent_number is not None:
                    require(type(payload) is dict, "invalid parent response")
                    payload = [payload]
                require(type(payload) is list and len(payload) <= PAGE_SIZE, "invalid bounded row list")
                count = len(payload)
                for i, value in enumerate(payload):
                    try:
                        row = row_from(value, repo, lane, observed, parent_number)
                        if parent_number is None and row.updated <= start.replace(microsecond=0):
                            reasons.append("row_not_after_requested_since")
                            continue
                        rows.append((row, Locator(request_url, iso(observed), digest, i)))
                    except (ValueError, TypeError, OverflowError):
                        reasons.append("invalid_metadata_row")
            except (ValueError, TypeError, OverflowError, RecursionError, UnicodeError):
                reasons.append("malformed_projection")
    # Header strings are returned only if fully parsed as safe. Link can include
    # arbitrary untrusted URL text if malformed; never echo rejected Link values.
    if headers is not None and "link" in dict(headers):
        if not link_validated:
            headers = tuple((k, v) for k, v in headers if k != "link")
    return CaptureReceipt(
        expected_lane,
        expected,
        request_url,
        status,
        iso(observed) if observed else None,
        headers,
        digest,
        size,
        raw_sha,
        count,
        count - len(rows) if count is not None else None,
        next_page,
        next_url,
        tuple(sorted(set(reasons))),
    ), rows


def scan(repo, lane, captures, start, end, cap):
    records, rows, reasons = [], [], []
    high_watermark = None
    previous_updated = None
    sort_conflict = False
    prior_next = None
    seen_cursors = set()
    terminal = False
    if not captures:
        reasons.append("missing_initial_page")
    for page, capture in enumerate(captures, 1):
        if terminal:
            reasons.append("unexpected_page_after_terminal_or_invalid_header")
            # Record but do not use unrequested continuation.
            record, _ = parse_capture(capture, repo, lane, start, end, page)
            records.append(record)
            continue
        record, current = parse_capture(
            capture, repo, lane, start, end, page, prior_next=prior_next, seen_cursors=seen_cursors
        )
        records.append(record)
        reasons.extend(record.reasons)
        observed = utc(record.observed_at) if record.observed_at else None
        if high_watermark is not None and observed is not None and observed < high_watermark:
            reasons.append("page_observation_order_regressed")
            current = []
        if observed is not None:
            high_watermark = max(high_watermark, observed) if high_watermark is not None else observed
        for row, _ in current:
            if previous_updated is not None and row.updated > previous_updated:
                sort_conflict = True
                reasons.append("updated_descending_order_contradiction")
            previous_updated = row.updated
        rows.extend(current)
        prior_next = record.next_url
        if prior_next is not None:
            cursor = equivalent_page(prior_next, repo, lane, start).after
            if cursor is not None:
                seen_cursors.add(cursor)
        terminal = record.next_page is None or bool(record.reasons and record.row_count is None)
    if records and not terminal:
        reasons.append("page_cap_reached" if len(captures) == cap else "missing_continuation_page")
    # A violated updated-descending chain invalidates the entire lane.
    return records, [] if sort_conflict else rows, reasons


def collect(repo, *, start, end, issues, comments, parent_lookups=(), page_cap=MAX_PAGES):
    """Return bounded candidate event receipt from exact metadata-only projections.

    Captures are tuples in actual request order; parent_lookups tuples of
    (native issue number, Capture). No opaque body, title, or user fields are accepted.
    """
    root(repo)
    start, end = utc(start), utc(end)
    require(start < end, "invalid window")
    require(type(page_cap) is int and 1 <= page_cap <= MAX_PAGES, "invalid page cap")
    require(
        type(issues) is tuple
        and type(comments) is tuple
        and len(issues) <= page_cap
        and len(comments) <= page_cap,
        "invalid bounded page bundles",
    )
    require(type(parent_lookups) is tuple and len(parent_lookups) <= MAX_LOOKUPS, "invalid lookup bundle")
    lookup_numbers = set()
    captures = list(issues) + list(comments)
    for pair in parent_lookups:
        require(type(pair) is tuple and len(pair) == 2, "invalid parent lookup pair")
        number, capture = pair
        native_id(number)
        require(number not in lookup_numbers, "duplicate parent lookup")
        lookup_numbers.add(number)
        captures.append(capture)
    total_bytes = sum(len(c.metadata) for c in captures if type(c) is Capture and type(c.metadata) is bytes)
    require(total_bytes <= MAX_TOTAL_BYTES, "total metadata byte bound exceeded")
    issue_receipts, issue_rows, issue_reasons = scan(repo, "issues", issues, start, end, page_cap)
    comment_receipts, comment_rows, comment_reasons = scan(repo, "comments", comments, start, end, page_cap)
    records = issue_receipts + comment_receipts
    # Parent lookups only establish metadata identity/type; never create events.
    known = {r.number for r, _ in issue_rows}
    needed = {r.number for r, _ in comment_rows} - known
    parent_rows = []
    for number, capture in parent_lookups:
        record, rows = parse_capture(capture, repo, "issues", start, end, parent_number=number)
        records.append(record)
        if number not in needed:
            comment_reasons.append("unneeded_parent_lookup")
            continue
        comment_reasons.extend(record.reasons)
        if not record.reasons:
            parent_rows.extend(rows)
    # Dedup identical source observations, retaining every locator. Any native-id
    # or issue-number conflict quarantines whole receipt to avoid accidental joins.
    grouped_issues, grouped_comments, issue_number_ids = (
        defaultdict(list),
        defaultdict(list),
        defaultdict(set),
    )
    for row, loc in issue_rows + parent_rows:
        grouped_issues[row.native_id].append((row, loc))
        issue_number_ids[row.number].add(row.native_id)
    for row, loc in comment_rows:
        grouped_comments[row.native_id].append((row, loc))
    issue_conflict = any(len({r for r, _ in group}) > 1 for group in grouped_issues.values()) or any(
        len(ids) > 1 for ids in issue_number_ids.values()
    )
    comment_conflict = any(len({r for r, _ in group}) > 1 for group in grouped_comments.values())
    if issue_conflict:
        issue_reasons.append("conflicting_issue_identity")
        comment_reasons.append("parent_identity_conflict")
    if comment_conflict:
        comment_reasons.append("conflicting_comment_identity")
    if any(len(group) > 1 for group in grouped_issues.values()):
        issue_reasons.append("duplicate_issue_observation_overlap")
    if any(len(group) > 1 for group in grouped_comments.values()):
        comment_reasons.append("duplicate_comment_observation_overlap")
    events, counts = [], Counter()
    counts.update(
        issue_projected_rows=len(issue_rows),
        comment_projected_rows=len(comment_rows),
        parent_projected_rows=len(parent_rows),
    )
    issue_list_ids = {r.native_id for r, _ in issue_rows}
    if not issue_conflict and not comment_conflict:
        by_number = {group[0][0].number: group for group in grouped_issues.values()}

        def add_event(row, locators, parent_locators=()):
            if start < row.created <= end:
                kind, timestamp, field = f"new_{row.kind}", row.created, "created_at"
            elif row.created <= start and start < row.updated <= end:
                kind = "issue_activity_observed" if row.kind == "issue" else "comment_update_observed"
                timestamp, field = row.updated, "updated_at"
            else:
                counts[f"{row.kind}_outside_window"] += 1
                return
            group_id = f"github-issue:{repo}:{row.number}"
            event_id = f"github:{repo}:{kind}:{row.native_id}:{iso(timestamp)}"
            events.append(
                Event(
                    group_id,
                    event_id,
                    kind,
                    row.native_id,
                    row.number,
                    iso(timestamp),
                    field,
                    row.html_url,
                    tuple(locators),
                    tuple(parent_locators),
                )
            )
            counts[kind] += 1

        for ident, group in grouped_issues.items():
            row = group[0][0]
            if ident not in issue_list_ids:
                continue
            if row.is_pr:
                counts["excluded_pr_issues"] += 1
                continue
            add_event(row, [loc for _, loc in group])
        for group in grouped_comments.values():
            row = group[0][0]
            parent = by_number.get(row.number)
            if parent is None:
                counts["unknown_parent_comments"] += 1
                comment_reasons.append("unknown_comment_parent")
                continue
            if parent[0][0].is_pr:
                counts["excluded_pr_comments"] += 1
                continue
            if "/pull/" in row.html_url or row.created < parent[0][0].created:
                counts["inconsistent_parent_comments"] += 1
                comment_reasons.append("inconsistent_comment_parent")
                continue
            add_event(row, [loc for _, loc in group], [loc for _, loc in parent])
    reasons = tuple(sorted(set(issue_reasons + comment_reasons)))
    return Receipt(
        SCHEMA,
        repo,
        iso(start),
        iso(end),
        page_cap,
        PAGE_SIZE,
        MAX_LOOKUPS,
        total_bytes,
        "partial_or_inconsistent" if issue_reasons else "bounded_pagination_traversed",
        "partial_or_inconsistent" if comment_reasons else "bounded_pagination_traversed",
        "partial_or_inconsistent" if reasons else "bounded_pagination_traversed",
        tuple(records),
        tuple(sorted(events, key=lambda e: (utc(e.source_reported_at), e.event_id))),
        dict(sorted(counts.items())),
        reasons,
    )
