"""Offline editorial issue assembly; structural eligibility is not verified news.

Caller supplies source-specific occurrence receipts and a separate review of the
exact merged event. This module authenticates neither source nor reviewer,
infers no significance or time from keywords and never authorizes publication.
Only explicit event IDs group; semantic deduplication belongs to the reviewer.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timezone
from hashlib import sha256
from urllib.parse import urlsplit

SCHEMA = "radar-editorial-issue-v2"
STAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})", re.ASCII)
DAY = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,159}", re.ASCII)
OCCURRENCE = {"submitted", "revised", "published", "released", "merged", "announced", "followup"}
TIME_FIELDS = OCCURRENCE | {"updated", "observed", "unknown"}
EVENT_FIELDS = {"event_id", "topic", "title", "previous_state", "new_state", "consequence", "scope",
                "limitations", "anchor_occurrence_id", "event_type", "event_time", "precision", "receipts"}
RECEIPT_FIELDS = {"receipt_id", "url", "role", "support_role", "occurrence_id", "time_field", "source_time", "precision", "observed_by", "observation_precision",
                  "support", "source_status"}
REVIEW_FIELDS = {"event_id", "event_sha256", "reviewer", "review_origin", "tier", "reason", "supports_delta", "supports_scope",
                 "material_consequence", "primary_occurrence_reviewed", "dedup_reviewed"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(value, expected, name):
    require(type(value) is dict and set(value) == expected, f"invalid {name} fields")


def string(value, name, limit=1800):
    require(type(value) is str and 0 < len(value.strip()) <= limit and len(value) <= limit,
            f"invalid {name}")
    require(not any(ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF for c in value),
            f"unsafe {name}")
    return value


def identifier(value):
    require(type(value) is str and ID.fullmatch(value), "invalid identifier")
    return value


def timestamp(value):
    require(type(value) is str and STAMP.fullmatch(value), "timestamp requires explicit time and offset")
    require(not value.endswith("-00:00"), "unknown UTC offset")
    if not value.endswith("Z"):
        require(int(value[-5:-3]) <= 23 and int(value[-2:]) <= 59, "invalid UTC offset")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise ValueError("invalid timestamp") from exc


def dated(value, precision):
    if precision == "timestamp":
        return timestamp(value)
    if precision == "day":
        require(type(value) is str and DAY.fullmatch(value), "invalid source-reported day")
        return date.fromisoformat(value)
    require(precision == "unknown" and value is None, "invalid unknown event time")
    return None


def https_url(value):
    string(value, "source URL", 1200)
    require(value.isascii() and not any(c.isspace() or c == "\\" for c in value), "unsafe source URL")
    try:
        parsed = urlsplit(value)
        host = parsed.hostname
        require(parsed.scheme == "https" and host and "." in host and parsed.port in (None, 443)
                and not parsed.username and not parsed.password and not parsed.query,
                "source URL must be direct HTTPS without credentials or query")
        require(bool(re.fullmatch(r"[a-z0-9.-]+", host)) and not host.endswith((".local", ".internal"))
                and not re.fullmatch(r"[0-9.]+", host), "unsupported source host")
    except ValueError as exc:
        raise ValueError("invalid source URL") from exc
    return value


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                             allow_nan=False).encode("utf-8")).hexdigest()


def receipt(value):
    fields(value, RECEIPT_FIELDS, "receipt")
    identifier(value["receipt_id"])
    https_url(value["url"])
    require(value["role"] in {"primary", "secondary"}, "invalid source role")
    require(value["time_field"] in TIME_FIELDS, "invalid time field")
    require(value["support_role"] in {"occurrence", "context"}, "invalid support role")
    if value["support_role"] == "occurrence":
        identifier(value["occurrence_id"])
        require(value["time_field"] in OCCURRENCE, "occurrence receipt must name occurrence field")
    else:
        require(value["occurrence_id"] is None, "context receipt cannot identify occurrence")
    require(value["source_status"] in {"public_source_read", "metadata_only", "unavailable"},
            "invalid source status")
    string(value["support"], "support summary")
    require(value["observation_precision"] in {"exact", "upper_bound"}, "invalid observation precision")
    observed = timestamp(value["observed_by"])
    occurrence = dated(value["source_time"], value["precision"])
    if isinstance(occurrence, datetime):
        require(occurrence <= observed, "source time after observation")
    if type(occurrence) is date:
        # A displayed day lacks a source offset. Allow one-day timezone boundary,
        # but the value cannot establish strict timestamp recency in any case.
        require((occurrence - observed.date()).days <= 1, "source day implausibly after observation")
    if value["time_field"] == "unknown":
        require(value["precision"] == "unknown", "unknown time field cannot assert source time")
    return dict(value)


def group_events(rows):
    """Group editorial families; each explicit occurrence has one consistent time/type.

    Anchor and related occurrences remain distinct. Conflicting dates or types
    for the same occurrence ID fail closed; another related occurrence does not
    establish the anchor's freshness. Equivalent offset timestamps are equal.
    """
    require(type(rows) is list and len(rows) <= 1000, "invalid candidate list")
    grouped = {}
    receipt_owners = {}
    occurrence_owners = {}
    occurrence_values = {}
    for row in rows:
        fields(row, EVENT_FIELDS, "event")
        key = identifier(row["event_id"])
        for name in ("topic", "title", "previous_state", "new_state", "consequence", "scope", "limitations"):
            string(row[name], name)
        require(row["previous_state"].strip() != row["new_state"].strip(), "no explicit state delta")
        require(row["event_type"] in OCCURRENCE, "invalid occurrence type")
        anchor = identifier(row["anchor_occurrence_id"])
        anchor_value = (row["event_type"], row["precision"], dated(row["event_time"], row["precision"]))
        require(occurrence_owners.setdefault(anchor, key) == key, "occurrence reused across events")
        require(occurrence_values.setdefault(anchor, anchor_value) == anchor_value, "conflicting anchor occurrence")
        require(type(row["receipts"]) is list and 0 < len(row["receipts"]) <= 50, "receipts required")
        description = {k: v for k, v in row.items() if k != "receipts"}
        current = grouped.setdefault(key, (description, {}))
        require(current[0] == description, "conflicting descriptions for same event")
        for source in row["receipts"]:
            source = receipt(source)
            rid = source["receipt_id"]
            if source["support_role"] == "occurrence":
                oid = source["occurrence_id"]
                occurrence_value = (source["time_field"], source["precision"],
                                    dated(source["source_time"], source["precision"]))
                require(occurrence_owners.setdefault(oid, key) == key, "occurrence reused across events")
                require(occurrence_values.setdefault(oid, occurrence_value) == occurrence_value,
                        "conflicting occurrence type, precision or time")
            # A receipt can only belong to one exact editorial event. Distinct
            # support statements from the same document need distinct receipts.
            require(receipt_owners.setdefault(rid, key) == key, "receipt reused across events")
            require(current[1].setdefault(rid, source) == source, "conflicting receipt ID")
    return [{**desc, "receipts": sorted(sources.values(), key=lambda s: s["receipt_id"])}
            for desc, sources in grouped.values()]


def _occurrence_receipts(event, cutoff):
    eligible = []
    expected = dated(event["event_time"], event["precision"])
    for source in event["receipts"]:
        require(timestamp(source["observed_by"]) <= cutoff, "post-cutoff source observation")
        if (source["role"] == "primary" and source["source_status"] == "public_source_read"
                and source["support_role"] == "occurrence"
                and source["occurrence_id"] == event["anchor_occurrence_id"]
                and source["time_field"] == event["event_type"]
                and source["precision"] == event["precision"]
                and dated(source["source_time"], source["precision"]) == expected
                and expected is not None):
            eligible.append(source["receipt_id"])
    return eligible


def assemble_issue(*, window_start, cutoff, candidates, reviews, claimed_writer, coverage):
    """Create an ordered candidate edition, with no story quota or publication authority.

    The occurrence window is (start, cutoff]. Day precision is contextual only;
    timestamps require an explicit offset, never inferred from observation time.
    A reviewer-provided decision is mandatory for every included event. Distinct
    writer/reviewer names and an event digest bind claimed input, not trust.
    """
    start, end = timestamp(window_start), timestamp(cutoff)
    require(start < end, "empty or reversed editorial window")
    identifier(claimed_writer)
    fields(coverage, {"status", "checked", "gaps"}, "coverage")
    require(coverage["status"] in {"selective", "degraded", "unknown"}, "unsupported coverage assertion")
    for k in ("checked", "gaps"):
        require(type(coverage[k]) is list and len(coverage[k]) <= 100, "invalid coverage list")
        for value in coverage[k]:
            string(value, "coverage detail")
    require(bool(coverage["gaps"]), "coverage limitations required")
    events = group_events(candidates)
    by_id = {e["event_id"]: e for e in events}
    require(type(reviews) is list and len(reviews) <= len(events), "invalid review list")
    reviewed = {}
    for review in reviews:
        fields(review, REVIEW_FIELDS, "review")
        key = identifier(review["event_id"])
        require(key in by_id and key not in reviewed, "unknown or duplicate review")
        require(review["event_sha256"] == digest(by_id[key]), "review does not bind exact merged event")
        require(identifier(review["reviewer"]).casefold() != claimed_writer.casefold(), "same claimed writer/reviewer")
        require(review["tier"] in {"major", "worth_reading", "tape", "hold"}, "unknown editorial tier")
        string(review["reason"], "editorial reason")
        require(review["review_origin"] in {"detached_candidate_review", "transcribed_editorial_label"},
                "unknown review origin")
        for name in REVIEW_FIELDS - {"event_id", "event_sha256", "reviewer", "review_origin", "tier", "reason"}:
            require(type(review[name]) is bool, "invalid review verdict")
        reviewed[key] = review
    output = {"schema": SCHEMA, "window_start": window_start, "cutoff": cutoff,
              "coverage": {k: list(v) if type(v) is list else v for k, v in coverage.items()},
              "major": [], "worth_reading": [], "tape": [], "dated_tape": [], "held": [],
              "review_authentication": "unassessed", "semantic_support": "unassessed",
              "publication_eligible": False}
    for event in events:
        key = event["event_id"]
        occurrence_ids = _occurrence_receipts(event, end)
        when = dated(event["event_time"], event["precision"])
        if isinstance(when, datetime):
            require(when <= end, "post-cutoff event occurrence")
        fresh = isinstance(when, datetime) and start < when <= end and bool(occurrence_ids)
        dated_tape = type(when) is date and start.date() <= when <= end.date() and bool(occurrence_ids)
        decision = reviewed.get(key)
        reason = None
        if decision is None:
            reason = "no exact event review supplied"
        elif decision["tier"] == "hold":
            reason = "editorial hold"
        elif not all(decision[n] for n in ("supports_delta", "supports_scope", "primary_occurrence_reviewed",
                                          "dedup_reviewed")) or not occurrence_ids:
            reason = "required claimed review or matching dated primary occurrence receipt absent"
        elif decision["tier"] == "major" and not fresh:
            reason = "strict timestamp recency not established"
        elif decision["tier"] == "tape" and not (fresh or dated_tape):
            reason = "no qualifying recent timestamp or source-reported day"
        elif type(when) is date and when > end.date():
            reason = "source-reported date after UTC cutoff day; not included"
        elif decision["tier"] == "major" and not decision["material_consequence"]:
            reason = "material consequence not endorsed by claimed reviewer"
        if reason:
            output["held"].append({"event_id": key, "reason": reason})
            continue
        temporal_label = "in_window_source_reported_timestamp" if fresh else "dated_context_not_strictly_fresh"
        tier = "dated_tape" if decision["tier"] == "tape" and not fresh else decision["tier"]
        output[tier].append({**event, "temporal_label": temporal_label,
                                        "matching_occurrence_receipt_ids": occurrence_ids,
                                        "editorial_review": dict(decision)})
    output["major_status"] = "candidate_major_present" if output["major"] else "no_major_eligible_in_reviewed_input"
    return output
