import contextlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import prospective_receipt_contract as p


def raw(obj):
    return json.dumps(obj).encode()


def lock():
    return {
        "commit": p.LOCK_COMMIT,
        "tree": p.LOCK_TREE,
        "server_observed_at": "2027-01-02T06:00:00Z",
        "service_receipt_sha256": "1" * 64,
    }


def health():
    collectors = [
        {
            "collector": "hf_trending",
            "status": "degraded",
            "issue_class": "reported_failure_unclassified",
            "written": 0,
            "sources": [
                {"source_lane": "models", "status": "ok", "issue_class": None, "items": 0},
                {"source_lane": "datasets", "status": "failed", "issue_class": "unknown", "items": None},
            ],
        },
        {"collector": "arxiv", "status": "failed", "issue_class": "unknown", "written": 0, "sources": None},
    ]
    return {
        "manifest_sha256": "b" * 64,
        "collectors": collectors,
        "aggregate": p.health_aggregate(collectors),
    }


def source():
    return {
        "date": p.DAYS[0],
        "artifact_id": "1",
        "workflow_run_id": "2",
        "server_run_started_at": "2027-01-02T17:00:00Z",
        "server_created_at": "2027-01-02T18:10:00Z",
        "artifact_service_receipt_sha256": "3" * 64,
        "run_service_receipt_sha256": "4" * 64,
        "authorized_archive_reference": "synthetic local reference",
        "archive_sha256": "a" * 64,
        "manifest_sha256": "b" * 64,
        "snapshot_id": "snapshot:" + "a" * 64,
        "completed_at": "2027-01-02T18:00:00Z",
        "observation_count": 0,
        "status": "degraded",
        "service_manifest_sha256": None,
        "collection_health": health(),
    }


def stage(src, **kwargs):
    return {
        "stage": "source_receipt",
        "date": p.DAYS[0],
        "commit": "c" * 40,
        "tree": "d" * 40,
        "server_observed_at": "2027-01-02T18:11:00Z",
        "payload_sha256": p.sha(raw(src)),
        "service_receipt_sha256": "2" * 64,
    } | kwargs


def checked(src, st=None, lk=None):
    lr = raw(lk or lock())
    sr, tr = raw(src), raw(st or stage(src))
    return p.verify_source_stage(sr, p.sha(sr), tr, p.sha(tr), p.verify_lock(lr, p.sha(lr)), p.DAYS[0])


class TestReceiptContract(unittest.TestCase):
    def test_declared_only(self):
        src = source()
        result = checked(src)
        self.assertTrue(result["declared_lock_before_run_start"])
        self.assertFalse(result["archive_checked"])
        self.assertFalse(result["server_evidence_authenticated"])
        self.assertFalse(result["offline_git_ancestry_and_receipt_bytes_verified"])
        self.assertFalse(result["collection_health"]["archive_manifest_checked"])
        self.assertFalse(result["collection_health"]["service_manifest_evidence_authenticated"])
        self.assertEqual(
            result["collection_health"]["aggregate"]["collectors_with_unavailable_source_lists"], 1
        )
        self.assertEqual(result["collection_health"]["aggregate"]["ok_sources_with_reported_zero_items"], 1)
        self.assertEqual(result["collection_health"]["aggregate"]["source_items_null_rows"], 1)
        self.assertNotIn("synthetic local reference", json.dumps(result))

    def test_pre_run_chronology(self):
        src = source()
        for time in ("2027-01-02T17:00:00Z", "2027-01-02T18:05:00Z"):
            with self.assertRaises(ValueError):
                checked(src, lk=lock() | {"server_observed_at": time})
        for invalid in (
            src | {"server_run_started_at": "2027-01-02T18:01:00Z"},
            src | {"server_created_at": "2027-01-02T17:59:59Z"},
        ):
            with self.assertRaises(ValueError):
                checked(invalid)
        with self.assertRaises(ValueError):
            checked(src, stage(src, server_observed_at="2027-01-02T18:09:59Z"))

    def test_nonzero_evidence_pins_and_stage_identity(self):
        src = source()
        for field in ("artifact_service_receipt_sha256", "run_service_receipt_sha256"):
            with self.assertRaises(ValueError):
                checked(src | {field: "0" * 64})
        with self.assertRaises(ValueError):
            checked(src, lk=lock() | {"service_receipt_sha256": "0" * 64})
        for st in (
            stage(src, commit=p.LOCK_COMMIT, tree=p.LOCK_TREE),
            stage(src, service_receipt_sha256="0" * 64),
            stage(src, payload_sha256="0" * 64),
        ):
            with self.assertRaises(ValueError):
                checked(src, st)
        sr, tr = raw(src), raw(stage(src))
        with self.assertRaises(ValueError):
            p.verify_source_stage(
                sr, p.sha(sr), tr, "0" * 64, p.stamp(lock()["server_observed_at"]), p.DAYS[0]
            )

    def test_health_tamper_and_private_field_rejected(self):
        for mutate in ("aggregate", "manifest", "extra_error", "unknown_source_label", "status"):
            src = source()
            h = src["collection_health"]
            if mutate == "aggregate":
                h["aggregate"]["source_rows"] += 1
            elif mutate == "manifest":
                h["manifest_sha256"] = "a" * 64
            elif mutate == "extra_error":
                h["collectors"][0]["sources"][1]["error"] = "PRIVATE"
            elif mutate == "unknown_source_label":
                h["collectors"][0]["sources"][1]["source_lane"] = "PRIVATE"
            else:
                src["status"] = "ok"
            with self.assertRaises(ValueError):
                checked(src)
        src = source()
        src["collection_health"]["collectors"][0]["sources"][1]["source_lane"] = None
        src["collection_health"]["aggregate"] = p.health_aggregate(src["collection_health"]["collectors"])
        self.assertEqual(checked(src)["collection_health"]["aggregate"]["unknown_source_lanes"], 1)

    def test_offline_git_exact_ancestry_and_committed_payload(self):
        src = source()
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)

            def git(*args):
                return subprocess.check_output(
                    [
                        "git",
                        "-C",
                        d,
                        "-c",
                        "user.name=synthetic",
                        "-c",
                        "user.email=synthetic@example.invalid",
                        "-c",
                        "commit.gpgsign=false",
                        *args,
                    ],
                    stderr=subprocess.DEVNULL,
                )

            git("init", "-q")
            (repo / "lock.txt").write_text("synthetic lock")
            git("add", "lock.txt")
            git("commit", "-qm", "lock")
            lock_commit = git("rev-parse", "HEAD").decode().strip()
            lock_tree = git("rev-parse", "HEAD^{tree}").decode().strip()
            payload = raw(src)
            (repo / "receipt.json").write_bytes(payload)
            git("add", "receipt.json")
            git("commit", "-qm", "source")
            commit = git("rev-parse", "HEAD").decode().strip()
            tree = git("rev-parse", "HEAD^{tree}").decode().strip()
            st = raw(stage(src, commit=commit, tree=tree))
            with patch.multiple(p, LOCK_COMMIT=lock_commit, LOCK_TREE=lock_tree):
                self.assertTrue(p.verify_offline_git(repo, st, p.sha(st), payload, "receipt.json"))
                for path in ("../receipt.json", "missing.json", "lock.txt"):
                    with self.assertRaises(ValueError):
                        p.verify_offline_git(repo, st, p.sha(st), payload, path)
                wrong = raw(stage(src, commit=commit, tree="0" * 40))
                with self.assertRaises(ValueError):
                    p.verify_offline_git(repo, wrong, p.sha(wrong), payload, "receipt.json")
                git("checkout", "-q", "--orphan", "disconnected")
                git("commit", "-qm", "unrelated")
                unrelated = raw(
                    stage(
                        src,
                        commit=git("rev-parse", "HEAD").decode().strip(),
                        tree=git("rev-parse", "HEAD^{tree}").decode().strip(),
                    )
                )
                with self.assertRaises(ValueError):
                    p.verify_offline_git(repo, unrelated, p.sha(unrelated), payload, "receipt.json")

    def test_bounded_nofollow_regular_files(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            regular = root / "regular"
            regular.write_bytes(b"1234")
            self.assertEqual(p.read_regular_bounded(regular, 4), b"1234")
            fifo = root / "fifo"
            os.mkfifo(fifo)
            alias = root / "alias"
            alias.symlink_to(regular)
            directory_alias = root / "directory_alias"
            directory_alias.symlink_to(root, target_is_directory=True)
            big = root / "oversize"
            big.write_bytes(b"12345")
            # Reading special files must never begin, even at open-time races.
            with patch.object(p.os, "read", side_effect=AssertionError("unexpected read")):
                for path in (fifo, alias, directory_alias / "regular", root, big):
                    with self.subTest(path=path.name), self.assertRaises((ValueError, OSError)):
                        p.read_regular_bounded(path, 4)

    def test_cli_rejects_bad_paths_before_output(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            lock_bytes = raw(lock())
            lock_file = root / "lock.json"
            lock_file.write_bytes(lock_bytes)
            locked = root / "pinned_public_file"
            locked.write_bytes(b"pinned")
            src_raw = raw(source())
            stage_raw = raw(stage(source()))
            source_file = root / "source.json"
            source_file.write_bytes(src_raw)
            stage_file = root / "stage.json"
            stage_file.write_bytes(stage_raw)
            fifo = root / "fifo"
            os.mkfifo(fifo)
            alias = root / "alias"
            alias.symlink_to(lock_file)
            big = root / "oversize"
            with big.open("wb") as f:
                f.truncate(p.MAX_RECEIPT_BYTES + 1)
            base = [
                "contract",
                "--locked-files",
                d,
                "--lock-receipt",
                str(lock_file),
                "--lock-receipt-sha",
                p.sha(lock_bytes),
                "--date",
                p.DAYS[0],
                "--source-receipt",
                str(source_file),
                "--source-receipt-sha",
                p.sha(src_raw),
                "--source-stage",
                str(stage_file),
                "--source-stage-sha",
                p.sha(stage_raw),
            ]

            def run_cli(args, expected):
                out, err = io.StringIO(), io.StringIO()
                with (
                    patch.dict(p.PINS, {"pinned_public_file": p.sha(b"pinned")}, clear=True),
                    patch("sys.argv", args),
                    contextlib.redirect_stdout(out),
                    contextlib.redirect_stderr(err),
                ):
                    self.assertEqual(p.main(), expected)
                if expected:
                    self.assertEqual(out.getvalue(), "")
                    self.assertIn("Preflight failed", err.getvalue())
                else:
                    self.assertFalse(json.loads(out.getvalue())["source"]["server_evidence_authenticated"])

            run_cli(base, 0)
            for flag, path in (
                ("--lock-receipt", alias),
                ("--source-receipt", fifo),
                ("--source-stage", big),
            ):
                changed = list(base)
                changed[changed.index(flag) + 1] = str(path)
                run_cli(changed, 2)
            wrong_pin = list(base)
            wrong_pin[wrong_pin.index("--source-receipt-sha") + 1] = "0" * 64
            run_cli(wrong_pin, 2)

    def test_local_file_pin_duplicate_json(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(p.PINS, {"locked": p.sha(b"ok")}, clear=True):
            path = Path(d) / "locked"
            path.write_bytes(b"ok")
            self.assertEqual(p.verify_files(d), p.PINS)
            path.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                p.verify_files(d)
        data = b'{"commit":1,"comm\\u0069t":2}'
        with self.assertRaises(ValueError):
            p.pinned_json(data, p.sha(data))


if __name__ == "__main__":
    unittest.main()
