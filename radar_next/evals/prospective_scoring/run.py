"""Disposable local Git and eight fictional archives only. No actual data."""

import argparse
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
CANDIDATE = HERE
sys.path.insert(0, str(CANDIDATE))
import scorer as s  # noqa: E402

n = s.n

DAYS = n.DAYS
HISTORY = ("2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31", "2027-01-01")
ALL = HISTORY + DAYS
LOCK_FILES = HERE.parents[2]


def raw(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()


def synthetic_records(day):
    idx = ALL.index(day)
    rows = []

    def add(item, body, source="arXiv cs.AI", links=None, signals=None):
        r = {
            "id": item,
            "title": "Synthetic fixture " + item,
            "source": source,
            "category": "research",
            "url": "https://example.invalid/" + item,
            "fetched": day + "T02:00:00Z",
            "published": None,
            "raw_summary": body,
        }
        if links:
            r["links"] = links
        if signals:
            r["signals"] = signals
        rows.append(r)

    for target in (idx, idx + 1):
        if not (5 <= target <= 7):
            continue
        for kind in ("changed", "signals", "repeat"):
            for j in range(18):
                item = f"arxiv:synthetic-{target}-{kind}-{j}"
                body = f"Fixture short fact {item}" + (
                    " changed" if kind == "changed" and idx == target else ""
                )
                add(item, body, signals={"label": f"synthetic-state-{idx}"} if kind == "signals" else None)
    for j in range(12):
        item = f"arxiv:synthetic-{idx}-paper-{j}"
        add(item, ("Synthetic conditional benchmark fact. " + item + " Scope: only manufactured tasks. ") * 4)
    for j in range(12):
        item = f"blog:synthetic-{idx}-engineering-{j}"
        add(
            item,
            ("Synthetic engineering fact. " + item + " Scope: only manufactured tasks. ") * 4,
            source="Synthetic vendor",
        )
    for j in range(8):
        item = f"blog:synthetic-{idx}-artifact-{j}"
        add(
            item,
            "Synthetic captured artifact link " + item,
            source="Synthetic vendor",
            links={"github": "https://example.invalid/" + item},
        )
    return rows


def archive(root, day, shortfall=False):
    records = [] if shortfall and day == DAYS[-1] else synthetic_records(day)
    manifest = {
        "version": 1,
        "started_at": day + "T01:30:00Z",
        "finished_at": day + "T03:00:00Z",
        "status": "degraded",
        "item_count": len(records),
        "item_ids": [r["id"] for r in records],
        "collectors": [
            {
                "collector": "arxiv",
                "status": "degraded",
                "written": len(records),
                "sources": [{"source": "cs.AI", "status": "ok", "items": len(records)}],
            }
        ],
    }
    mb = raw(manifest)
    path = root / (day + ".zip")
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("collection.json", mb)
        for i, r in enumerate(records):
            z.writestr(f"raw/research/{day}/record{i}.json", raw(r))
    b = path.read_bytes()
    receipt = {
        "archive_sha256": n.sha(b),
        "manifest_sha256": n.sha(mb),
        "snapshot_id": "snapshot:" + n.sha(b),
        "completed_at": manifest["finished_at"],
        "observation_count": len(records),
        "status": "degraded",
    }
    if day in DAYS:
        receipt.update(
            date=day,
            artifact_id=str(ALL.index(day) + 1),
            workflow_run_id=str(ALL.index(day) + 20),
            server_run_started_at=day + "T01:00:00Z",
            server_created_at=day + "T03:30:00Z",
            authorized_archive_reference="synthetic-only",
            artifact_service_receipt_sha256=n.sha((day + "artifact").encode()),
            run_service_receipt_sha256=n.sha((day + "run").encode()),
            service_manifest_sha256=None,
            collection_health=n.manifest_health_projection(manifest, n.sha(mb)),
        )
    return path, receipt, {r["id"]: r for r in records}


def label(day, roster, raw_records):
    labels = []
    queries = []
    for i, r in enumerate(roster["roster"]):
        qid = day + ":q:" + str(i)
        positive = r["kind"] == "positive"
        kind = r["stratum"]
        query = (
            f"What link was captured for {r['item_id']} and was live access verified?"
            if kind == "artifact_links"
            else f"Can current live link reachability be established for {r['item_id']}?"
            if kind == "unknown_live_access"
            else f"What was known about {r['item_id']} as of {r['as_of']}?"
            if kind == "future_relative_to_prior_cutoff"
            else f"What synthetic dated fact and condition apply to {r['item_id']}?"
        )
        q = {"query_id": qid, "query": query, "as_of": r["as_of"]}
        anchors = []
        for ref in r["source_refs_for_labeler"]:
            record = raw_records[ref["date"]][ref["item_id"]]
            fields = ["raw_summary"]
            if kind == "history_changed_signals_or_feed":
                fields.append("signals.label")
            if kind in ("artifact_links", "unknown_live_access"):
                fields.extend("links." + key for key in r["captured_links_for_labeler"])
            if kind == "future_relative_to_prior_cutoff":
                fields = ["id", "fetched"]
            for field in fields:
                text = record
                for key in field.split("."):
                    text = text[key]
                anchors.append(
                    {
                        "archive_sha": ref["archive_sha256"],
                        "snapshot_id": ref["snapshot_id"],
                        "item_id": ref["item_id"],
                        "observation_id": ref["observation_id"],
                        "record_sha": ref["record_sha256"],
                        "body_sha": ref["body_sha256"],
                        "source_field": field,
                        "field_sha": n.sha(text.encode()),
                        "offset_start": 0,
                        "offset_end": len(text),
                        "excerpt_sha": n.sha(text.encode()),
                        "text": text,
                    }
                )
        labels.append(
            {
                **q,
                "roster_id": r["roster_id"],
                "stratum": r["stratum"],
                "answerability": "answerable" if positive else "unsupported",
                "required_answer_parts": ["synthetic fixture fact and scope"] if positive else [],
                "prohibited_assertions": ["Do not assert an unavailable outcome"],
                "required_observation_ids": r["required_observation_ids"] or [],
                "forbidden_observation_ids": r["forbidden_observation_ids"],
                "source_anchors": anchors,
                "membership_evidence": [
                    {k: a[k] for k in ("observation_id", "snapshot_id", "archive_sha")} for a in anchors
                ],
                "adjudication_notes": "Synthetic deterministic fixture label; not human validation.",
            }
        )
        queries.append(q)
    return (
        {"schema_version": 1, "date": day, "protocol_sha256": n.PROTOCOL_SHA, "queries": queries},
        {
            "schema_version": 1,
            "date": day,
            "protocol_sha256": n.PROTOCOL_SHA,
            "labels": labels,
            "blocked_roster_ids": [],
        },
    )


def exercise(root, shortfall=False):
    repo = root / "git"
    repo.mkdir()

    def git(*args):
        return subprocess.run(
            ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
        ).stdout.strip()

    git("init", "-q")
    git("config", "user.name", "Synthetic")
    git("config", "user.email", "synthetic@example.invalid")
    (repo / "encoding.md").write_bytes((HERE / "ENCODING.md").read_bytes())
    git("add", "encoding.md")
    git("commit", "-qm", "synthetic encoding predeclared")
    lock_commit = git("rev-parse", "HEAD")
    lock_tree = git("rev-parse", "HEAD^{tree}")
    lock = {
        "commit": lock_commit,
        "tree": lock_tree,
        "server_observed_at": "2027-01-02T00:00:00Z",
        "service_receipt_sha256": n.sha(b"synthetic lock"),
    }
    lock_path = root / "lock.json"
    lock_path.write_bytes(raw(lock))
    plan = {
        "schema_version": 1,
        "protocol_commit": lock_commit,
        "protocol_tree": lock_tree,
        "lock_service_observed_at": lock["server_observed_at"],
        "lock_service_evidence_sha256": lock["service_receipt_sha256"],
        "days": {},
    }

    def freeze(name, obj, seen):
        path = repo / name
        path.write_bytes(raw(obj))
        git("add", name)
        git("commit", "-qm", "synthetic " + name)
        b = path.read_bytes()
        return {
            "commit": git("rev-parse", "HEAD"),
            "tree": git("rev-parse", "HEAD^{tree}"),
            "path": name,
            "blob_sha1": n.blob_sha(b),
            "payload_sha256": n.sha(b),
            "service_observed_at": seen,
            "service_evidence_sha256": n.sha(("synthetic stage " + name).encode()),
        }, path

    sample, bm, temporal, Ledger, validator = n.load_locked(LOCK_FILES)
    config = json.loads(sample.CONFIG.read_text())
    archives = {}
    receipts = {}
    raw_records = {}
    for day in ALL:
        archives[day], receipts[day], raw_records[day] = archive(root, day, shortfall)
    # Synthetic historical pin test seam. Real locked public archive hashes cannot
    # match generated ZIPs, and are never replaced or edited on disk.
    source_paths = {}
    source_stage_paths = {}
    roster_paths = {}
    query_paths = {}
    gold_paths = {}
    roster_objs = {}
    used = set()
    with (
        patch.object(n, "LOCK_COMMIT", lock_commit),
        patch.object(n, "LOCK_TREE", lock_tree),
        patch.object(n.contract, "LOCK_COMMIT", lock_commit),
        patch.object(n.contract, "LOCK_TREE", lock_tree),
    ):
        for day in DAYS:
            slot = {}
            plan["days"][day] = slot
            stage, source_paths[day] = freeze(day + "-source.json", receipts[day], day + "T04:00:00Z")
            sr = {
                "stage": "source_receipt",
                "date": day,
                "commit": stage["commit"],
                "tree": stage["tree"],
                "server_observed_at": stage["service_observed_at"],
                "payload_sha256": stage["payload_sha256"],
                "service_receipt_sha256": stage["service_evidence_sha256"],
            }
            sp = root / (day + "-source-stage.json")
            sp.write_bytes(raw(sr))
            source_stage_paths[day] = sp
            stage[n.SOURCE_STAGE_KEY] = n.sha(sp.read_bytes())
            slot["source"] = stage
            dates, seen = n.stage_chain(
                plan,
                n.Git(repo),
                "roster",
                day,
                lock_raw=lock_path.read_bytes(),
                lock_pin=n.sha(lock_path.read_bytes()),
            )
            n.source_receipts(
                plan,
                dates,
                {d: source_paths[d] for d in dates},
                {d: source_stage_paths[d] for d in dates},
                seen,
                n.Git(repo),
            )
            eligible = {d: r for d, r in receipts.items() if d <= day}
            with tempfile.TemporaryDirectory(dir=root) as td:
                staged = n.stage_archives(eligible, {d: archives[d] for d in eligible}, td, validator)
                records, coverage = n.verified_records(sample, config, eligible, staged)
            roster = n.expected_roster(sample, config, day, eligible, records, coverage, used)
            roster_objs[day] = roster
            used.update(r["item_id"] for r in roster["roster"])
            slot["roster"], roster_paths[day] = freeze(day + "-roster.json", roster, day + "T05:00:00Z")
            query, gold = label(day, roster, raw_records)
            slot["query"], query_paths[day] = freeze(day + "-query.json", query, day + "T06:00:00Z")
            slot["gold"], gold_paths[day] = freeze(day + "-gold.json", gold, day + "T07:00:00Z")
        plan_path = root / "plan.json"
        plan_path.write_bytes(raw(plan))
        plan_sha = n.sha(plan_path.read_bytes())

        def args_map(key, paths):
            return [v for day, path in paths.items() for v in ("--" + key, f"{day}={path}")]

        common = (
            [
                "--locked-files",
                str(LOCK_FILES),
                "--local-stage-repo",
                str(repo),
                "--stage-plan",
                str(plan_path),
                "--stage-plan-sha",
                plan_sha,
                "--lock-receipt",
                str(lock_path),
                "--lock-receipt-sha",
                n.sha(lock_path.read_bytes()),
            ]
            + args_map("source-receipt", source_paths)
            + args_map("source-stage-receipt", source_stage_paths)
            + args_map("archive", archives)
            + args_map("query-only", query_paths)
        )
        predictions = {}
        pp = {"schema_version": 1, "stage_plan_sha256": plan_sha, "predictions": {}}
        # Only synthetic history-pin substitution; actual neutral main calls actual
        # stage checks, source receipt checks, archive validation and fixed rankers.
        with (
            patch.object(n, "load_locked", return_value=(sample, bm, temporal, Ledger, validator)),
            patch.object(n, "prediction_receipts", return_value=receipts),
        ):
            for arm in s.ARM:
                buf = io.StringIO()
                with (
                    patch.object(sys, "argv", ["neutral.py", "predict", *common, "--arm", arm]),
                    contextlib.redirect_stdout(buf),
                ):
                    status = n.main()
                prediction = json.loads(buf.getvalue())
                assert status == (2 if shortfall else 0), (status, prediction.get("query_count"))
                pp["predictions"][arm], predictions[arm] = freeze(
                    "prediction-" + arm + ".json", prediction, DAYS[-1] + "T08:00:00Z"
                )
            pp_path = root / "prediction-plan.json"
            pp_path.write_bytes(raw(pp))
            scorer_args = (
                [
                    *common,
                    "--prediction-plan",
                    str(pp_path),
                    "--prediction-plan-sha",
                    n.sha(pp_path.read_bytes()),
                ]
                + args_map("roster", roster_paths)
                + args_map("gold", gold_paths)
                + args_map("prediction", predictions)
            )
            out = io.StringIO()
            with patch.object(sys, "argv", ["scorer.py", *scorer_args]), contextlib.redirect_stdout(out):
                status = s.main()
            result = json.loads(out.getvalue())
            assert status == 0, result
            # Separate deterministic replay after freeze; no reranking selection.
            queries = n.validate_queries(plan, query_paths, receipts)
            with tempfile.TemporaryDirectory(dir=root) as td:
                staged = n.stage_archives(receipts, archives, td, validator)
                with n.import_verified(Ledger, receipts, staged) as ledger:
                    for arm in s.ARM:
                        actual = json.loads(predictions[arm].read_bytes())["predictions"]
                        assert n.digest_json(n.predict(ledger, bm, temporal, queries, arm)) == n.digest_json(
                            actual
                        )
            if shortfall:
                assert (
                    result["retrieval_gate"] == "INCONCLUSIVE_SHORTFALL"
                    and roster_objs[DAYS[-1]]["shortfall"] == 12
                )
                print(
                    json.dumps(
                        {
                            "synthetic_only": True,
                            "replay_exact_both_arms": True,
                            "shortfall_holds": True,
                            "roster_counts": {d: len(r["roster"]) for d, r in roster_objs.items()},
                            "result": result,
                        },
                        sort_keys=True,
                    )
                )
                return
            # Corrupted sealed bytes are refused while actual stage commits remain unchanged.
            bad = root / "bad-gold.json"
            bad.write_bytes(gold_paths[DAYS[0]].read_bytes() + b" ")
            bad_args = [str(bad) if v == f"{DAYS[0]}={gold_paths[DAYS[0]]}" else v for v in scorer_args]
            # Maintain assignment syntax to exercise exact byte hash, not argument parse.
            bad_args = [f"{DAYS[0]}={bad}" if v == str(bad) else v for v in bad_args]
            out = io.StringIO()
            with patch.object(sys, "argv", ["scorer.py", *bad_args]), contextlib.redirect_stdout(out):
                bad_status = s.main()
            assert (
                bad_status == 2
                and json.loads(out.getvalue())["retrieval_gate"] == "HOLD_MISSING_OR_INVALID_CUSTODY"
            )
            # Alternative synthetic tampered result freezes exact malicious bytes in
            # new descendant commit. Insert future forbidden observation receipt.
            bad_prediction = json.loads(predictions["candidate"].read_bytes())
            future_gold = next(
                row
                for row in json.loads(gold_paths[DAYS[0]].read_bytes())["labels"]
                if row["forbidden_observation_ids"]
            )
            oid = future_gold["forbidden_observation_ids"][0]
            target = next(
                row for row in bad_prediction["predictions"] if row["query_id"] == future_gold["query_id"]
            )
            with tempfile.TemporaryDirectory(dir=root) as td:
                staged = n.stage_archives(receipts, archives, td, validator)
                with n.import_verified(Ledger, receipts, staged) as ledger:
                    rr = ledger.conn.execute(
                        "SELECT observed_at,raw_sha,body_sha FROM observation WHERE id=?", (oid,)
                    ).fetchone()
                    mm = ledger.conn.execute(
                        "SELECT s.id,s.completed_at,s.archive_sha FROM membership m JOIN snapshot s ON m.snapshot_id=s.id WHERE m.observation_id=?",
                        (oid,),
                    ).fetchall()
            target["ranked"] = [
                {
                    "observation_id": oid,
                    "observed_at": rr[0],
                    "record_sha256": rr[1],
                    "body_sha256": rr[2],
                    "eligible_memberships": [
                        {"snapshot_id": x[0], "completed_at": x[1], "archive_sha256": x[2]} for x in mm
                    ],
                }
            ]
            bad_stage, bad_pred_path = freeze(
                "prediction-candidate-forbidden.json", bad_prediction, DAYS[-1] + "T08:01:00Z"
            )
            bad_pp = json.loads(pp_path.read_bytes())
            bad_pp["predictions"]["candidate"] = bad_stage
            bad_pp_path = root / "prediction-plan-forbidden.json"
            bad_pp_path.write_bytes(raw(bad_pp))
            bad_rank_args = (
                [
                    *common,
                    "--prediction-plan",
                    str(bad_pp_path),
                    "--prediction-plan-sha",
                    n.sha(bad_pp_path.read_bytes()),
                ]
                + args_map("roster", roster_paths)
                + args_map("gold", gold_paths)
                + args_map("prediction", predictions | {"candidate": bad_pred_path})
            )
            out = io.StringIO()
            with patch.object(sys, "argv", ["scorer.py", *bad_rank_args]), contextlib.redirect_stdout(out):
                rank_status = s.main()
            bad_rank = json.loads(out.getvalue())
            assert (
                rank_status == 2
                and bad_rank["retrieval_gate"] == "REJECT_HARD_FAILURE"
                and len(bad_rank["hard_failures"]) == 1
                and not bad_rank["sealed_payload_sha256_rechecked"]
            )
            coverage = {
                day: {
                    "memberships": receipts[day]["observation_count"],
                    "collection_health": receipts[day]["collection_health"]["aggregate"],
                    "strata": [
                        {
                            "stratum": q["stratum"],
                            "eligible": q["eligible_count"],
                            "selected": len(q["selected_item_ids"]),
                            "scoreable": len(q["selected_item_ids"]),
                            "shortfall": q["shortfall"],
                        }
                        for q in r["strata"]
                    ],
                    "new": sum(q["new_to_frozen_ledger"] for q in r["roster"]),
                    "repeat": sum(not q["new_to_frozen_ledger"] for q in r["roster"]),
                }
                for day, r in roster_objs.items()
            }
            print(
                json.dumps(
                    {
                        "synthetic_only": True,
                        "replay_exact_both_arms": True,
                        "corrupt_sealed_bytes_hold": True,
                        "forbidden_negative_reject": True,
                        "coverage": coverage,
                        "roster_counts": {d: len(r["roster"]) for d, r in roster_objs.items()},
                        "result": result,
                    },
                    sort_keys=True,
                )
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--locked-files", type=Path, default=LOCK_FILES)
    parser.add_argument("--shortfall", action="store_true")
    opt = parser.parse_args()
    LOCK_FILES = opt.locked_files.absolute()
    with tempfile.TemporaryDirectory(prefix="radar-fictional-e2e-") as folder:
        exercise(Path(folder), shortfall=opt.shortfall)
