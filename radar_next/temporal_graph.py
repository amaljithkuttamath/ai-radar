"""Exact-ID temporal recurrence over explicit, frozen collection snapshots.

This graph tracks captured memberships, not citations, semantic relationships,
external novelty or deletion. “Rediscovered” means re-observed after a gap in
this selected snapshot window; missing observations remain unknown even when
collection reported success. Changed body hashes indicate changed captured text,
not proof of source revision, new research results or semantic difference.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

from .ledger import Ledger, canonical, sha, utc

FIRST = "first_seen_in_window"
REOBSERVED = "reobserved_contiguous"
REDISCOVERED = "rediscovered_after_gap"
PARTIAL_MISSING = "not_observed_partial_collection"
COMPLETE_MISSING = "not_observed_collection_reported_ok"
PRESENT = {FIRST, REOBSERVED, REDISCOVERED}


def _missing_state(snapshot: dict) -> str:
    if snapshot["manifest_status"] in {"degraded", "failed"} or snapshot["reported_source_issues"]:
        return PARTIAL_MISSING
    return COMPLETE_MISSING


def build_temporal_graph(ledger: Ledger, snapshot_ids: list[str],
                         *, as_of: str | None = None) -> dict:
    """Build a reproducible graph from explicit snapshot membership.

    Snapshot completion, not source-reported publication time, controls the
    replay cutoff. Later snapshots are excluded before observing their contents.
    First/last timestamps denote first/last included snapshot completions, not
    global publication or actual new research. Observed_at is retained separately.
    """
    if not snapshot_ids or len(set(snapshot_ids)) != len(snapshot_ids):
        raise ValueError("explicit unique snapshot IDs required")
    cutoff = utc(as_of) if as_of else None
    snapshots = [ledger.summary(sid) for sid in snapshot_ids]
    snapshots = sorted((s for s in snapshots if cutoff is None or s["completed_at"] <= cutoff),
                       key=lambda s: s["completed_at"])
    if not snapshots:
        raise ValueError("no selected completed snapshots within cutoff")
    if len({s["completed_at"] for s in snapshots}) != len(snapshots):
        raise ValueError("ambiguous ordering of simultaneous snapshots")
    cutoff = cutoff or snapshots[-1]["completed_at"]

    histories = {}
    snapshot_stats = []
    for position, snapshot in enumerate(snapshots):
        sid = snapshot["snapshot_id"]
        rows = ledger.observations(sid)
        current = {r["item_id"]: r for r in rows}
        if len(current) != len(rows) or len(rows) != snapshot["observation_count"]:
            raise ValueError("snapshot membership/count mismatch")
        stats = Counter()
        # Only generate missing statuses for already observed identities.
        # Pre-first-seen identities would leak future identity discovery.
        for item_id in histories.keys() - current.keys():
            entity = histories[item_id]
            state = _missing_state(snapshot)
            entity["timeline"].append({
                "snapshot_id": sid, "state": state, "body_change": "unassessed",
                "external_existence": "unassessed", "source_observation_id": None,
            })
            stats[state] += 1
        for item_id, row in sorted(current.items()):
            if sha(row["body"].encode()) != row["body_sha"]:
                raise ValueError("observation body hash mismatch")
            if row["observed_at"] > snapshot["completed_at"]:
                raise ValueError("observation postdates completed snapshot")
            if item_id not in histories:
                entity = histories[item_id] = {
                    "entity_id": item_id, "identity_basis": "exact_canonical_item_id",
                    "first_seen_snapshot_id": sid, "first_seen_at": snapshot["completed_at"],
                    "first_observed_at": row["observed_at"], "last_seen_snapshot_id": sid,
                    "last_seen_at": snapshot["completed_at"], "last_observed_at": row["observed_at"],
                    "title_last_seen": row["title"], "url_last_seen": row["url"], "timeline": [],
                    "seen_count": 0, "rediscovered_count": 0, "body_changed_count": 0,
                    "distinct_body_hashes": [], "external_novelty": "unassessed",
                    "external_existence": "unassessed", "citation_relationships": "unassessed",
                    "semantic_relationships": "unassessed",
                }
                state = FIRST
                body_change = "no_prior_observation"
                metadata_change = "no_prior_observation"
                previous_id = None
                gap = 0
            else:
                entity = histories[item_id]
                prior = next(t for t in reversed(entity["timeline"]) if t["state"] in PRESENT)
                # An identical observation ID can have been reused across archives;
                # it is not necessarily an independent source retrieval.
                gap = position - prior["snapshot_position"] - 1
                state = REDISCOVERED if gap else REOBSERVED
                body_change = "captured_body_changed" if row["body_sha"] != prior["body_sha256"] else "same_body"
                metadata_change = "changed" if any(
                    row[key] != prior[key] for key in ("title", "source", "url", "published_at")
                ) else "unchanged"
                previous_id = prior["source_observation_id"]
            entity["timeline"].append({
                "snapshot_id": sid, "snapshot_position": position, "state": state,
                "source_observation_id": row["id"], "previous_source_observation_id": previous_id,
                "observation_id_reused": previous_id == row["id"] if previous_id else False,
                "body_sha256": row["body_sha"], "body_change": body_change,
                "metadata_change": metadata_change, "gap_snapshot_count": gap,
                "observed_at": row["observed_at"], "published_at": row["published_at"],
                "title": row["title"], "source": row["source"], "url": row["url"], "source_kind": row["kind"],
                "external_existence": "unassessed",
            })
            entity["last_seen_snapshot_id"] = sid
            entity["last_seen_at"] = snapshot["completed_at"]
            entity["last_observed_at"] = row["observed_at"]
            entity["title_last_seen"] = row["title"]
            entity["url_last_seen"] = row["url"]
            entity["seen_count"] += 1
            entity["rediscovered_count"] += state == REDISCOVERED
            entity["body_changed_count"] += body_change == "captured_body_changed"
            if row["body_sha"] not in entity["distinct_body_hashes"]:
                entity["distinct_body_hashes"].append(row["body_sha"])
            stats[state] += 1
            stats["captured_body_changed"] += body_change == "captured_body_changed"
        snapshot_stats.append({
            **snapshot, "position": position, "state_counts": {key: stats[key] for key in (
                FIRST, REOBSERVED, REDISCOVERED, PARTIAL_MISSING, COMPLETE_MISSING,
                "captured_body_changed"
            )},
        })

    entities = []
    for item_id, entity in sorted(histories.items()):
        entity["current_window_state"] = entity["timeline"][-1]["state"]
        entities.append(entity)

    graph = {
        "schema_version": 1, "as_of": cutoff, "window_start": snapshots[0]["completed_at"],
        "window_end": snapshots[-1]["completed_at"], "external_coverage": "unassessed",
        "relationship_basis": "exact_item_id_capture_membership_only",
        "citation_edges": [], "semantic_edges": [],
        "relationship_coverage": {"citation": "unassessed", "semantic": "unassessed"},
        "snapshots": snapshot_stats, "entities": entities,
        "counts": {
            "snapshot_count": len(snapshots),
            "memberships": sum(s["observation_count"] for s in snapshots),
            "distinct_item_ids": len(entities),
            "repeated_item_ids": sum(e["seen_count"] > 1 for e in entities),
            "present_in_all_selected_snapshots": sum(e["seen_count"] == len(snapshots) for e in entities),
            "rediscovered_item_ids": sum(e["rediscovered_count"] > 0 for e in entities),
            "captured_body_changed_item_ids": sum(e["body_changed_count"] > 0 for e in entities),
            "unknown_not_observed_latest": sum(e["current_window_state"] not in PRESENT for e in entities),
        },
    }
    graph["graph_sha256"] = sha(canonical(graph))
    return graph


def summarize(graph: dict, *, examples_per_kind: int = 2) -> dict:
    """Compact deterministic export with explicit denominators and examples.

    Example selection is ID-order, not ranking or editorial significance.
    The full graph remains reproducible from the exact selected snapshot IDs.
    """
    if not 0 <= examples_per_kind <= 20:
        raise ValueError("examples_per_kind must be in 0..20")
    entities = graph["entities"]
    examples = {
        "all_snapshots": [e for e in entities if e["seen_count"] == len(graph["snapshots"])][:examples_per_kind],
        "rediscovered_after_gap": [e for e in entities if e["rediscovered_count"]][:examples_per_kind],
        "captured_body_changed": [e for e in entities if e["body_changed_count"]][:examples_per_kind],
        "unknown_not_observed_latest": [e for e in entities if e["current_window_state"] not in PRESENT][:examples_per_kind],
    }
    # Compact example trajectories keep only snapshot position/state/body info,
    # titles, URL, dates and source identity. No unverified semantic links.
    def compact(e):
        return {**{k: v for k, v in e.items() if k != "timeline"},
                "timeline": [{k: t[k] for k in ("snapshot_id", "state", "source_observation_id",
                                                "body_change", "body_sha256", "gap_snapshot_count")
                              if k in t} for t in e["timeline"]]}

    result = {k: v for k, v in graph.items() if k != "entities"}
    result["examples"] = {kind: [compact(e) for e in examples] for kind, examples in examples.items()}
    result["export_mode"] = "summary_with_id_ordered_examples"
    result["summary_sha256"] = sha(canonical(result))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--snapshot", action="append")
    inputs.add_argument("--archive", type=Path, action="append")
    parser.add_argument("--as-of")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    with Ledger(args.db) as ledger:
        ids = args.snapshot or [ledger.import_archive(path)["snapshot_id"] for path in args.archive]
        full = build_temporal_graph(ledger, ids, as_of=args.as_of)
    result = summarize(full) if args.summary else full
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"graph_sha256": full["graph_sha256"], **full["counts"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

