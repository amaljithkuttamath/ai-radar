"""Export a private static search index from authorized frozen Ledger archives.

No raw JSON, signals, arbitrary metadata or credentials are included. Render
captured public source text as data, not HTML. The full export is local/private
and is intentionally not tracked by Git.
"""
from __future__ import annotations

import argparse
import ipaddress
import json
from pathlib import Path
import re
from urllib.parse import parse_qsl, urlsplit

from radar_next.ledger import Ledger, canonical, sha

SECRET = re.compile(
    r"(?:\b(?:ghp_|github_pat_|sk-(?:proj-|live-)?|AKIA|ASIA|xox[baprs]-)[A-Za-z0-9_-]{16,}\b|"
    r"\b(?:password|api[_ -]?key|access[_ -]?token|secret[_ -]?key)\s*[:=]\s*\S{8,}|"
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b)", re.I
)
ALLOWED_LINKS = {"github", "project", "discussion"}


def safe_url(value):
    if not isinstance(value, str) or not value or SECRET.search(value) or any(c.isspace() or ord(c) < 32 for c in value):
        return None
    try:
        parsed = urlsplit(value)
        host = parsed.hostname
        if parsed.scheme != "https" or not host or parsed.username or parsed.password:
            return None
        if host == "localhost" or host.endswith((".local", ".internal")) or "." not in host:
            return None
        try:
            ip = ipaddress.ip_address(host)
        except ValueError:
            pass
        else:
            if not ip.is_global:
                return None
        if any(re.search(r"(?:token|secret|password|api.?key|signature|credential|auth)", key, re.I)
               for key, _ in parse_qsl(parsed.query, keep_blank_values=True)):
            return None
        return value
    except ValueError:
        return None


def build(ledger, archives):
    snapshots = sorted((ledger.import_archive(p) for p in archives), key=lambda x: x["completed_at"])
    if len({s["snapshot_id"] for s in snapshots}) != len(snapshots):
        raise ValueError("duplicate archive")
    bodies = {}
    identities = {}
    versions = {}
    summaries = []
    withheld, omitted_links = 0, 0
    for index, s in enumerate(snapshots):
        summaries.append({"id": s["snapshot_id"], "date": s["completed_at"][:10], "completed_at": s["completed_at"],
                          "status": s["manifest_status"], "count": s["observation_count"], "issues": s["reported_source_issues"]})
        for row in ledger.observations(s["snapshot_id"]):
            if row["id"] in versions:
                versions[row["id"]]["captures"].append(index)
                continue
            if sha(row["body"].encode()) != row["body_sha"]:
                raise ValueError("body hash mismatch")
            label = row["title"] if not SECRET.search(row["title"]) else "[Title withheld]"
            source = row["source"] if not SECRET.search(row["source"]) else "[Source withheld]"
            # Item IDs are canonical public collector IDs. Fail closed rather
            # than replacing one and accidentally collapsing identities.
            if SECRET.search(row["item_id"]):
                raise ValueError("potentially sensitive identity; review privately before export")
            body_status = "withheld" if SECRET.search(row["body"]) else "captured" if row["body"] else "empty"
            if body_status == "withheld":
                withheld += 1
            elif body_status == "captured":
                bodies[row["body_sha"]] = row["body"]
            primary = safe_url(row["url"])
            if not primary:
                omitted_links += 1
            links = []
            raw = json.loads(row["raw_json"])
            for kind, value in sorted((raw.get("links") or {}).items()):
                if kind not in ALLOWED_LINKS:
                    continue
                link = safe_url(value)
                if link:
                    links.append({"kind": kind, "url": link})
                else:
                    omitted_links += 1
            version = {"id": row["id"], "item_id": row["item_id"], "title": label, "source": source,
                       "kind": row["kind"], "observed_at": row["observed_at"], "published_at": row["published_at"],
                       "body_sha": row["body_sha"], "body_status": body_status, "url": primary,
                       "links": links, "captures": [index]}
            versions[row["id"]] = version
            identities.setdefault(row["item_id"], []).append(version["id"])
    unique = sum(len(v) for v in identities.values())
    membership = sum(len(v["captures"]) for v in versions.values())
    if unique != len(versions) or membership != sum(s["count"] for s in summaries):
        raise ValueError("full corpus count or membership mismatch")
    out = {"schema_version": 1, "mode": "private_frozen_full_corpus_search", "external_coverage": "unassessed",
           "semantic_support": "unassessed", "snapshots": summaries, "entities": identities,
           "versions": versions, "bodies": bodies,
           "counts": {"identities": len(identities), "unique_observations": unique, "memberships": membership,
                      "distinct_exported_bodies": len(bodies), "withheld_sensitive_bodies": withheld,
                      "omitted_unsafe_links": omitted_links}}
    out["export_sha256"] = sha(canonical(out))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, action="append", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with Ledger(":memory:") as ledger:
        data = build(ledger, args.archive)
    args.out.write_bytes(canonical(data))
    print(json.dumps({"export_sha256": data["export_sha256"], **data["counts"],
                      "size_bytes": args.out.stat().st_size}, sort_keys=True))


if __name__ == "__main__":
    main()
