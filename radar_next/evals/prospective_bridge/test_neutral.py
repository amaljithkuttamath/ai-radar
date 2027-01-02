import json
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import neutral as n

LOCK = n.LOCK_COMMIT
TREE = n.LOCK_TREE
D = n.DAYS


def raw(value):
    return json.dumps(value).encode()


class FakeGit:
    """Fake local object map for negative tests, not claimed real provenance."""

    def __init__(self):
        self.bindings = {}
        self.order = {LOCK: 0}
        self.blobs = {}

    def run(self, *args):
        if args[:2] == ("cat-file", "-t"):
            return "commit"
        if args[0] == "rev-parse":
            return TREE
        raise AssertionError(args)

    def commit_binding(self, commit, tree):
        assert (commit, tree) == (LOCK, TREE)

    def object_bytes(self, oid, kind):
        assert kind == "blob"
        return self.blobs[oid]

    def object_binding(self, stage):
        self.bindings[stage["path"]] = stage

    def ancestor(self, first, second):
        if self.order[first] > self.order[second]:
            raise ValueError("not ancestor")


def stages(temp):
    git = FakeGit()
    plan = {
        "schema_version": 1,
        "protocol_commit": LOCK,
        "protocol_tree": TREE,
        "lock_service_observed_at": "2027-01-02T01:00:00Z",
        "lock_service_evidence_sha256": "a" * 64,
        "days": {},
    }
    paths = {}
    receipts = {}
    count = 0
    for day in D:
        prior = "2027-01-0" + str(int(day[-1]) - 1)
        src = {
            "date": day,
            "artifact_id": "1",
            "workflow_run_id": "2",
            "server_created_at": day + "T03:00:00Z",
            "authorized_archive_reference": "synthetic",
            "archive_sha256": n.sha(day.encode()),
            "manifest_sha256": "f" * 64,
            "snapshot_id": "snapshot:" + n.sha(day.encode()),
            "completed_at": day + "T02:00:00Z",
            "observation_count": 1,
            "status": "degraded",
            "server_run_started_at": day + "T01:30:00Z",
            "artifact_service_receipt_sha256": "a" * 64,
            "run_service_receipt_sha256": "b" * 64,
            "service_manifest_sha256": None,
            "collection_health": n.manifest_health_projection(
                {
                    "collectors": [
                        {
                            "collector": "arxiv",
                            "status": "degraded",
                            "written": 1,
                            "sources": [],
                        }
                    ]
                },
                "f" * 64,
            ),
        }
        q = {
            "schema_version": 1,
            "date": day,
            "protocol_sha256": n.PROTOCOL_SHA,
            "queries": [
                {
                    "query_id": day + ":q",
                    "query": "synthetic only",
                    "as_of": prior + "T02:00:00Z",
                }
            ],
        }
        receipts[day] = src
        plan["days"][day] = {}
        for name, payload in (
            ("source", src),
            ("roster", {"frozen": "synthetic", "date": day}),
            ("query", q),
            ("gold", {"never_read": "synthetic", "date": day}),
        ):
            count += 1
            commit = f"{count:040x}"
            git.order[commit] = count
            data = raw(payload)
            path = Path(temp) / (day + "-" + name + ".json")
            if name != "gold":
                path.write_bytes(data)
                paths[day, name] = path
            git.blobs[n.blob_sha(data)] = data
            plan["days"][day][name] = {
                "commit": commit,
                "tree": "a" * 40,
                "path": path.name,
                "blob_sha1": n.blob_sha(data),
                "payload_sha256": n.sha(data),
                "service_evidence_sha256": "b" * 64,
                "service_observed_at": day + f"T0{count % 4 + 4}:00:00Z",
            }
        # Strict monotonic timestamps inside day
        for i, name in enumerate(n.STAGES):
            plan["days"][day][name]["service_observed_at"] = day + f"T0{i + 4}:00:00Z"
        refresh_source_stage(plan, day, paths, temp)
    receipts["2027-01-01"] = {"completed_at": "2027-01-01T02:00:00Z"}
    return git, plan, paths, receipts


def lock_args(plan):
    lock = raw(
        {
            "commit": LOCK,
            "tree": TREE,
            "server_observed_at": plan["lock_service_observed_at"],
            "service_receipt_sha256": plan["lock_service_evidence_sha256"],
        }
    )
    return {"lock_raw": lock, "lock_pin": n.sha(lock)}


def refresh_source_stage(plan, day, paths, temp):
    stage = plan["days"][day]["source"]
    meta = {
        "stage": "source_receipt",
        "date": day,
        "commit": stage["commit"],
        "tree": stage["tree"],
        "server_observed_at": stage["service_observed_at"],
        "payload_sha256": stage["payload_sha256"],
        "service_receipt_sha256": stage["service_evidence_sha256"],
    }
    b = raw(meta)
    p = Path(temp) / (day + "-stage.json")
    p.write_bytes(b)
    paths[day, "source_stage"] = p
    stage[n.SOURCE_STAGE_KEY] = n.sha(b)


class Tests(unittest.TestCase):
    def test_zero_stage_payload_pins_fail_before_gold_access(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in n.STAGES:
                git, plan, _, _ = stages(tmp)
                plan["days"][D[0]][name]["payload_sha256"] = "0" * 64
                with self.assertRaisesRegex(ValueError, "invalid stage hash metadata"):
                    n.stage_chain(plan, git, "predict", **lock_args(plan))

    def test_date_stage_path_blob_and_claimed_payload_collisions_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            for key in ("path", "blob_sha1", "payload_sha256"):
                git, plan, _, _ = stages(tmp)
                plan["days"][D[1]]["gold"][key] = plan["days"][D[0]]["gold"][key]
                with self.assertRaisesRegex(ValueError, "date-stage path or payload identity reused"):
                    n.stage_chain(plan, git, "predict", **lock_args(plan))

    def test_stage_checks_and_query_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            git, plan, paths, receipts = stages(tmp)
            days, end = n.stage_chain(plan, git, "predict", **lock_args(plan))
            self.assertEqual(days, D)
            source = n.source_receipts(
                plan,
                D,
                {d: paths[d, "source"] for d in D},
                {d: paths[d, "source_stage"] for d in D},
                end,
                git,
            )
            self.assertEqual(len(source), 3)
            queries = n.validate_queries(plan, {d: paths[d, "query"] for d in D}, receipts)
            self.assertEqual(len(queries), 3)
            self.assertTrue(all(set(q) == {"date", "query_id", "query", "as_of"} for q in queries))
            self.assertFalse(any(Path(tmp).glob("*-gold.json")))
            plan["days"][D[0]]["gold"]["service_observed_at"] = D[0] + "T01:00:00Z"
            with self.assertRaises(ValueError):
                n.stage_chain(plan, git, "predict", **lock_args(plan))

    def test_enhanced_receipt_exact_stage_and_run_chronology(self):
        with tempfile.TemporaryDirectory() as tmp:
            git, plan, paths, receipts = stages(tmp)
            days, seen = n.stage_chain(plan, git, "predict", **lock_args(plan))

            def check():
                return n.source_receipts(
                    plan,
                    days,
                    {d: paths[d, "source"] for d in D},
                    {d: paths[d, "source_stage"] for d in D},
                    seen,
                    git,
                )

            self.assertEqual(check(), [receipts[d] for d in D])
            d = D[0]
            src = receipts[d].copy()
            src["server_run_started_at"] = d + "T00:59:59Z"
            b = raw(src)
            paths[d, "source"].write_bytes(b)
            plan["days"][d]["source"].update(blob_sha1=n.blob_sha(b), payload_sha256=n.sha(b))
            git.blobs[n.blob_sha(b)] = b
            refresh_source_stage(plan, d, paths, tmp)
            with self.assertRaisesRegex(ValueError, "lock/run"):
                check()
            src["server_run_started_at"] = d + "T01:30:00Z"
            src["artifact_service_receipt_sha256"] = "0" * 64
            b = raw(src)
            paths[d, "source"].write_bytes(b)
            plan["days"][d]["source"].update(blob_sha1=n.blob_sha(b), payload_sha256=n.sha(b))
            git.blobs[n.blob_sha(b)] = b
            refresh_source_stage(plan, d, paths, tmp)
            with self.assertRaisesRegex(ValueError, "nonzero"):
                check()

    def test_real_synthetic_stage_plan_and_exact_enhanced_source_blob(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gitroot = root / "git"
            gitroot.mkdir()

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(gitroot), *args],
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout.strip()

            git("init", "-q")
            git("config", "user.name", "Synthetic")
            git("config", "user.email", "synthetic@example.invalid")
            (gitroot / "lock").write_text("synthetic lock")
            git("add", "lock")
            git("commit", "-qm", "synthetic lock")
            lock_commit = git("rev-parse", "HEAD")
            lock_tree = git("rev-parse", "HEAD^{tree}")
            _, _, _, receipts = stages(tmp)
            day = D[0]
            src = receipts[day]
            data = raw(src)
            (gitroot / "nested").mkdir()
            (gitroot / "nested" / "source.json").write_bytes(data)
            git("add", "nested/source.json")
            git("commit", "-qm", "exact source receipt")
            stage_commit = git("rev-parse", "HEAD")
            stage_tree = git("rev-parse", "HEAD^{tree}")
            observed = day + "T04:00:00Z"
            stage = {
                "stage": "source_receipt",
                "date": day,
                "commit": stage_commit,
                "tree": stage_tree,
                "server_observed_at": observed,
                "payload_sha256": n.sha(data),
                "service_receipt_sha256": "b" * 64,
            }
            stage_bytes = raw(stage)
            stage_path = root / "source_stage.json"
            stage_path.write_bytes(stage_bytes)
            plan = {
                "schema_version": 1,
                "protocol_commit": lock_commit,
                "protocol_tree": lock_tree,
                "lock_service_observed_at": day + "T01:00:00Z",
                "lock_service_evidence_sha256": "a" * 64,
                "days": {
                    day: {
                        "source": {
                            "commit": stage_commit,
                            "tree": stage_tree,
                            "path": "nested/source.json",
                            "blob_sha1": n.blob_sha(data),
                            "payload_sha256": n.sha(data),
                            "service_observed_at": observed,
                            "service_evidence_sha256": "b" * 64,
                            n.SOURCE_STAGE_KEY: n.sha(stage_bytes),
                        }
                    }
                },
            }
            lock = raw(
                {
                    "commit": lock_commit,
                    "tree": lock_tree,
                    "server_observed_at": plan["lock_service_observed_at"],
                    "service_receipt_sha256": "a" * 64,
                }
            )
            checker = n.Git(gitroot)
            with (
                patch.object(n, "LOCK_COMMIT", lock_commit),
                patch.object(n, "LOCK_TREE", lock_tree),
                patch.object(n.contract, "LOCK_COMMIT", lock_commit),
                patch.object(n.contract, "LOCK_TREE", lock_tree),
            ):
                days, seen = n.stage_chain(plan, checker, "roster", day, lock_raw=lock, lock_pin=n.sha(lock))
                output = n.source_receipts(
                    plan,
                    days,
                    {day: gitroot / "nested" / "source.json"},
                    {day: stage_path},
                    seen,
                    checker,
                )
                self.assertEqual(output, [src])
                self.assertEqual(set(output[0]), set(src))
                stage["server_observed_at"] = day + "T04:00:01Z"
                bad = raw(stage)
                stage_path.write_bytes(bad)
                plan["days"][day]["source"][n.SOURCE_STAGE_KEY] = n.sha(bad)
                with self.assertRaisesRegex(ValueError, "stage plan differs"):
                    n.source_receipts(
                        plan,
                        days,
                        {day: gitroot / "nested" / "source.json"},
                        {day: stage_path},
                        seen,
                        checker,
                    )

    def test_actual_manifest_health_disagrees_despite_consistent_declaration(self):
        manifest = {
            "version": 1,
            "started_at": D[0] + "T01:00:00Z",
            "finished_at": D[0] + "T02:00:00Z",
            "status": "degraded",
            "item_count": 1,
            "collectors": [
                {
                    "collector": "arxiv",
                    "status": "degraded",
                    "written": 1,
                    "sources": [{"source": "cs.AI", "status": "ok", "items": 1}],
                }
            ],
        }
        h = n.sha(raw(manifest))
        r = {
            "completed_at": manifest["finished_at"],
            "status": "degraded",
            "observation_count": 1,
            "server_run_started_at": D[0] + "T00:59:00Z",
            "collection_health": n.manifest_health_projection(manifest, h),
        }
        self.assertTrue(n.verify_manifest_receipt(D[0], r, manifest, h))
        r["collection_health"]["collectors"][0]["sources"][0]["items"] = 2
        r["collection_health"]["aggregate"] = n.contract.health_aggregate(
            r["collection_health"]["collectors"]
        )
        with self.assertRaisesRegex(ValueError, "projection"):
            n.verify_manifest_receipt(D[0], r, manifest, h)

    def test_prior_bytes_are_pinned_before_archive_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, plan, paths, _ = stages(tmp)
            paths[D[0], "roster"].write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "pinned stage"):
                n.pin_prior_rosters(plan, D[:2], {D[0]: paths[D[0], "roster"]})

    def test_graft_cannot_invent_raw_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(root), *args],
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout.strip()

            git("init", "-q")
            git("config", "user.name", "Synthetic")
            git("config", "user.email", "synthetic@example.invalid")
            (root / "a").write_text("first")
            git("add", "a")
            git("commit", "-qm", "first")
            first = git("rev-parse", "HEAD")
            git("checkout", "--orphan", "other")
            git("rm", "-rf", ".")
            (root / "b").write_text("other")
            git("add", "b")
            git("commit", "-qm", "other")
            other = git("rev-parse", "HEAD")
            (root / ".git" / "info" / "grafts").write_text(other + " " + first + "\n")
            with self.assertRaisesRegex(ValueError, "ancestry not established"):
                n.Git(root).ancestor(first, other)

    def test_reject_query_label_and_changed_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, plan, paths, receipts = stages(tmp)
            path = paths[D[0], "query"]
            payload = json.loads(path.read_bytes())
            payload["queries"][0]["gold_ids"] = []
            b = raw(payload)
            path.write_bytes(b)
            with self.assertRaises(ValueError):
                n.validate_queries(plan, {d: paths[d, "query"] for d in D}, receipts)
            plan["days"][D[0]]["query"].update(payload_sha256=n.sha(b), blob_sha1=n.blob_sha(b))
            with self.assertRaisesRegex(ValueError, "non-query fields"):
                n.validate_queries(plan, {d: paths[d, "query"] for d in D}, receipts)

    def test_prior_roster_replayed_not_just_self_asserted(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, plan, paths, receipts = stages(tmp)
            expected = {"roster": [{"item_id": "fixed"}]}
            p = paths[D[0], "roster"]
            p.write_bytes(raw(expected))
            plan["days"][D[0]]["roster"].update(
                payload_sha256=n.sha(raw(expected)), blob_sha1=n.blob_sha(raw(expected))
            )
            with patch.object(n, "expected_roster", return_value=expected):
                used = n.regenerate_prior(
                    None,
                    None,
                    plan,
                    D[:2],
                    receipts,
                    {},
                    {},
                    n.pin_prior_rosters(plan, D[:2], {D[0]: p}),
                )
                self.assertEqual(used, {"fixed"})
                forged = {"roster": []}
                p.write_bytes(raw(forged))
                plan["days"][D[0]]["roster"].update(
                    payload_sha256=n.sha(raw(forged)), blob_sha1=n.blob_sha(raw(forged))
                )
                with self.assertRaisesRegex(ValueError, "deterministic replay"):
                    n.regenerate_prior(
                        None,
                        None,
                        plan,
                        D[:2],
                        receipts,
                        {},
                        {},
                        n.pin_prior_rosters(plan, D[:2], {D[0]: p}),
                    )

    def test_local_git_checks_blob_and_ancestry_without_reading_gold(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(root), *args],
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout.strip()

            git("init", "-q")
            git("config", "user.name", "Synthetic")
            git("config", "user.email", "synthetic@example.invalid")
            data = b"synthetic sealed gold, not read by checker"
            (root / "sealed.json").write_bytes(data)
            git("add", "sealed.json")
            git("commit", "-qm", "synthetic stage")
            commit = git("rev-parse", "HEAD")
            tree = git("rev-parse", "HEAD^{tree}")
            stage = {
                "commit": commit,
                "tree": tree,
                "path": "sealed.json",
                "blob_sha1": n.blob_sha(data),
                "payload_sha256": n.sha(data),
                "service_observed_at": "2027-01-02T05:00:00Z",
                "service_evidence_sha256": "1" * 64,
            }
            checker = n.Git(root)
            checker.object_binding(stage)
            checker.ancestor(commit, commit)
            with self.assertRaises(ValueError):
                checker.object_binding(stage | {"blob_sha1": "0" * 40})
            with self.assertRaises(ValueError):
                checker.object_binding(stage | {"path": "../unsafe"})

    def test_exact_locked_rankers_on_synthetic_archive(self):
        import os
        import sys
        from pathlib import Path

        # pytest can load the repo package during collection. Preserve the
        # locked runner's clean-process guard instead of clearing imports.
        if any(k == "radar_next" or k.startswith("radar_next.") for k in sys.modules):
            env = {
                k: os.environ[k]
                for k in ("PATH", "LANG", "LC_ALL", "TZ", "HOME", "TMPDIR")
                if k in os.environ
            }
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "unittest",
                    "test_neutral.Tests.test_exact_locked_rankers_on_synthetic_archive",
                ],
                cwd=Path(__file__).resolve().parent,
                env=env,
                timeout=60,
                check=True,
            )
            return
        locked = Path(__file__).resolve().parents[3]  # exact lock bytes validated before import
        sample, bm, temporal, Ledger, validator = n.load_locked(locked)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            paths = {}
            receipts = {}
            for day in ("2027-01-01", "2027-01-02"):
                item = "arxiv:synthetic" + day[-1]
                record = {
                    "id": item,
                    "title": "Synthetic lookup",
                    "source": "arXiv cs.AI",
                    "category": "research",
                    "url": "https://example.invalid",
                    "fetched": day + "T01:00:00Z",
                    "published": None,
                    "raw_summary": "This synthetic observation is related to lookup.",
                }
                manifest = {
                    "version": 1,
                    "started_at": day + "T00:00:00Z",
                    "finished_at": day + "T02:00:00Z",
                    "status": "degraded",
                    "item_count": 1,
                    "item_ids": [item],
                    "collectors": [
                        {
                            "collector": "arxiv",
                            "status": "degraded",
                            "written": 1,
                            "sources": [],
                        }
                    ],
                }
                path = root / (day + "-source.zip")
                mb = raw(manifest)
                with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
                    z.writestr("collection.json", mb)
                    z.writestr(f"raw/research/{day}/record.json", raw(record))
                blob = path.read_bytes()
                digest = n.sha(blob)
                receipts[day] = {
                    "archive_sha256": digest,
                    "manifest_sha256": n.sha(mb),
                    "snapshot_id": "snapshot:" + digest,
                    "completed_at": day + "T02:00:00Z",
                    "observation_count": 1,
                    "status": "degraded",
                }
                if day in D:
                    receipts[day].update(
                        server_run_started_at=day + "T00:00:00Z",
                        collection_health=n.manifest_health_projection(manifest, n.sha(mb)),
                    )
                paths[day] = path
            with tempfile.TemporaryDirectory(dir=root) as staging:
                staged = n.stage_archives(receipts, paths, staging, validator)
                config = json.loads(sample.CONFIG.read_text())
                records, coverage = n.verified_records(sample, config, receipts, staged)
                expected = n.expected_roster(sample, config, D[0], receipts, records, coverage, set())
                roster_path = root / "frozen-roster.json"
                payload = raw(expected)
                roster_path.write_bytes(payload)
                roster_plan = {
                    "days": {
                        D[0]: {
                            "roster": {
                                "payload_sha256": n.sha(payload),
                                "blob_sha1": n.blob_sha(payload),
                            }
                        }
                    }
                }
                frozen = n.regenerate_prior(
                    sample,
                    config,
                    roster_plan,
                    D[:2],
                    receipts,
                    records,
                    coverage,
                    n.pin_prior_rosters(roster_plan, D[:2], {D[0]: roster_path}),
                )
                self.assertEqual(frozen, {r["item_id"] for r in expected["roster"]})
                self.assertGreater(expected["shortfall"], 0)
                with n.import_verified(Ledger, receipts, staged) as ledger:
                    queries = [
                        {
                            "query_id": "q",
                            "date": "2027-01-02",
                            "query": "synthetic lookup",
                            "as_of": "2027-01-01T02:00:00.000000+00:00",
                        }
                    ]
                    for arm in ("baseline", "candidate"):
                        out = n.predict(ledger, bm, temporal, queries, arm)[0]
                        self.assertIsNone(out["failure"])
                        self.assertEqual(out["eligible_document_count"], 1)
                        self.assertEqual(len(out["ranked"]), 1)
                        self.assertTrue(all(r["observed_at"][:10] == "2027-01-01" for r in out["ranked"]))
                        self.assertNotIn("synthetic lookup", json.dumps(out))


if __name__ == "__main__":
    unittest.main()
