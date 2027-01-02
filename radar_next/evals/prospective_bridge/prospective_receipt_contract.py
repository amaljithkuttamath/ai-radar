"""Offline metadata-only receipt contract for the immutable prospective Jan2–4 lock.

Does not read source archives, authenticate server evidence, execute sample/rank,
or authorize collection/delivery. Checks explicitly supplied local bytes only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

LOCK_COMMIT = "af309513bf0996dca79a06b02a9fe866e26df251"
LOCK_TREE = "44431c7ed025535acf5c286f6159a41358192480"
DAYS = ("2027-01-02", "2027-01-03", "2027-01-04")
PINS = {
    "radar_next/evals/prospective_protocol.json": "7b7ee06d30126013bf10558789f27860d4c822f9c3b6da30f22b2a0ef3ef3f03",
    "radar_next/evals/prospective_protocol.md": "366b2ba507926c4b65b91c2ed0503781b662e76924307178127aaf9f42bfafbd",
    "radar_next/evals/prospective_sample.py": "f698e4c1ad4e62868abd47e62786e1f51f7f5e5763b5dda74aad4f2078b6ab98",
    "radar_next/tests/test_prospective_sample.py": "6130ab5b1e8c1f19eb7b3110254a6641430807b70aab140cbfbda079cbd5914f",
    "radar_next/evals/open_dev_retrieval_questions.json": "7ced807b25be919de03bdd4bda40fa5d481b897998bfd51a2840b73c486c4ddd",
    "radar_next/evals/retrieval_benchmark.py": "b25c65bbaf0b39deb77d2234e374b6d0ad90a26bd9d67d30c25c65af8e71d1f1",
    "radar_next/evals/temporal_lexical.py": "316d254d08830e2299d681f033ce87558ecfe919bd453dce508ae653b69315d9",
    "radar_next/ledger.py": "432e3fc4e36935f72ed8a441228868bfb97ed1a5ec0669f551b8ee6d7ff7ee49",
    "radar_next/__init__.py": "2bf6248618433d96efc00c27f9a80a73ddff2b0dcf99589b95c9d84790d4497b",
    "pyproject.toml": "733296d1567e6fa7739c3b0dcda898880c2f5c9670f7be5d3f5d7d1f859cc2fd",
    "uv.lock": "f27629b407b15fbde80413c595dec3354ff29b3ab6f2141c5ada86f9c909c854",
}
HEX = re.compile(r"[0-9a-f]{64}")
GIT = re.compile(r"[0-9a-f]{40}")
NUM = re.compile(r"[1-9][0-9]{0,19}")
UTC = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|\+00:00)")
MAX_RECEIPT_BYTES = 2_000_000
GIT_RECEIPT_PATH = re.compile(r"[A-Za-z0-9._/-]+")
# Only static configured source names and the explicit date lane are accepted.
# Unknown or unavailable labels become explicit null; never copy error messages.
SOURCE_LANES = {
    "arxiv": {"cs.LG", "cs.CL", "cs.AI", "cs.RO", "cs.CV"},
    "github_trending": {"llm", "large-language-models", "agents", "rag", "diffusion-models", "machine-learning"},
    "hf_trending": {"models", "datasets"},
    "hackernews": {"front_page"},
    "hf_papers": set(),
    "lab_pages": {"Anthropic News", "Meta AI Blog", "Mistral AI News"},
    "lab_blogs": {
        "OpenAI Blog", "Google DeepMind", "Microsoft Research", "Apple Machine Learning Research",
        "Hugging Face Blog", "AWS Machine Learning Blog", "Google AI Blog", "Amazon Science",
        "Berkeley AI Research", "MIT News AI", "NVIDIA Blog", "AMD Investor News", "Google Research",
        "NVIDIA Technical Blog", "TechCrunch AI", "Simon Willison", "Import AI", "Latent Space",
        "MIT Technology Review AI", "IEEE Spectrum AI", "Interconnects", "One Useful Thing",
        "Ahead of AI", "Lil'Log", "Eugene Yan", "AI Alignment Forum", "CSET Georgetown",
    },
}
COLLECTOR_STATUSES = {"ok", "degraded", "failed", "disabled", "unknown"}
SOURCE_STATUSES = {"ok", "failed", "unknown"}


def known_source_lane(collector, lane):
    if lane is None:
        return True
    if not isinstance(lane, str) or collector not in SOURCE_LANES:
        return False
    if collector == "hf_papers":
        try:
            return datetime.strptime(lane, "%Y-%m-%d").date().isoformat() == lane
        except ValueError:
            return False
    return lane in SOURCE_LANES[collector]


def valid_count(value):
    return value is None or (type(value) is int and value >= 0)


def issue_matches(status, issue):
    if status in {"ok", "disabled"}:
        return issue is None
    if status in {"failed", "degraded"}:
        return issue in {"reported_failure_unclassified", "unknown"}
    return issue == "unknown"


def health_aggregate(collectors):
    """Projection-only aggregate: fetched and written counts are not unique coverage."""
    require(isinstance(collectors, list), "missing collector health list")
    collector_statuses, source_statuses = Counter(), Counter()
    known_writes = known_items = null_writes = null_items = missing_source_lists = unknown_lanes = 0
    source_rows = empty_ok_sources = 0
    seen_collectors = set()
    for collector in collectors:
        require(isinstance(collector, dict)
                and set(collector) == {"collector", "status", "issue_class", "written", "sources"},
                "invalid collector health schema")
        name, status = collector["collector"], collector["status"]
        require(name in SOURCE_LANES or name is None, "unrecognized collector lane must be null")
        require(name not in seen_collectors and status in COLLECTOR_STATUSES,
                "duplicate or invalid collector health identity")
        seen_collectors.add(name)
        require(issue_matches(status, collector["issue_class"]) and valid_count(collector["written"]),
                "invalid collector issue/count")
        collector_statuses[status] += 1
        if collector["written"] is None:
            null_writes += 1
        else:
            known_writes += collector["written"]
        sources = collector["sources"]
        if sources is None:
            missing_source_lists += 1
            continue
        require(isinstance(sources, list), "invalid per-source health rows")
        seen_lanes = set()
        for source in sources:
            require(isinstance(source, dict)
                    and set(source) == {"source_lane", "status", "issue_class", "items"},
                    "invalid per-source health schema")
            lane, src_status, items = source["source_lane"], source["status"], source["items"]
            require(known_source_lane(name, lane) and lane not in seen_lanes
                    and src_status in SOURCE_STATUSES, "duplicate or invalid per-source lane/status")
            seen_lanes.add(lane)
            require(issue_matches(src_status, source["issue_class"]) and valid_count(items)
                    and (src_status != "failed" or items is None), "invalid per-source issue/count")
            source_rows += 1
            source_statuses[src_status] += 1
            empty_ok_sources += src_status == "ok" and items == 0
            unknown_lanes += lane is None
            if items is None:
                null_items += 1
            else:
                known_items += items
    return {"collector_rows": len(collectors), "collector_status_counts": dict(collector_statuses),
            "source_rows": source_rows, "source_status_counts": dict(source_statuses),
            "collector_written_known_sum": known_writes, "collector_written_null_rows": null_writes,
            "source_items_known_sum": known_items, "source_items_null_rows": null_items,
            "collectors_with_unavailable_source_lists": missing_source_lists, "unknown_source_lanes": unknown_lanes,
            "ok_sources_with_reported_zero_items": empty_ok_sources}


def verify_health(data):
    health = data["collection_health"]
    require(isinstance(health, dict) and set(health) == {"manifest_sha256", "collectors", "aggregate"},
            "missing or invalid collection health projection")
    require(health["manifest_sha256"] == data["manifest_sha256"], "health projection manifest pin mismatch")
    require(data["service_manifest_sha256"] is None or evidence_digest(data["service_manifest_sha256"]),
            "invalid optional service manifest evidence digest")
    expected = health_aggregate(health["collectors"])
    # JSON booleans compare equal to numbers in Python; compare canonical bytes instead.
    require(json.dumps(health["aggregate"], sort_keys=True, separators=(",", ":")) ==
            json.dumps(expected, sort_keys=True, separators=(",", ":")), "health aggregate mismatch")
    # Mirror pinned legacy collector aggregation only when the supplied statuses are known.
    counts = expected["collector_status_counts"]
    status_checked = bool(expected["collector_rows"]) and not counts.get("unknown") and data["status"] != "complete"
    if status_checked:
        successful = counts.get("ok", 0) + counts.get("degraded", 0)
        overall = "failed" if not successful else (
            "ok" if successful == counts.get("ok", 0) and not counts.get("failed") else "degraded"
        )
        require(data["status"] == overall, "collector/overall declared health status mismatch")
    return {"health_projection_consistency_verified": True, "archive_manifest_checked": False,
            "declared_overall_status_consistency_verified": status_checked,
            "service_manifest_evidence_present": data["service_manifest_sha256"] is not None,
            "service_manifest_evidence_authenticated": False, "external_coverage": "unassessed",
            "aggregate": expected}



def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def valid(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def evidence_digest(value):
    return valid(HEX, value) and value != "0" * 64


def stamp(value):
    require(valid(UTC, value), "invalid UTC service timestamp")
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)  # noqa: FURB162, UP017


def read_regular_bounded(path, max_bytes=MAX_RECEIPT_BYTES):
    """Read stable, bounded regular-file bytes without following any symlink.

    O_NONBLOCK prevents blocking at FIFO open; verify fstat size/type before
    reading, enforce a concurrent-growth bound, retain exact opened bytes.
    """
    require(type(max_bytes) is int and 0 <= max_bytes <= MAX_RECEIPT_BYTES, "invalid file byte limit")
    path = Path(path)
    parts = path.parts
    require(bool(parts) and not (path.is_absolute() and len(parts) == 1), "invalid receipt path")
    start, names = (path.anchor, parts[1:]) if path.is_absolute() else (".", parts)
    flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
    directory = os.open(start, flags | os.O_DIRECTORY)
    try:
        for name in names[:-1]:
            child = os.open(name, flags | os.O_DIRECTORY, dir_fd=directory)
            os.close(directory)
            directory = child
        def identity(st):
            return (st.st_dev, st.st_ino, st.st_mode, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
        declared = os.stat(names[-1], dir_fd=directory, follow_symlinks=False)
        require(stat.S_ISREG(declared.st_mode), "receipt/locked path is not regular file")
        require(0 <= declared.st_size <= max_bytes, "receipt/locked file byte limit")
        fd = os.open(names[-1], flags, dir_fd=directory)
        try:
            before = os.fstat(fd)
            require(stat.S_ISREG(before.st_mode), "receipt/locked path is not regular file")
            require(0 <= before.st_size <= max_bytes, "receipt/locked file byte limit")
            require(identity(declared) == identity(before), "receipt/locked path changed before reading")
            data = bytearray()
            while True:
                chunk = os.read(fd, min(65_536, max_bytes + 1 - len(data)))
                if not chunk:
                    break
                data.extend(chunk)
                require(len(data) <= max_bytes, "receipt/locked file grew beyond byte limit")
            after = os.fstat(fd)
            require(identity(before) == identity(after) and len(data) == before.st_size,
                    "receipt/locked file changed while reading")
            return bytes(data)
        finally:
            os.close(fd)
    finally:
        os.close(directory)


def strict_json(raw):
    require(isinstance(raw, bytes) and len(raw) <= MAX_RECEIPT_BYTES, "receipt byte limit")
    def object_pairs(pairs):
        out = {}
        for key, value in pairs:
            require(key not in out, "duplicate receipt key")
            out[key] = value
        return out
    def reject_constant(_value):
        raise ValueError("non-finite JSON constant")
    return json.loads(raw, object_pairs_hook=object_pairs, parse_constant=reject_constant)


def pinned_json(raw, expected):
    require(isinstance(raw, bytes) and len(raw) <= MAX_RECEIPT_BYTES, "receipt byte limit")
    require(valid(HEX, expected) and sha(raw) == expected, "receipt bytes SHA mismatch")
    return strict_json(raw)


def verify_files(root):
    root = Path(root)
    for relative, expected in PINS.items():
        path = root / relative
        try:
            blob = read_regular_bounded(path)
        except OSError as exc:
            raise ValueError("missing or unreadable locked path: " + relative) from exc
        require(sha(blob) == expected, "locked file SHA mismatch: " + relative)
    return dict(PINS)


def verify_lock(raw, expected_sha):
    data = pinned_json(raw, expected_sha)
    require(isinstance(data, dict) and set(data) == {"commit", "tree", "server_observed_at", "service_receipt_sha256"}, "wrong lock receipt schema")
    require(data["commit"] == LOCK_COMMIT and data["tree"] == LOCK_TREE, "wrong immutable lock")
    require(evidence_digest(data["service_receipt_sha256"]), "missing/nonzero lock service evidence digest required")
    # Timestamp is supplied by caller; this helper does not acquire server evidence.
    return stamp(data["server_observed_at"])


def verify_source_stage(raw, expected_sha, stage_raw, stage_expected_sha, lock_seen, day):
    """Validate declared source receipt, not the fresh archive or authentic origin."""
    data = pinned_json(raw, expected_sha)
    stage = pinned_json(stage_raw, stage_expected_sha)
    required = {"date", "artifact_id", "workflow_run_id", "server_created_at", "authorized_archive_reference",
                "archive_sha256", "manifest_sha256", "snapshot_id", "completed_at", "observation_count", "status",
                "server_run_started_at", "artifact_service_receipt_sha256", "run_service_receipt_sha256",
                "service_manifest_sha256", "collection_health"}
    require(isinstance(data, dict) and required == set(data), "missing or unrecognized source fields")
    require(day in DAYS and data["date"] == day, "wrong frozen date")
    require(valid(NUM, str(data["artifact_id"])) and not isinstance(data["artifact_id"], bool)
            and valid(NUM, str(data["workflow_run_id"])) and not isinstance(data["workflow_run_id"], bool), "invalid declared artifact/run ID")
    require(valid(HEX, data["archive_sha256"]) and valid(HEX, data["manifest_sha256"])
            and data["snapshot_id"] == "snapshot:" + data["archive_sha256"], "wrong source hashes/identity")
    require(isinstance(data["authorized_archive_reference"], str) and bool(data["authorized_archive_reference"].strip()), "missing archive reference")
    require(type(data["observation_count"]) is int and data["observation_count"] >= 0
            and data["status"] in {"ok", "degraded", "failed", "complete"}, "invalid collection count/status")
    require(evidence_digest(data["artifact_service_receipt_sha256"])
            and evidence_digest(data["run_service_receipt_sha256"]), "missing/nonzero artifact or run evidence digest required")
    started, completed, created = (stamp(data["server_run_started_at"]), stamp(data["completed_at"]),
                                   stamp(data["server_created_at"]))
    require(completed.date().isoformat() == day and lock_seen < started <= completed <= created,
            "declared lock/run/capture/upload ordering invalid")
    health = verify_health(data)
    # stage commit metadata separate from source contents, and checksum-bound.
    require(isinstance(stage, dict) and set(stage) == {"stage", "date", "commit", "tree", "server_observed_at", "payload_sha256", "service_receipt_sha256"}, "wrong stage schema")
    require(stage["stage"] == "source_receipt" and stage["date"] == day and stage["payload_sha256"] == expected_sha, "source stage payload mismatch")
    require(valid(GIT, stage["commit"]) and valid(GIT, stage["tree"])
            and stage["commit"] not in {LOCK_COMMIT, "0" * 40}
            and stage["tree"] != "0" * 40 and evidence_digest(stage["service_receipt_sha256"]),
            "invalid/distinct stage receipt identity")
    require(created <= stamp(stage["server_observed_at"]), "declared receipt stage precedes artifact")
    return {"date": day, "source_receipt_sha256": expected_sha, "stage_receipt_sha256": stage_expected_sha,
            "archive_sha256": data["archive_sha256"], "manifest_sha256": data["manifest_sha256"],
            "declared_status": data["status"], "declared_observation_count": data["observation_count"],
            "declared_stage_order_valid": True, "declared_lock_before_run_start": True,
            "archive_checked": False, "server_evidence_authenticated": False,
            "offline_git_ancestry_and_receipt_bytes_verified": False, "collection_health": health}


def verify_offline_git(repo, stage_raw, stage_expected_sha, payload_raw, payload_path):
    """Validate local objects and exact stage blob; never authenticate a timestamp."""
    stage = pinned_json(stage_raw, stage_expected_sha)
    require(isinstance(payload_raw, bytes) and len(payload_raw) <= MAX_RECEIPT_BYTES, "receipt byte limit")
    require(isinstance(stage, dict) and valid(GIT, stage.get("commit"))
            and valid(GIT, stage.get("tree")) and stage["commit"] != LOCK_COMMIT,
            "invalid stage identity")
    require(stage.get("stage") == "source_receipt" and stage.get("payload_sha256") == sha(payload_raw),
            "stage payload identity mismatch")
    require(isinstance(payload_path, str) and valid(GIT_RECEIPT_PATH, payload_path), "invalid committed receipt path")
    path = PurePosixPath(payload_path)
    require(not path.is_absolute() and path.as_posix() == payload_path
            and not any(part in {".", "..", ".git"} for part in path.parts), "unsafe committed receipt path")
    env = dict(os.environ)
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
                "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR", "GIT_NAMESPACE"):
        env.pop(key, None)
    env.update({"GIT_NO_REPLACE_OBJECTS": "1", "GIT_NO_LAZY_FETCH": "1",
                "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0", "GIT_ALLOW_PROTOCOL": ""})

    def git(*args):
        command = ["git", "-C", os.fspath(repo), "-c", "protocol.allow=never", "--no-replace-objects", *args]
        try:
            proc = subprocess.run(command, env=env, capture_output=True, check=True, timeout=15)
        except (subprocess.SubprocessError, OSError) as exc:
            raise ValueError("offline Git object/ancestry verification failed") from exc
        return proc.stdout

    def verify_object(oid, kind):
        size = int(git("cat-file", "-s", oid).strip())
        require(0 <= size <= MAX_RECEIPT_BYTES, "offline Git object byte limit")
        body = git("cat-file", kind, oid)
        require(len(body) == size, "offline Git object size mismatch")
        header = f"{kind} {len(body)}\0".encode()
        require(hashlib.sha1(header + body).hexdigest() == oid, "Git object hash mismatch")  # Git SHA-1 object identity, not an authentication claim.
        return body

    for oid, tree in ((LOCK_COMMIT, LOCK_TREE), (stage["commit"], stage["tree"])):
        body = verify_object(oid, "commit")
        require(body.split(b"\n", 1)[0] == b"tree " + tree.encode(), "Git commit tree mismatch")
        verify_object(tree, "tree")
    # Walk actual hashed commit parent headers, not replace refs, local grafts,
    # mutable branch names or caller-supplied ancestry assertions.
    todo, visited = [stage["commit"]], set()
    ancestor_found = False
    while todo:
        oid = todo.pop()
        if oid in visited:
            continue
        require(len(visited) < 1024, "offline ancestry traversal budget exceeded")
        visited.add(oid)
        body = verify_object(oid, "commit")
        parents = [line[7:].decode() for line in body.split(b"\n\n", 1)[0].split(b"\n")
                   if line.startswith(b"parent ")]
        require(all(valid(GIT, parent) for parent in parents), "invalid hashed Git parent identity")
        if LOCK_COMMIT in parents:
            ancestor_found = True
            break
        todo.extend(parents)
    require(ancestor_found, "lock is not ancestor of source stage")
    entry = git("ls-tree", "-z", stage["commit"], "--", payload_path)
    expected_suffix = b"\t" + payload_path.encode() + b"\0"
    require(entry.endswith(expected_suffix) and entry.count(b"\0") == 1, "missing specified committed receipt blob")
    mode, kind, oid = entry[:-len(expected_suffix)].split()
    require(mode in {b"100644", b"100755"} and kind == b"blob", "nonregular committed receipt blob")
    blob = verify_object(oid.decode(), "blob")
    require(blob == payload_raw, "committed receipt bytes mismatch")
    return True


def preflight(root, lock_raw, lock_sha):
    verify_files(root)
    verify_lock(lock_raw, lock_sha)
    return {"stage": "metadata_preflight_only", "protocol_commit": LOCK_COMMIT, "protocol_tree": LOCK_TREE,
            "locked_files_verified": len(PINS), "declared_lock_receipt_sha256": lock_sha,
            "external_service_evidence_authenticated": False, "source_archive_opened": False,
            "prospective_result": "unexecuted", "publication_eligible": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--locked-files", type=Path, required=True)
    parser.add_argument("--lock-receipt", type=Path, required=True)
    parser.add_argument("--lock-receipt-sha", required=True)
    parser.add_argument("--date")
    parser.add_argument("--source-receipt", type=Path)
    parser.add_argument("--source-receipt-sha")
    parser.add_argument("--source-stage", type=Path)
    parser.add_argument("--source-stage-sha")
    parser.add_argument("--offline-git-repo", type=Path)
    parser.add_argument("--committed-source-receipt-path")
    args = parser.parse_args()
    try:
        lock = read_regular_bounded(args.lock_receipt)
        result = preflight(args.locked_files, lock, args.lock_receipt_sha)
        opts = (args.date, args.source_receipt, args.source_receipt_sha, args.source_stage, args.source_stage_sha)
        git_opts = (args.offline_git_repo, args.committed_source_receipt_path)
        if any(opts) or any(git_opts):
            require(all(opts), "incomplete source stage pins")
            require(not any(git_opts) or all(git_opts), "incomplete offline Git verification parameters")
            source_raw, stage_raw = (read_regular_bounded(args.source_receipt),
                                     read_regular_bounded(args.source_stage))
            result["source"] = verify_source_stage(source_raw, args.source_receipt_sha, stage_raw,
                                                    args.source_stage_sha,
                                                    verify_lock(lock, args.lock_receipt_sha), args.date)
            if all(git_opts):
                result["source"]["offline_git_ancestry_and_receipt_bytes_verified"] = verify_offline_git(
                    args.offline_git_repo, stage_raw, args.source_stage_sha, source_raw,
                    args.committed_source_receipt_path,
                )
        print(json.dumps(result, sort_keys=True))
    except (ValueError, TypeError, KeyError, OSError):
        print("Preflight failed; no stage approval or archive access.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
