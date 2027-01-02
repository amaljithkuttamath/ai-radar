"""Historical metadata-only lane remediation; no collection or network."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date
import hashlib
import json
import re
from pathlib import Path

DATES = ["2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31", "2027-01-01"]
POLICY = [
    (
        "observed_failure",
        "Inspect failed source trace and configuration; preserve failure visibility. Do not activate alternatives automatically.",
    ),
    (
        "unknown_lane_state",
        "Inspect missing or inconsistent status/count metadata; do not infer success or failure.",
    ),
    (
        "known_runtime_cap_reached",
        "Review explicit cap, pagination and total-results receipts; retain all captured identities in Discover.",
    ),
    (
        "default_cap_candidate",
        "Verify resolved runtime cap and page totals before declaring truncation; compare captured count to documented default only.",
    ),
    (
        "membership_provenance",
        "Retain per-lane memberships and source-version receipts before deduplication; never count overlap as external misses.",
    ),
    (
        "repeated_successful_empty",
        "Inspect feed/parser timestamps, query window, eligibility and response item counts. Empty success does not establish outage or completeness.",
    ),
    (
        "metadata_freshness",
        "Verify publisher timestamps and parsing; missing dates or summaries are not fresh publication evidence.",
    ),
    (
        "external_coverage_unassessed",
        "Measure publisher feed inventory and eligibility independently under a frozen time window; no external recall denominator is currently present.",
    ),
]
RANK = {name: i + 1 for i, (name, _) in enumerate(POLICY)}
ACTIONS = dict(POLICY)


def integer(value):
    return type(value) is int and value >= 0


def classify(row, default_cap=None):
    status = row.get("status")
    n = row.get("eligible_items_reported")
    if status in {"failed", "degraded"}:
        return "failed_or_degraded"
    if status != "ok" or not integer(n):
        return "unknown"
    if n == 0:
        return "ok_empty"
    cap = row.get("configured_runtime_cap")
    basis = row.get("runtime_cap_receipt")
    explicit = bool(isinstance(basis, str) and basis.strip())
    if explicit and row.get("runtime_uncapped") is True and cap is not None:
        return "unknown"
    if explicit and row.get("runtime_uncapped") is True and cap is None:
        return "ok_nonempty_explicit_uncapped"
    if explicit and integer(cap) and cap > 0 and row.get("runtime_uncapped") is not True:
        return "known_runtime_cap_reached" if n >= cap else "ok_nonempty_below_runtime_cap"
    # Default-cap matching is *not* a verified resolved runtime cap.
    if row.get("collector") == "arxiv" and integer(default_cap) and default_cap > 0 and n >= default_cap:
        return "default_cap_candidate"
    return "ok_nonempty_cap_unknown"


def report(census):
    days = census["days"]
    dates = [d["date"] for d in days]
    if dates != sorted(set(dates)) or not all(date.fromisoformat(s) for s in dates):
        raise ValueError("unique ascending dates required")
    if not dates:
        raise ValueError("empty date set")
    histories = defaultdict(list)
    metadata = defaultdict(lambda: Counter())
    day_summary = []
    for d in days:
        seen = set()
        counts = Counter()
        for r in d["source_lane_census"]:
            key = (r["collector"], r["lane"])
            if key in seen:
                raise ValueError("duplicate lane in capture")
            seen.add(key)
            state = classify(r, d.get("arxiv_default_cap_assumption"))
            counts[state] += 1
            entry = {
                "capture_date": d["date"],
                "state": state,
                "reported_status": r.get("status"),
                "eligible_items_reported": r.get("eligible_items_reported"),
            }
            if state == "failed_or_degraded":
                raw = r.get("reported_error")
                matched = re.search(r"HTTP Error ([1-5][0-9]{2})", raw) if isinstance(raw, str) else None
                entry["reported_http_status"] = int(matched[1]) if matched else None
            if state == "default_cap_candidate":
                entry["default_cap_assumption"] = d["arxiv_default_cap_assumption"]
            if state == "known_runtime_cap_reached":
                entry["configured_runtime_cap"] = r["configured_runtime_cap"]
                entry["runtime_cap_receipt"] = r["runtime_cap_receipt"]
            histories[key].append(entry)
        for source, counts_ in d.get("archive_row_source_census", {}).items():
            for field in (
                "count",
                "missing_or_invalid_published",
                "blank_summary",
                "older_than_window_by_published_field",
            ):
                v = counts_.get(field)
                if integer(v):
                    metadata[source][field] += v
        day_summary.append(
            {
                "date": d["date"],
                "archive_sha256": d.get("archive_sha256"),
                "manifest_sha256": d.get("manifest_sha256"),
                "collection_status": d.get("collection_status"),
                "captured_rows": d.get("item_count"),
                "lane_state_counts": dict(counts),
                "external_coverage": "unassessed",
            }
        )
    diagnostics = []
    all_lanes = []

    def add(category, key, evidence):
        diagnostics.append(
            {
                "priority": RANK[category],
                "diagnostic": category,
                "lane": key,
                "evidence": evidence,
                "next_investigation": ACTIONS[category],
                "automatic_action": False,
            }
        )

    for (collector, lane), entries in sorted(histories.items()):
        counts = Counter(e["state"] for e in entries)
        missing = sorted(set(dates) - {e["capture_date"] for e in entries})
        key = {"collector": collector, "lane": lane}
        all_lanes.append(
            {
                **key,
                "observed_capture_count": len(entries),
                "missing_capture_dates": missing,
                "states": dict(counts),
                "history": entries,
            }
        )
        for state, category, minimum in (
            ("failed_or_degraded", "observed_failure", 1),
            ("unknown", "unknown_lane_state", 1),
            ("known_runtime_cap_reached", "known_runtime_cap_reached", 1),
            ("default_cap_candidate", "default_cap_candidate", 1),
            ("ok_empty", "repeated_successful_empty", 3),
        ):
            if counts[state] >= minimum:
                add(
                    category,
                    key,
                    {
                        "matching_capture_count": counts[state],
                        "observed_capture_count": len(entries),
                        "capture_dates": [e["capture_date"] for e in entries if e["state"] == state],
                        "missing_capture_dates": missing,
                        "reported_http_statuses": sorted(
                            {
                                e["reported_http_status"]
                                for e in entries
                                if e["state"] == state and e.get("reported_http_status") is not None
                            }
                        ),
                    },
                )
    collector_merge = []
    overlap_names = ("arxiv", "hf_papers", "github_trending")
    observed_overlap_names = set()
    excluded_overlap_evidence = False
    for d in days:
        cols = d.get("collector_counts", {})
        row = {"date": d["date"]}
        for name in overlap_names:
            c = cols.get(name, {})
            lanes = [r for r in d["source_lane_census"] if r["collector"] == name]
            if name not in cols and not lanes:
                continue
            observed_overlap_names.add(name)
            hits, written = c.get("reported_lane_items"), c.get("written")
            # A numeric known-lane sum is not a complete reported hit count.
            # Require all visible lane counts to be explicit, successful, and
            # reconcile exactly to the reported sum. This is not source recall.
            complete_reported = (
                bool(lanes)
                and c.get("status") == "ok"
                and all(
                    r.get("status") == "ok" and integer(r.get("eligible_items_reported"))
                    for r in lanes
                )
                and integer(hits)
                and integer(written)
                and sum(r["eligible_items_reported"] for r in lanes) == hits
                and hits >= written
            )
            if complete_reported:
                row[name] = {
                    "reported_lane_hits": hits,
                    "written": written,
                    "hit_minus_written": hits - written,
                }
            else:
                excluded_overlap_evidence = True
        merge = d.get("metadata_merge_diagnostic", {})
        overlap = merge.get("inferred_overlap_hf_arxiv")
        if overlap is not None:
            a_written = merge.get("arxiv_written")
            h_written = merge.get("hf_written")
            research = merge.get("final_research_rows")
            # Require the source-census merge operands and reconcile them to
            # eligible captured write counts. Bounds/arithmetic are necessary,
            # not proof of actual overlap or external completeness.
            if (
                "arxiv" in row and "hf_papers" in row
                and all(integer(v) for v in (overlap, a_written, h_written, research))
                and a_written == row["arxiv"]["written"]
                and h_written == row["hf_papers"]["written"]
                and overlap <= min(a_written, h_written)
                and a_written + h_written - research == overlap
            ):
                row["hf_arxiv_inferred_overlap"] = overlap
            else:
                excluded_overlap_evidence = True
        collector_merge.append(row)
    cross = census.get("cross_day", {})
    overlap_totals = {}
    for name in ("arxiv", "hf_papers", "github_trending"):
        eligible = [r[name] for r in collector_merge if name in r]
        if eligible:
            overlap_totals[name] = {
                k: sum(r[k] for r in eligible) for k in ("reported_lane_hits", "written", "hit_minus_written")
            }
    inferred = [r["hf_arxiv_inferred_overlap"] for r in collector_merge if "hf_arxiv_inferred_overlap" in r]
    membership = {
        "per_capture": collector_merge,
        "collector_totals": overlap_totals,
        "hf_arxiv_inferred_overlap_sum": sum(inferred) if inferred else None,
        "observations": cross.get("observations"),
        "unique_item_ids": cross.get("unique_item_ids"),
        "recaptured_ids": cross.get("recaptured_ids"),
        "source_label_change_count": len(cross.get("source_label_changes", [])),
        "meaning": "Reported hit/write differences and recaptures are captured membership diagnostics, not external recall or missing documents.",
    }
    if (
        excluded_overlap_evidence
        or any(any(name not in row for row in collector_merge) for name in observed_overlap_names)
        or (inferred and len(inferred) != len(dates))
    ):
        eligible = ", ".join(
            f"{name} {sum(name in row for row in collector_merge)}/{len(dates)}"
            for name in overlap_names if name in observed_overlap_names
        )
        inferred_count = len(inferred)
        membership["meaning"] += (
            " Collector-days lacking complete, reconciled reported lane evidence or absent were excluded."
            f" Eligible collector-day counts (all captured days denominator): {eligible or 'none'}."
            f" Inferred HF/arXiv overlap eligible days: {inferred_count}/{len(dates)} (bounded and reconciled merge operands required)."
        )
    if (
        any(v["hit_minus_written"] for v in overlap_totals.values())
        or membership["hf_arxiv_inferred_overlap_sum"]
    ):
        add(
            "membership_provenance",
            {"collector": "cross_collector", "lane": "identity_and_membership"},
            {
                "collector_totals": overlap_totals,
                "hf_arxiv_inferred_overlap_sum": membership["hf_arxiv_inferred_overlap_sum"],
            },
        )
    for src, values in sorted(metadata.items()):
        if (
            values["missing_or_invalid_published"]
            or values["blank_summary"]
            or values["older_than_window_by_published_field"]
        ):
            add("metadata_freshness", {"collector": "archive_row_source_census", "lane": src}, dict(values))
    add(
        "external_coverage_unassessed",
        {"collector": "all", "lane": "publisher_feed_parser_inventory"},
        {"external_denominator": None, "captured_days": len(days)},
    )
    diagnostics.sort(
        key=lambda x: (
            x["priority"],
            -x["evidence"].get("matching_capture_count", 0),
            x["lane"]["collector"],
            x["lane"]["lane"],
        )
    )
    return {
        "scope": "historical_metadata_only_no_external_recall",
        "capture_dates": dates,
        "policy_order": [{"priority": RANK[k], "diagnostic": k, "next_investigation": v} for k, v in POLICY],
        "day_summary": day_summary,
        "lane_count": len(all_lanes),
        "lane_histories": all_lanes,
        "prioritized_diagnostics": diagnostics,
        "membership_diagnostics": membership,
        "external_coverage": "unassessed",
        "discover_policy": "Enumerate all captured eligible identities without arbitrary display cap; paginate interface if needed without omitting membership. This report does not change collection or UI.",
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("census", type=Path)
    a = p.parse_args()
    raw = a.census.read_bytes()
    census = json.loads(raw)
    if [d["date"] for d in census["days"]] != DATES:
        raise ValueError("historical Dec28–Jan1 scope only")
    out = report(census)
    out["input_census_sha256"] = hashlib.sha256(raw).hexdigest()
    print(json.dumps(out, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
