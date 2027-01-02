"""Explicit offline, metadata-only shadow receipt; no delivery or inference."""
from __future__ import annotations

import argparse
import binascii
from collections import Counter
from datetime import datetime, timezone
import io
import json
import math
import os
from pathlib import Path
import re
import secrets
import stat
import struct
import zipfile
import zlib

from .ledger import MAX_MEMBERS, MAX_UNCOMPRESSED, Ledger, canonical, sha

REPO = "amaljithkuttamath/ai-radar"
WORKFLOW = ".github/workflows/collect-corpus.yml"
SCHEMA = "radar-next-receipt-sidecar-v1"
HEX = re.compile(r"[0-9a-f]{64}")
HEAD = re.compile(r"[0-9a-f]{40}")
RUN = re.compile(r"[1-9][0-9]{0,19}")
STAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|\+00:00)")
RAW = re.compile(r"raw/(research|releases|hardware)/(\d{4}-\d{2}-\d{2})/[^/\\\x00-\x1f]+\.json")
DIR = re.compile(r"raw/(?: (?:research|releases|hardware)/(?:\d{4}-\d{2}-\d{2}/)?)?", re.X)
HEALTH = {"ok", "success", "complete", "degraded", "failed", "disabled", "skipped", "empty",
          "partial", "unavailable", "error", "timeout", "truncated", "unknown"}
RECEIPT_KEYS = {"receipt_version", "provenance", "repository", "head_repository", "workflow",
                "branch", "run_id", "run_attempt", "artifact_id", "artifact_name", "head_sha",
                "run_started_at", "run_completed_at", "conclusion", "archive_sha256",
                "manifest_sha256"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def date(value):
    require(isinstance(value, str) and STAMP.fullmatch(value), "invalid UTC timestamp")
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def iso(value):
    return value.isoformat(timespec="microseconds")


def pair_object(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, "duplicate decoded JSON key")
        result[k] = v
    return result


def parse(data):
    def bad(_):
        raise ValueError("nonfinite JSON")
    def finite(value):
        number = float(value)
        require(math.isfinite(number), "nonfinite JSON")
        return number
    return json.loads(data.decode("utf-8"), object_pairs_hook=pair_object,
                      parse_constant=bad, parse_float=finite)


def bounded_read(path, cap):
    # Read once and bind the exact bytes used below; no second archive open.
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as file:
        require(stat.S_ISREG(os.fstat(file.fileno()).st_mode), "input must be regular file")
        data = file.read(cap + 1)
    require(len(data) <= cap, "input byte budget exceeded")
    return data


def zip_envelope(blob):
    """Strict single-disk classic ZIP with no comments or trailing bytes.

    Parse the fixed EOCD exactly at the end and enumerate central records
    independently. Python's ZipFile accepts certain inconsistent EOCD fields.
    """
    require(len(blob) >= 22, "missing ZIP end record")
    end = len(blob)-22
    sig, disk, cd_disk, per_disk, total, size, offset, comment = struct.unpack_from("<4s4H2IH", blob, end)
    require(sig == b"PK\x05\x06" and comment == 0, "ZIP end/comment mismatch")
    require(disk == cd_disk == 0 and per_disk == total and 0 < total <= MAX_MEMBERS
            and total != 0xffff and size != 0xffffffff and offset != 0xffffffff,
            "multi-disk, ZIP64, or inconsistent central count")
    require(offset < end and size == end-offset, "central directory envelope mismatch")
    pos = offset
    entries = []
    for _ in range(total):
        require(pos+46 <= end and blob[pos:pos+4] == b"PK\x01\x02",
                "invalid central directory record")
        name_len, extra_len, comment_len, member_disk = struct.unpack_from("<4H", blob, pos+28)
        local_offset = struct.unpack_from("<I", blob, pos+42)[0]
        flags = struct.unpack_from("<H", blob, pos+8)[0]
        stop = pos+46+name_len+extra_len+comment_len
        require(name_len > 0 and stop <= end and extra_len == comment_len == member_disk == 0
                and local_offset < offset, "unsupported central directory member")
        name = blob[pos+46:pos+46+name_len].decode("utf-8" if flags & 0x800 else "cp437")
        entries.append((name, local_offset))
        pos = stop
    require(pos == end and len(set(entries)) == len(entries),
            "central count, size or duplicate member mismatch")
    return offset, entries



def strict_member(blob, info, next_offset, aggregate_actual):
    """Check the exact local record and bounded actual expansion, not ZipExtFile prefix."""
    offset = info.header_offset
    require(0 <= offset <= next_offset <= len(blob) and offset + 30 <= next_offset,
            "invalid ZIP local bounds")
    header = struct.unpack_from("<4s5H3I2H", blob, offset)
    signature, version, flags, method, _, _, crc, compressed, expanded, name_len, extra_len = header
    require(signature == b"PK\x03\x04" and version == info.extract_version <= 20
            and flags == info.flag_bits and flags & ~0x808 == 0
            and method == info.compress_type and method in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}
            and extra_len == 0 and not info.extra, "unsupported ZIP local header")
    begin = offset + 30
    data_start = begin + name_len
    data_end = data_start + info.compress_size
    require(data_start <= data_end <= next_offset, "invalid ZIP data bounds")
    name = blob[begin:data_start].decode("utf-8" if flags & 0x800 else "cp437")
    require(name == info.orig_filename, "ZIP local name mismatch")
    expected = (info.CRC, info.compress_size, info.file_size)
    if flags & 8:
        # Explicit signed, 32-bit descriptor; no ZIP64, ambiguous or padded descriptors.
        require((crc, compressed, expanded) == (0, 0, 0) and data_end + 16 == next_offset
                and blob[data_end:data_end+4] == b"PK\x07\x08"
                and struct.unpack_from("<3I", blob, data_end+4) == expected,
                "ZIP descriptor mismatch")
    else:
        require(data_end == next_offset and (crc, compressed, expanded) == expected,
                "ZIP local/central size or CRC mismatch")
    budget = min(info.file_size, MAX_UNCOMPRESSED - aggregate_actual)
    require(budget >= 0, "ZIP expansion budget exceeded")
    if method == zipfile.ZIP_STORED:
        require(info.compress_size == info.file_size <= budget, "stored ZIP size mismatch")
        payload = blob[data_start:data_end]
    else:
        decoder = zlib.decompressobj(-zlib.MAX_WBITS)
        pieces = []
        count = 0
        for pos in range(data_start, data_end, 65536):
            chunk = blob[pos:min(pos+65536, data_end)]
            require(not decoder.eof, "ZIP data after DEFLATE EOF")
            try:
                piece = decoder.decompress(chunk, budget-count+1)
            except zlib.error as exc:
                raise ValueError("invalid DEFLATE stream") from exc
            count += len(piece)
            require(count <= budget and not decoder.unconsumed_tail and not decoder.unused_data,
                    "ZIP actual expansion exceeds declared size or trailing stream data")
            pieces.append(piece)
        require(decoder.eof and not decoder.unconsumed_tail and not decoder.unused_data,
                "incomplete or trailing DEFLATE stream")
        payload = b"".join(pieces)
    require(len(payload) == info.file_size and binascii.crc32(payload) & 0xffffffff == info.CRC,
            "ZIP actual size or CRC mismatch")
    return payload



def health_counts(manifest):
    collectors = manifest.get("collectors")
    require(isinstance(collectors, list) and collectors, "missing collector health")
    c_count, s_count = Counter(), Counter()
    names, source_names = set(), set()
    def status(value):
        require(isinstance(value, str) and value in HEALTH, "unknown health status")
        return value
    for collector in collectors:
        require(isinstance(collector, dict), "invalid collector health")
        name = collector.get("collector")
        require(isinstance(name, str) and name and name not in names, "ambiguous collector health")
        names.add(name)
        c_count[status(collector.get("status"))] += 1
        sources = collector.get("sources", [])
        require(isinstance(sources, list), "invalid source health")
        for source in sources:
            require(isinstance(source, dict), "invalid source health")
            label = source.get("source")
            require(isinstance(label, str) and label and (name, label) not in source_names,
                    "ambiguous source health")
            source_names.add((name, label))
            s_count[status(source.get("status"))] += 1
    return dict(c_count), dict(s_count)


def build_receipt(archive_bytes, producer_bytes, *, expected_receipt_sha, expected_run,
                  expected_head, as_of, max_age_seconds=86400):
    """Pure validation of caller-pinned receipt and ZIP; no trust/authentication inferred."""
    require(len(archive_bytes) <= MAX_UNCOMPRESSED and len(producer_bytes) <= 65536,
            "input byte budget exceeded")
    require(isinstance(expected_receipt_sha, str) and HEX.fullmatch(expected_receipt_sha)
            and sha(producer_bytes) == expected_receipt_sha, "producer receipt hash mismatch")
    p = parse(producer_bytes)
    require(isinstance(p, dict) and set(p) == RECEIPT_KEYS and type(p["receipt_version"]) is int
            and p["receipt_version"] == 1, "invalid producer schema")
    require(p["provenance"] in {"synthetic_fixture", "provided_unverified"}, "invalid provenance")
    require(p["repository"] == p["head_repository"] == REPO and p["workflow"] == WORKFLOW
            and p["branch"] == "main" and p["artifact_name"] == "corpus-raw"
            and p["conclusion"] == "success", "wrong producer identity/status")
    require(isinstance(expected_run, str) and RUN.fullmatch(expected_run)
            and p["run_id"] == expected_run and isinstance(expected_head, str)
            and HEAD.fullmatch(expected_head) and p["head_sha"] == expected_head,
            "wrong pinned run/head")
    require(type(p["run_attempt"]) is int and 1 <= p["run_attempt"] <= 100
            and isinstance(p["artifact_id"], str) and RUN.fullmatch(p["artifact_id"]),
            "invalid attempt/artifact ID")
    require(isinstance(p["archive_sha256"], str) and HEX.fullmatch(p["archive_sha256"])
            and sha(archive_bytes) == p["archive_sha256"], "archive hash mismatch")
    require(isinstance(p["manifest_sha256"], str) and HEX.fullmatch(p["manifest_sha256"]),
            "invalid manifest hash")
    start, finish, cutoff = date(p["run_started_at"]), date(p["run_completed_at"]), date(as_of)
    require(type(max_age_seconds) is int and 0 < max_age_seconds <= 604800,
            "invalid maximum age")
    require(start <= finish <= cutoff and (cutoff-finish).total_seconds() <= max_age_seconds,
            "stale/future producer")

    result = validate_archive(archive_bytes, archive_sha=p["archive_sha256"],
                              manifest_sha=p["manifest_sha256"], cutoff=cutoff,
                              max_age_seconds=max_age_seconds, run_interval=(start, finish))
    return result | {"producer_receipt_sha256": expected_receipt_sha,
                     "producer_provenance": p["provenance"], "producer_identity_authenticated": False,
                     "producer_binding": "caller_pins_match_supplied_unverified_receipt",
                     "run_id": p["run_id"], "run_attempt": p["run_attempt"], "artifact_id": p["artifact_id"],
                     "head_sha": p["head_sha"], "run_started_at": iso(start), "run_completed_at": iso(finish)}


def validate_archive(archive_bytes, *, archive_sha, manifest_sha, cutoff, max_age_seconds,
                     run_interval=None):
    """Check frozen bytes/manifest. A missing run_interval never establishes producer binding."""
    require(len(archive_bytes) <= MAX_UNCOMPRESSED and HEX.fullmatch(archive_sha)
            and sha(archive_bytes) == archive_sha, "archive hash mismatch")
    require(HEX.fullmatch(manifest_sha), "invalid manifest hash")
    require(type(max_age_seconds) is int and 0 < max_age_seconds <= 604800,
            "invalid maximum age")
    rows, paths, seen_names = [], set(), set()
    publication_missing = publication_null = 0
    central_offset, central_entries = zip_envelope(archive_bytes)
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as z:
        infos = z.infolist()
        require(z.start_dir == central_offset and len(infos) == len(central_entries)
                and [(i.orig_filename, i.header_offset) for i in infos] == central_entries,
                "parsed central directory disagrees with exact envelope")
        require(len(infos) <= MAX_MEMBERS and sum(x.file_size for x in infos) <= MAX_UNCOMPRESSED,
                "ZIP expansion budget exceeded")
        members = sorted(infos, key=lambda item: item.header_offset)
        require(members and members[0].header_offset == 0, "ZIP leading data or empty archive")
        payloads = {}
        actual = 0
        for i, info in enumerate(members):
            n = info.filename
            require(n == info.orig_filename and n not in seen_names, "ambiguous ZIP member")
            seen_names.add(n)
            mode = stat.S_IFMT(info.external_attr >> 16)
            require(info.flag_bits & ~0x808 == 0 and info.compress_type in
                    {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}, "unsupported ZIP entry")
            next_offset = members[i+1].header_offset if i+1 < len(members) else z.start_dir
            payload = strict_member(archive_bytes, info, next_offset, actual)
            actual += len(payload)
            require(actual <= MAX_UNCOMPRESSED, "ZIP actual aggregate expansion exceeds budget")
            if info.is_dir():
                require(DIR.fullmatch(n) and mode in {0, stat.S_IFDIR} and info.file_size == 0,
                        "unsafe ZIP directory")
                continue
            require(mode in {0, stat.S_IFREG} and (n == "collection.json" or RAW.fullmatch(n)),
                    "unsafe ZIP member")
            paths.add(n)
            payloads[n] = payload
        require("collection.json" in paths, "missing manifest")
        manifest_bytes = payloads["collection.json"]
        require(sha(manifest_bytes) == manifest_sha, "manifest hash mismatch")
        m = parse(manifest_bytes)
        require(isinstance(m, dict) and type(m.get("version")) is int and m["version"] == 1,
                "invalid manifest")
        manifest_start, completed = date(m.get("started_at")), date(m.get("finished_at"))
        require(manifest_start <= completed <= cutoff
                and (cutoff-completed).total_seconds() <= max_age_seconds, "stale/wrong manifest time")
        if run_interval is not None:
            require(run_interval[0] <= manifest_start <= completed <= run_interval[1],
                    "manifest outside producer interval")
        require(m.get("status") in {"ok", "degraded"}, "collection unsuccessful")
        require(type(m.get("item_count")) is int and 0 <= m["item_count"] <= MAX_MEMBERS,
                "invalid item count")
        ids = m.get("item_ids")
        require(isinstance(ids, list) and all(isinstance(v, str) and v.strip() for v in ids)
                and len(set(ids)) == len(ids) == m["item_count"], "manifest ID ambiguity/count")
        collector_counts, source_counts = health_counts(m)
        if m["status"] == "ok":
            require(set(collector_counts) <= {"ok", "disabled"}
                    and set(source_counts) <= {"ok", "success", "complete", "disabled", "skipped"},
                    "manifest ok contradicts reported lane health")
        for name in sorted(paths - {"collection.json"}):
            raw = payloads[name]
            value = parse(raw)
            require(isinstance(value, dict), "invalid observation record")
            if "published" not in value:
                publication_missing += 1
            elif value["published"] is None:
                publication_null += 1
            else:
                require(isinstance(value["published"], str) and bool(value["published"].strip()),
                        "invalid reported publication type")
            row = Ledger._observation(value, raw)  # no SQLite connection or file writes
            moment = date(value["fetched"])
            require(manifest_start <= moment <= completed, "observation outside collection interval")
            match = RAW.fullmatch(name)
            # The collector groups paths by UTC fetched day.
            require(match.group(2) == moment.date().isoformat()
                    and value.get("category") == match.group(1), "wrong observation path/date/category")
            rows.append(row)
    require(len(rows) == len({r[1] for r in rows}) == m["item_count"]
            and {r[1] for r in rows} == set(ids), "duplicate/missing/unexpected observations")
    # Digest sorted exact record and body hashes without exposing IDs, URLs or bodies.
    member_digest = sha(canonical(sorted((r[1], r[10], r[9]) for r in rows)))
    seen_times = sorted(r[2] for r in rows)
    publication_times = sorted(r[3] for r in rows if r[3])
    result = {"schema": SCHEMA, "as_of": iso(cutoff), "max_age_seconds": max_age_seconds,
              "archive_sha256": archive_sha, "manifest_sha256": manifest_sha,
              "collection_started_at": iso(manifest_start), "collection_finished_at": iso(completed),
              "manifest_status": m["status"], "observation_count": len(rows),
              "membership_digest": member_digest, "membership_integrity": "exact",
              "observed_range": [seen_times[0], seen_times[-1]] if seen_times else None,
              "reported_publication_range": [publication_times[0], publication_times[-1]]
              if publication_times else None,
              "missing_reported_publication_count": publication_missing + publication_null,
              "publication_field_absent_count": publication_missing,
              "publication_field_null_count": publication_null,
              "body_present_count": sum(bool(r[8].strip()) for r in rows),
              "source_class_counts": dict(Counter(r[6] for r in rows)),
              "collector_status_counts": collector_counts, "source_status_counts": source_counts,
              "external_coverage": "unassessed", "semantic_support": "unassessed",
              "publication_eligible": False, "provider_calls": 0}
    return result



def historical_unverified(archive_bytes, *, archive_sha, manifest_sha, as_of, max_age_seconds=86400):
    """Open-development historical integrity only; never a producer-bound sidecar receipt."""
    result = validate_archive(archive_bytes, archive_sha=archive_sha, manifest_sha=manifest_sha,
                              cutoff=date(as_of), max_age_seconds=max_age_seconds)
    return result | {"producer_receipt_sha256": None, "producer_provenance": "provided_unverified",
                     "producer_identity_authenticated": False, "producer_binding": "unavailable",
                     "run_id": None, "run_attempt": None, "artifact_id": None, "head_sha": None,
                     "run_started_at": None, "run_completed_at": None}


def persist_receipt(result, directory=None):
    """No mutable latest pointer; private dedicated local directory, immutable exact bytes."""
    directory = Path(directory) if directory is not None else Path(f"/tmp/radar-next-sidecar-{os.getuid()}")
    require(directory.is_absolute() and directory.parent == Path("/tmp") and directory.name not in {"", ".."},
            "receipt storage must be a direct private /tmp directory")
    try:
        directory.mkdir(mode=0o700)
    except FileExistsError:
        pass
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    tmp = None
    try:
        st = os.fstat(fd)
        require(st.st_uid == os.getuid() and st.st_mode & 0o077 == 0, "unsafe receipt directory")
        content = canonical(result) + b"\n"
        name = sha(content) + ".json"
        def check_existing():
            try:
                existing = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
            except FileNotFoundError:
                return False
            with os.fdopen(existing, "rb") as stream:
                require(stat.S_ISREG(os.fstat(stream.fileno()).st_mode), "not regular receipt")
                require(stream.read(len(content)+1) == content, "existing receipt differs")
            return True
        if not check_existing():
            candidate = ".pending-" + secrets.token_hex(16)
            stage = os.open(candidate, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fd)
            tmp = candidate
            with os.fdopen(stage, "wb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.link(tmp, name, src_dir_fd=fd, dst_dir_fd=fd, follow_symlinks=False)
            except FileExistsError:
                require(check_existing(), "concurrent receipt mismatch")
            os.fsync(fd)
        return str(directory / name)
    finally:
        if tmp is not None:
            os.unlink(tmp, dir_fd=fd)
        os.close(fd)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--enable-offline-shadow", action="store_true")
    parser.add_argument("--archive")
    parser.add_argument("--producer-receipt")
    parser.add_argument("--expected-receipt-sha")
    parser.add_argument("--expected-run")
    parser.add_argument("--expected-head")
    parser.add_argument("--as-of")
    parser.add_argument("--max-age-seconds", type=int, default=86400)
    parser.add_argument("--store", action="store_true")
    args = parser.parse_args(argv)
    if not args.enable_offline_shadow:
        return 0  # kill switch: no input read, no output, no side effects
    try:
        require(all((args.archive, args.producer_receipt, args.expected_receipt_sha,
                     args.expected_run, args.expected_head, args.as_of)), "missing explicit pins")
        receipt = build_receipt(
            bounded_read(args.archive, MAX_UNCOMPRESSED), bounded_read(args.producer_receipt, 65536),
            expected_receipt_sha=args.expected_receipt_sha, expected_run=args.expected_run,
            expected_head=args.expected_head, as_of=args.as_of, max_age_seconds=args.max_age_seconds)
        if args.store:
            persist_receipt(receipt)
        print(canonical(receipt).decode())
        return 0
    except (ValueError, OSError, TypeError, KeyError, OverflowError, RecursionError, zipfile.BadZipFile):
        # Do not echo untrusted source text/paths or claim success on failure.
        parser.exit(2, "shadow receipt validation failed; no fresh receipt\n")


if __name__ == "__main__":
    raise SystemExit(main())
