"""Offline custody and exact-ID retrieval scoring, no semantic or production approval."""

import argparse
import json
import math
import os
import random
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

BRIDGE = Path(__file__).resolve().parent.parent / "prospective_bridge"
sys.path.insert(0, str(BRIDGE))
import neutral as n  # noqa: E402

if Path(n.__file__).resolve() != BRIDGE / "neutral.py":
    raise ValueError("wrong prospective bridge import")

ARM = ("baseline", "candidate")
K = (1, 3, 5, 10)
require = n.require


def exact_blob(git, path, stage):
    data = n.read_regular(path, n.MAX_RECEIPT)
    require(
        n.contract.evidence_digest(stage["payload_sha256"]) and n.sha(data) == stage["payload_sha256"],
        "exact stage SHA mismatch",
    )
    require(
        n.blob_sha(data) == stage["blob_sha1"] and git.object_bytes(stage["blob_sha1"], "blob") == data,
        "exact committed stage blob mismatch",
    )
    return data


def freeze_predictions(git, plan, plan_sha, prediction_plan, paths):
    require(
        set(prediction_plan) == {"schema_version", "stage_plan_sha256", "predictions"}
        and type(prediction_plan["schema_version"]) is int
        and prediction_plan["schema_version"] == 1
        and prediction_plan["stage_plan_sha256"] == plan_sha
        and set(prediction_plan["predictions"]) == set(paths) == set(ARM),
        "prediction plan binding",
    )
    stages = [s for slots in plan["days"].values() for s in slots.values()]
    seen = [{s[k] for s in stages} for k in ("path", "blob_sha1", "payload_sha256")]
    prior = plan["days"][n.DAYS[-1]]["gold"]
    raw = {}
    for arm in ARM:
        s = prediction_plan["predictions"][arm]
        t = n.check_stage(s, git, "prediction")
        require(
            s["commit"] != prior["commit"] and t >= n.stamp(prior["service_observed_at"]),
            "prediction not frozen after all gold",
        )
        git.ancestor(prior["commit"], s["commit"])
        for key, used in zip(("path", "blob_sha1", "payload_sha256"), seen):
            require(s[key] not in used, "prediction stage reused")
            used.add(s[key])
        raw[arm] = exact_blob(git, paths[arm], s)
    return raw


def sealed_bytes(git, plan, rosters, golds):
    require(set(rosters) == set(golds) == set(n.DAYS), "sealed date set incomplete")
    out = {}
    for day in n.DAYS:
        for kind, paths in (("roster", rosters), ("gold", golds)):
            out[day, kind] = exact_blob(git, paths[day], plan["days"][day][kind])
    return out  # all byte checks complete before any sealed JSON parse


def prediction_envelope(p, arm, plan, plan_sha, receipts, queries):
    expected = {
        "mode": "query_only_unscored_predictions",
        "arm": arm,
        "protocol_commit": n.LOCK_COMMIT,
        "protocol_sha256": n.PROTOCOL_SHA,
        "stage_plan_sha256": plan_sha,
        "frozen_source_archive_sha256": {d: r["archive_sha256"] for d, r in receipts.items()},
        "source_receipt_sha256": {d: plan["days"][d]["source"]["payload_sha256"] for d in n.DAYS},
        "source_stage_receipt_sha256": {d: plan["days"][d]["source"][n.SOURCE_STAGE_KEY] for d in n.DAYS},
        "collection_health_projection_sha256": {
            d: n.digest_json(receipts[d]["collection_health"]) for d in n.DAYS
        },
        "collection_health_projection_matched_actual_manifest": True,
        "query_sha256": {d: plan["days"][d]["query"]["payload_sha256"] for d in n.DAYS},
        "gold_blob_identity_checked_without_content_access": True,
        "gold_payload_sha256_rechecked": False,
        "roster_payload_sha256_rechecked": False,
        "sealed_payload_pins_nonzero_and_date_stage_distinct": True,
        "sealed_payload_sha256_verification_required_after_prediction_freeze": True,
        "locked_file_sha256": n.PINS,
        "query_counts_by_date": {d: sum(q["date"] == d for q in queries) for d in n.DAYS},
        "shortfall_uncertified": len(queries) != 36,
        "prospective_gate": "unassessed_until_sealed_gold_scoring",
        "local_git_stage_order_checked": True,
        "external_service_evidence_authenticated": False,
        "query_count": len(queries),
        "publication_eligible": False,
    }
    require(
        set(p) == set(expected) | {"runtime_python", "predictions"}
        and all(n.digest_json(p[k]) == n.digest_json(v) for k, v in expected.items()),
        "prediction envelope mismatch",
    )
    require(isinstance(p["runtime_python"], str) and p["runtime_python"], "runtime absent")
    rows = p["predictions"]
    require(
        isinstance(rows, list)
        and [(r["query_id"], r["date"], r["as_of"]) for r in rows]
        == [(q["query_id"], q["date"], q["as_of"]) for q in queries],
        "prediction/query order or count mismatch",
    )
    return rows


def verify_anchor(anchor, ledger, refs):
    keys = {
        "archive_sha",
        "snapshot_id",
        "item_id",
        "observation_id",
        "record_sha",
        "body_sha",
        "source_field",
        "field_sha",
        "offset_start",
        "offset_end",
        "excerpt_sha",
        "text",
    }
    require(set(anchor) == keys, "anchor schema")
    oid = anchor["observation_id"]
    require(
        any(
            r["observation_id"] == oid
            and r["snapshot_id"] == anchor["snapshot_id"]
            and r["archive_sha256"] == anchor["archive_sha"]
            and r["item_id"] == anchor["item_id"]
            and r["record_sha256"] == anchor["record_sha"]
            and r["body_sha256"] == anchor["body_sha"]
            for r in refs
        ),
        "anchor outside exact roster references",
    )
    row = ledger.conn.execute(
        "SELECT raw_json,raw_sha,body_sha,item_id FROM observation WHERE id=?", (oid,)
    ).fetchone()
    require(
        row is not None and tuple(row[1:]) == (anchor["record_sha"], anchor["body_sha"], anchor["item_id"]),
        "anchor observation mismatch",
    )
    membership = ledger.conn.execute(
        "SELECT 1 FROM membership m JOIN snapshot s ON m.snapshot_id=s.id WHERE m.observation_id=? AND s.id=? AND s.archive_sha=?",
        (oid, anchor["snapshot_id"], anchor["archive_sha"]),
    ).fetchone()
    require(membership is not None, "anchor membership absent")
    field = n.strict_json(row[0].encode())
    require(isinstance(anchor["source_field"], str), "anchor field type")
    for key in anchor["source_field"].split("."):
        require(isinstance(field, dict) and key in field, "anchor field missing")
        field = field[key]
    start, end = anchor["offset_start"], anchor["offset_end"]
    require(
        isinstance(field, str)
        and n.sha(field.encode()) == anchor["field_sha"]
        and type(start) is int
        and type(end) is int
        and 0 <= start < end <= len(field)
        and field[start:end] == anchor["text"]
        and n.sha(anchor["text"].encode()) == anchor["excerpt_sha"],
        "anchor byte/offset mismatch",
    )
    return field if start == 0 and end == len(field) else None


def require_differing_full_field(refs, full_fields):
    require(
        len(refs) == 2 and refs[0]["observation_id"] != refs[1]["observation_id"],
        "history needs two distinct observations",
    )
    old, new = (r["observation_id"] for r in refs)
    require(
        any(
            (new, field) in full_fields and full_fields[new, field] != value
            for (oid, field), value in full_fields.items()
            if oid == old and (field == "source" or field.startswith("signals."))
        ),
        "history requires differing full literal field on both observations; numeric-only unresolved",
    )


def require_future_full_fields(forbidden, full_fields):
    require(
        bool(forbidden)
        and all((oid, field) in full_fields for oid in forbidden for field in ("id", "fetched")),
        "future negative lacks full exact id/fetched anchors",
    )


def bind_gold(gold_by_day, roster_by_day, queries, ledger):
    qmap = {q["query_id"]: q for q in queries}
    used_queries = set()
    used_items = set()
    bound = {}
    blocked = []
    for day in n.DAYS:
        roster = roster_by_day[day]["roster"]
        rm = {r["roster_id"]: r for r in roster}
        require(
            len(rm) == len(roster) and not used_items.intersection(r["item_id"] for r in roster),
            "duplicate roster identity",
        )
        used_items.update(r["item_id"] for r in roster)
        g = gold_by_day[day]
        require(
            set(g)
            == {
                "schema_version",
                "date",
                "protocol_sha256",
                "labels",
                "blocked_roster_ids",
            }
            and type(g["schema_version"]) is int
            and g["schema_version"] == 1
            and g["date"] == day
            and g["protocol_sha256"] == n.PROTOCOL_SHA,
            "gold envelope",
        )
        block = g["blocked_roster_ids"]
        require(
            isinstance(block, list) and len(set(block)) == len(block) and set(block) <= set(rm),
            "invalid blocked roster list",
        )
        labeled = set()
        for x in g["labels"]:
            required = {
                "query_id",
                "roster_id",
                "query",
                "as_of",
                "stratum",
                "answerability",
                "required_answer_parts",
                "prohibited_assertions",
                "required_observation_ids",
                "forbidden_observation_ids",
                "source_anchors",
                "membership_evidence",
                "adjudication_notes",
            }
            require(
                required <= set(x) <= required | {"known_distractor_ids"},
                "unsupported gold shape/alternative",
            )
            rid = x["roster_id"]
            qid = x["query_id"]
            require(
                rid in rm
                and rid not in labeled
                and rid not in block
                and qid in qmap
                and qid not in used_queries,
                "gold roster/query binding",
            )
            r = rm[rid]
            q = qmap[qid]
            require(
                q["date"] == day
                and q["query"] == x["query"]
                and n.stamp(q["as_of"]) == n.stamp(x["as_of"]) == n.stamp(r["as_of"])
                and x["stratum"] == r["stratum"],
                "gold query/roster scope mismatch",
            )
            require(
                x["answerability"] in {"answerable", "unsupported", "ambiguous"}
                and isinstance(x["adjudication_notes"], str)
                and x["adjudication_notes"].strip(),
                "gold label missing",
            )
            for k in ("required_answer_parts", "prohibited_assertions"):
                require(
                    isinstance(x[k], list) and all(isinstance(t, str) and t.strip() for t in x[k]),
                    "gold parts malformed",
                )
            ids = x["required_observation_ids"]
            forbidden = x["forbidden_observation_ids"]
            distractors = x.get("known_distractor_ids", [])
            for vals in (ids, forbidden, distractors):
                require(
                    isinstance(vals, list)
                    and all(isinstance(v, str) for v in vals)
                    and len(set(vals)) == len(vals),
                    "gold ID set malformed",
                )
            require(
                not set(ids) & (set(forbidden) | set(distractors))
                and set(forbidden) == set(r["forbidden_observation_ids"]),
                "gold forbidden mismatch",
            )
            if r["kind"] == "positive":
                require(
                    x["answerability"] in {"answerable", "ambiguous", "unsupported"}
                    and (
                        x["answerability"] != "answerable"
                        or ids == r["required_observation_ids"]
                        and bool(ids)
                        and bool(x["required_answer_parts"])
                    ),
                    "positive gold mismatch",
                )
                scoreable = x["answerability"] == "answerable"
            else:
                require(
                    not ids and x["answerability"] != "answerable" and bool(x["prohibited_assertions"]),
                    "negative gold mismatch",
                )
                scoreable = x["answerability"] == "unsupported"
            anchors = x["source_anchors"]
            require(isinstance(anchors, list), "anchor list absent")
            full_fields = {}
            for anchor in anchors:
                full = verify_anchor(anchor, ledger, r["source_refs_for_labeler"])
                if full is not None:
                    full_fields[anchor["observation_id"], anchor["source_field"]] = full
            require(
                not scoreable or (bool(anchors) and set(ids) <= {a["observation_id"] for a in anchors}),
                "gold lacks required source anchor",
            )
            for oid in ids + distractors:
                eligible = ledger.conn.execute(
                    "SELECT 1 FROM observation o JOIN membership m ON m.observation_id=o.id JOIN snapshot s ON m.snapshot_id=s.id WHERE o.id=? AND o.observed_at<=? AND s.completed_at<=?",
                    (oid, q["as_of"], q["as_of"]),
                ).fetchone()
                require(eligible is not None, "gold/distractor ID outside cutoff")
            if distractors:
                notes = n.strict_json(x["adjudication_notes"].encode())
                require(
                    isinstance(notes, dict)
                    and isinstance(notes.get("known_distractor_reasons"), dict)
                    and set(notes["known_distractor_reasons"]) == set(distractors)
                    and all(
                        isinstance(reason, str) and reason.strip()
                        for reason in notes["known_distractor_reasons"].values()
                    ),
                    "predeclared distractor reasons missing or mismatched",
                )
            if scoreable and r["stratum"] == "future_relative_to_prior_cutoff":
                require_future_full_fields(forbidden, full_fields)
            if scoreable and r["stratum"] in {"unknown_live_access", "artifact_links"}:
                links = r["captured_links_for_labeler"]
                require(
                    bool(links)
                    and all(
                        any(a["source_field"] == "links." + key and a["text"] == value for a in anchors)
                        for key, value in links.items()
                    ),
                    "captured link context missing",
                )
            if scoreable and r["stratum"] == "history_changed_signals_or_feed":
                require_differing_full_field(r["source_refs_for_labeler"], full_fields)
            expected_members = [
                {
                    "observation_id": a["observation_id"],
                    "snapshot_id": a["snapshot_id"],
                    "archive_sha": a["archive_sha"],
                }
                for a in anchors
            ]
            require(
                {n.digest_json(v) for v in x["membership_evidence"]}
                == {n.digest_json(v) for v in expected_members},
                "gold membership evidence mismatch",
            )
            labeled.add(rid)
            used_queries.add(qid)
            bound[qid] = {
                "day": day,
                "stratum": r["stratum"],
                "kind": r["kind"],
                "source_kind": r["source_refs_for_labeler"][-1]["kind"],
                "scoreable": scoreable,
                "gold": ids,
                "forbidden": forbidden,
                "distractors": distractors,
                "cutoff": q["as_of"],
            }
        require(
            set(rm) == labeled | set(block),
            "selected roster omitted without explicit block",
        )
        blocked.extend(block)
    require(used_queries == set(qmap), "unlabeled query")
    return bound, blocked


def ranking_ids(row, ledger, cutoff):
    require(
        row["failure"] is None and isinstance(row["ranked"], list) and len(row["ranked"]) <= 10,
        "missing/failed ranking",
    )
    ids = []
    for r in row["ranked"]:
        require(
            set(r)
            == {
                "observation_id",
                "observed_at",
                "record_sha256",
                "body_sha256",
                "eligible_memberships",
            },
            "rank receipt shape mismatch",
        )
        oid = r["observation_id"]
        require(oid not in ids, "duplicate ranked ID")
        rowdb = ledger.conn.execute(
            "SELECT observed_at,raw_sha,body_sha FROM observation WHERE id=?", (oid,)
        ).fetchone()
        require(
            rowdb is not None
            and tuple(rowdb) == (r["observed_at"], r["record_sha256"], r["body_sha256"])
            and n.stamp(r["observed_at"]) <= n.stamp(cutoff),
            "unknown/future ranked ID or receipt mismatch",
        )
        ms = ledger.conn.execute(
            "SELECT s.id,s.completed_at,s.archive_sha FROM membership m JOIN snapshot s ON m.snapshot_id=s.id WHERE m.observation_id=? AND s.completed_at<=? ORDER BY s.completed_at,s.id",
            (oid, cutoff),
        ).fetchall()
        require(
            bool(ms)
            and r["eligible_memberships"]
            == [{"snapshot_id": a, "completed_at": b, "archive_sha256": c} for a, b, c in ms],
            "eligible membership mismatch",
        )
        ids.append(oid)
    return ids


def wilson(x, N):
    if not N:
        return None
    p = x / N
    z = 1.959963984540054
    d = 1 + z * z / N
    c = (p + z * z / (2 * N)) / d
    h = z * math.sqrt(p * (1 - p) / N + z * z / (4 * N * N)) / d
    return [max(0, c - h), min(1, c + h)]


def metric(rows):
    N = len(rows)
    if not N:
        return None
    total = sum(len(r["gold"]) for r in rows)
    by = {}
    for k in K:
        hits = [len(set(r["ranked"][:k]) & set(r["gold"])) for r in rows]
        exact = sum(h == len(r["gold"]) for h, r in zip(hits, rows))
        by[str(k)] = {
            "all_gold_count": exact,
            "all_gold": exact / N,
            "wilson95": wilson(exact, N),
            "micro_recall": sum(hits) / total,
            "macro_recall": sum(h / len(r["gold"]) for h, r in zip(hits, rows)) / N,
        }
    distractor_n = sum(len(r["distractors"]) for r in rows)
    distractor_hits = sum(len(set(r["ranked"]) & set(r["distractors"])) for r in rows)
    return {
        "n": N,
        "at_k": by,
        "mrr_at_10": sum(
            next((1 / (i + 1) for i, v in enumerate(r["ranked"]) if v in r["gold"]), 0) for r in rows
        )
        / N,
        "exact_gold_id_coverage_at_10": {
            "retrieved": len(set().union(*(set(r["ranked"]) & set(r["gold"]) for r in rows))),
            "required": len(set().union(*(set(r["gold"]) for r in rows))),
        },
        "known_distractor_denominator": distractor_n,
        "known_distractor_rate_at_10": distractor_hits / distractor_n if distractor_n else None,
        "known_distractor_hits_at_10": sum(len(set(r["ranked"]) & set(r["distractors"])) for r in rows),
    }


def calculate(bound, rankings, blocked, shortfall):
    rows = {a: [] for a in ARM}
    neg = {a: [] for a in ARM}
    errors = []
    for a in ARM:
        require(set(rankings[a]) == set(bound), "missing paired result")
        for q, g in bound.items():
            ids = rankings[a][q]
            if ids is None or len(ids) > 10 or len(ids) != len(set(ids)) or set(ids) & set(g["forbidden"]):
                errors.append({"arm": a, "query_id": q, "failure": "invalid_or_forbidden_ranking"})
                continue
            if not g["scoreable"]:
                continue
            if g["kind"] == "negative":
                neg[a].append(q)
            else:
                rows[a].append({"query_id": q, **g, "ranked": ids})
    overall = {a: metric(rows[a]) for a in ARM}
    result = {
        "publication_eligible": False,
        "authorization_verified": False,
        "semantic_gate": "unassessed",
        "retrieval_gate": "HOLD",
        "hard_failures": errors,
        "blocked_count": len(blocked) + sum(not g["scoreable"] for g in bound.values()),
        "roster_shortfall": shortfall,
        "positive": overall,
        "negative_retrieval_safety": {
            "not_semantic_abstention": True,
            **{
                a: {
                    "safe_count": len(neg[a]),
                    "n": sum(g["kind"] == "negative" and g["scoreable"] for g in bound.values()),
                    "wilson95": wilson(
                        len(neg[a]),
                        sum(g["kind"] == "negative" and g["scoreable"] for g in bound.values()),
                    ),
                }
                for a in ARM
            },
        },
    }
    result["hard_failure_count"] = len(errors)
    result["groups"] = {}
    for key in ("day", "stratum"):
        values = n.DAYS if key == "day" else sorted({g[key] for g in bound.values()})
        result["groups"][key] = {
            v: {a: metric([r for r in rows[a] if r[key] == v]) for a in ARM} for v in values
        }
    if errors:
        result["retrieval_gate"] = "REJECT_HARD_FAILURE"
        return result
    min_ok = all(
        sum(r["day"] == d for r in rows["baseline"]) == 10
        and sum(bound[q]["day"] == d for q in neg["baseline"]) == 2
        for d in n.DAYS
    )
    if not min_ok or shortfall or result["blocked_count"]:
        result["retrieval_gate"] = "INCONCLUSIVE_SHORTFALL"
        return result
    b, c = rows["baseline"], rows["candidate"]

    def exact(r):
        return int(set(r["gold"]) <= set(r["ranked"]))

    delta = [exact(y) - exact(x) for x, y in zip(b, c)]
    rng = random.Random(27010204)
    groups = [[v for v, r in zip(delta, b) if r["day"] == d] for d in n.DAYS]
    dist = sorted(sum(sum(rng.choices(g, k=len(g))) for g in groups) / len(delta) for _ in range(10000))

    def quantile(q):
        index = (len(dist) - 1) * q
        lower = int(index)
        return dist[lower] + (index - lower) * (dist[min(lower + 1, len(dist) - 1)] - dist[lower])

    lo, hi = quantile(0.025), quantile(0.975)
    wins = delta.count(1)
    losses = delta.count(-1)
    m = wins + losses
    p = min(1, 2 * sum(math.comb(m, i) for i in range(min(wins, losses) + 1)) / 2**m) if m else 1
    per = {}
    for key in ("day", "stratum"):
        per[key] = {
            v: {a: metric([r for r in rows[a] if r[key] == v]) for a in ARM}
            for v in sorted({r[key] for r in b})
        }
    ob, oc = overall["baseline"], overall["candidate"]
    gates = {
        "all_gold10": oc["at_k"]["10"]["all_gold"] >= 0.90,
        "micro10": oc["at_k"]["10"]["micro_recall"] >= 0.95,
        "gain10": sum(delta) / len(delta) >= 0.10,
        "paired_ci_floor": lo >= -0.05,
        "all_gold3": oc["at_k"]["3"]["all_gold"] >= ob["at_k"]["3"]["all_gold"] - 0.05,
        "mrr": oc["mrr_at_10"] >= ob["mrr_at_10"] - 0.05,
        "group_no_regression": all(
            v["candidate"]["at_k"]["10"]["all_gold"] >= v["baseline"]["at_k"]["10"]["all_gold"]
            for group in per.values()
            for v in group.values()
        ),
        "no_full_to_zero": all(not exact(x) or bool(set(y["gold"]) & set(y["ranked"])) for x, y in zip(b, c)),
    }
    result.update(
        paired={
            "wins": wins,
            "losses": losses,
            "gain": sum(delta) / len(delta),
            "bootstrap95": [lo, hi],
            "mcnemar_exact_descriptive": p,
        },
        groups=per,
        gates=gates,
        retrieval_gate="LOCAL_METRIC_GATE_ONLY" if all(gates.values()) else "GATES_NOT_MET",
        superiority_local_metric_only=all(gates.values()) and lo > 0,
    )
    return result


REPLAY_WORKER_SHA = "9a3f4101804991e08163009378be35402f16cbc14d4308b0121f682a31215adf"


def isolated_replay(locked_files, receipts, archives, queries):
    """One fixed both-arm query-only process. No roster/gold paths in input."""
    worker = Path(__file__).with_name("replay_worker.py").absolute()
    require(
        n.sha(n.read_regular(worker, n.MAX_RECEIPT)) == REPLAY_WORKER_SHA,
        "replay worker pin mismatch",
    )
    require(
        n.sha(n.read_regular(Path(n.__file__), n.MAX_RECEIPT))
        == "145e409e9732652a6264407fc50f01c4f9de4514d6d616f737fdb951a810c755",
        "neutral helper pin mismatch",
    )
    payload = {
        "locked_files": str(Path(locked_files).absolute()),
        "receipts": receipts,
        "archives": {d: str(Path(p).absolute()) for d, p in archives.items()},
        "queries": queries,
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()
    with tempfile.TemporaryDirectory(prefix="query-only-input-") as td:
        path = Path(td) / "input.json"
        path.write_bytes(raw)
        env = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL") if k in os.environ}
        proc = subprocess.run(
            [sys.executable, "-I", "-B", str(worker), str(path), n.sha(raw)],
            env=env,
            capture_output=True,
            check=True,
            timeout=300,
        )
    result = n.strict_json(proc.stdout)
    require(set(result) == set(ARM), "replay output shape")
    return result


def replay_mismatches(predictions, replayed):
    require(set(predictions) == set(replayed) == set(ARM), "replay arm mismatch")
    failures = []
    for arm in ARM:
        expected = predictions[arm]
        actual = replayed[arm]
        if len(expected) != len(actual):
            failures.append({"arm": arm, "failure": "replay_row_count_mismatch"})
        for old, new in zip(expected, actual):
            if n.digest_json(old) != n.digest_json(new):
                failures.append(
                    {
                        "arm": arm,
                        "query_id": old.get("query_id"),
                        "failure": "exact_pinned_ranker_replay_mismatch",
                    }
                )
    return failures


def coverage_summary(roster, receipts, bound, score_results, records):
    """Frozen membership/health and selected scoreability; not source recall."""
    result = {}
    for day in n.DAYS:
        ro = roster[day]
        selected = ro["roster"]
        g = [v for v in bound.values() if v["day"] == day]
        strata = []
        for sr in ro["strata"]:
            name = sr["stratum"]
            admitted = [r for r in selected if r["stratum"] == name]
            strata.append(
                {
                    "stratum": name,
                    "eligible": sr["eligible_count"],
                    "eligible_by_source_kind": dict(
                        Counter(records[day][item]["kind"] for item in sr["eligible_item_ids_sorted"])
                    ),
                    "selected_by_source_kind": dict(
                        Counter(x["source_refs_for_labeler"][-1]["kind"] for x in admitted)
                    ),
                    "scoreable_by_source_kind": dict(
                        Counter(x["source_kind"] for x in g if x["stratum"] == name and x["scoreable"])
                    ),
                    "selected": len(admitted),
                    "scoreable": sum(x["stratum"] == name and x["scoreable"] for x in g),
                    "shortfall": sr["shortfall"],
                    "new": sum(x["new_to_frozen_ledger"] for x in admitted),
                    "repeat": sum(not x["new_to_frozen_ledger"] for x in admitted),
                    "hard_failure_count": sum(
                        f.get("query_id")
                        in {q for q, v in bound.items() if v["day"] == day and v["stratum"] == name}
                        for f in score_results["hard_failures"]
                    ),
                }
            )
        result[day] = {
            "membership_count": receipts[day]["observation_count"],
            "collection_status": receipts[day]["status"],
            "collection_health": receipts[day]["collection_health"],
            "external_coverage": "unassessed",
            "selected": len(selected),
            "scoreable": sum(x["scoreable"] for x in g),
            "strata": strata,
            "new": sum(r["new_to_frozen_ledger"] for r in selected),
            "repeat": sum(not r["new_to_frozen_ledger"] for r in selected),
        }
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in (
        "locked-files",
        "local-stage-repo",
        "stage-plan",
        "lock-receipt",
        "prediction-plan",
    ):
        p.add_argument("--" + key, type=Path, required=True)
    for key in ("stage-plan-sha", "lock-receipt-sha", "prediction-plan-sha"):
        p.add_argument("--" + key, required=True)
    for key in (
        "source-receipt",
        "source-stage-receipt",
        "archive",
        "query-only",
        "roster",
        "gold",
        "prediction",
    ):
        p.add_argument("--" + key, action="append", default=[])
    a = p.parse_args()
    try:
        _, plan = n.pinned_json(a.stage_plan, a.stage_plan_sha)
        _, predplan = n.pinned_json(a.prediction_plan, a.prediction_plan_sha)
        git = n.Git(a.local_stage_repo)
        dates, seen = n.stage_chain(
            plan,
            git,
            "predict",
            lock_raw=n.read_regular(a.lock_receipt, n.MAX_RECEIPT),
            lock_pin=a.lock_receipt_sha,
        )
        sources = n.source_receipts(
            plan,
            dates,
            n.assignments(a.source_receipt),
            n.assignments(a.source_stage_receipt),
            seen,
            git,
        )
        receipts = n.prediction_receipts(sources, dates)
        queries = n.validate_queries(plan, n.assignments(a.query_only), receipts)
        raw_predictions = freeze_predictions(
            git, plan, a.stage_plan_sha, predplan, n.assignments(a.prediction)
        )
        predictions = {
            arm: prediction_envelope(
                n.strict_json(raw_predictions[arm]),
                arm,
                plan,
                a.stage_plan_sha,
                receipts,
                queries,
            )
            for arm in ARM
        }
        # Replay before opening any sealed roster/gold byte. Exact frozen rows
        # are compared to one deterministic both-arm query-only child process.
        replayed = isolated_replay(a.locked_files, receipts, n.assignments(a.archive), queries)
        mismatch = replay_mismatches(predictions, replayed)
        if mismatch:
            print(
                json.dumps(
                    {
                        "retrieval_gate": "REJECT_HARD_FAILURE",
                        "hard_failure_count": len(mismatch),
                        "hard_failures": mismatch,
                        "custody_failure_count": 0,
                        "replay_exact_both_arms": False,
                        "sealed_payload_sha256_rechecked": False,
                        "publication_eligible": False,
                        "authorization_verified": False,
                        "semantic_gate": "unassessed",
                        "automatic_merge": False,
                        "metrics": "unassessed_no_gold_access_on_replay_mismatch",
                    }
                )
            )
            return 2
        raw_sealed = sealed_bytes(git, plan, n.assignments(a.roster), n.assignments(a.gold))
        roster = {d: n.strict_json(raw_sealed[d, "roster"]) for d in dates}
        gold = {d: n.strict_json(raw_sealed[d, "gold"]) for d in dates}
        sample, bm, _, Ledger, validator = n.load_locked(a.locked_files)
        config = json.loads(sample.CONFIG.read_text())
        with tempfile.TemporaryDirectory(prefix="offline-custody-") as td:
            archives = n.stage_archives(receipts, n.assignments(a.archive), td, validator)
            records, coverage = n.verified_records(sample, config, receipts, archives)
            used = set()
            for day in dates:
                expected = n.expected_roster(sample, config, day, receipts, records, coverage, used)
                require(
                    n.digest_json(expected) == n.digest_json(roster[day]),
                    "sealed roster differs from deterministic replay",
                )
                used.update(r["item_id"] for r in expected["roster"])
            with n.import_verified(Ledger, receipts, archives) as ledger:
                bound, blocked = bind_gold(gold, roster, queries, ledger)
                rankings = {arm: {} for arm in ARM}
                for arm in ARM:
                    for r in predictions[arm]:
                        qid = r["query_id"]
                        try:
                            eligible = bm.corpus_before(ledger, r["as_of"])
                            require(
                                type(r["eligible_document_count"]) is int
                                and r["eligible_document_count"] == len(eligible),
                                "eligible count mismatch",
                            )
                            ids = ranking_ids(r, ledger, bound[qid]["cutoff"])
                            require(
                                set(ids) <= {x["id"] for x in eligible},
                                "ranking not in exact frozen eligible corpus",
                            )
                            rankings[arm][qid] = ids
                        except (ValueError, TypeError, KeyError):
                            rankings[arm][qid] = None
                output = calculate(
                    bound,
                    rankings,
                    blocked,
                    sum(r["shortfall"] for r in roster.values()),
                )
        output.update(
            replay_exact_both_arms=True,
            custody_failure_count=0,
            source_coverage=coverage_summary(roster, receipts, bound, output, records),
            scope="offline exact-ID scoring of supplied historical/synthetic stage declarations; not authenticated",
            stage_plan_sha256=a.stage_plan_sha,
            prediction_plan_sha256=a.prediction_plan_sha,
            sealed_payload_sha256_rechecked=True,
            external_service_evidence_authenticated=False,
            production_eligible=False,
            automatic_merge=False,
        )
        print(json.dumps(output, sort_keys=True, indent=2))
        return 0
    except Exception:  # noqa: BLE001 - refuse malformed custody without leaking contents
        print(
            json.dumps(
                {
                    "retrieval_gate": "HOLD_MISSING_OR_INVALID_CUSTODY",
                    "custody_failure_count": 1,
                    "hard_failure_count": 1,
                    "publication_eligible": False,
                    "semantic_gate": "unassessed",
                    "authorization_verified": False,
                    "automatic_merge": False,
                }
            )
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
