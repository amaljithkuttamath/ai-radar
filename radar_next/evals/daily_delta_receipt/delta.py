"""Daily delta projection of a caller-verified local ledger; metadata only."""

import datetime as dt
import hashlib
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path

# Reuse the exact existing temporal state vocabulary and ledger helpers, not
# the full graph, whose observation path loads source text.
from radar_next.temporal_graph import FIRST, REOBSERVED, REDISCOVERED
from radar_next.ledger import source_class


class Hold(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise Hold(reason)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def file_sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def canonical(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def is_hash(x):
    return type(x) is str and re.fullmatch(r"[a-f0-9]{64}", x) is not None and x != "0" * 64


def stamp(x):
    try:
        need(
            type(x) is str
            and re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|\+00:00)", x
            ),
            "invalid timestamp",
        )
        v = dt.datetime.fromisoformat(x.replace("Z", "+00:00"))
        need(v.utcoffset() == dt.timedelta(0), "non-UTC timestamp")
        return v
    except (TypeError, ValueError) as exc:
        raise Hold("invalid UTC timestamp") from exc


def pinned_lineage(raw, pin, *, minimum=2):
    need(
        type(raw) is bytes and len(raw) <= 1_000_000 and is_hash(pin) and sha(raw) == pin, "lineage byte pin"
    )

    def pairs(values):
        d = {}
        for k, v in values:
            need(k not in d, "duplicate lineage key")
            d[k] = v
        return d

    def invalid(_):
        raise Hold("nonfinite lineage")

    try:
        v = json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)
    except (TypeError, ValueError, UnicodeError, RecursionError) as exc:
        raise Hold("malformed lineage") from exc
    need(
        type(v) is dict
        and set(v) == {"schema_version", "snapshots"}
        and type(v["schema_version"]) is int
        and v["schema_version"] == 1,
        "lineage schema",
    )
    rows = v["snapshots"]
    need(type(rows) is list and minimum <= len(rows) <= 366, "insufficient or oversized snapshot lineage")
    seen = set()
    prior = None
    for row in rows:
        need(
            type(row) is dict
            and set(row)
            == {
                "snapshot_id",
                "archive_sha256",
                "manifest_sha256",
                "completed_at",
                "status",
                "observation_count",
                "evidence_basis",
                "source_receipt_sha256",
                "stage_receipt_sha256",
            },
            "snapshot receipt projection shape",
        )
        need(
            is_hash(row["archive_sha256"])
            and is_hash(row["manifest_sha256"])
            and row["snapshot_id"] == "snapshot:" + row["archive_sha256"]
            and row["snapshot_id"] not in seen,
            "snapshot identity",
        )
        time = stamp(row["completed_at"])
        need(
            prior is None or time > prior and time.date() > prior.date(),
            "non-increasing snapshot completion/date",
        )
        prior = time
        seen.add(row["snapshot_id"])
        need(
            row["status"] in ("ok", "degraded", "failed", "complete")
            and type(row["observation_count"]) is int
            and row["observation_count"] >= 0,
            "snapshot status/count",
        )
        need(is_hash(row["source_receipt_sha256"]), "source receipt pin")
        if row["evidence_basis"] == "historical_pinned_snapshot_metadata":
            need(row["stage_receipt_sha256"] is None, "historical stage evidence unknown")
        elif row["evidence_basis"] == "caller_verified_source_stage_projection":
            need(is_hash(row["stage_receipt_sha256"]), "source stage pin")
        else:
            raise Hold("unsupported receipt basis")
    return rows


def source_type(kind, src):
    if kind == "paper_metadata":
        return "paper_metadata"
    if kind == "community":
        return "community_discussion"
    if src == "GitHub Search":
        return "repository_search_activity"
    if src == "HF Trending Models":
        return "model_registry_trending_activity"
    if src == "HF Trending Datasets":
        return "dataset_registry_trending_activity"
    return "other_publisher_or_editorial_feed_unassessed"


def temporal_bucket(publication, prior, current):
    # This is only a field timing, including activity timestamps in legacy feeds.
    if publication is None:
        return "reported_date_unknown"
    t = stamp(publication)
    if t > current:
        return "reported_date_after_current_completion"
    if t > prior:
        return "reported_date_between_completions"
    return "reported_date_at_or_before_prior_completion"


def daily_delta(
    ledger_path, ledger_pin, lineage_bytes, lineage_pin, *, prior_lineage_bytes=None, prior_lineage_pin=None
):
    """Return aggregate and private IDs. Caller must verify archive/service receipts first."""
    need(is_hash(ledger_pin) and file_sha(ledger_path) == ledger_pin, "ledger byte pin")
    lineage = pinned_lineage(lineage_bytes, lineage_pin)
    # This must come from the independently preserved previous admitted
    # lineage receipt, not a fresh hash derived from the candidate submission.
    admitted_prior = pinned_lineage(prior_lineage_bytes, prior_lineage_pin, minimum=1)
    need(
        len(lineage) == len(admitted_prior) + 1 and lineage[:-1] == admitted_prior,
        "candidate is not exact prior lineage plus one snapshot",
    )
    previous = {}
    latest = None
    path = Path(ledger_path).resolve()
    # exact columns only: do not call Ledger.observations()/graph, which fetch text.
    with sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True) as conn:
        conn.row_factory = sqlite3.Row
        # All intervening snapshot completions must be represented; no gaps in
        # the admitted ledger roster, no inference about absent dates or archives.
        all_snapshot_rows = conn.execute(
            "SELECT id,archive_sha,completed_at,status,observation_count FROM snapshot"
        ).fetchall()
        # Equivalent Z/+00:00 and fractional-second spellings do not have a
        # reliable lexical order. Parse every metadata cutoff strictly before
        # filtering the chosen inclusive window. Invalid times fail closed.
        start, end = stamp(admitted_prior[0]["completed_at"]), stamp(lineage[-1]["completed_at"])
        dated = [(stamp(r["completed_at"]), r) for r in all_snapshot_rows]
        inside = [(t, r) for t, r in dated if start <= t <= end]
        need(len({t for t, _ in inside}) == len(inside), "ambiguous equal snapshot cutoff")
        actual = [r for _, r in sorted(inside, key=lambda x: (x[0], x[1]["id"]))]
        need(len(actual) == len(lineage), "ledger lineage omits/adds a snapshot")
        for i, (record, s) in enumerate(zip(actual, lineage, strict=True)):
            need(
                tuple(record)
                == (
                    s["snapshot_id"],
                    s["archive_sha256"],
                    s["completed_at"],
                    s["status"],
                    s["observation_count"],
                ),
                "snapshot receipt projection mismatch",
            )
            rows = conn.execute(
                "SELECT o.id,o.item_id,o.observed_at,o.published_at,o.kind,o.source,o.body_sha FROM membership m JOIN observation o ON o.id=m.observation_id WHERE m.snapshot_id=? ORDER BY o.item_id,o.id",
                (s["snapshot_id"],),
            ).fetchall()
            need(
                len(rows) == s["observation_count"]
                and len({r["item_id"] for r in rows}) == len(rows) == len({r["id"] for r in rows}),
                "snapshot membership duplicate/count",
            )
            for r in rows:
                need(
                    type(r["id"]) is str
                    and r["id"].startswith("obs:")
                    and is_hash(r["id"][4:])
                    and type(r["item_id"]) is str
                    and bool(r["item_id"])
                    and is_hash(r["body_sha"]),
                    "observation metadata identity",
                )
                need(
                    type(r["source"]) is str
                    and bool(r["source"].strip())
                    and r["kind"] == source_class(r["source"], r["item_id"]),
                    "source classification mismatch",
                )
                need(
                    stamp(r["observed_at"]) <= stamp(s["completed_at"]), "observation after membership cutoff"
                )
                if r["published_at"] is not None:
                    stamp(r["published_at"])
            if i < len(lineage) - 1:
                for r in rows:
                    previous[r["item_id"]] = (i, dict(r))
            else:
                latest = [dict(r) for r in rows]
    need(file_sha(ledger_path) == ledger_pin, "ledger changed during verification")
    prior_cutoff = stamp(lineage[-2]["completed_at"])
    current_cutoff = stamp(lineage[-1]["completed_at"])
    candidates = []
    for row in latest:
        past = previous.get(row["item_id"])
        prev = past[1] if past else None
        state = FIRST if past is None else REOBSERVED if past[0] == len(lineage) - 2 else REDISCOVERED
        body = (
            "no_prior_observation"
            if prev is None
            else "captured_body_changed"
            if prev["body_sha"] != row["body_sha"]
            else "same_body"
        )
        partition = (
            "first_captured"
            if prev is None
            else "reobserved_changed_body"
            if body == "captured_body_changed"
            else "reobserved_same_body"
        )
        candidates.append(
            {
                "item_id": row["item_id"],
                "observation_id": row["id"],
                "body_sha256": row["body_sha"],
                "capture_state": state,
                "body_comparison": body,
                "partition": partition,
                "source_type": source_type(row["kind"], row["source"]),
                "reported_date_timing": temporal_bucket(row["published_at"], prior_cutoff, current_cutoff),
                "prior_snapshot_id": lineage[past[0]]["snapshot_id"] if past else None,
                "prior_observation_id": prev["id"] if prev else None,
            }
        )

    def group(rs):
        return {
            "count": len(rs),
            "partition": dict(sorted(Counter(x["partition"] for x in rs).items())),
            "capture_states": dict(sorted(Counter(x["capture_state"] for x in rs).items())),
            "reported_date_timing": dict(sorted(Counter(x["reported_date_timing"] for x in rs).items())),
            "first_captured_reported_date_timing": dict(
                sorted(
                    Counter(
                        x["reported_date_timing"] for x in rs if x["partition"] == "first_captured"
                    ).items()
                )
            ),
        }

    private = {
        "schema_version": 1,
        "scope": "owner-private exact local candidate identities; no rank, claims or body text",
        "ledger_sha256": ledger_pin,
        "lineage_sha256": lineage_pin,
        "prior_lineage_sha256": prior_lineage_pin,
        "snapshot_id": lineage[-1]["snapshot_id"],
        "candidates": candidates,
    }
    aggregate = {
        "schema_version": 1,
        "status": "HOLD_METADATA_ONLY",
        "ledger_sha256": ledger_pin,
        "lineage_sha256": lineage_pin,
        "prior_lineage_sha256": prior_lineage_pin,
        "chosen_window_start_utc": admitted_prior[0]["completed_at"],
        "chosen_window_end_utc": lineage[-1]["completed_at"],
        "chosen_window_scope": "exact independently pinned prior admitted snapshot prefix plus one current snapshot; not first seen globally",
        "private_candidate_projection_sha256": sha(canonical(private)),
        "lineage": [
            {
                k: s[k]
                for k in (
                    "snapshot_id",
                    "archive_sha256",
                    "manifest_sha256",
                    "completed_at",
                    "status",
                    "observation_count",
                    "evidence_basis",
                    "source_receipt_sha256",
                    "stage_receipt_sha256",
                )
            }
            for s in lineage
        ],
        "current_completion_utc": lineage[-1]["completed_at"],
        "previous_completion_utc": lineage[-2]["completed_at"],
        "current_collection_status": lineage[-1]["status"],
        "prior_observed_unique_items": len(previous),
        "prior_items_not_observed_current": len(set(previous) - {x["item_id"] for x in candidates}),
        "all": group(candidates),
        "by_source_type": {
            k: group([x for x in candidates if x["source_type"] == k])
            for k in sorted({x["source_type"] for x in candidates})
        },
        "scope": "captured identity and reported body SHA/date-field comparisons only; all missing/unobserved source contents unknown",
        "source_lane_health": "not independently assessed here; read authorized manifest health receipt separately",
        "source_authentication": "unassessed",
        "external_coverage": "unassessed",
        "semantic_support": "unassessed",
        "actual_release_or_launch": "unassessed",
        "publication_eligible": False,
    }
    return aggregate, private
