"""Explicit opt-in public metadata driver. urllib may use configured environment
proxies; no explicit auth is supplied. The 12-second socket timeout is not a
hard end-to-end wall clock deadline. All outputs are private local projections.
"""

import argparse
import dataclasses
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
import re
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener, HTTPRedirectHandler

from radar_next.github_issue_capture import (
    Capture,
    collect,
    endpoint,
    root,
    utc,
    continuation,
    headers_for,
    iso,
    equivalent_page,
    SCHEMA,
    MAX_PAGE_BYTES,
)

DIR = None
REPO = "openai/codex"
START = END = None
MAX_RAW = 4_000_000
HEADER_NAMES = ("link", "date", "retry-after", "x-ratelimit-remaining")
TARGET_ISSUE = TARGET_COMMENT = None


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


opener = build_opener(NoRedirect())
remaining = None
stop = False
driver_reasons = []
requests = 0


def safe_headers(resp):
    result = []
    for key in HEADER_NAMES:
        vals = resp.headers.get_all(key, [])
        if len(vals) > 1:
            # Multiple Link fields could be valid HTTP but unsupported here.
            return None
        if vals:
            result.append((key, vals[0]))
    try:
        return headers_for(tuple(result))
    except (ValueError, TypeError):
        return None


def project_row(row, lane):
    if not isinstance(row, dict):
        return {}
    keys = ["id", "created_at", "updated_at", "html_url"]
    keys += ["issue_url"] if lane == "comments" else ["number"]
    result = {}
    for key in keys:
        val = row.get(key)
        # Only accepted primitive metadata, never nested body/title/user data.
        if key in ("id", "number"):
            if type(val) is not int:
                return {}
        elif not isinstance(val, str) or len(val) > 1024:
            return {}
        result[key] = val
    if lane != "comments":
        result["has_pull_request"] = "pull_request" in row
    return result


def decode_raw(raw):
    """Reject duplicate properties at every depth and nonfinite numeric input."""

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate raw JSON property")
            result[key] = value
        return result

    def integer(value):
        if len(value) > 20:
            raise ValueError("oversized raw JSON integer")
        return int(value)

    def floating(value):
        result = float(value)
        if not math.isfinite(result):
            raise ValueError("nonfinite raw JSON numeric value")
        return result

    def bad_constant(_):
        raise ValueError("nonfinite raw JSON constant")

    return json.loads(
        raw,
        object_pairs_hook=pairs,
        parse_int=integer,
        parse_float=floating,
        parse_constant=bad_constant,
    )


def parent_number(url):
    prefix = root(REPO) + "/"
    tail = url[len(prefix) :] if isinstance(url, str) and url.startswith(prefix) else ""
    if not re.fullmatch(r"[1-9][0-9]{0,18}", tail):
        return None
    number = int(tail)
    return number if number < 2**63 else None


def get(url, lane, is_parent=False):
    global stop, remaining, requests
    if is_parent:
        if parent_number(url) is None:
            raise ValueError("invalid parent lookup URL")
    else:
        key = equivalent_page(url, REPO, lane, utc(START))
        if key.before is not None:
            raise ValueError("backward cursor must never be fetched")
    if stop or requests >= 8 or (remaining is not None and remaining < 15):
        stop = True
        driver_reasons.append("rate_floor_or_previous_failure")
        return None
    requests += 1
    req = Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "ai-radar-offline-dogfood/1",
        },
    )
    status = None
    hdr = None
    digest = None
    metadata = b""
    try:
        try:
            resp = opener.open(req, timeout=12)
        except HTTPError as exc:
            resp = exc
        with resp:
            status = resp.status
            hdr = safe_headers(resp)
            # Only the exact allowed, validated single-value header set may
            # authorize continuation. Duplicates/invalid headers stop globally.
            raw_remaining = (
                dict(hdr).get("x-ratelimit-remaining") if hdr is not None else None
            )
            if hdr is None:
                stop = True
                driver_reasons.append("invalid_or_ambiguous_headers")
            elif isinstance(raw_remaining, str) and re.fullmatch(
                r"[0-9]{1,10}", raw_remaining
            ):
                remaining = int(raw_remaining)
            else:
                stop = True
                driver_reasons.append("missing_rate_remaining")
            retry_after = dict(hdr).get("retry-after") if hdr is not None else None
            # Explicit zero is the only accepted Retry-After continuation.
            # Positive or ambiguous values never trigger automatic retry.
            if retry_after is not None and retry_after != "0":
                stop = True
                driver_reasons.append("retry_after_positive_or_ambiguous")
            if status != 200:
                stop = True
                driver_reasons.append("http_error")
            else:
                raw = resp.read(MAX_RAW + 1)
                observed = iso(datetime.now(timezone.utc))
                if len(raw) > MAX_RAW:
                    stop = True
                    driver_reasons.append("raw_response_cap")
                else:
                    digest = sha256(raw).hexdigest()
                    try:
                        data = decode_raw(raw)
                        if is_parent:
                            projected = project_row(data, lane)
                        elif isinstance(data, list) and len(data) <= 100:
                            projected = [project_row(row, lane) for row in data]
                        else:
                            raise ValueError("bad shape")
                        metadata = json.dumps(
                            projected, ensure_ascii=True, separators=(",", ":")
                        ).encode()
                        if len(metadata) > MAX_PAGE_BYTES:
                            metadata = b""
                            raise ValueError("projection size cap")
                    except (ValueError, TypeError, UnicodeError, RecursionError):
                        stop = True
                        driver_reasons.append("projection_error")
                    finally:
                        del raw
                return Capture(url, status, observed, hdr, metadata, digest)
        return Capture(
            url, status, iso(datetime.now(timezone.utc)), hdr, metadata, digest
        )
    except (OSError, URLError, TimeoutError, ValueError):
        stop = True
        driver_reasons.append("transport_failure")
        return None


def pages(lane):
    global stop
    result = []
    url = endpoint(REPO, lane, utc(START), 1)
    seen_cursors = set()
    for index in range(1, 3):
        cap = get(url, lane)
        if cap is None:
            break
        result.append(cap)
        if cap.status != 200 or not cap.metadata:
            break
        try:
            next_url = continuation(
                cap.headers,
                REPO,
                lane,
                utc(START),
                index,
                current_url=url,
                seen_cursors=seen_cursors,
            )
        except (ValueError, TypeError):
            driver_reasons.append(f"{lane}_unsupported_link_or_headers")
            stop = True
            break
        if next_url is None:
            break
        cursor = equivalent_page(next_url, REPO, lane, utc(START)).after
        if cursor is not None:
            seen_cursors.add(cursor)
        # Request exact validated server Link, never reconstruct it.
        url = next_url
    return tuple(result)


def rows(captures):
    for cap in captures:
        if cap.status == 200 and cap.metadata:
            payload = json.loads(cap.metadata)
            if isinstance(payload, list):
                yield from payload


def write_private(name, value):
    path = DIR / name
    payload = (
        json.dumps(value, ensure_ascii=True, sort_keys=True, indent=2) + "\n"
    ).encode()
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o400)
    with os.fdopen(fd, "wb") as f:
        f.write(payload)
    return sha256(payload).hexdigest()


def as_input(c):
    obj = dataclasses.asdict(c)
    obj["metadata"] = c.metadata.decode("utf-8")
    return obj


def main():
    issues = pages("issues")
    comments = pages("comments")
    # Prioritize target parent if absent, then stable numeric order.
    known = {row["number"] for row in rows(issues) if type(row.get("number")) is int}
    missing = set()
    for row in rows(comments):
        n = parent_number(row.get("issue_url", ""))
        if n is not None and n not in known:
            missing.add(n)
    lookups = []
    for n in sorted(missing, key=lambda n: (n != TARGET_ISSUE, n))[:4]:
        cap = get(root(REPO) + f"/{n}", "issues", True)
        if cap is None:
            break
        lookups.append((n, cap))
    inp = {
        "start": START,
        "end": END,
        "repo": REPO,
        "page_cap": 2,
        "issues": [as_input(c) for c in issues],
        "comments": [as_input(c) for c in comments],
        "parent_lookups": [[n, as_input(c)] for n, c in lookups],
    }
    input_sha = write_private("input.json", inp)
    receipt = collect(
        REPO,
        start=START,
        end=END,
        issues=issues,
        comments=comments,
        parent_lookups=tuple(lookups),
        page_cap=2,
    )
    target_rows = {
        "issue": [
            row
            for row in rows(issues)
            if TARGET_ISSUE is not None and row.get("number") == TARGET_ISSUE
        ],
        "comment": [
            row
            for row in rows(comments)
            if TARGET_COMMENT is not None and row.get("id") == TARGET_COMMENT
        ],
        "parent_lookup": [
            json.loads(c.metadata)
            for n, c in lookups
            if n == TARGET_ISSUE and c.status == 200 and c.metadata
        ],
    }
    target_events = [
        dataclasses.asdict(e)
        for e in receipt.events
        if e.issue_number == TARGET_ISSUE
        or (
            e.event_type in ("new_comment", "comment_update_observed")
            and e.native_id == TARGET_COMMENT
        )
    ]
    # Aggregate-only, exclude all non-target IDs, URLs, native payloads and locators.
    agg = {
        k: getattr(receipt, k)
        for k in (
            "schema",
            "repo",
            "start_exclusive",
            "end_inclusive",
            "page_cap_per_lane",
            "page_size",
            "lookup_cap",
            "total_supplied_metadata_bytes",
            "issue_status",
            "comment_status",
            "status",
            "counts",
            "reasons",
            "source_completeness",
            "source_authentication",
            "semantic_support",
            "publication_eligible",
        )
    }
    agg.update(
        input_sha256=input_sha,
        request_count=requests,
        last_rate_remaining=remaining,
        driver_page_cap=2,
        driver_lookup_cap=4,
        driver_max_requests=8,
        driver_raw_cap_bytes=MAX_RAW,
        driver_reasons=sorted(set(driver_reasons)),
        event_count=len(receipt.events),
        capture_summary=[
            {
                k: getattr(c, k)
                for k in (
                    "lane",
                    "response_status",
                    "observed_at",
                    "metadata_sha256",
                    "metadata_bytes",
                    "caller_raw_api_sha256_unverified",
                    "row_count",
                    "rejected_row_count",
                    "next_page",
                    "reasons",
                )
            }
            for c in receipt.captures
        ],
        target_row_counts={k: len(v) for k, v in target_rows.items()},
        target_event_count=len(target_events),
    )
    target_sha = write_private(
        "target.json", {"rows": target_rows, "events": target_events}
    )
    agg["target_receipt_sha256"] = target_sha
    aggregate_sha = write_private("aggregate.json", agg)
    print(
        json.dumps(
            {
                "input_sha256": input_sha,
                "aggregate_sha256": aggregate_sha,
                "target_sha256": target_sha,
                **agg,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Opt-in bounded public openai/codex metadata projection; default offline"
    )
    parser.add_argument("--live-public", action="store_true")
    parser.add_argument("--start")
    parser.add_argument("--end")
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--issue-number", type=int)
    parser.add_argument("--comment-id", type=int)
    args = parser.parse_args()
    if not args.live_public:
        print(
            "Offline default. Explicit --live-public is required for any network request."
        )
        raise SystemExit(0)
    if SCHEMA != "radar-next-github-issue-capture-v4":
        parser.error("requires exact V4 parser schema")
    if not (args.start and args.end and args.output_dir):
        parser.error("live capture requires --start, --end, and a new --output-dir")
    if not utc(args.start) < utc(args.end) <= datetime.now(timezone.utc):
        parser.error("invalid UTC window")
    for ident in (args.issue_number, args.comment_id):
        if ident is not None and not 0 < ident < 2**63:
            parser.error("invalid target native ID")
    DIR = args.output_dir
    START, END = args.start, args.end
    TARGET_ISSUE, TARGET_COMMENT = args.issue_number, args.comment_id
    # No existing directory, symlink reuse, output overwrite, or implicit rerun.
    DIR.mkdir(mode=0o700, parents=False, exist_ok=False)
    main()
