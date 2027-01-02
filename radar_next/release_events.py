"""Offline, metadata-only primary release-event intake contract.

No HTTP, source activation, title inference, inferred release date or launch
claim. Explicitly selected captures/projections only; fixtures are synthetic.
"""

from __future__ import annotations

import json
import math
import re
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime, time, timedelta, timezone
from hashlib import sha256
from urllib.parse import urlsplit

from radar_next.primary_releases import (
    MAX_BYTES,
    _load_bounded_json,
    _parse_date,
    _publisher_path,
    _utc,
    inspect_capture,
)

UTC = timezone.utc
REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}/[A-Za-z0-9][A-Za-z0-9._-]{0,99}")
REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,159}")
HEX40 = re.compile(r"[a-f0-9]{40}")
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")
DAY = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)
MAX_ROWS = 100
SCHEMA = "radar-next-release-event-intake-v1"


@dataclass(frozen=True)
class Event:
    event_type: str
    entity_id: str
    event_id: str
    version: str | None
    version_commit: str | None
    event_date: str | None
    event_date_precision: str
    event_date_field: str | None
    time_status: str
    observed_at: str
    capture_digest: str
    entry_index: int
    source_url: str
    source_schema: str
    provenance: str
    primary_release_event_candidate: bool
    claimed_stability: str | None
    availability: str = "unassessed"
    source_authentication: str = "unassessed"
    semantic_support: str = "unassessed"
    event_locator: str | None = None
    activity_fields: tuple[dict, ...] = ()


@dataclass(frozen=True)
class Receipt:
    schema: str
    source_schema: str
    capture_digest: str | None
    observed_at: str
    status: str
    coverage: str
    events: tuple[Event, ...]
    rejected_rows: int
    stable_in_window_candidates: int
    prerelease_in_window_candidates: int
    release_note_in_window_candidates: int
    verified_launches: str = "unassessed"
    publication_eligible: bool = False


def require(ok, message):
    if not ok:
        raise ValueError(message)


def valid(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def safe_ref(value):
    return (
        valid(REF, value)
        and not any(part in ("", ".", "..") for part in value.split("/"))
        and not any(part.endswith((".lock", ".")) for part in value.split("/"))
        and ".." not in value
    )


def safe_github_tag(value):
    """Validate a conservative, component-safe Git tag ref before event intake.

    Preserve exact case, Unicode letters and slash-separated names. The prior
    parser independently binds the decoded direct URL to the exact tag.
    """
    if not isinstance(value, str) or not value or value == "@" or ".." in value or "@{" in value:
        return False
    if any(
        c.isspace() or c in "~^:?*[\\" or ord(c) == 127 or unicodedata.category(c) in {"Cc", "Cf", "Cs"}
        for c in value
    ):
        return False
    return all(
        part and not part.startswith(".") and not part.endswith((".lock", ".")) for part in value.split("/")
    )


def canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode()


def digest(data):
    return sha256(data).hexdigest()


def receipt(schema, data, observed, status, coverage, events, rejected=0):
    # Conflicting repeated identifiers are diagnostics, not released events.
    ids = Counter(e.event_id for e in events)
    conflicting = {e.event_id for e in events if ids[e.event_id] > 1}
    if conflicting:
        events = [
            replace(e, time_status="identity_conflict", primary_release_event_candidate=False)
            if e.event_id in conflicting
            else e
            for e in events
        ]
        status = "partial_or_inconsistent"
    stable = sum(
        e.primary_release_event_candidate
        and e.event_type == "github_release_published"
        and e.claimed_stability == "stable"
        and e.time_status == "in_window"
        for e in events
    )
    pre = sum(
        e.primary_release_event_candidate
        and e.event_type == "github_release_published"
        and e.claimed_stability == "prerelease"
        and e.time_status == "in_window"
        for e in events
    )
    notes = sum(
        e.primary_release_event_candidate
        and e.event_type == "vendor_release_note_published"
        and e.time_status == "in_window"
        for e in events
    )
    return Receipt(
        SCHEMA,
        schema,
        digest(data) if data is not None else None,
        _utc(observed).isoformat(),
        status,
        coverage,
        tuple(events),
        rejected,
        stable,
        pre,
        notes,
    )


def timestamp_state(value, observed, start, end):
    event = _parse_date(value)
    if event is None:
        return None, "unknown_or_invalid_event_date"
    if event > observed:
        return event.isoformat(), "future_vs_observation"
    if event < start:
        return event.isoformat(), "older"
    if event > end:
        return event.isoformat(), "after_window"
    return event.isoformat(), "in_window"


def window(observed, start, end):
    observed, start, end = _utc(observed), _utc(start), _utc(end)
    require(start < end <= observed, "invalid window")
    return observed, start, end


def github(capture, *, start, end):
    """Reuse prior bounded official GitHub Releases parser, not Search proxy."""
    observed, start, end = window(capture.observed_at, start, end)
    coverage = inspect_capture(capture, start=start, end=end)
    # RSS is intentionally not a GitHub release event.
    require(coverage.lane.startswith("GitHub Releases: "), "only registered Releases API capture")
    schema = "github_releases_api_response"
    events = []
    invalid_tags = 0
    for row in coverage.observations:
        if not safe_github_tag(row.version_tag):
            invalid_tags += 1
            continue
        is_release = row.publication_kind in ("stable_release", "prerelease")
        valid_date = row.time_status in ("in_window", "older", "after_window")
        candidates = bool(is_release and row.published_at and valid_date)
        events.append(
            Event(
                "github_release_published"
                if candidates
                else "github_release_record_observed"
                if is_release
                else "github_draft_observed",
                coverage.lane.removeprefix("GitHub Releases: "),
                row.canonical_id,
                row.version_tag,
                None,
                row.published_at if is_release else None,
                "timestamp" if is_release and row.published_at else "unknown",
                "published_at" if is_release else None,
                row.time_status if is_release else "draft_not_a_publication",
                row.observed_at,
                row.response_sha256,
                row.entry_index,
                row.source_url,
                schema,
                "caller_supplied_official_api_response_bytes; published_at distinct from commit/creation and push",
                candidates,
                {"stable_release": "stable", "prerelease": "prerelease"}.get(row.publication_kind),
                event_locator=row.url,
            )
        )
    # github malformed/oversize response handling is delegated to prior adapter;
    # do not rehash rejected oversized body into a claim.
    return receipt(
        schema,
        capture.body if isinstance(capture.body, bytes) and len(capture.body) <= MAX_BYTES else None,
        observed,
        "partial_or_inconsistent" if invalid_tags else coverage.status,
        coverage.coverage,
        events,
        coverage.rejected_rows + invalid_tags,
    )


def parse_json(data):
    require(isinstance(data, bytes) and len(data) <= MAX_BYTES, "invalid bounded bytes")
    return _load_bounded_json(data)


def hf_refs(repo, projection, observed):
    """Explicit SDK projection of list_repo_refs(): ref existence, never release.

    Actual response provenance/transport is not established by this projection.
    Branch/tag/commit observation dates are not creation/publication dates.
    """
    require(
        valid(REPO, repo) and all(p not in (".", "..") for p in repo.split("/")), "invalid exact model repo"
    )
    observed = _utc(observed)
    schema = "hf_sdk_gitrefs_projection_v1"
    payload = parse_json(projection)
    require(
        isinstance(payload, dict)
        and set(payload) == {"schema_version", "repo_id", "repo_type", "branches", "tags"}
        and type(payload["schema_version"]) is int
        and payload["schema_version"] == 1
        and payload["repo_type"] == "model"
        and payload["repo_id"] == repo,
        "wrong HF projection identity",
    )
    rows = []
    for key, prefix, event_type in (
        ("tags", "refs/tags/", "hf_model_tag_observed"),
        ("branches", "refs/heads/", "hf_model_branch_observed"),
    ):
        require(isinstance(payload[key], list), "missing ref list")
        rows.extend((prefix, event_type, row) for row in payload[key])
    require(len(rows) <= MAX_ROWS, "too many refs")
    events, rejected = [], 0
    for i, (prefix, event_type, row) in enumerate(rows):
        if not (
            isinstance(row, dict)
            and set(row) == {"name", "ref", "target_commit"}
            and safe_ref(row["name"])
            and row["ref"] == prefix + row["name"]
            and valid(HEX40, row["target_commit"])
        ):
            rejected += 1
            continue
        # Stable ref identity separate from target commit, which may move.
        eid = f"hf-model-ref:{repo}:{row['ref']}"
        events.append(
            Event(
                event_type,
                f"hfmodel:{repo}",
                eid,
                row["name"],
                row["target_commit"],
                None,
                "unknown",
                None,
                "publication_unknown",
                observed.isoformat(),
                digest(projection),
                i,
                f"https://huggingface.co/{repo}",
                schema,
                "caller_normalized_sdk_ref_projection; target commit is not a tag timestamp",
                False,
                None,
            )
        )
    return receipt(
        schema,
        projection,
        observed,
        "partial_or_inconsistent" if rejected else "observed_refs" if events else "successful_empty",
        "ref_coverage_unassessed",
        events,
        rejected,
    )


@dataclass(frozen=True)
class VendorSchema:
    """Explicit opt-in fixture mapping, not a configured production adapter."""

    publisher: str
    source_url: str
    note_path_prefix: str


def vendor_notes(spec, data, observed, *, start, end):
    """Explicit declared release-note records, not prose/title classification.

    Fixture/normalized schema only; real vendor-specific extraction, provenance
    validation and registry approval remain required before collecting.
    """
    observed, start, end = window(observed, start, end)
    require(type(spec) is VendorSchema and valid(TOKEN, spec.publisher), "unregistered vendor mapping")
    origin = urlsplit(spec.source_url)
    require(
        origin.scheme == "https"
        and origin.netloc
        and not origin.username
        and not origin.password
        and not origin.query
        and not origin.fragment
        and re.fullmatch(r"/(?:[A-Za-z0-9._-]+/)+", spec.note_path_prefix)
        and not any(part in (".", "..") for part in spec.note_path_prefix.split("/")),
        "unsafe vendor source mapping",
    )
    _publisher_path(spec.source_url, (origin.netloc,))
    # The normalized record is caller-provided, not an actual site response.
    schema = "vendor_explicit_release_note_projection_v1"
    payload = parse_json(data)
    require(
        isinstance(payload, dict)
        and set(payload) == {"schema_version", "publisher", "records"}
        and type(payload["schema_version"]) is int
        and payload["schema_version"] == 1
        and payload["publisher"] == spec.publisher
        and isinstance(payload["records"], list)
        and len(payload["records"]) <= MAX_ROWS,
        "wrong vendor projection",
    )
    events, rejected = [], 0
    required = {
        "event_type",
        "product",
        "native_note_id",
        "version",
        "publication_date",
        "date_basis",
        "note_url",
    }
    for i, row in enumerate(payload["records"]):
        try:
            require(
                isinstance(row, dict)
                and set(row) == required
                and row["event_type"] == "release_note_published",
                "not explicit release-note event",
            )
            require(
                valid(TOKEN, row["product"])
                and valid(TOKEN, row["native_note_id"])
                and safe_ref(row["version"]),
                "invalid explicit product/note/version",
            )
            u, path = _publisher_path(row["note_url"], (origin.netloc,))
            require(
                path.startswith(spec.note_path_prefix)
                and len(path) > len(spec.note_path_prefix)
                and not u.query
                and not u.fragment,
                "wrong release note path",
            )
            raw = row["publication_date"]
            require(
                row["date_basis"]
                in ("UTC_calendar_date", "local_calendar_date_unknown_timezone", "RFC3339_timestamp"),
                "unknown publication time basis",
            )
            if valid(DAY, raw):
                d = date.fromisoformat(raw)
                require(
                    row["date_basis"] in ("UTC_calendar_date", "local_calendar_date_unknown_timezone"),
                    "date precision mismatch",
                )
                low = datetime.combine(d, time.min, UTC)
                high = low + timedelta(days=1)
                # Date-only precision: boundary overlaps are ambiguous; no fabricated midnight event timestamp.
                state = (
                    "future_vs_observation"
                    if low > observed
                    else "older"
                    if high <= start
                    else "after_window"
                    if low > end
                    else "in_window"
                    if start <= low and high <= end and high <= observed
                    else "date_precision_boundary_unknown"
                )
                if row["date_basis"] == "local_calendar_date_unknown_timezone":
                    state = "date_timezone_unknown"
                event_date, precision = raw, "date"
            else:
                event_date, state = timestamp_state(raw, observed, start, end)
                require(
                    not event_date or row["date_basis"] == "RFC3339_timestamp", "timestamp precision mismatch"
                )
                precision = "timestamp" if event_date else "unknown"
            candidate = bool(event_date and state in ("in_window", "older", "after_window"))
            events.append(
                Event(
                    "vendor_release_note_published" if candidate else "vendor_release_note_observed",
                    f"vendor:{spec.publisher}:{row['product']}",
                    f"vendor-note:{spec.publisher}:{row['product']}:{row['native_note_id']}",
                    row["version"],
                    None,
                    event_date,
                    precision,
                    "publication_date/" + row["date_basis"],
                    state,
                    observed.isoformat(),
                    digest(data),
                    i,
                    spec.source_url,
                    schema,
                    "caller_normalized_release-note_metadata_not_live_verified",
                    candidate,
                    None,
                    event_locator=row["note_url"],
                )
            )
        except (ValueError, TypeError, OverflowError, AttributeError):
            rejected += 1
    return receipt(
        schema,
        data,
        observed,
        "partial_or_inconsistent"
        if rejected
        or any(
            e.time_status
            in (
                "unknown_or_invalid_event_date",
                "future_vs_observation",
                "date_precision_boundary_unknown",
                "date_timezone_unknown",
            )
            for e in events
        )
        else "observed_release_notes"
        if events
        else "successful_empty",
        "vendor_coverage_unassessed",
        events,
        rejected,
    )


def activity_fields(kind, row, observed):
    time_keys = (
        ("pushed_at", "created_at") if kind == "github_repository_search" else ("lastModified", "createdAt")
    )
    metric_keys = (
        ("stargazers_count", "forks_count")
        if kind == "github_repository_search"
        else ("likes", "downloads", "trendingScore")
    )
    output = []
    for key in time_keys:
        value = _parse_date(row.get(key))
        output.append(
            {
                "field": key,
                "kind": "activity_or_registry_time",
                "value": value.isoformat() if value else None,
                "status": "absent"
                if key not in row
                else "explicit_null"
                if row[key] is None
                else "invalid"
                if value is None
                else "future_vs_observation"
                if value > observed
                else "reported",
                "is_release_date": False,
            }
        )
    for key in metric_keys:
        value = row.get(key)
        valid_metric = (
            type(value) is int
            and 0 <= value <= 2**63 - 1
            or type(value) is float
            and math.isfinite(value)
            and 0 <= value <= 2**63 - 1
        )
        output.append(
            {
                "field": key,
                "kind": "activity_metric",
                "value": value if valid_metric else None,
                "status": "reported"
                if valid_metric
                else "absent"
                if key not in row
                else "explicit_null"
                if value is None
                else "invalid",
                "is_release_date": False,
            }
        )
    return tuple(output)


def activities(kind, data, observed):
    """Explicit repository/trending metadata projections. Never release events."""
    observed = _utc(observed)
    require(kind in ("github_repository_search", "hf_model_trending"), "unregistered activity shape")
    payload = parse_json(data)
    require(isinstance(payload, list) and len(payload) <= MAX_ROWS, "invalid activity rows")
    events, rejected = [], 0
    for i, row in enumerate(payload):
        if not isinstance(row, dict):
            rejected += 1
            continue
        name = row.get("full_name") if kind == "github_repository_search" else row.get("id")
        if not valid(REPO, name):
            rejected += 1
            continue
        # No published_at, createdAt, lastModified, pushed_at, popularity or tag
        # may populate release_date. Retain activity field semantics in provenance.
        schema = kind + "_projection_v1"
        if kind == "github_repository_search":
            entity, eid = "ghrepo:" + name, "github-activity:" + name
            provenance = "pushed_at/created_at are activity/repo metadata, not release publication"
        else:
            entity, eid = "hfmodel:" + name, "hf-trending:" + name
            provenance = "lastModified/createdAt and popularity are registry signals, not release publication"
        events.append(
            Event(
                "repository_activity_observed"
                if kind == "github_repository_search"
                else "registry_trending_observed",
                entity,
                eid,
                None,
                None,
                None,
                "unknown",
                None,
                "release_date_unknown",
                observed.isoformat(),
                digest(data),
                i,
                "https://github.com/" + name
                if kind == "github_repository_search"
                else "https://huggingface.co/" + name,
                schema,
                provenance,
                False,
                None,
                activity_fields=activity_fields(kind, row, observed),
            )
        )
    return receipt(
        kind + "_projection_v1",
        data,
        observed,
        "partial_or_inconsistent" if rejected else "activity_only",
        "activity_coverage_unassessed",
        events,
        rejected,
    )


def compare_ref_observations(old, new):
    require(
        old.event_id == new.event_id
        and old.event_type == new.event_type
        and old.event_type in ("hf_model_tag_observed", "hf_model_branch_observed")
        and old.time_status == new.time_status == "publication_unknown"
        and _parse_date(old.observed_at) < _parse_date(new.observed_at),
        "not an unambiguous ordered ref comparison",
    )
    return {
        "event_id": old.event_id,
        "old_target_commit": old.version_commit,
        "new_target_commit": new.version_commit,
        "old_observed_at": old.observed_at,
        "new_observed_at": new.observed_at,
        "target_changed": old.version_commit != new.version_commit,
        "release_event_inferred": False,
        "semantic_change": "unassessed",
        "event_date": None,
    }


def export_metadata(result):
    """Metadata only: no captured response body or arbitrary title/description."""
    return asdict(result)
