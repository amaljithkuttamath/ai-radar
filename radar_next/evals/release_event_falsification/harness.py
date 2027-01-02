"""Synthetic release intake falsification. Frozen expectations precede execution."""

import json
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path

from radar_next.primary_releases import Capture
from radar_next.release_events import (
    VendorSchema,
    activities,
    compare_ref_observations,
    github,
    hf_refs,
    vendor_notes,
)

PINS = {
    "fixture.json": "f28234b2c242222d2ec8c4a4fb8ad8a53cde513f3f53ed9dc7fe655ac56a933f",
    "../../release_events.py": "dc61903b4ffd6f6eaf79307370764821e995209f877e6c53b23ca4948df2621c",
    "../../primary_releases.py": "dc53323befed863b66e5425b640b229b06a274ccd678cd080bb5be8f4b55a967",
}
UTC = timezone.utc
ROOT = Path(__file__).parent


def sha(raw):
    return sha256(raw).hexdigest()


def iso(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00") if value.endswith("Z") else value)


def baseline(row, start, end, observed):
    value = next(
        (
            row[k]
            for k in ("published_at", "pushed_at", "lastModified", "createdAt", "publication_date")
            if row.get(k)
        ),
        None,
    )
    if not isinstance(value, str):
        return False
    try:
        dt = iso(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return start <= dt <= end and dt <= observed
    except ValueError:
        return False


def input_rows(case):
    payload = case["payload"]
    if case["kind"] == "hf_refs":
        return payload["tags"] + payload["branches"]
    if case["kind"] == "vendor":
        return payload["records"]
    return payload


def counts(rows, method):
    p = Counter()
    for row in rows:
        expected = row["expected_category"] == "event"
        promote = row[method]
        p["rows"] += 1
        p["expected_events"] += expected
        p["promoted"] += promote
        p["true_promotions"] += expected and promote
        p["false_promotions"] += not expected and promote
        p["event_misses"] += expected and not promote
        p["non_event_abstentions"] += not expected and not promote
        p["all_abstentions"] += not promote
    return dict(p)


def run():
    for name, digest in PINS.items():
        if sha((ROOT / name).read_bytes()) != digest:
            raise ValueError("Frozen fixture or integrated parser changed: " + name)
    fixture = json.loads((ROOT / "fixture.json").read_text())
    start, end, default = map(iso, (fixture["start"], fixture["end"], fixture["observed_at"]))
    rows = []
    receipts = {}
    results = {}
    for case in fixture["cases"]:
        observed = iso(case["observed_at"]) if "observed_at" in case else default
        raw = json.dumps(case["payload"], ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        kind = case["kind"]
        if kind == "github":
            result = github(Capture(case["source_url"], 200, observed, raw, False), start=start, end=end)
        elif kind == "hf_refs":
            result = hf_refs(case["repo"], raw, observed)
        elif kind == "vendor":
            result = vendor_notes(
                VendorSchema("fixture", "https://docs.example.invalid/releases.json", "/releases/"),
                raw,
                observed,
                start=start,
                end=end,
            )
        else:
            result = activities(kind, raw, observed)
        results[case["id"]] = result
        assert result.capture_digest == sha(raw)
        assert result.observed_at == observed.isoformat()
        assert not result.publication_eligible and result.verified_launches == "unassessed"
        actual = {e.entry_index: e for e in result.events}
        assert len(actual) == len(result.events)
        assert all(
            e.capture_digest == result.capture_digest
            and e.observed_at == result.observed_at
            and e.source_schema == result.source_schema
            and e.provenance
            and e.availability == e.source_authentication == e.semantic_support == "unassessed"
            for e in result.events
        )
        assert all(i < len(case["expected"]) for i in actual)
        receipts[case["id"]] = {
            "capture_sha256": result.capture_digest,
            "schema": result.source_schema,
            "status": result.status,
            "coverage": result.coverage,
            "rejected_rows": result.rejected_rows,
            "retained_rows": len(actual),
        }
        for i, (source, expect) in enumerate(zip(input_rows(case), case["expected"], strict=True)):
            event = actual.get(i)
            shape_match = (
                (event is None)
                if expect.get("missing")
                else bool(
                    event
                    and (event.event_id, event.event_type, event.time_status)
                    == (expect["event_id"], expect["type"], expect["state"])
                )
            )
            promoted = bool(
                event and event.primary_release_event_candidate and event.time_status == "in_window"
            )
            rows.append(
                {
                    "case": case["id"],
                    "index": i,
                    "expected_category": expect["category"],
                    "expected_shape_match": shape_match,
                    "naive_promote": baseline(source, start, end, observed),
                    "strict_promote": promoted,
                    "retained": event is not None,
                    "event_id": event.event_id if event else None,
                    "type": event.event_type if event else None,
                    "state": event.time_status if event else None,
                }
            )
    old, new = results["hf-old"].events[0], results["hf-new"].events[0]
    move = compare_ref_observations(old, new)
    assert move["target_changed"] and not move["release_event_inferred"] and move["event_date"] is None
    return {
        "scope": fixture["scope"],
        "input_pins": PINS,
        "expected_categories": dict(Counter(row["expected_category"] for row in rows)),
        "naive": counts(rows, "naive_promote"),
        "strict": counts(rows, "strict_promote"),
        "shape_matches": sum(row["expected_shape_match"] for row in rows),
        "capture_receipts": receipts,
        "hf_ref_comparison": move,
        "rows": rows,
        "external_recall": "unassessed",
        "verified_launches": "unassessed",
        "production_accuracy": "unassessed",
        "publication_eligible": False,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True) + "\n", end="")
