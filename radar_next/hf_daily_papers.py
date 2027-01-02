"""Offline metadata-only HF Daily Papers date/page adapter.

No transport, credentials, ranking, semantic novelty, or activation. A dated
HF list membership is a discovery signal, never an arXiv publication event.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import date, datetime, timezone
from hashlib import sha256
import re
from urllib.parse import urlencode

from .primary_releases import _load_bounded_json

ENDPOINT = "https://huggingface.co/api/daily_papers"
MAX_BYTES = 2 * 1024 * 1024
MAX_PAGES = 10
MAX_LIMIT = 100
DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})")
ARXIV = re.compile(r"([0-9]{2})(0[1-9]|1[0-2])\.([0-9]{4,5})(?:v([1-9][0-9]{0,3}))?")
HEX = re.compile(r"[a-f0-9]{64}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def checked_day(value):
    require(type(value) is str and DAY.fullmatch(value), "invalid ISO day")
    return date.fromisoformat(value)


def checked_timestamp(value):
    require(type(value) is str and STAMP.fullmatch(value), "invalid offset timestamp")
    require(not value.endswith("-00:00"), "unknown UTC offset")
    if not value.endswith("Z"):
        require(int(value[-5:-3]) <= 23 and int(value[-2:]) <= 59, "invalid offset")
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def arxiv_identity(value):
    """Only modern numeric IDs supported; do not invent versions for bare IDs."""
    require(type(value) is str and (m := ARXIV.fullmatch(value)), "unsupported arXiv ID")
    yy, mm, serial, version = m.groups()
    require((int(yy), int(mm)) >= (7, 4) and int(serial) > 0, "invalid modern arXiv ID")
    require(len(serial) == (4 if int(yy) < 15 else 5), "invalid modern ID serial width")
    return f"{yy}{mm}.{serial}", int(version) if version else None


def request_url(day, page, limit):
    checked_day(day)
    require(type(page) is int and 0 <= page < MAX_PAGES, "page outside bounded range")
    require(type(limit) is int and 1 <= limit <= MAX_LIMIT, "invalid page limit")
    return f"{ENDPOINT}?{urlencode({'date': day, 'p': page, 'limit': limit, 'sort': 'publishedAt'})}"


def source_date(value, observed):
    """Preserve only a safe provider metadata day and status, not an event instant."""
    if value is None:
        return None, "missing"
    try:
        if type(value) is str and DAY.fullmatch(value):
            day = checked_day(value)
            if day > observed.date():
                return None, "post_observation"
            return day.isoformat(), "date_only"
        stamp = checked_timestamp(value)
        if stamp > observed:
            return None, "post_observation"
        return stamp.date().isoformat(), "timestamp_reduced_to_utc_day"
    except (ValueError, OverflowError):
        return None, "malformed"


@dataclass(frozen=True)
class Row:
    row_index: int
    canonical_id: str
    version: int | None
    hf_paper_reported_day: str | None
    paper_date_status: str
    hf_curated_day: str | None
    curated_date_status: str
    requested_day_membership: str
    top_published_day_uninterpreted: str | None
    top_published_status: str


@dataclass(frozen=True)
class Page:
    requested_day: str
    page: int
    limit: int
    url: str
    observed_by: str
    raw_response_sha256: str
    raw_response_bytes: int
    digest_status: str
    link_header_present: bool | None
    row_count: int
    rejected_rows: int
    rows: tuple[Row, ...]


def _identity(paper, entry):
    # Do not fall back from a malformed nested ID to an outer ambiguous ID.
    nested = [arxiv_identity(paper[k]) for k in ("id", "arxivId") if k in paper and paper[k] is not None]
    require(bool(nested), "missing nested arXiv ID")
    outer = [arxiv_identity(entry[k]) for k in ("id", "arxivId") if k in entry and entry[k] is not None]
    all_ids = nested + outer
    require(len({x[0] for x in all_ids}) == 1, "conflicting canonical arXiv IDs")
    versions = {x[1] for x in all_ids if x[1] is not None}
    require(len(versions) <= 1, "conflicting version IDs")
    # A bare nested ID must not get a version inferred from ambiguous outer data.
    nested_versions = {x[1] for x in nested if x[1] is not None}
    return nested[0][0], next(iter(nested_versions), None)


def _row(entry, index, requested_day, observed):
    require(type(entry) is dict and type(entry.get("paper")) is dict, "expected nested paper object")
    paper = entry["paper"]
    key, version = _identity(paper, entry)
    require((2000 + int(key[:2]), int(key[2:4])) <= (observed.year, observed.month),
            "arXiv ID month after observation bound")
    published, pub_status = source_date(paper.get("publishedAt"), observed)
    # Observed official API uses nested submittedOnDailyAt. Top publishedAt is
    # ambiguous (actual values differ from paper.publishedAt), not a fallback.
    curated, cur_status = source_date(paper.get("submittedOnDailyAt"), observed)
    if "submittedOnDailyAt" in entry:
        outer_curated, outer_status = source_date(entry["submittedOnDailyAt"], observed)
        if outer_curated != curated or outer_status in {"malformed", "post_observation"}:
            curated, cur_status = None, "conflicting_curated_metadata"
    top_day, top_status = source_date(entry.get("publishedAt"), observed)
    membership = "confirmed_provider_day" if curated == requested_day else "mismatch" if curated else "unknown"
    if published and curated and published > curated:
        pub_status = "reported_day_after_curation_not_event_proof"
    return Row(index, "arxiv:" + key, version, published, pub_status, curated, cur_status, membership,
               top_day, top_status)


def _parse_rows(rows, *, day, page, limit, observed_by, raw_sha, raw_bytes, digest_status, link_present):
    url = request_url(day, page, limit)
    observed = checked_timestamp(observed_by)
    require(checked_day(day) <= observed.date(), "requested day after observation bound")
    require(type(rows) is list and len(rows) <= limit, "invalid page response shape or limit")
    require(type(raw_sha) is str and HEX.fullmatch(raw_sha), "invalid source digest")
    require(type(raw_bytes) is int and 0 < raw_bytes <= MAX_BYTES, "invalid response byte count")
    require(link_present is None or type(link_present) is bool, "invalid Link header evidence")
    accepted = []
    rejected = 0
    for i, value in enumerate(rows):
        try:
            accepted.append(_row(value, i, day, observed))
        except (ValueError, OverflowError, TypeError):
            rejected += 1
    return Page(day, page, limit, url, observed_by, raw_sha, raw_bytes, digest_status, link_present,
                len(rows), rejected, tuple(accepted))


def parse_page(raw, *, day, page, limit, observed_by, link_header_present=None):
    """Inspect bounded raw bytes in memory; return no raw content or personal fields."""
    require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES, "response exceeds bounded size")
    rows = _load_bounded_json(raw)
    return _parse_rows(rows, day=day, page=page, limit=limit, observed_by=observed_by,
                       raw_sha=sha256(raw).hexdigest(), raw_bytes=len(raw), digest_status="computed_from_input_bytes",
                       link_present=link_header_present)


def parse_metadata_projection(raw, *, day, page, limit, expected_projection_sha256):
    """Read separately pinned, sanitized historical projection, not original response.

    The captured raw-body digest is reported metadata, not recomputed or authenticated.
    Every projected row already excludes body and user fields; we parse only the
    documented narrow fields again. No claims that sanitization is lossless.
    """
    require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES, "projection exceeds bound")
    require(sha256(raw).hexdigest() == expected_projection_sha256, "projection digest mismatch")
    obj = _load_bounded_json(raw)
    required = {"kind", "request_url", "observed_by", "observation_precision", "raw_response_sha256",
                "raw_response_bytes", "projected_rows", "pagination_link_present"}
    require(type(obj) is dict and set(obj) == required, "invalid projection shape")
    require(obj["kind"] == "live_public_metadata_projection_only" and
            obj["observation_precision"] == "upper_bound_after_read", "unsupported projection provenance")
    require(obj["request_url"] == request_url(day, page, limit), "projection request mismatch")
    return _parse_rows(obj["projected_rows"], day=day, page=page, limit=limit, observed_by=obj["observed_by"],
                       raw_sha=obj["raw_response_sha256"], raw_bytes=obj["raw_response_bytes"],
                       digest_status="reported_raw_digest_not_recomputed",
                       link_present=obj["pagination_link_present"])


def _validate_page_receipt(p):
    """Enforce narrow metadata shape again; not authentication of Python input."""
    require(p.url == request_url(p.requested_day, p.page, p.limit), "page URL mismatch")
    observed = checked_timestamp(p.observed_by)
    require(checked_day(p.requested_day) <= observed.date(), "requested day after observation bound")
    require(type(p.raw_response_sha256) is str and HEX.fullmatch(p.raw_response_sha256), "invalid page digest")
    require(type(p.raw_response_bytes) is int and 0 < p.raw_response_bytes <= MAX_BYTES, "invalid page bytes")
    require(p.digest_status in {"computed_from_input_bytes", "reported_raw_digest_not_recomputed"}, "invalid digest status")
    require(p.link_header_present is None or type(p.link_header_present) is bool, "invalid Link evidence")
    require(type(p.rows) is tuple and type(p.row_count) is int and type(p.rejected_rows) is int and
            0 <= p.rejected_rows <= p.row_count <= p.limit and len(p.rows) + p.rejected_rows == p.row_count,
            "invalid record count")
    previous = -1
    date_statuses = {"missing", "malformed", "post_observation", "date_only", "timestamp_reduced_to_utc_day"}
    for row in p.rows:
        require(type(row) is Row and type(row.row_index) is int and previous < row.row_index < p.row_count,
                "invalid row index or shape")
        previous = row.row_index
        require(type(row.canonical_id) is str and row.canonical_id.startswith("arxiv:"), "invalid canonical ID")
        key, version = arxiv_identity(row.canonical_id[6:])
        require(version is None and row.canonical_id == "arxiv:" + key, "noncanonical ID")
        require(row.version is None or type(row.version) is int and 1 <= row.version <= 9999, "invalid row version")
        require((2000 + int(key[:2]), int(key[2:4])) <= (observed.year, observed.month), "future arXiv ID month")
        require(row.paper_date_status in date_statuses | {"reported_day_after_curation_not_event_proof"}, "invalid paper date status")
        require(row.curated_date_status in date_statuses | {"conflicting_curated_metadata"}, "invalid curation date status")
        require(row.top_published_status in date_statuses, "invalid top date status")
        for day, status in ((row.hf_paper_reported_day, row.paper_date_status),
                            (row.hf_curated_day, row.curated_date_status),
                            (row.top_published_day_uninterpreted, row.top_published_status)):
            if day is not None:
                require(checked_day(day) <= observed.date() and status in {"date_only", "timestamp_reduced_to_utc_day",
                                                                        "reported_day_after_curation_not_event_proof"},
                        "inconsistent date metadata")
            else:
                require(status in {"missing", "malformed", "post_observation", "conflicting_curated_metadata"},
                        "inconsistent missing date")
        membership = ("confirmed_provider_day" if row.hf_curated_day == p.requested_day else
                      "mismatch" if row.hf_curated_day else "unknown")
        require(row.requested_day_membership == membership, "inconsistent day membership")
        after = bool(row.hf_paper_reported_day and row.hf_curated_day and row.hf_paper_reported_day > row.hf_curated_day)
        require(after == (row.paper_date_status == "reported_day_after_curation_not_event_proof"),
                "inconsistent paper/curation date relationship")


def assemble_day(pages, *, day, limit, cutoff, prior_ids=None):
    """Dedup canonical IDs while retaining exact page/row provenance, no promotion.

    A short/empty listing alone cannot prove global coverage. Only an explicit
    empty terminal page without a Link header supports a bounded traversal stop.
    Page-number pagination may shift; a repeated identity marks partial coverage.
    The supplied prior set is incomplete by default and never proves first sight.
    """
    request_url(day, 0, limit)
    cutoff_dt = checked_timestamp(cutoff)
    require(checked_day(day) <= cutoff_dt.date(), "requested day after cutoff")
    require(type(pages) is list and len(pages) <= MAX_PAGES, "invalid bounded page list")
    prior = None
    if prior_ids is not None:
        require(type(prior_ids) is list and len(prior_ids) <= 10000, "invalid prior ID set")
        prior = {"arxiv:" + arxiv_identity(value[6:] if type(value) is str and value.startswith("arxiv:")
                                            else value)[0] for value in prior_ids}
    grouped = {}
    issues = []
    receipt_pages = []
    previous_observed = None
    for i, p in enumerate(pages):
        require(type(p) is Page and p.requested_day == day and p.limit == limit and p.page == i,
                "missing, reordered or wrong-day page")
        _validate_page_receipt(p)
        observed = checked_timestamp(p.observed_by)
        require(observed <= cutoff_dt, "post-cutoff observation bound")
        require(previous_observed is None or observed >= previous_observed, "reversed observation bounds")
        previous_observed = observed
        if p.rejected_rows:
            issues.append("rejected_rows")
        if p.row_count == 0 and i != len(pages) - 1:
            issues.append("pages_after_empty")
        receipt_pages.append({k: v for k, v in asdict(p).items() if k != "rows"})
        for row in p.rows:
            target = grouped.setdefault(row.canonical_id, [])
            if target:
                issues.append("repeated_canonical_identity")
            if row.requested_day_membership != "confirmed_provider_day":
                issues.append("unconfirmed_day_membership")
            if row.paper_date_status in {"malformed", "missing", "post_observation", "reported_day_after_curation_not_event_proof"}:
                issues.append("unknown_or_inconsistent_paper_date")
            target.append({**asdict(row), "page": p.page, "raw_response_sha256": p.raw_response_sha256,
                           "observed_by": p.observed_by})
    if not pages:
        issues.append("no_pages_supplied")
    elif not (pages[-1].row_count == 0 and pages[-1].link_header_present is False):
        issues.append("terminal_page_not_established")
        if len(pages) == MAX_PAGES:
            issues.append("page_cap_reached")
    candidates = []
    for key, refs in grouped.items():
        memberships = {r["requested_day_membership"] for r in refs}
        pub_days = {r["hf_paper_reported_day"] for r in refs if r["hf_paper_reported_day"]}
        if len(pub_days) > 1:
            issues.append("conflicting_paper_metadata_days")
        candidates.append({"canonical_id": key, "versions": sorted({r["version"] for r in refs if r["version"] is not None}),
                           "version_unknown": any(r["version"] is None for r in refs),
                           "membership": "confirmed_provider_day" if memberships == {"confirmed_provider_day"} else "unconfirmed_or_conflicting",
                           "prior_lineage": "unknown_without_supplied_lineage" if prior is None else
                           "seen_in_supplied_prior_ids" if key in prior else "not_in_supplied_prior_ids_not_first_seen_proof",
                           "new_publication": "unestablished", "first_observed": "unestablished",
                           "promotion_eligible": False, "receipts": refs})
    return {"schema": "hf-daily-metadata-v1", "requested_day": day, "cutoff": cutoff,
            "status": "partial" if issues else "bounded_page_traversal_exhausted_not_global_coverage",
            "issues": sorted(set(issues)), "pages": receipt_pages, "unique_identities": len(candidates),
            "confirmed_provider_day": sum(c["membership"] == "confirmed_provider_day" for c in candidates),
            "records": candidates, "global_coverage": "unassessed", "source_authentication": "unassessed",
            "semantic_support": "unassessed", "publication_eligible": False}
