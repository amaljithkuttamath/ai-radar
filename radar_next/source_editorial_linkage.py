"""Offline exact source-metadata-to-editorial-reference linkage, not truth review.

The selected target projection and source aggregate are caller-pinned local
files, not authenticated source bytes. A later captured related occurrence
cannot attest the editorial anchor or backdate collection to an old edition.
"""
from __future__ import annotations

import re
from hashlib import sha256

from .editorial_issue import timestamp
from .primary_releases import _load_bounded_json

HEX = re.compile(r"[a-f0-9]{64}")
GH_URL = re.compile(r"https://github\.com/openai/codex/issues/([1-9][0-9]*)(?:#issuecomment-([1-9][0-9]*))?")
ARXIV_URL = re.compile(r"https://arxiv\.org/(?:abs|html)/([0-9]{4}\.[0-9]{4,5})(v[1-9][0-9]*)?")
MAX_BYTES = 2 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pinned_json(raw, expected_sha):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES, "invalid bounded JSON bytes")
    require(type(expected_sha) is str and HEX.fullmatch(expected_sha) and sha256(raw).hexdigest() == expected_sha,
            "local input pin mismatch")
    return _load_bounded_json(raw)


def target_events(projection, aggregate, *, aggregate_sha):
    """Validate source event identity and cross-check observation hash/time with aggregate.

    Omits source request locators. The original target-only receipt digest is
    reported from both inputs; its private raw bytes are not present here.
    """
    require(projection["schema"] == "target-only-collector-event-projection-v1", "unexpected target projection")
    require(projection["aggregate_receipt_sha256"] == aggregate_sha, "target aggregate pin mismatch")
    require(aggregate["schema"] == projection["source_capture_schema"] == "radar-next-github-issue-capture-v3",
            "unexpected source receipt schema")
    target_sha = projection["reported_target_receipt_sha256"]
    require(type(target_sha) is str and HEX.fullmatch(target_sha) and target_sha == aggregate["target_receipt_sha256"],
            "reported private target digest mismatch")
    events = projection["events"]
    require(type(events) is list and len(events) <= 20 and len(events) == aggregate["target_event_count"],
            "selected target count mismatch")
    by_id = {}
    for event in events:
        require(type(event) is dict and set(event) == {"event_id", "event_type", "group_id", "issue_number",
                "native_id", "source_reported_at", "source_reported_field", "source_url", "observation_receipts"},
                "invalid projected event fields")
        require(type(event["native_id"]) is int and 0 < event["native_id"] < 2**63 and
                type(event["issue_number"]) is int and 0 < event["issue_number"] < 2**63,
                "invalid native identities")
        match = GH_URL.fullmatch(event["source_url"])
        require(match is not None and int(match[1]) == event["issue_number"], "source URL/issue identity mismatch")
        kind = "new_comment" if match[2] else "new_issue"
        require(event["event_type"] == kind and event["source_reported_field"] == "created_at",
                "only exact created occurrence metadata can link")
        if match[2]:
            require(int(match[2]) == event["native_id"], "native comment URL mismatch")
        require(event["group_id"] == f'github-issue:openai/codex:{event["issue_number"]}', "group identity mismatch")
        when = timestamp(event["source_reported_at"])
        require(timestamp(aggregate["start_exclusive"]) < when <= timestamp(aggregate["end_inclusive"]),
                "source occurrence outside source window")
        canonical_time = when.isoformat().replace("+00:00", "Z")
        require(event["event_id"] == f'github:openai/codex:{kind}:{event["native_id"]}:{canonical_time}',
                "source event ID mismatch")
        require(event["event_id"] not in by_id, "duplicate source event ID")
        locs = event["observation_receipts"]
        require(type(locs) is list and 0 < len(locs) <= 10, "invalid observation receipt list")
        seen = set()
        for loc in locs:
            require(type(loc) is dict and set(loc) == {"metadata_sha256", "observed_at"}, "invalid observation fields")
            digest = loc["metadata_sha256"]
            observed = timestamp(loc["observed_at"])
            require(type(digest) is str and HEX.fullmatch(digest) and
                    when <= timestamp(aggregate["end_inclusive"]) <= observed, "invalid observation chronology")
            key = (digest, observed)
            require(key not in seen, "duplicate observation receipt")
            seen.add(key)
            lane = "issues" if kind == "new_issue" else "comments"
            matches = [a for a in aggregate["capture_summary"] if a["metadata_sha256"] == digest and
                       timestamp(a["observed_at"]) == observed and a["lane"] == lane and a["response_status"] == 200]
            require(len(matches) == 1 and matches[0]["row_count"] > 0, "observation not linked to one aggregate capture")
        by_id[event["event_id"]] = event
    return by_id


def link_event(event, *, claims, source_events, edition_cutoff, audit_cutoff):
    """Require declared source IDs, match exact URL and source time, distinguish later evidence.

    Claims name the editorial receipt and whether collector linkage is required
    or direct/manual source check was reported. No cross-story identity inference.
    """
    edition_end, audit_end = timestamp(edition_cutoff), timestamp(audit_cutoff)
    require(edition_end <= audit_end, "audit precedes edition")
    receipts = {r["receipt_id"]: r for r in event["receipts"]}
    require(len(receipts) == len(event["receipts"]), "duplicate editorial source receipt")
    require(type(claims) is list and len(claims) <= len(receipts), "invalid linkage claim list")
    by_id = {}
    for claim in claims:
        require(type(claim) is dict and set(claim) == {"receipt_id", "mode", "source_event_id"}, "invalid linkage claim")
        rid = claim["receipt_id"]
        require(rid in receipts and rid not in by_id, "unknown or duplicate editorial receipt reference")
        require(claim["mode"] in {"collector_required", "manual_source_check_declared"}, "invalid linkage mode")
        require((type(claim["source_event_id"]) is str and bool(claim["source_event_id"])) if
                claim["mode"] == "collector_required" else claim["source_event_id"] is None, "invalid declared event ID")
        by_id[rid] = claim
    rows = []
    for rid, r in receipts.items():
        claim = by_id.get(rid)
        anchor = r["support_role"] == "occurrence" and r["occurrence_id"] == event["anchor_occurrence_id"]
        result = {"receipt_id": rid, "anchor": anchor, "status": "not_claimed", "collector_observed_by_edition": False}
        if claim:
            if anchor and (r["time_field"] != event["event_type"] or r["precision"] != event["precision"] or
                           r["precision"] == "timestamp" and timestamp(r["source_time"]) != timestamp(event["event_time"])):
                result["status"] = "held_anchor_occurrence_mismatch"
            elif r["support_role"] != "occurrence" or r["precision"] != "timestamp" or r["role"] != "primary" or r["source_status"] != "public_source_read":
                result["status"] = "held_ineligible_editorial_reference"
            elif timestamp(r["source_time"]) > timestamp(r["observed_by"]) or timestamp(r["observed_by"]) > edition_end:
                result["status"] = "held_editorial_source_after_cutoff"
            elif claim["mode"] == "manual_source_check_declared":
                result["status"] = "manual_source_check_declared_not_collector_linked"
            else:
                matched = source_events.get(claim["source_event_id"])
                if matched is None:
                    result["status"] = "held_source_event_not_in_selected_projection"
                elif (matched["event_id"] != claim["source_event_id"] or matched["source_url"] != r["url"] or
                      timestamp(matched["source_reported_at"]) != timestamp(r["source_time"]) or
                      matched["source_reported_field"] != "created_at" or r["time_field"] != "followup"):
                    result["status"] = "held_exact_url_time_or_occurrence_mismatch"
                else:
                    eligible = [x for x in matched["observation_receipts"] if timestamp(x["observed_at"]) <= audit_end]
                    if not eligible:
                        result["status"] = "held_source_observation_after_audit"
                    else:
                        result["collector_observed_by_edition"] = any(timestamp(x["observed_at"]) <= edition_end for x in eligible)
                        result["status"] = ("exact_metadata_link_by_edition" if result["collector_observed_by_edition"] else
                                            "exact_metadata_link_later_observation_not_backdated")
                        result["matched_metadata_sha256"] = sorted({x["metadata_sha256"] for x in eligible})
                        result["matched_observed_at"] = sorted({x["observed_at"] for x in eligible})
        rows.append(result)
    anchors = [r for r in rows if r["anchor"]]
    if any(r["status"] == "exact_metadata_link_by_edition" for r in anchors):
        anchor_status = "collector_anchor_linked_by_edition"
    elif any(r["status"] == "exact_metadata_link_later_observation_not_backdated" for r in anchors):
        anchor_status = "collector_anchor_linked_only_later"
    elif any(r["status"] == "manual_source_check_declared_not_collector_linked" for r in anchors):
        anchor_status = "manual_anchor_declared_not_collector_linked"
    else:
        anchor_status = "collector_anchor_unproven_hold"
    return {"editorial_event_id": event["event_id"], "anchor_status": anchor_status,
            "collector_anchor_linked_by_edition": anchor_status == "collector_anchor_linked_by_edition",
            "collector_claims_held": sum(r["status"].startswith("held_") for r in rows), "receipts": rows,
            "source_authentication": "unassessed", "semantic_support": "unassessed", "publication_eligible": False}


def hf_context(event, hf_results, *, edition_cutoff, audit_cutoff):
    """Canonical-ID context only; curation is not publication or version proof."""
    edition_end, audit_end = timestamp(edition_cutoff), timestamp(audit_cutoff)
    require(edition_end <= audit_end, "audit precedes edition")
    ids = {"arxiv:" + m[1] for r in event["receipts"] if (m := ARXIV_URL.fullmatch(r["url"]))}
    context = []
    for packet in hf_results:
        require(packet["schema"] == "hf-daily-metadata-v1" and packet["publication_eligible"] is False and
                packet["source_authentication"] == packet["semantic_support"] == "unassessed", "invalid HF scope")
        observed = [timestamp(p["observed_by"]) for p in packet["pages"]]
        require(all(t <= audit_end for t in observed), "HF observation after audit")
        matches = [r for r in packet["records"] if r["canonical_id"] in ids]
        require(all(r["promotion_eligible"] is False and r["new_publication"] == "unestablished" for r in matches),
                "HF context cannot be a publication event")
        context.append({"curated_day": packet["requested_day"], "page_scope_status": packet["status"],
                        "observed_after_edition": any(t > edition_end for t in observed),
                        "canonical_matches": len(matches), "confirmed_provider_day": sum(r["membership"] == "confirmed_provider_day" for r in matches),
                        "publication_occurrence_link": "unestablished", "version_link": "unestablished"})
    return {"editorial_event_id": event["event_id"], "context": context, "publication_eligible": False,
            "source_authentication": "unassessed", "semantic_support": "unassessed"}
