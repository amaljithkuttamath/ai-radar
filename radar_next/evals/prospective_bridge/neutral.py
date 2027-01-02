"""Offline, pinned prior-roster replay and neutral query-only prediction.

Never reads prospective gold bodies; only checks their immutable Git blob IDs.
No network, provider calls, publication, or change to locked algorithms.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import types
import zipfile
from pathlib import Path, PurePosixPath

RECEIPT_HELPER_SHA = "ee3daa3c4af56bd3bce4d475790113f81ff20b9c9f779c88d38b19288c3aa6b4"


def load_receipt_helper():
    path = Path(__file__).with_name("prospective_receipt_contract.py")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as file:
        if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
            raise ValueError("invalid receipt helper file")
        content = file.read(2_000_001)
    if hashlib.sha256(content).hexdigest() != RECEIPT_HELPER_SHA:
        raise ValueError("receipt helper hash mismatch")
    module = types.ModuleType("prospective_receipt_contract")
    module.__file__ = str(path)
    exec(compile(content, str(path), "exec"), module.__dict__)  # noqa: S102 - exact pinned local helper
    return module


contract = load_receipt_helper()
DAYS, GIT, HEX, LOCK_COMMIT, LOCK_TREE, PINS = (
    contract.DAYS,
    contract.GIT,
    contract.HEX,
    contract.LOCK_COMMIT,
    contract.LOCK_TREE,
    contract.PINS,
)
require, sha, stamp, strict_json, valid, verify_files = (
    contract.require,
    contract.sha,
    contract.stamp,
    contract.strict_json,
    contract.valid,
    contract.verify_files,
)

PROTOCOL_SHA = PINS["radar_next/evals/prospective_protocol.json"]
HISTORY_PINS_SHA = "a36dab34a40b9523505683a53b8cf600dd865a6a430f85ed79d9ee39612500f0"
SIDECAR_SHA = "e58ab1aa042fe46448014a2600be67e04af055efb85a8f7ca109d422f4889098"
MAX_RECEIPT = contract.MAX_RECEIPT_BYTES
MAX_ZIP = 100_000_000
PRIVATE_STAGE_KEYS = {
    "commit",
    "tree",
    "path",
    "blob_sha1",
    "payload_sha256",
    "service_observed_at",
    "service_evidence_sha256",
}
SOURCE_STAGE_KEY = "source_stage_receipt_sha256"
STAGES = ("source", "roster", "query", "gold")
ID = re.compile(r"[A-Za-z0-9_.:-]{1,160}")


def read_regular(path, budget):
    require(".." not in Path(path).parts, "ambiguous local path")
    if budget <= contract.MAX_RECEIPT_BYTES:
        return contract.read_regular_bounded(path, budget)
    # ZIP bytes use same non-following stable descriptor discipline with the
    # independently bounded archive envelope size, not the metadata limit.
    require(budget == MAX_ZIP, "unexpected archive byte limit")
    path = Path(path)
    require(path.name and ".." not in path.parts, "invalid archive path")
    parts = path.parts
    start, names = (path.anchor, parts[1:]) if path.is_absolute() else (".", parts)
    flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
    directory = os.open(start, flags | os.O_DIRECTORY)

    def key(st):
        return (
            st.st_dev,
            st.st_ino,
            st.st_mode,
            st.st_size,
            st.st_mtime_ns,
            st.st_ctime_ns,
        )

    try:
        for name in names[:-1]:
            child = os.open(name, flags | os.O_DIRECTORY, dir_fd=directory)
            os.close(directory)
            directory = child
        declared = os.stat(names[-1], dir_fd=directory, follow_symlinks=False)
        require(
            stat.S_ISREG(declared.st_mode) and 0 < declared.st_size <= budget,
            "archive size/type refused",
        )
        fd = os.open(names[-1], flags, dir_fd=directory)
        try:
            require(key(os.fstat(fd)) == key(declared), "archive changed prior to read")
            data = bytearray()
            while True:
                chunk = os.read(fd, min(65536, budget + 1 - len(data)))
                if not chunk:
                    break
                data.extend(chunk)
                require(len(data) <= budget, "archive grew beyond limit")
            require(
                key(os.fstat(fd)) == key(declared)
                and len(data) == declared.st_size
                and key(os.stat(names[-1], dir_fd=directory, follow_symlinks=False))
                == key(declared),
                "archive changed during read",
            )
            return bytes(data)
        finally:
            os.close(fd)
    finally:
        os.close(directory)


def digest_json(value):
    return sha(
        json.dumps(
            value,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode()
    )


def blob_sha(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def pinned_json(path, pin):
    raw = read_regular(path, MAX_RECEIPT)
    require(valid(HEX, pin) and sha(raw) == pin, "pinned stage payload mismatch")
    return raw, strict_json(raw)


def safe_path(path):
    require(
        isinstance(path, str)
        and len(path) <= 512
        and re.fullmatch(r"[A-Za-z0-9_.\/-]+", path)
        and not PurePosixPath(path).is_absolute()
        and all(p not in ("", ".", "..", ".git") for p in path.split("/")),
        "unsafe stage path",
    )
    return path


class Git:
    """Local hash-checked Git commits/trees; never read gold/roster blob content in prediction."""

    def __init__(self, root):
        self.root = Path(root)

    def raw(self, *args):
        env = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL") if k in os.environ}
        env.update(
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL="/dev/null",
            GIT_TERMINAL_PROMPT="0",
            GIT_NO_REPLACE_OBJECTS="1",
            GIT_NO_LAZY_FETCH="1",
            GIT_OPTIONAL_LOCKS="0",
            GIT_ALLOW_PROTOCOL="",
        )
        return subprocess.run(
            [
                "git",
                "-C",
                str(self.root),
                "--no-optional-locks",
                "-c",
                "protocol.allow=never",
                "--no-replace-objects",
                *args,
            ],
            env=env,
            capture_output=True,
            check=True,
            timeout=15,
        ).stdout

    def run(self, *args):
        return self.raw(*args).decode().strip()

    def object_bytes(self, oid, kind):
        require(
            valid(GIT, oid) and self.run("cat-file", "-t", oid) == kind,
            "invalid local object type",
        )
        size = int(self.run("cat-file", "-s", oid))
        require(0 <= size <= MAX_RECEIPT, "local object size exceeded")
        body = self.raw("cat-file", kind, oid)
        require(
            len(body) == size
            and hashlib.sha1(f"{kind} {size}\0".encode() + body).hexdigest() == oid,
            "local Git object digest mismatch",
        )
        return body

    def commit_binding(self, commit, tree):
        body = self.object_bytes(commit, "commit")
        require(
            body.split(b"\n", 1)[0] == b"tree " + tree.encode(), "commit tree mismatch"
        )
        self.object_bytes(tree, "tree")

    def object_binding(self, stage):
        path = safe_path(stage["path"])
        self.commit_binding(stage["commit"], stage["tree"])
        tree = stage["tree"]
        segments = path.split("/")
        for i, part in enumerate(segments):
            # Read and hash each actual tree; no traversal via grafts/replacements.
            self.object_bytes(tree, "tree")
            entry = self.raw("ls-tree", "-z", tree, "--", part)
            suffix = b"\t" + part.encode() + b"\0"
            require(
                entry.endswith(suffix) and entry.count(b"\0") == 1,
                "stage path missing or ambiguous",
            )
            mode, kind, oid = entry[: -len(suffix)].split()
            tree = oid.decode()
            if i + 1 < len(segments):
                require(mode == b"040000" and kind == b"tree", "non-tree stage path")
            else:
                require(
                    mode in (b"100644", b"100755")
                    and kind == b"blob"
                    and tree == stage["blob_sha1"]
                    and self.run("cat-file", "-t", tree) == "blob",
                    "stage path not exact regular committed blob",
                )

    def ancestor(self, first, second):
        # Walk hashed parent headers; local grafts cannot invent ancestry.
        todo = [second]
        visited = set()
        while todo:
            oid = todo.pop()
            if oid in visited:
                continue
            require(len(visited) < 1024, "local ancestry budget exceeded")
            visited.add(oid)
            body = self.object_bytes(oid, "commit")
            if oid == first:
                return
            parents = [
                line[7:].decode()
                for line in body.split(b"\n\n", 1)[0].split(b"\n")
                if line.startswith(b"parent ")
            ]
            require(all(valid(GIT, p) for p in parents), "malformed Git parent")
            todo.extend(parents)
        raise ValueError("stage ancestry not established")


def check_stage(stage, git, name):
    expected = PRIVATE_STAGE_KEYS | ({SOURCE_STAGE_KEY} if name == "source" else set())
    require(
        isinstance(stage, dict) and set(stage) == expected,
        "invalid stage metadata shape",
    )
    require(
        all(
            valid(GIT, stage[k]) and stage[k] != "0" * 40
            for k in ("commit", "tree", "blob_sha1")
        )
        and contract.evidence_digest(stage["payload_sha256"])
        and contract.evidence_digest(stage["service_evidence_sha256"])
        and (name != "source" or contract.evidence_digest(stage[SOURCE_STAGE_KEY])),
        "invalid stage hash metadata",
    )
    seen = stamp(stage["service_observed_at"])
    git.object_binding(stage)
    return seen


def stage_chain(plan, git, mode, target=None, *, lock_raw, lock_pin):
    require(
        isinstance(plan, dict)
        and set(plan)
        == {
            "schema_version",
            "protocol_commit",
            "protocol_tree",
            "lock_service_observed_at",
            "lock_service_evidence_sha256",
            "days",
        },
        "unexpected stage plan shape",
    )
    require(
        type(plan["schema_version"]) is int
        and plan["schema_version"] == 1
        and plan["protocol_commit"] == LOCK_COMMIT
        and plan["protocol_tree"] == LOCK_TREE,
        "wrong protocol lock",
    )
    lock_seen = contract.verify_lock(lock_raw, lock_pin)
    lock = contract.pinned_json(lock_raw, lock_pin)
    require(
        plan["lock_service_observed_at"] == lock["server_observed_at"]
        and plan["lock_service_evidence_sha256"] == lock["service_receipt_sha256"],
        "stage plan differs from pinned lock receipt",
    )
    git.commit_binding(LOCK_COMMIT, LOCK_TREE)
    days = DAYS if mode == "predict" else tuple(d for d in DAYS if d <= target)
    require(
        bool(days) and (mode != "roster" or target in DAYS), "wrong roster target date"
    )
    require(
        isinstance(plan["days"], dict) and set(plan["days"]) == set(days),
        "missing/unexpected frozen dates",
    )
    previous_commit, previous_time = LOCK_COMMIT, lock_seen
    # Distinct date-stage receipts are separately frozen. Reject reused paths or
    # payload identities (including byte-identical empty placeholders).
    seen_paths, seen_blobs, seen_payloads = set(), set(), set()
    for day in days:
        stage_names = STAGES if mode == "predict" or day != target else ("source",)
        slots = plan["days"][day]
        require(
            isinstance(slots, dict) and set(slots) == set(stage_names),
            "missing/unexpected stage",
        )
        require(
            len({v["path"] for v in slots.values()}) == len(slots)
            and len({v["blob_sha1"] for v in slots.values()}) == len(slots),
            "stage payloads must be separate committed blobs",
        )
        for name in stage_names:
            stage = slots[name]
            seen = check_stage(stage, git, name)
            require(
                stage["path"] not in seen_paths
                and stage["blob_sha1"] not in seen_blobs
                and stage["payload_sha256"] not in seen_payloads,
                "date-stage path or payload identity reused",
            )
            seen_paths.add(stage["path"])
            seen_blobs.add(stage["blob_sha1"])
            seen_payloads.add(stage["payload_sha256"])
            require(previous_time <= seen, "declared stage chronology reversed")
            # Source receipt->roster->labeling must advance immutable commits. Gold
            # and query-only projections may share the same label-sealing commit.
            require(
                stage["commit"] != previous_commit or name == "gold",
                "stage not separately frozen",
            )
            git.ancestor(previous_commit, stage["commit"])
            previous_commit, previous_time = stage["commit"], seen
    return days, lock_seen


def stage_payload(path, stage):
    raw, value = pinned_json(path, stage["payload_sha256"])
    require(
        blob_sha(raw) == stage["blob_sha1"], "local bytes differ from frozen Git blob"
    )
    return value


def source_receipts(plan, today, sources, stages, lock_seen, git):
    require(
        set(sources) == set(stages) == set(today),
        "source receipt/stage date set differs",
    )
    rows = []
    for day in today:
        stage = plan["days"][day]["source"]
        raw = read_regular(sources[day], MAX_RECEIPT)
        stage_raw = read_regular(stages[day], MAX_RECEIPT)
        pin = stage["payload_sha256"]
        stage_pin = stage[SOURCE_STAGE_KEY]
        check = contract.verify_source_stage(
            raw, pin, stage_raw, stage_pin, lock_seen, day
        )
        declared = contract.pinned_json(stage_raw, stage_pin)
        require(
            declared["commit"] == stage["commit"]
            and declared["tree"] == stage["tree"]
            and declared["server_observed_at"] == stage["service_observed_at"]
            and declared["service_receipt_sha256"] == stage["service_evidence_sha256"],
            "source stage plan differs from exact receipt stage",
        )
        # Explicitly compare committed source blob bytes (never roster/gold content).
        require(
            blob_sha(raw) == stage["blob_sha1"]
            and git.object_bytes(stage["blob_sha1"], "blob") == raw,
            "source receipt exact committed bytes differ",
        )
        require(check["source_receipt_sha256"] == pin, "source receipt binding differs")
        receipt = contract.pinned_json(raw, pin)
        require(
            receipt["observation_count"] <= 10_000, "source observation budget exceeded"
        )
        rows.append(receipt)  # full enhanced receipt, unchanged fields
    return rows


def load_locked(root):
    """Verify exact locked files before importing any locked module."""
    origin = Path(root).absolute()
    verify_files(origin)
    # Import only a clean, private copy of individually rehashed lock files;
    # no untracked __init__, stale bytecode, or changed code lookup path.
    global _locked_temp
    _locked_temp = tempfile.TemporaryDirectory(prefix="radar-locked-code-")
    root = Path(_locked_temp.name)
    for name, expected in PINS.items():
        data = read_regular(origin / name, MAX_RECEIPT)
        require(sha(data) == expected, "locked file changed during copy")
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    sys.dont_write_bytecode = True
    require(
        not any(k == "radar_next" or k.startswith("radar_next.") for k in sys.modules),
        "locked module already loaded; use isolated process",
    )
    sys.path.insert(0, str(root))
    from radar_next.evals import prospective_sample as sample
    from radar_next.evals import retrieval_benchmark as bm
    from radar_next.evals import temporal_lexical as temporal
    from radar_next.ledger import Ledger

    for module, relative in (
        (sample, "radar_next/evals/prospective_sample.py"),
        (bm, "radar_next/evals/retrieval_benchmark.py"),
        (temporal, "radar_next/evals/temporal_lexical.py"),
    ):
        require(
            Path(module.__file__).resolve() == root / relative,
            "wrong imported locked source",
        )
    sidecar_path = Path(__file__).with_name("strict_sidecar.py")
    sidecar_bytes = read_regular(sidecar_path, MAX_RECEIPT)
    require(sha(sidecar_bytes) == SIDECAR_SHA, "ZIP validator bytes changed")
    validator = types.ModuleType("radar_next._strict_sidecar")
    validator.__file__ = str(sidecar_path)
    validator.__package__ = "radar_next"
    exec(compile(sidecar_bytes, str(sidecar_path), "exec"), validator.__dict__)  # noqa: S102 - exact pinned local validator
    return sample, bm, temporal, Ledger, validator


def prediction_receipts(sources, today):
    # No gold fixture is parsed during predicting; snapshot-only pins were
    # extracted from the exact open-development fixture at authoring time.
    path = Path(__file__).with_name("historical_snapshot_pins.json")
    _, history = pinned_json(path, HISTORY_PINS_SHA)
    require(
        set(history)
        == {"2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31", "2027-01-01"},
        "historical snapshot set mismatch",
    )
    combined = history | {r["date"]: r for r in sources}
    require(
        set(combined) == set(history) | set(today)
        and len({r["archive_sha256"] for r in combined.values()}) == len(combined),
        "snapshot identities differ",
    )
    return combined


def manifest_health_projection(manifest, manifest_sha):
    """Deterministic sanitized projection of the exact admitted manifest."""
    require(
        isinstance(manifest, dict) and isinstance(manifest.get("collectors"), list),
        "manifest collector health unavailable",
    )

    def status(value, allowed):
        return value if isinstance(value, str) and value in allowed else "unknown"

    def count(value):
        return value if type(value) is int and value >= 0 else None

    def issue(state):
        return (
            None
            if state in {"ok", "disabled"}
            else "reported_failure_unclassified"
            if state in {"failed", "degraded"}
            else "unknown"
        )

    rows = []
    for c in manifest["collectors"]:
        require(isinstance(c, dict), "invalid collector row")
        name = c.get("collector")
        if not isinstance(name, str) or name not in contract.SOURCE_LANES:
            name = None
        state = status(c.get("status"), contract.COLLECTOR_STATUSES)
        raw_sources = c.get("sources")
        sources = None
        if raw_sources is not None:
            require(isinstance(raw_sources, list), "invalid manifest source list")
            sources = []
            for src in raw_sources:
                require(isinstance(src, dict), "invalid source row")
                lane = src.get("source")
                if not contract.known_source_lane(name, lane):
                    lane = None
                ss = status(src.get("status"), contract.SOURCE_STATUSES)
                sources.append(
                    {
                        "source_lane": lane,
                        "status": ss,
                        "issue_class": issue(ss),
                        "items": None if ss == "failed" else count(src.get("items")),
                    }
                )
        rows.append(
            {
                "collector": name,
                "status": state,
                "issue_class": issue(state),
                "written": count(c.get("written")),
                "sources": sources,
            }
        )
    return {
        "manifest_sha256": manifest_sha,
        "collectors": rows,
        "aggregate": contract.health_aggregate(rows),
    }


def verify_manifest_receipt(day, receipt, manifest, manifest_sha):
    require(
        isinstance(manifest, dict)
        and type(manifest.get("version")) is int
        and manifest["version"] == 1,
        "invalid manifest",
    )
    require(
        manifest.get("status") == receipt["status"]
        and type(manifest.get("item_count")) is int
        and manifest["item_count"] == receipt["observation_count"]
        and stamp(manifest["finished_at"]) == stamp(receipt["completed_at"])
        and stamp(manifest["started_at"]) <= stamp(manifest["finished_at"]),
        "manifest receipt mismatch",
    )
    if day in DAYS:
        require(
            stamp(receipt["server_run_started_at"]) <= stamp(manifest["started_at"]),
            "manifest collection started before declared run",
        )
        actual = manifest_health_projection(manifest, manifest_sha)
        require(
            digest_json(actual) == digest_json(receipt["collection_health"]),
            "source health projection differs from actual archive manifest",
        )
    return True


def stage_archives(receipts, archive_paths, temp_dir, validator):
    """Copy only caller-pinned bytes after receipt locks; strict ZIP then immutable local staging."""
    require(set(receipts) == set(archive_paths), "archive date set differs")
    staged = {}
    for day, receipt in sorted(receipts.items()):
        raw = read_regular(archive_paths[day], MAX_ZIP)
        require(sha(raw) == receipt["archive_sha256"], "archive byte pin differs")
        offset, entries = validator.zip_envelope(raw)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            members = sorted(archive.infolist(), key=lambda i: i.header_offset)
            require(
                archive.start_dir == offset
                and [(i.orig_filename, i.header_offset) for i in archive.infolist()]
                == entries,
                "archive central envelope differs",
            )
            require(
                members
                and members[0].header_offset == 0
                and sum(m.file_size for m in members)
                <= min(MAX_ZIP, validator.MAX_UNCOMPRESSED),
                "archive expansion/leading bytes exceeded",
            )
            actual = 0
            manifest = None
            names = set()
            for i, member in enumerate(members):
                require(
                    member.orig_filename == member.filename
                    and member.filename not in names,
                    "ambiguous member",
                )
                names.add(member.filename)
                end = members[i + 1].header_offset if i + 1 < len(members) else offset
                mode = stat.S_IFMT(member.external_attr >> 16)
                payload = validator.strict_member(raw, member, end, actual)
                actual += len(payload)
                require(
                    actual <= min(MAX_ZIP, validator.MAX_UNCOMPRESSED),
                    "actual archive expansion exceeded",
                )
                if member.is_dir():
                    require(
                        validator.DIR.fullmatch(member.filename)
                        and mode in (0, stat.S_IFDIR)
                        and not payload,
                        "unsafe archive directory",
                    )
                    continue
                require(
                    mode in (0, stat.S_IFREG)
                    and (
                        member.filename == "collection.json"
                        or validator.RAW.fullmatch(member.filename)
                    ),
                    "unsafe archive member",
                )
                if member.filename == "collection.json":
                    manifest = payload
                else:
                    # Additional validation before the frozen legacy parser reads it.
                    value = validator.parse(payload)
                    require(isinstance(value, dict), "record not an object")
            require(
                manifest is not None and sha(manifest) == receipt["manifest_sha256"],
                "manifest byte pin differs",
            )
            verify_manifest_receipt(
                day, receipt, validator.parse(manifest), sha(manifest)
            )
        target = Path(temp_dir) / (day + ".zip")
        # private temporary custody, not a new receipt or archive fetch
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o400)
        with os.fdopen(fd, "wb") as file:
            file.write(raw)
        staged[day] = target
    return staged


def verified_records(sample, config, receipts, staged):
    return sample.load_records(receipts, list(staged.values()))


def expected_roster(sample, config, day, receipts, records, coverage, used):
    rs = {d: v for d, v in receipts.items() if d <= day}
    current_records = {d: v for d, v in records.items() if d <= day}
    rows, strata = sample.select_roster(config, day, rs, current_records, used)
    return {
        "status": "source_roster_frozen_before_labeling_and_ranking",
        "date": day,
        "protocol_sha256": PROTOCOL_SHA,
        "source_receipts": rs,
        "source_coverage": {d: v for d, v in coverage.items() if d <= day},
        "previous_used_item_ids": sorted(used),
        "roster": rows,
        "strata": strata,
        "shortfall": sum(s["shortfall"] for s in strata),
    }


def pin_prior_rosters(plan, dates, prior_paths):
    require(set(prior_paths) == set(dates[:-1]), "prior roster date set differs")
    return {
        day: stage_payload(prior_paths[day], plan["days"][day]["roster"])
        for day in dates[:-1]
    }


def regenerate_prior(
    sample, config, plan, dates, receipts, records, coverage, prior_payloads
):
    require(set(prior_payloads) == set(dates[:-1]), "prior roster date set differs")
    used = set()
    for day in dates[:-1]:
        expected = expected_roster(
            sample, config, day, receipts, records, coverage, used
        )
        prior = prior_payloads[day]
        require(
            prior == expected, "prior frozen roster differs from deterministic replay"
        )
        ids = [r["item_id"] for r in expected["roster"]]
        require(
            not used.intersection(ids) and len(ids) == len(set(ids)),
            "repeat selected identity",
        )
        used.update(ids)
    return used


def validate_queries(plan, paths, receipts):
    require(set(paths) == set(DAYS), "query-only date set differs")
    queries = []
    seen = set()
    dates = sorted(receipts)
    for day in DAYS:
        payload = stage_payload(paths[day], plan["days"][day]["query"])
        require(
            isinstance(payload, dict)
            and set(payload) == {"schema_version", "date", "protocol_sha256", "queries"}
            and type(payload["schema_version"]) is int
            and payload["schema_version"] == 1
            and payload["date"] == day
            and payload["protocol_sha256"] == PROTOCOL_SHA,
            "invalid query-only envelope",
        )
        rows = payload["queries"]
        require(
            isinstance(rows, list) and len(rows) <= 12,
            "query count exceeds frozen quota",
        )
        prior = dates[dates.index(day) - 1]
        valid_time = {stamp(receipts[d]["completed_at"]): d for d in (prior, day)}
        previous_cutoff = 0
        for row in rows:
            require(
                isinstance(row, dict)
                and set(row) == {"query_id", "query", "as_of"}
                and valid(ID, row["query_id"])
                and row["query_id"] not in seen,
                "non-query fields or duplicate query ID",
            )
            require(
                isinstance(row["query"], str)
                and 0 < len(row["query"].strip()) <= 4000
                and len(row["query"]) <= 4000,
                "invalid query text",
            )
            when = stamp(row["as_of"])
            require(
                when in valid_time,
                "query cutoff not current/previous frozen completion",
            )
            previous_cutoff += valid_time[when] == prior
            seen.add(row["query_id"])
            queries.append(
                {**row, "as_of": when.isoformat(timespec="microseconds"), "date": day}
            )
        require(previous_cutoff <= 1, "too many prior-cutoff queries")
    return queries


def import_verified(Ledger, receipts, staged):
    ledger = Ledger(":memory:")
    ledger.conn.execute("PRAGMA temp_store=MEMORY")
    try:
        for day, path in sorted(staged.items()):
            r = receipts[day]
            result = ledger.import_archive(path)
            require(
                result["snapshot_id"] == r["snapshot_id"]
                and result["completed_at"]
                == stamp(r["completed_at"]).isoformat(timespec="microseconds")
                and result["observation_count"] == r["observation_count"]
                and result["manifest_status"] == r["status"],
                "archive membership/cutoff/status differs",
            )
        return ledger
    except Exception:
        ledger.close()
        raise


def predict(ledger, bm, temporal, queries, arm):
    require(arm in ("baseline", "candidate"), "invalid fixed arm")
    rows = []
    for q in queries:
        cutoff = q["as_of"]
        record = {
            "query_id": q["query_id"],
            "date": q["date"],
            "as_of": cutoff,
            "ranked": [],
            "failure": None,
        }
        try:
            eligible = bm.corpus_before(ledger, cutoff)
            by_id = {row["id"]: row for row in eligible}
            record["eligible_document_count"] = len(eligible)
            ids = (
                bm.bm25(eligible, q["query"], k=10)
                if arm == "baseline"
                else temporal.temporal_rank(eligible, q["query"], cutoff, k=10)
            )
            require(
                isinstance(ids, list) and len(ids) <= 10 and len(set(ids)) == len(ids),
                "invalid rank shape/duplicate",
            )
            for oid in ids:
                require(
                    oid in by_id and by_id[oid]["observed_at"] <= cutoff,
                    "unknown/future observation",
                )
                memberships = ledger.conn.execute(
                    """SELECT s.id,s.completed_at,s.archive_sha FROM membership m JOIN snapshot s ON m.snapshot_id=s.id
                       WHERE m.observation_id=? AND s.completed_at<=? ORDER BY s.completed_at,s.id""",
                    (oid, cutoff),
                ).fetchall()
                require(bool(memberships), "no eligible membership")
                row = by_id[oid]
                record["ranked"].append(
                    {
                        "observation_id": oid,
                        "observed_at": row["observed_at"],
                        "record_sha256": row["raw_sha"],
                        "body_sha256": row["body_sha"],
                        "eligible_memberships": [
                            {"snapshot_id": s, "completed_at": c, "archive_sha256": a}
                            for s, c, a in memberships
                        ],
                    }
                )
        except Exception:  # noqa: BLE001
            record["failure"] = "ranker_or_integrity_failure"
        rows.append(record)
    return rows


def assignments(values):
    result = {}
    for value in values:
        key, sep, path = value.partition("=")
        require(
            bool(sep) and key not in result and path,
            "invalid duplicate date assignment",
        )
        result[key] = Path(path)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["roster", "predict"])
    p.add_argument("--locked-files", type=Path, required=True)
    p.add_argument("--local-stage-repo", type=Path, required=True)
    p.add_argument("--stage-plan", type=Path, required=True)
    p.add_argument("--stage-plan-sha", required=True)
    p.add_argument("--lock-receipt", type=Path, required=True)
    p.add_argument("--lock-receipt-sha", required=True)
    p.add_argument("--source-stage-receipt", action="append", default=[])
    p.add_argument("--source-receipt", action="append", default=[])
    p.add_argument("--archive", action="append", default=[])
    p.add_argument("--prior-roster", action="append", default=[])
    p.add_argument("--query-only", action="append", default=[])
    p.add_argument("--date")
    p.add_argument("--arm", choices=["baseline", "candidate"])
    a = p.parse_args()
    try:
        _, plan = pinned_json(a.stage_plan, a.stage_plan_sha)
        git = Git(a.local_stage_repo)
        lock_raw = read_regular(a.lock_receipt, MAX_RECEIPT)
        dates, lock_seen = stage_chain(
            plan, git, a.mode, a.date, lock_raw=lock_raw, lock_pin=a.lock_receipt_sha
        )
        sources = source_receipts(
            plan,
            dates,
            assignments(a.source_receipt),
            assignments(a.source_stage_receipt),
            lock_seen,
            git,
        )
        sample, bm, temporal, Ledger, validator = load_locked(a.locked_files)
        config = json.loads(sample.CONFIG.read_text())
        receipts = (
            prediction_receipts(sources, dates)
            if a.mode == "predict"
            else sample.receipt_map(config, sources, dates[-1])
        )
        prior_paths, query_paths = (
            assignments(a.prior_roster),
            assignments(a.query_only),
        )
        if a.mode == "predict":
            require(
                not prior_paths and a.arm and not a.date,
                "prediction must receive only query input, not roster/gold",
            )
            queries = validate_queries(plan, query_paths, receipts)
        else:
            require(
                not query_paths and not a.arm and set(prior_paths) == set(dates[:-1]),
                "wrong roster inputs",
            )
            prior_payloads = pin_prior_rosters(plan, dates, prior_paths)
        with tempfile.TemporaryDirectory(prefix="radar-prospective-") as directory:
            staged = stage_archives(
                receipts, assignments(a.archive), directory, validator
            )
            if a.mode == "roster":
                records, coverage = verified_records(sample, config, receipts, staged)
                used = regenerate_prior(
                    sample,
                    config,
                    plan,
                    dates,
                    receipts,
                    records,
                    coverage,
                    prior_payloads,
                )
                result = expected_roster(
                    sample, config, dates[-1], receipts, records, coverage, used
                )
                # Exact locked stdout schema for eventual external freeze; not actually committed here.
            else:
                with import_verified(Ledger, receipts, staged) as ledger:
                    rows = predict(ledger, bm, temporal, queries, a.arm)
                result = {
                    "mode": "query_only_unscored_predictions",
                    "arm": a.arm,
                    "protocol_commit": LOCK_COMMIT,
                    "protocol_sha256": PROTOCOL_SHA,
                    "stage_plan_sha256": a.stage_plan_sha,
                    "frozen_source_archive_sha256": {
                        d: r["archive_sha256"] for d, r in receipts.items()
                    },
                    "source_receipt_sha256": {
                        d: plan["days"][d]["source"]["payload_sha256"] for d in DAYS
                    },
                    "source_stage_receipt_sha256": {
                        d: plan["days"][d]["source"][SOURCE_STAGE_KEY] for d in DAYS
                    },
                    "collection_health_projection_sha256": {
                        d: digest_json(receipts[d]["collection_health"]) for d in DAYS
                    },
                    "collection_health_projection_matched_actual_manifest": True,
                    "query_sha256": {
                        d: plan["days"][d]["query"]["payload_sha256"] for d in DAYS
                    },
                    "gold_blob_identity_checked_without_content_access": True,
                    "gold_payload_sha256_rechecked": False,
                    "roster_payload_sha256_rechecked": False,
                    "sealed_payload_pins_nonzero_and_date_stage_distinct": True,
                    "sealed_payload_sha256_verification_required_after_prediction_freeze": True,
                    "locked_file_sha256": PINS,
                    "query_counts_by_date": {
                        d: sum(r["date"] == d for r in rows) for d in DAYS
                    },
                    "shortfall_uncertified": len(rows) != 36,
                    "prospective_gate": "unassessed_until_sealed_gold_scoring",
                    "runtime_python": sys.version.split()[0],
                    "local_git_stage_order_checked": True,
                    "external_service_evidence_authenticated": False,
                    "query_count": len(rows),
                    "predictions": rows,
                    "publication_eligible": False,
                }
        if a.mode == "roster":
            print(
                "Deterministic roster candidate only; freeze exact stdout bytes before labeling.",
                file=sys.stderr,
            )
        print(json.dumps(result, indent=2, ensure_ascii=False))
        if a.mode == "predict" and (
            result["shortfall_uncertified"]
            or any(r["failure"] for r in result["predictions"])
        ):
            return 2
        return 0
    except Exception:  # noqa: BLE001
        print(
            "Prospective input/receipt verification failed; no results certified.",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
