"""Synthetic-only receipt, archive and rollback tests."""
import binascii
import io
import json
import os
from pathlib import Path
import stat
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import zlib

from radar_next.ledger import canonical, sha
from radar_next.receipt_sidecar import (
    REPO, WORKFLOW, bounded_read, build_receipt, historical_unverified, main, persist_receipt, strict_member,
)

START = "2030-01-02T10:00:00Z"
FINISH = "2030-01-02T10:02:00Z"
ASOF = "2030-01-02T10:03:00Z"
HEAD = "b"*40
ROW = {"id": "arxiv:synthetic", "title": "DO NOT LEAK", "source": "arXiv synthetic",
       "category": "research", "url": "https://example.invalid/private", "fetched": START,
       "published": None, "raw_summary": "PRIVATE SYNTHETIC BODY"}
MANIFEST = {"version": 1, "started_at": START, "finished_at": FINISH, "status": "degraded",
            "item_count": 1, "item_ids": [ROW["id"]], "collectors": [
                {"collector": "synthetic", "status": "degraded",
                 "sources": [{"source": "synthetic unavailable", "status": "failed"}]}]}
NAME = "raw/research/2030-01-02/item.json"


def fixture(*, manifest=None, row=None, extras=(), producer=None, manifest_raw=None, row_raw=None,
            compression=zipfile.ZIP_STORED, descriptor=False):
    manifest = dict(MANIFEST) if manifest is None else manifest
    mb = canonical(manifest) if manifest_raw is None else manifest_raw
    body = canonical(ROW if row is None else row) if row_raw is None else row_raw
    class Nonseekable(io.BytesIO):
        def seek(self, *args):
            raise OSError("nonseekable")
    blob = Nonseekable() if descriptor else io.BytesIO()
    with zipfile.ZipFile(blob, "w", compression=compression) as z:
        z.writestr("collection.json", mb)
        z.writestr(NAME, body)
        for n, value in extras:
            z.writestr(n, value)
    archive = blob.getvalue()
    r = {"receipt_version": 1, "provenance": "synthetic_fixture", "repository": REPO,
         "head_repository": REPO, "workflow": WORKFLOW, "branch": "main", "run_id": "7",
         "run_attempt": 1, "artifact_id": "8", "artifact_name": "corpus-raw", "head_sha": HEAD,
         "run_started_at": START, "run_completed_at": FINISH, "conclusion": "success",
         "archive_sha256": sha(archive), "manifest_sha256": sha(mb)}
    r.update(producer or {})
    return archive, canonical(r)


def validate(data, **kwargs):
    a, p = data
    pins = dict(expected_receipt_sha=sha(p), expected_run="7", expected_head=HEAD, as_of=ASOF)
    pins.update(kwargs)
    return build_receipt(a, p, **pins)


class SidecarTest(unittest.TestCase):
    def test_exact_metadata_and_non_disclosure(self):
        data = fixture()
        x = validate(data)
        self.assertEqual(x, validate(data))
        self.assertEqual(x["observation_count"], 1)
        self.assertEqual(x["manifest_status"], "degraded")
        self.assertEqual(x["source_status_counts"], {"failed": 1})
        self.assertEqual(x["external_coverage"], "unassessed")
        self.assertFalse(x["publication_eligible"])
        self.assertFalse(x["producer_identity_authenticated"])
        self.assertEqual(x["provider_calls"], 0)
        for secret in [ROW["title"], ROW["raw_summary"], ROW["id"], ROW["url"]]:
            self.assertNotIn(secret, json.dumps(x))

    def test_run_and_pin_mismatch(self):
        for kw in ({"expected_run": "8"}, {"expected_head": "a"*40},
                   {"expected_receipt_sha": "0"*64}, {"as_of": START},
                   {"as_of": "2030-01-05T10:00:00Z"}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                validate(fixture(), **kw)

    def test_untrusted_producer_fields(self):
        for kw in ({"branch": "dev"}, {"conclusion": "failed"}, {"head_repository": "bad/repo"},
                   {"workflow": "other.yml"}, {"run_attempt": True}, {"artifact_id": ""}, {"artifact_name": "bad"},
                   {"archive_sha256": "0"*64}, {"manifest_sha256": "0"*64},
                   {"run_started_at": FINISH}, {"provenance": "verified"}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                validate(fixture(producer=kw))

    def test_manifest_membership_and_duplicate_ids(self):
        for kw in ({"item_count": 2}, {"item_ids": ["unrelated"]},
                   {"item_ids": [ROW["id"]]*2, "item_count": 2}, {"status": "failed"},
                   {"finished_at": "2030-01-02T10:03:00Z"}, {"item_count": True}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                validate(fixture(manifest=MANIFEST | kw))
        with self.assertRaises(ValueError):
            validate(fixture(extras=[("raw/research/2030-01-02/duplicate.json", canonical(ROW))]))

    def test_invalid_observation_and_stale(self):
        for kw in ({"fetched": "2030-01-02T10:03:00Z"}, {"fetched": "2030-01-01T15:00:00Z"},
                   {"url": "file:///etc/passwd"}, {"category": "hardware"}, {"raw_summary": [1]}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                validate(fixture(row=ROW | kw))

    def test_duplicate_decoded_keys_and_nan(self):
        for kw in ({"manifest_raw": canonical(MANIFEST)[:-1]+b',"ver\\u0073ion":1}'},
                   {"row_raw": canonical(ROW)[:-1]+b',"i\\u0064":"same"}'},
                   {"row_raw": canonical(ROW)[:-1]+b',"nested":{"x":NaN}}'}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                validate(fixture(**kw))

    def test_unsafe_member(self):
        symlink = zipfile.ZipInfo("raw/research/2030-01-02/symlink.json")
        symlink.create_system = 3
        symlink.external_attr = (stat.S_IFLNK | 0o777) << 16
        for n in ("../collection.json", "/absolute", "raw/../bad.json", "raw/research/2030-01-02/../a.json",
                  "raw/research/2030-01-02/also\\bad.json", "other.json", symlink, "collection.json"):
            with self.subTest(n=n), self.assertRaises(ValueError):
                validate(fixture(extras=[(n, b"bad")]))

    def test_store_idempotent_corrupt_conflict_and_rollback(self):
        x = validate(fixture())
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(persist_receipt(x, tmp))
            self.assertEqual(path.name, sha(canonical(x)+b"\n") + ".json")
            original_stat = path.stat()
            self.assertEqual(str(path), persist_receipt(x, tmp))
            self.assertEqual(path.stat().st_mtime_ns, original_stat.st_mtime_ns)
            later = Path(persist_receipt(x | {"as_of": "other"}, tmp))
            self.assertNotEqual(path, later)
            self.assertEqual(path.read_bytes(), canonical(x)+b"\n")
            later.unlink()  # rollback means keep previous pinned immutable digest, not overwrite
            self.assertTrue(path.exists())
            path.write_bytes(b"corrupt")
            with self.assertRaises(ValueError):
                persist_receipt(x, tmp)
            self.assertEqual(path.read_bytes(), b"corrupt")

    def test_store_rejects_symlink(self):
        x = validate(fixture())
        with tempfile.TemporaryDirectory() as tmp:
            name = Path(tmp)/ (sha(canonical(x)+b"\n")+".json")
            target = Path(tmp)/"target"
            target.write_text("unchanged")
            name.symlink_to(target)
            with self.assertRaises(OSError):
                persist_receipt(x, tmp)
            self.assertEqual(target.read_text(), "unchanged")
            directory = Path(tmp)/"link"
            directory.symlink_to(tmp, target_is_directory=True)
            with self.assertRaises((OSError, ValueError)):
                persist_receipt(x, directory)

    def test_default_off_and_enabled_requires_pins(self):
        self.assertEqual(main(["--archive", "/definitely-not-readable", "--store"]), 0)
        with self.assertRaises(SystemExit) as e:
            main(["--enable-offline-shadow"])
        self.assertEqual(e.exception.code, 2)

    def test_archive_hash_tamper(self):
        a, p = fixture()
        with self.assertRaises(ValueError):
            validate((a+b"changed",p))

    def test_expansion_member_and_byte_caps(self):
        with patch("radar_next.receipt_sidecar.MAX_MEMBERS", 1):
            with self.assertRaises(ValueError):
                validate(fixture())
        a, p = fixture()
        with patch("radar_next.receipt_sidecar.MAX_UNCOMPRESSED", 32):
            with self.assertRaises(ValueError):
                validate((a,p))

    def test_historical_unverified_is_not_producer_bound(self):
        archive, producer = fixture()
        mb = json.loads(producer)["manifest_sha256"]
        x = historical_unverified(archive, archive_sha=sha(archive), manifest_sha=mb, as_of=ASOF)
        self.assertEqual(x["membership_integrity"], "exact")
        self.assertEqual(x["producer_binding"], "unavailable")
        self.assertIsNone(x["run_id"])
        self.assertIsNone(x["head_sha"])
        self.assertFalse(x["publication_eligible"])

    def test_valid_deflate_and_signed_descriptor(self):
        for descriptor in (False, True):
            with self.subTest(descriptor=descriptor):
                self.assertEqual(validate(fixture(compression=zipfile.ZIP_DEFLATED,
                                                  descriptor=descriptor))["observation_count"], 1)

    def test_forged_deflate_prefix_size_crc(self):
        prefix = canonical(ROW)
        a, p = fixture(row_raw=prefix + b" "*1_000_000, compression=zipfile.ZIP_DEFLATED)
        forged = bytearray(a)
        with zipfile.ZipFile(io.BytesIO(a)) as z:
            info = z.getinfo(NAME)
            crc = binascii.crc32(prefix) & 0xffffffff
            struct.pack_into("<I", forged, info.header_offset+14, crc)
            struct.pack_into("<I", forged, info.header_offset+22, len(prefix))
            pos = z.start_dir
            for _ in z.infolist():
                name_len, extra_len, comment_len = struct.unpack_from("<3H", forged, pos+28)
                if forged[pos+46:pos+46+name_len] == NAME.encode():
                    struct.pack_into("<I", forged, pos+16, crc)
                    struct.pack_into("<I", forged, pos+24, len(prefix))
                    break
                pos += 46+name_len+extra_len+comment_len
        # Show stdlib prefix extraction would accept the forged size/CRC.
        with zipfile.ZipFile(io.BytesIO(forged)) as z:
            self.assertEqual(z.read(NAME), prefix)
        producer = json.loads(p)
        producer["archive_sha256"] = sha(forged)
        with self.assertRaisesRegex(ValueError, "actual expansion"):
            validate((bytes(forged), canonical(producer)))

    def test_deflate_eof_crc_and_unused_stream(self):
        payload = b"valid payload"
        enc = zlib.compressobj(wbits=-zlib.MAX_WBITS)
        complete = enc.compress(payload) + enc.flush()
        def record(data, crc):
            i = zipfile.ZipInfo(NAME)
            i.compress_type = zipfile.ZIP_DEFLATED
            i.compress_size = len(data)
            i.file_size = len(payload)
            i.CRC = crc
            i.header_offset = 0
            local = struct.pack("<4s5H3I2H", b"PK\x03\x04", i.extract_version, 0,
                                i.compress_type, 0, 0, i.CRC, i.compress_size, i.file_size,
                                len(NAME.encode()), 0) + NAME.encode() + data
            return local, i
        crc = binascii.crc32(payload) & 0xffffffff
        for data, check in ((complete[:-1], crc), (complete+b"trailing", crc), (complete, crc^1)):
            blob, info = record(data, check)
            with self.subTest(check=check, length=len(data)), self.assertRaises(ValueError):
                strict_member(blob, info, len(blob), 0)
        blob, info = record(complete, crc)
        self.assertEqual(strict_member(blob, info, len(blob), 0), payload)

    def test_publication_field_null_absent_invalid_types(self):
        absent = dict(ROW)
        del absent["published"]
        x = validate(fixture(row=absent))
        self.assertEqual((x["publication_field_absent_count"], x["publication_field_null_count"]), (1, 0))
        x = validate(fixture())
        self.assertEqual((x["publication_field_absent_count"], x["publication_field_null_count"]), (0, 1))
        for value in (False, True, 0, 1, [], {}, "", "   "):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate(fixture(row=ROW | {"published": value}))

    def test_manifest_ok_failed_lane_rejected(self):
        for collector_status in ("ok", "degraded"):
            manifest = MANIFEST | {"status": "ok", "collectors": [
                {"collector": "synthetic", "status": collector_status,
                 "sources": [{"source": "lane", "status": "failed"}]}]}
            with self.subTest(collector=collector_status), self.assertRaises(ValueError):
                validate(fixture(manifest=manifest))

    def test_fifo_symlink_input_rejected_without_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            fifo = Path(tmp)/"fifo"
            os.mkfifo(fifo)
            with self.assertRaises(ValueError):
                bounded_read(fifo, 64)
            target = Path(tmp)/"target"
            target.write_bytes(b"data")
            link = Path(tmp)/"link"
            link.symlink_to(target)
            with self.assertRaises(OSError):
                bounded_read(link, 64)
            self.assertEqual(bounded_read(target, 64), b"data")

    def test_forged_eocd_count_comment_trailing_and_disk_rejected(self):
        a, p = fixture()
        base_producer = json.loads(p)
        eocd = len(a)-22
        self.assertEqual(a[eocd:eocd+4], b"PK\x05\x06")
        variants = []
        for offset, fmt, value in ((8, "<H", 0), (10, "<H", 0), (8, "<H", 1),
                                   (20, "<H", 100), (4, "<H", 1), (6, "<H", 1),
                                   (10, "<H", 0xffff), (12, "<I", 0xffffffff),
                                   (16, "<I", 0xffffffff)):
            forged = bytearray(a)
            struct.pack_into(fmt, forged, eocd+offset, value)
            variants.append(bytes(forged))
        forged = bytearray(a)
        struct.pack_into("<2H", forged, eocd+8, 0, 0)
        # Stdlib trusts neither count: confirms the specific spoof accepted by prior implementation.
        with zipfile.ZipFile(io.BytesIO(forged)) as z:
            self.assertEqual(len(z.infolist()), 2)
        variants.append(bytes(forged))
        variants.append(a+b"junk")
        # Even correctly declared comments are unsupported by this strict envelope.
        forged = bytearray(a)
        struct.pack_into("<H", forged, eocd+20, 4)
        variants.append(bytes(forged)+b"junk")
        # Central-directory padding with adjusted directory length.
        forged = bytearray(a[:eocd]+b"padding"+a[eocd:])
        size = struct.unpack_from("<I", a, eocd+12)[0]
        struct.pack_into("<I", forged, eocd+7+12, size+7)
        variants.append(bytes(forged))
        for i, blob in enumerate(variants):
            producer = base_producer | {"archive_sha256": sha(blob)}
            with self.subTest(i=i), self.assertRaises(ValueError):
                validate((blob, canonical(producer)))

    def test_directory_entries_allowed(self):
        self.assertEqual(validate(fixture(extras=[("raw/", b""), ("raw/research/", b""),
                                                   ("raw/research/2030-01-02/", b"")]))["observation_count"],1)


if __name__ == "__main__":
    unittest.main()
