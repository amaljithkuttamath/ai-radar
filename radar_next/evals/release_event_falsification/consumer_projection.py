"""Offline consumer-safe projection of exact synthetic release receipts.

Only a separately typed publication_candidate record can be admitted. Source
observations (including contradictory published-type records) cannot promote.
"""

from __future__ import annotations

import json
from datetime import date, datetime
from hashlib import sha256
from pathlib import Path

from radar_next.primary_releases import Capture, _parse_date
from radar_next.release_events import VendorSchema, activities, github, hf_refs, vendor_notes

ROOT = Path(__file__).parent
PINS = {
    "fixture.json": "f28234b2c242222d2ec8c4a4fb8ad8a53cde513f3f53ed9dc7fe655ac56a933f",
    "report.json": "a9b17350904d41c4717904cb7cc469755c3ea359a16554f28fa282610a343351",
    "../../release_events.py": "dc61903b4ffd6f6eaf79307370764821e995209f877e6c53b23ca4948df2621c",
    "../../primary_releases.py": "dc53323befed863b66e5425b640b229b06a274ccd678cd080bb5be8f4b55a967",
}


def sha(data):
    return sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def iso(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00") if value.endswith("Z") else value)


def raw_bytes(payload):
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def input_rows(kind, payload):
    if kind == "hf_refs":
        return payload["tags"] + payload["branches"]
    if kind == "vendor":
        return payload["records"]
    return payload


def timestamp_reason(kind, row, event):
    if kind not in ("github", "vendor"):
        return "no_release_date_on_activity_or_ref_schema"
    field = "published_at" if kind == "github" else "publication_date"
    if not isinstance(row, dict):
        return "source_row_malformed"
    if field not in row:
        return "publication_field_absent"
    if row[field] is None:
        return "publication_field_explicit_null"
    if kind == "vendor" and row.get("date_basis") in (
        "UTC_calendar_date",
        "local_calendar_date_unknown_timezone",
    ):
        try:
            value = row[field]
            require(
                isinstance(value, str) and date.fromisoformat(value).isoformat() == value, "not calendar date"
            )
        except ValueError:
            return "publication_field_invalid"
        return (
            "publication_date_timezone_unknown"
            if row["date_basis"] == "local_calendar_date_unknown_timezone"
            else "reported_calendar_date"
        )
    if _parse_date(row[field]) is None:
        return "publication_field_invalid"
    return "reported_timestamp"


def exact_receipt(case, start, end, observed):
    """Input projections only; re-run the locked candidate, never trust caller flags."""
    data = raw_bytes(case["payload"])
    kind = case["kind"]
    if kind == "github":
        receipt = github(Capture(case["source_url"], 200, observed, data, False), start=start, end=end)
    elif kind == "vendor":
        receipt = vendor_notes(
            VendorSchema("fixture", "https://docs.example.invalid/releases.json", "/releases/"),
            data,
            observed,
            start=start,
            end=end,
        )
    elif kind == "hf_refs":
        receipt = hf_refs(case["repo"], data, observed)
    elif kind in ("github_repository_search", "hf_model_trending"):
        receipt = activities(kind, data, observed)
    else:
        raise ValueError("unknown input schema")
    return data, receipt


def _is_admissible_recomputed_receipt_only(kind, event, reason):
    """Internal gate only on receipt events independently recomputed by project; not a generic input validator."""
    if event is None:
        return False
    primary_type = (
        kind == "github"
        and event.source_schema == "github_releases_api_response"
        and event.event_type == "github_release_published"
        and event.claimed_stability in ("stable", "prerelease")
        and reason == "reported_timestamp"
        and event.event_date_precision == "timestamp"
        and event.event_date_field == "published_at"
    ) or (
        kind == "vendor"
        and event.source_schema == "vendor_explicit_release_note_projection_v1"
        and event.event_type == "vendor_release_note_published"
        and reason in ("reported_timestamp", "reported_calendar_date")
        and event.event_date_precision in ("timestamp", "date")
        and event.event_date_field
        in ("publication_date/UTC_calendar_date", "publication_date/RFC3339_timestamp")
    )
    if event.event_date_precision == "timestamp":
        valid_date = _parse_date(event.event_date) is not None
    elif event.event_date_precision == "date":
        try:
            valid_date = (
                isinstance(event.event_date, str)
                and date.fromisoformat(event.event_date).isoformat() == event.event_date
            )
        except ValueError:
            valid_date = False
    else:
        valid_date = False
    return bool(
        primary_type
        and valid_date
        and event.primary_release_event_candidate is True
        and event.time_status == "in_window"
        and event.event_date
        and event.entity_id
        and event.event_id
        and event.version
        and event.event_locator
    )


def provenance(receipt, event, index):
    return {
        "capture_digest": receipt.capture_digest,
        "source_schema": receipt.source_schema,
        "captured_at": receipt.observed_at,
        "entry_index": index,
        "source_url": event.source_url if event else None,
        "event_locator": event.event_locator if event else None,
        "reported_provenance": event.provenance if event else "source_row_rejected_by_parser",
        "source_authentication": "unassessed",
        "semantic_support": "unassessed",
        "availability": "unassessed",
    }


def project(case, start, end, observed, claimed_receipt=None):
    data, receipt = exact_receipt(case, start, end, observed)
    if claimed_receipt is not None:
        require(claimed_receipt == receipt, "receipt drift or contradictory supplied event fields")
    require(receipt.capture_digest == sha(data), "receipt byte identity mismatch")
    retained = {event.entry_index: event for event in receipt.events}
    require(len(retained) == len(receipt.events), "duplicate entry indices")
    candidates = []
    metadata = []
    for i, row in enumerate(input_rows(case["kind"], case["payload"])):
        event = retained.get(i)
        reason = timestamp_reason(case["kind"], row, event)
        proof = provenance(receipt, event, i)
        if _is_admissible_recomputed_receipt_only(case["kind"], event, reason):
            candidates.append(
                {
                    "record_type": "publication_candidate",
                    "publication_candidate": True,
                    "candidate_kind": event.event_type,
                    "entity_id": event.entity_id,
                    "event_id": event.event_id,
                    "version": event.version,
                    "event_date": event.event_date,
                    "event_date_precision": event.event_date_precision,
                    "time_field_state": reason,
                    "reported_stability": event.claimed_stability,
                    "reported_date_field": event.event_date_field,
                    "provenance": proof,
                }
            )
        else:
            # Deliberately NOT named event_type/candidate_kind; cannot be mistaken
            # for a normalized publication-candidate by generic type-only code.
            metadata.append(
                {
                    "record_type": "source_observation_only",
                    "publication_candidate": False,
                    "identity": event.event_id if event else None,
                    "version_observed": event.version if event else None,
                    "version_commit_observed": event.version_commit if event else None,
                    "reported_observation_kind": event.event_type if event else "rejected_source_row",
                    "reported_time_state": event.time_status if event else "rejected_by_parser",
                    "reported_publication_value": event.event_date if event else None,
                    "reported_date_field": event.event_date_field if event else None,
                    "activity_fields": event.activity_fields if event else (),
                    "time_field_state": reason,
                    "provenance": proof,
                }
            )
    require(
        len(candidates) + len(metadata) == len(input_rows(case["kind"], case["payload"])),
        "projection membership mismatch",
    )
    return {
        "case": case["id"],
        "source_schema": receipt.source_schema,
        "capture_digest": receipt.capture_digest,
        "coverage": receipt.coverage,
        "status": receipt.status,
        "publication_candidates": candidates,
        "source_observations": metadata,
        "publication_eligible": False,
        "verified_launches": "unassessed",
    }


def run():
    for name, pin in PINS.items():
        require(sha((ROOT / name).read_bytes()) == pin, "frozen input changed")
    fixture = json.loads((ROOT / "fixture.json").read_text())
    old = json.loads((ROOT / "report.json").read_text())
    prior = {(row["case"], row["index"]): row for row in old["rows"]}
    start, end, observed = map(iso, (fixture["start"], fixture["end"], fixture["observed_at"]))
    projections = []
    compare = []
    for case in fixture["cases"]:
        result = project(case, start, end, iso(case["observed_at"]) if "observed_at" in case else observed)
        projections.append(result)
        for kind in ("publication_candidates", "source_observations"):
            for row in result[kind]:
                index = row["provenance"]["entry_index"]
                exp = prior[case["id"], index]
                promote = row["publication_candidate"]
                compare.append(
                    {
                        "case": case["id"],
                        "index": index,
                        "expected_category": exp["expected_category"],
                        "candidate_projection": promote,
                        "frozen_strict_prediction": exp["strict_promote"],
                        "matches_frozen_prediction": promote == exp["strict_promote"],
                        "matches_frozen_expectation": promote == (exp["expected_category"] == "event"),
                    }
                )
    return {
        "scope": "synthetic consumer-shape safety only; no accuracy/recall/real launch claim",
        "pins": PINS,
        "row_count": len(compare),
        "candidate_count": sum(r["candidate_projection"] for r in compare),
        "matched_frozen_predictions": sum(r["matches_frozen_prediction"] for r in compare),
        "matched_frozen_expectations": sum(r["matches_frozen_expectation"] for r in compare),
        "projections": projections,
        "comparison": compare,
        "publication_eligible": False,
        "external_recall": "unassessed",
    }


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2) + "\n", end="")
