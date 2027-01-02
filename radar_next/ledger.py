"""Immutable-by-API, content-addressed observations and snapshot membership.

The SQLite ledger is an experiment boundary, not an authentication boundary.
All imported content is untrusted source evidence; no imported strings execute.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

MAX_MEMBERS = 10_000
MAX_UNCOMPRESSED = 100_000_000


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def utc(value: str) -> str:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("timestamp must include timezone")
    return dt.astimezone(timezone.utc).isoformat(timespec="microseconds")


def require_url(value: str) -> str:
    if not isinstance(value, str) or any(c.isspace() or ord(c) < 32 for c in value):
        raise ValueError("invalid URL")
    url = urlsplit(value)
    if url.scheme not in {"https", "http"} or not url.hostname or url.username or url.password:
        raise ValueError("only public HTTP(S) citation syntax is permitted")
    return value


def source_class(source: str, item_id: str) -> str:
    """Conservative source type; this does not adjudicate any assertion's truth."""
    if source == "Hacker News" or item_id.startswith("hn:"):
        return "community"
    if source.startswith("arXiv") or source == "HF Daily Papers":
        return "paper_metadata"
    return "unassessed"


SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS snapshot (
    id TEXT PRIMARY KEY, archive_sha TEXT NOT NULL UNIQUE,
    manifest_json TEXT NOT NULL, completed_at TEXT NOT NULL,
    status TEXT NOT NULL, observation_count INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS observation (
    id TEXT PRIMARY KEY, item_id TEXT NOT NULL, observed_at TEXT NOT NULL,
    published_at TEXT, url TEXT NOT NULL, source TEXT NOT NULL, kind TEXT NOT NULL,
    title TEXT NOT NULL, body TEXT NOT NULL, body_sha TEXT NOT NULL,
    raw_sha TEXT NOT NULL, raw_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS observation_item_time ON observation(item_id, observed_at);
CREATE TABLE IF NOT EXISTS membership (
    snapshot_id TEXT NOT NULL REFERENCES snapshot(id),
    observation_id TEXT NOT NULL REFERENCES observation(id),
    PRIMARY KEY(snapshot_id, observation_id)
);
"""


class Ledger:
    def __init__(self, path: Path | str):
        self.conn = sqlite3.connect(str(path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def close(self):
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def import_archive(self, path: Path) -> dict:
        """Import exact legacy collector corpus + manifest atomically, never extract files."""
        path = Path(path)
        if path.stat().st_size > MAX_UNCOMPRESSED:
            raise ValueError("archive exceeds byte budget")
        archive_sha = sha(path.read_bytes())
        snapshot_id = "snapshot:" + archive_sha
        existing = self.conn.execute("SELECT id FROM snapshot WHERE id=?", (snapshot_id,)).fetchone()
        if existing:
            return self.summary(snapshot_id)

        with zipfile.ZipFile(path) as z:
            infos = z.infolist()
            names = [i.filename for i in infos]
            if len(infos) > MAX_MEMBERS or sum(i.file_size for i in infos) > MAX_UNCOMPRESSED:
                raise ValueError("archive exceeds expansion budget")
            if len(names) != len(set(names)) or names.count("collection.json") != 1:
                raise ValueError("ambiguous archive manifest")
            manifest = json.loads(z.read("collection.json"))
            if not isinstance(manifest, dict) or manifest.get("version") != 1:
                raise ValueError("unsupported manifest version")
            if not isinstance(manifest.get("item_ids"), list) or not all(
                isinstance(i, str) and i for i in manifest["item_ids"]
            ):
                raise ValueError("invalid manifest IDs")
            if not isinstance(manifest.get("collectors"), list):
                raise ValueError("collector health missing")
            rows = []
            for n in names:
                if not re.fullmatch(r"raw/(?:research|releases|hardware)/\d{4}-\d{2}-\d{2}/[^/]+\.json", n):
                    if n.startswith("raw/") and n.endswith(".json"):
                        raise ValueError("unexpected observation path")
                    continue
                raw = z.read(n)
                value = json.loads(raw)
                rows.append(self._observation(value, raw))
            ids = [r[1] for r in rows]
            if len(set(ids)) != len(ids) or len(set(manifest["item_ids"])) != len(manifest["item_ids"]):
                raise ValueError("duplicate logical observations in one snapshot")
            if len(ids) != manifest.get("item_count") or set(ids) != set(manifest["item_ids"]):
                raise ValueError("manifest membership/count mismatch")
            status = manifest.get("status")
            if status not in {"ok", "degraded", "failed", "complete"}:
                raise ValueError("unrecognized collection status")
            # Manifest's own label is reported; never infer complete external coverage.
            completed = utc(manifest["finished_at"])
            if any(row[2] > completed for row in rows):
                raise ValueError("observation occurs after its manifest")

        with self.conn:
            self.conn.execute("INSERT INTO snapshot VALUES (?,?,?,?,?,?)", (
                snapshot_id, archive_sha, canonical(manifest).decode(), completed, status, len(rows)
            ))
            for row in rows:
                self.conn.execute("INSERT OR IGNORE INTO observation VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", row)
                self.conn.execute("INSERT INTO membership VALUES (?,?)", (snapshot_id, row[0]))
        return self.summary(snapshot_id)

    @staticmethod
    def _observation(value: dict, raw: bytes) -> tuple:
        if not isinstance(value, dict):
            raise ValueError("observation must be an object")
        for k in ("id", "title", "source", "fetched", "url"):
            if not isinstance(value.get(k), str) or not value[k].strip():
                raise ValueError(f"required observation field missing: {k}")
        body = value.get("raw_summary")
        if body is None:
            body = ""
        if not isinstance(body, str):
            raise ValueError("observation body must be text")
        observed = utc(value["fetched"])
        published = utc(value["published"]) if value.get("published") else None
        url = require_url(value["url"])
        raw_sha = sha(raw)
        # Canonical JSON ID is stable across formatting; include exact byte hash to preserve
        # exact original representations instead of overwriting earlier imports.
        oid = "obs:" + sha(canonical({"record": value, "raw_sha": raw_sha}))
        return (
            oid, value["id"], observed, published, url, value["source"],
            source_class(value["source"], value["id"]), value["title"], body, sha(body.encode()),
            raw_sha, raw.decode("utf-8"),
        )

    def summary(self, snapshot_id: str) -> dict:
        row = self.conn.execute("SELECT * FROM snapshot WHERE id=?", (snapshot_id,)).fetchone()
        if not row:
            raise KeyError(snapshot_id)
        manifest = json.loads(row["manifest_json"])
        counts = self.conn.execute(
            "SELECT kind, COUNT(*) n FROM observation o JOIN membership m ON o.id=m.observation_id "
            "WHERE m.snapshot_id=? GROUP BY kind ORDER BY kind", (snapshot_id,)
        ).fetchall()
        failures = []
        for collector in manifest["collectors"]:
            for source in collector.get("sources", []):
                if source.get("status") not in {"ok", "success"}:
                    failures.append({"collector": collector.get("collector"), "source": source.get("source"),
                                     "status": source.get("status")})
        return {"snapshot_id": snapshot_id, "archive_sha": row["archive_sha"], "completed_at": row["completed_at"],
                "manifest_status": row["status"], "observation_count": row["observation_count"],
                "source_classes": dict((r["kind"], r["n"]) for r in counts),
                "reported_source_issues": failures, "external_coverage": "unassessed"}

    def observations(self, snapshot_id: str, item_id: str | None = None) -> list[dict]:
        sql = (
            "SELECT o.* FROM observation o JOIN membership m ON o.id=m.observation_id WHERE m.snapshot_id=?"
        )
        args = [snapshot_id]
        if item_id is not None:
            sql += " AND o.item_id=?"
            args.append(item_id)
        sql += " ORDER BY o.observed_at,o.item_id,o.id"
        return [dict(r) for r in self.conn.execute(sql, args)]

    def observation(self, snapshot_id: str, observation_id: str) -> dict:
        row = self.conn.execute(
            "SELECT o.* FROM observation o JOIN membership m ON o.id=m.observation_id "
            "WHERE m.snapshot_id=? AND o.id=?", (snapshot_id, observation_id)
        ).fetchone()
        if not row:
            raise KeyError("observation absent from selected snapshot")
        return dict(row)

    def search(self, snapshot_id: str, query: str, limit: int = 20) -> list[dict]:
        """Literal, snapshot-scoped retrieval. No inference or external recall claim."""
        if not query.strip() or not 1 <= limit <= 100:
            raise ValueError("nonempty query and limit 1..100 required")
        escaped = query.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = "%" + escaped + "%"
        rows = self.conn.execute(
            "SELECT o.id,o.item_id,o.title,o.source,o.kind,o.url,o.observed_at "
            "FROM observation o JOIN membership m ON o.id=m.observation_id "
            "WHERE m.snapshot_id=? AND (o.title LIKE ? ESCAPE '\\' OR o.body LIKE ? ESCAPE '\\') "
            "ORDER BY (o.title LIKE ? ESCAPE '\\') DESC,o.observed_at DESC,o.id LIMIT ?",
            (snapshot_id, pattern, pattern, pattern, limit)
        ).fetchall()
        return [dict(row) for row in rows]

    def history(self, item_id: str, as_of: str) -> list[dict]:
        """Observation timeline limited to corpus snapshots complete at the cutoff."""
        cutoff = utc(as_of)
        rows = self.conn.execute(
            "SELECT DISTINCT o.id,o.item_id,o.title,o.url,o.source,o.kind,o.observed_at,"
            "o.published_at,o.body_sha FROM observation o "
            "JOIN membership m ON m.observation_id=o.id JOIN snapshot s ON s.id=m.snapshot_id "
            "WHERE o.item_id=? AND o.observed_at<=? AND s.completed_at<=? "
            "ORDER BY o.observed_at,o.id", (item_id, cutoff, cutoff)
        ).fetchall()
        return [dict(row) for row in rows]
