"""Pure offline append gate for a future separately authorized private export.

Consumes caller-pinned bytes only, does not open files, rebuild ledger, stage
archives, infer service authentication, preview a site, or publish anything.
"""
import collections
import datetime as dt
import hashlib
import json
import math
import re

# Reuse exact public exporter policy, do not fork URL/secret heuristics.
# Caller must bind this module and the exporter revision together.
from radar_next.ledger import source_class
from radar_next.preview.explorer.export_corpus import ALLOWED_LINKS, SECRET, safe_url


class Hold(ValueError):
    pass


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    try:
        return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    except (ValueError, TypeError, UnicodeError) as e:
        raise Hold("invalid canonical json") from e


def digest(value):
    return isinstance(value, str) and re.fullmatch("[a-f0-9]{64}", value) is not None and value != "0" * 64


def require(ok, label):
    if not ok:
        raise Hold(label)


def keys(obj, expected):
    return type(obj) is dict and set(obj) == set(expected)


def number(value):
    return type(value) is int and value >= 0


def stamp(value):
    try:
        require(isinstance(value, str) and re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|\+00:00)", value
        ) is not None, "utc timestamp required")
        p = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        require(p.utcoffset() == dt.timedelta(0), "utc timestamp required")
        return p
    except (TypeError, ValueError) as e:
        raise Hold("invalid utc timestamp") from e


def pinned(data, pin):
    require(type(data) is bytes and digest(pin) and sha(data) == pin, "exact input pin mismatch")
    def pairs(values):
        out = {}
        for k, v in values:
            require(k not in out, "duplicate json key")
            out[k] = v
        return out
    def finite(value):
        val = float(value)
        require(math.isfinite(val), "nonfinite json")
        return val
    def invalid(_):
        raise Hold("nonfinite json")
    try:
        return json.loads(data, object_pairs_hook=pairs, parse_float=finite, parse_constant=invalid)
    except (TypeError, ValueError, UnicodeError) as e:
        raise Hold("malformed json") from e


EXPORT_KEYS = ("schema_version", "mode", "external_coverage", "semantic_support", "snapshots",
               "entities", "versions", "bodies", "counts", "export_sha256")
COUNT_KEYS = ("identities", "unique_observations", "memberships", "distinct_exported_bodies",
              "withheld_sensitive_bodies", "omitted_unsafe_links")
SNAPSHOT_KEYS = ("id", "date", "completed_at", "status", "count", "issues")
VERSION_KEYS = ("id", "item_id", "title", "source", "kind", "observed_at", "published_at",
                "body_sha", "body_status", "url", "links", "captures")
RECEIPT_KEYS = ("source_receipt_sha256", "stage_receipt_sha256", "manifest_sha256", "archive_sha256",
                "snapshot_id", "completed_at", "status", "observation_count", "reported_source_issues",
                "ordered_archive_sha256")


def validate_export(data, pin):
    obj = pinned(data, pin)
    require(keys(obj, EXPORT_KEYS), "export schema mismatch")
    require(type(obj["schema_version"]) is int and obj["schema_version"] == 1
            and obj["mode"] == "private_frozen_full_corpus_search"
            and obj["external_coverage"] == obj["semantic_support"] == "unassessed", "export scope mismatch")
    require(canonical(obj) == data and digest(obj["export_sha256"])
            and sha(canonical({k: v for k, v in obj.items() if k != "export_sha256"})) == obj["export_sha256"],
            "export canonical digest mismatch")
    snapshots = obj["snapshots"]
    require(type(snapshots) is list and len(snapshots) > 0, "missing snapshots")
    dates, ids, times = [], [], []
    for s in snapshots:
        require(keys(s, SNAPSHOT_KEYS), "snapshot schema mismatch")
        require(isinstance(s["id"], str) and s["id"].startswith("snapshot:") and digest(s["id"][9:]),
                "invalid snapshot id")
        completed = stamp(s["completed_at"])
        require(s["date"] == completed.date().isoformat()
                and s["status"] in ("ok", "degraded", "failed", "complete")
                and number(s["count"]) and type(s["issues"]) is list, "invalid snapshot metadata")
        for issue in s["issues"]:
            require(keys(issue, ("collector", "source", "status"))
                    and all(v is None or isinstance(v, str) for v in issue.values()),
                    "invalid issue metadata")
        dates.append(s["date"])
        ids.append(s["id"])
        times.append(completed)
    require(len(set(ids)) == len(ids) and len(set(dates)) == len(dates)
            and times == sorted(times) and len(set(times)) == len(times), "ambiguous snapshot order")
    versions, entities, bodies = obj["versions"], obj["entities"], obj["bodies"]
    require(all(type(x) is dict for x in (versions, entities, bodies)), "invalid export indexes")
    for key, body in bodies.items():
        require(digest(key) and type(body) is str and bool(body) and sha(body.encode()) == key
                and not SECRET.search(body), "body digest or exporter policy mismatch")
    per_snapshot = collections.Counter()
    membership_items = set()
    referenced_bodies = set()
    withheld = 0
    for oid, v in versions.items():
        require(keys(v, VERSION_KEYS) and isinstance(oid, str) and oid.startswith("obs:")
                and digest(oid[4:]) and v["id"] == oid, "invalid version identity")
        require(isinstance(v["item_id"], str) and bool(v["item_id"]) and digest(v["body_sha"])
                and v["body_status"] in ("captured", "empty", "withheld"), "invalid version metadata")
        require(not SECRET.search(v["item_id"])
                and all(type(v[k]) is str and bool(v[k].strip()) and not SECRET.search(v[k])
                        for k in ("title", "source")), "invalid or unredacted exported label")
        require(type(v["kind"]) is str and v["kind"] in ("community", "paper_metadata", "unassessed")
                and (v["source"] == "[Source withheld]" or source_class(v["source"], v["item_id"]) == v["kind"]),
                "invalid exported source kind")
        require(v["url"] is None or type(v["url"]) is str and safe_url(v["url"]) == v["url"], "unsafe exported primary locator")
        links = v["links"]
        require(type(links) is list and len(links) <= len(ALLOWED_LINKS), "invalid exported link list")
        kinds = []
        for link in links:
            require(keys(link, ("kind", "url")) and type(link["kind"]) is str
                    and link["kind"] in ALLOWED_LINKS and type(link["url"]) is str
                    and safe_url(link["url"]) == link["url"], "unsafe exported linked locator")
            kinds.append(link["kind"])
        require(kinds == sorted(set(kinds)), "duplicate or unordered exported link kind")
        if v["published_at"] is not None:
            stamp(v["published_at"])  # reported publication may be later than capture
        observed = stamp(v["observed_at"])
        captures = v["captures"]
        require(type(captures) is list and len(captures) > 0 and all(number(i) and i < len(snapshots) for i in captures)
                and captures == sorted(set(captures)), "invalid capture memberships")
        for index in captures:
            require(observed <= times[index], "observation after capture cutoff")
            entry = (index, v["item_id"])
            require(entry not in membership_items, "duplicate logical item in capture")
            membership_items.add(entry)
            per_snapshot[index] += 1
        if v["body_status"] == "captured":
            require(v["body_sha"] in bodies, "captured body absent")
            referenced_bodies.add(v["body_sha"])
        elif v["body_status"] == "empty":
            require(v["body_sha"] == sha(b""), "empty body hash differs")
        else:
            require(v["body_sha"] not in bodies, "withheld fingerprint has exported body")
            withheld += 1
    require(referenced_bodies == set(bodies), "unreferenced exported body")
    seen = set()
    for item, members in entities.items():
        require(isinstance(item, str) and bool(item) and type(members) is list and bool(members), "invalid entity index")
        for oid in members:
            require(isinstance(oid, str) and oid in versions and oid not in seen
                    and versions[oid]["item_id"] == item, "invalid entity membership")
            seen.add(oid)
    require(seen == set(versions), "version/entity coverage mismatch")
    require(all(s["count"] == per_snapshot[i] for i, s in enumerate(snapshots)), "snapshot membership count mismatch")
    counts = obj["counts"]
    require(keys(counts, COUNT_KEYS) and all(number(n) for n in counts.values()), "invalid aggregate counts")
    expected = {"identities": len(entities), "unique_observations": len(versions),
                "memberships": sum(per_snapshot.values()), "distinct_exported_bodies": len(bodies),
                "withheld_sensitive_bodies": withheld}
    require(all(counts[k] == v for k, v in expected.items()), "aggregate count mismatch")
    return obj


def verify_append(previous_bytes, previous_pin, candidate_bytes, candidate_pin, receipt_bytes, receipt_pin):
    """Verify exact prior/candidate export and independent caller-pinned receipt projection.

    The projection is not an authenticated source receipt. Caller separately
    validates source/stage/manifest pins against immutable staged archive bytes.
    On any failure raise Hold; there is no mutation/publication side effect.
    """
    old = validate_export(previous_bytes, previous_pin)
    new = validate_export(candidate_bytes, candidate_pin)
    receipt = pinned(receipt_bytes, receipt_pin)
    require(keys(receipt, RECEIPT_KEYS), "missing or unrecognized source projection")
    require(all(digest(receipt[k]) for k in ("source_receipt_sha256", "stage_receipt_sha256",
                "manifest_sha256", "archive_sha256")), "invalid source evidence pin")
    require(receipt["snapshot_id"] == "snapshot:" + receipt["archive_sha256"], "source snapshot pin mismatch")
    n = len(old["snapshots"])
    require(len(new["snapshots"]) == n + 1 and new["snapshots"][:n] == old["snapshots"],
            "previous snapshot prefix changed or not exactly one append")
    latest = new["snapshots"][-1]
    require(latest["date"] > old["snapshots"][-1]["date"]
            and stamp(latest["completed_at"]) > stamp(old["snapshots"][-1]["completed_at"]),
            "new snapshot is not a strictly later utc date/completion")
    roster = receipt["ordered_archive_sha256"]
    require(type(roster) is list and roster == [s["id"][9:] for s in new["snapshots"]],
            "ordered archive roster mismatch")
    require(latest["id"] == receipt["snapshot_id"]
            and stamp(latest["completed_at"]) == stamp(receipt["completed_at"])
            and latest["status"] == receipt["status"]
            and number(receipt["observation_count"]) and latest["count"] == receipt["observation_count"]
            and latest["issues"] == receipt["reported_source_issues"], "new source projection mismatch")
    for oid, prior in old["versions"].items():
        require(oid in new["versions"], "prior observation removed")
        record = new["versions"][oid]
        prefix = [i for i in record["captures"] if i < n]
        require({**record, "captures": prefix} == prior, "prior observation or membership changed")
    for oid, record in new["versions"].items():
        if oid not in old["versions"]:
            require(record["captures"] == [n], "new version leaks into prior capture")
    for item, previous_ids in old["entities"].items():
        require(item in new["entities"] and new["entities"][item][:len(previous_ids)] == previous_ids,
                "prior entity order changed")
    require(all(h in new["bodies"] and new["bodies"][h] == body for h, body in old["bodies"].items()),
            "prior exported body changed")
    require(new["counts"]["memberships"] == old["counts"]["memberships"] + latest["count"]
            and new["counts"]["omitted_unsafe_links"] >= old["counts"]["omitted_unsafe_links"],
            "append aggregate mismatch")
    repeated = sum(n in new["versions"][oid]["captures"] for oid in old["versions"])
    new_versions = len(new["versions"]) - len(old["versions"])
    require(repeated + new_versions == latest["count"], "append membership accounting mismatch")
    omission_delta = new["counts"]["omitted_unsafe_links"] - old["counts"]["omitted_unsafe_links"]
    # Exporter checks at most one primary and three unique allowlisted links
    # per new observation ID; reused observation IDs bypass link processing.
    require(0 <= omission_delta <= (1 + len(ALLOWED_LINKS)) * new_versions,
            "omitted-link aggregate outside necessary exporter bound")
    return {"decision": "HOLD", "preview_candidate_only": True, "publication_eligible": False,
            "source_authentication": False, "external_coverage": "unassessed",
            "previous_export_file_sha256": previous_pin, "candidate_export_file_sha256": candidate_pin,
            "source_projection_sha256": receipt_pin, "previous_snapshots": n, "candidate_snapshots": n + 1,
            "new_memberships": latest["count"], "reobserved_exact_observations": repeated,
            "new_observation_ids": new_versions, "prior_projection_unchanged": True}
