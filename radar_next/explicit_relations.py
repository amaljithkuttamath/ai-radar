"""Evidence-bound identity locators and explicitly captured metadata relations.

An edge proves a field occurred in a frozen *collected record*, not that the
paper author provided the field, the target exists, the project is official,
or one item cites, causes, implements, or semantically resembles another.
Legacy collectors merge links across sources, so a paper's raw source label
cannot authenticate the origin of its links. No target URL is fetched.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import ipaddress
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from .ledger import Ledger, canonical, sha, source_class, utc

ARXIV = re.compile(r"[0-9]{4}\.[0-9]{4,5}\Z")
ARXIV_VERSION = re.compile(r"([0-9]{4}\.[0-9]{4,5})(v[1-9][0-9]*)?\Z")
GH_OWNER = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})\Z")
GH_REPO = re.compile(r"[A-Za-z0-9_.-]{1,100}\Z")
HF_PART = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\Z")
DNS = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")
RESERVED_GH = {"settings", "topics", "orgs", "users", "search", "marketplace", "explore",
               "login", "logout", "signup", "features", "collections", "sponsors", "about", "apps",
               "notifications", "security", "enterprise", "pricing", "events", "contact", "site"}
RESERVED_HF = {"collections", "docs", "blog", "settings", "api", "organizations", "join",
               "login", "search", "models", "datasets", "spaces", "papers", "posts"}


def _strict_url(value):
    """Conservative syntax only; syntax never certifies DNS, ownership or access."""
    if (not isinstance(value, str) or not value or len(value) > 4096
            or any(c.isspace() or ord(c) < 32 or ord(c) > 126 for c in value)
            or "\\" in value):
        raise ValueError("unsafe URL text")
    try:
        parsed = urlsplit(value)
        host = parsed.hostname
        if (parsed.scheme != "https" or not host or parsed.username is not None
                or parsed.password is not None or parsed.port is not None
                or not DNS.fullmatch(host) or "%" in parsed.netloc
                or any(label.startswith("xn--") for label in host.split("."))
                or host.endswith((".local", ".localhost", ".internal", ".test", ".invalid"))):
            raise ValueError("URL is not an admitted public HTTPS-shaped address")
        # Numeric IP literals are never accepted as public locators.
        try:
            ipaddress.ip_address(host)
        except ValueError:
            pass
        else:
            raise ValueError("numeric host is not an admitted public locator")
    except ValueError as exc:
        raise ValueError("URL is not an admitted public HTTPS-shaped address") from exc
    return parsed


def _locator(value: str) -> dict:
    """Normalize only known typed root forms; retain full external URL otherwise.

    GitHub repository slugs are case-normalized at the locator level; observed
    item IDs are not collapsed. Versioned arXiv URLs retain their version.
    HF model/dataset/space paths are kept case-sensitive. Generic URL identity
    retains the full captured URL spelling. No redirects or deep links become
    repo roots.
    """
    p = _strict_url(value)
    host = p.hostname
    path = p.path
    root = path[:-1] if path.endswith("/") else path
    parts = root.split("/")[1:] if root.startswith("/") else []
    clean = not p.query and not p.fragment and not any(
        x in {"", ".", ".."} or "%" in x for x in parts
    )
    if host == "github.com" and clean and len(parts) == 2:
        owner, repo = parts
        if (GH_OWNER.fullmatch(owner) and GH_REPO.fullmatch(repo) and owner.lower() not in RESERVED_GH
                and not repo.lower().endswith(".git")):
            slug = f"{owner.lower()}/{repo.lower()}"
            return {"locator_id": f"github_repo:{slug}", "kind": "github_repository_locator",
                    "canonical_url": f"https://github.com/{slug}"}
    if host == "arxiv.org" and clean and len(parts) == 2 and parts[0] == "abs":
        candidate = ARXIV_VERSION.fullmatch(parts[1])
        if candidate:
            pid, version = candidate.groups()
            item = pid + (version or "")
            return {"locator_id": f"arxiv_abs:{item}", "kind": "arxiv_abstract_locator",
                    "canonical_url": f"https://arxiv.org/abs/{item}"}
    if host == "huggingface.co" and clean:
        kind = "model"
        slug_parts = parts
        if parts and parts[0] in {"datasets", "spaces"}:
            kind = {"datasets": "dataset", "spaces": "space"}[parts[0]]
            slug_parts = parts[1:]
        if (len(slug_parts) in {1, 2} and (kind == "model" or len(slug_parts) == 2)
                and slug_parts[0] not in RESERVED_HF
                and all(HF_PART.fullmatch(x) for x in slug_parts)):
            slug = "/".join(slug_parts)
            prefix = {"model": "", "dataset": "datasets/", "space": "spaces/"}[kind]
            return {"locator_id": f"hf_{kind}:{slug}", "kind": f"hf_{kind}_locator",
                    "canonical_url": f"https://huggingface.co/{prefix}{slug}"}
    if (host == "news.ycombinator.com" and p.path == "/item" and not p.fragment
            and re.fullmatch(r"id=[0-9]+", p.query)):
        story = p.query[3:]
        return {"locator_id": f"hn_discussion:{story}", "kind": "hn_discussion_locator",
                "canonical_url": f"https://news.ycombinator.com/item?id={story}"}
    # No inference from an external/deep URL; exact literal locator only.
    exact = value
    return {"locator_id": "external_url:" + sha(exact.encode()), "kind": "external_url_locator",
            "canonical_url": exact}


def _object_pairs_no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field in captured record")
        result[key] = value
    return result


def _record(row: dict) -> dict:
    """Check exact collected raw bytes and identity against ledger row."""
    raw = row["raw_json"].encode()
    if sha(raw) != row["raw_sha"] or sha(row["body"].encode()) != row["body_sha"]:
        raise ValueError("captured raw/body digest mismatch")
    value = json.loads(raw, object_pairs_hook=_object_pairs_no_duplicates)
    expected_id = "obs:" + sha(canonical({"record": value, "raw_sha": row["raw_sha"]}))
    if row["id"] != expected_id:
        raise ValueError("captured observation ID mismatch")
    for field, key in (("id", "item_id"), ("source", "source"), ("url", "url"),
                       ("title", "title")):
        if value[field] != row[key]:
            raise ValueError("captured identity field mismatch")
    if (utc(value["fetched"]) != row["observed_at"]
            or (value.get("raw_summary") or "") != row["body"]
            or source_class(value["source"], value["id"]) != row["kind"]
            or (utc(value["published"]) if value.get("published") else None) != row["published_at"]):
        raise ValueError("captured observation metadata mismatch")
    if not isinstance(value.get("links", {}), dict):
        raise ValueError("captured links field is not an object")
    return value


def _identity(record: dict) -> tuple[dict, str]:
    item = record["id"]
    source = record["source"]
    prefix, sep, native = item.partition(":")
    if not sep:
        raise ValueError("unsupported item ID namespace")
    if prefix == "hn" and source == "Hacker News":
        if not re.fullmatch(r"[0-9]+", native):
            raise ValueError("unsupported HN story ID")
        location = _locator(record.get("links", {}).get("discussion"))
        if location["locator_id"] != f"hn_discussion:{native}":
            raise ValueError("HN discussion URL does not match story ID")
        return location, "/links/discussion"
    location = _locator(record["url"])
    lid = location["locator_id"]
    if prefix == "arxiv" and (source.startswith("arXiv ") or source == "HF Daily Papers"):
        if not ARXIV.fullmatch(native) or lid != f"arxiv_abs:{native}":
            raise ValueError("arXiv ID and abstract locator do not match")
    elif prefix == "ghrepo" and source == "GitHub Search":
        if lid != f"github_repo:{native.lower()}":
            raise ValueError("GitHub ID and repository locator do not match")
    elif prefix in {"hfmodel", "hfdataset"} and source == (
            "HF Trending Models" if prefix == "hfmodel" else "HF Trending Datasets"):
        expected = "hf_model" if prefix == "hfmodel" else "hf_dataset"
        if lid != f"{expected}:{native}":
            raise ValueError("HF artifact ID and locator do not match")
    elif prefix == "blog":
        # Feed-native ID is opaque; preserve it. The exact captured link may
        # resolve to a typed locator, but that alone cannot identify two items
        # as one, and collisions are reported as ambiguous.
        if not native:
            raise ValueError("empty opaque blog ID")
    else:
        raise ValueError("unsupported item ID/source pairing")
    return location, "/url"


def _receipt(row: dict, snapshot_id: str, path: str, value: str) -> dict:
    r = {"snapshot_id": snapshot_id, "observation_id": row["id"],
         "observed_at": row["observed_at"], "item_id": row["item_id"], "declared_source": row["source"],
         "source_class": row["kind"], "raw_record_sha256": row["raw_sha"],
         "field_path": path, "captured_value": value,
         "field_sha256": sha(canonical({"path": path, "value": value}))}
    r["receipt_id"] = "field:" + sha(canonical(r))
    return r


def _field(record, path):
    return record["url"] if path == "/url" else record.get("links", {}).get(path.split("/")[-1])


def verify_field_receipt(ledger: Ledger, receipt: dict) -> None:
    """Reconstruct the exact metadata receipt from its frozen ledger membership."""
    path = receipt.get("field_path")
    if path not in {"/url", "/links/github", "/links/project", "/links/discussion"}:
        raise ValueError("unsupported evidence field path")
    row = ledger.observation(receipt["snapshot_id"], receipt["observation_id"])
    record = _record(row)
    value = _field(record, path)
    if not isinstance(value, str) or canonical(receipt) != canonical(
            _receipt(row, receipt["snapshot_id"], path, value)):
        raise ValueError("field receipt differs from frozen raw record")


def build_explicit_relations(ledger: Ledger, snapshot_ids: list[str], *, as_of: str | None = None) -> dict:
    """Extract admitted identity and metadata edges as of each collection snapshot."""
    if not snapshot_ids or len(set(snapshot_ids)) != len(snapshot_ids):
        raise ValueError("explicit unique snapshot IDs required")
    cutoff = utc(as_of) if as_of else None
    snapshots = sorted((ledger.summary(sid) for sid in snapshot_ids), key=lambda s: s["completed_at"])
    snapshots = [s for s in snapshots if cutoff is None or s["completed_at"] <= cutoff]
    if not snapshots or len({s["completed_at"] for s in snapshots}) != len(snapshots):
        raise ValueError("empty or temporally ambiguous snapshot window")
    cutoff = cutoff or snapshots[-1]["completed_at"]
    by_locator = defaultdict(set)
    by_item = defaultdict(set)
    identities = []
    edges = defaultdict(list)
    rejected = []
    unsupported = Counter()
    source_id_counts = Counter()
    edge_source_counts = Counter()
    for snapshot in snapshots:
        sid = snapshot["snapshot_id"]
        rows = ledger.observations(sid)
        if len(rows) != snapshot["observation_count"] or len({r["item_id"] for r in rows}) != len(rows):
            raise ValueError("duplicate exact item IDs or membership discrepancy")
        # Establish all current locators before resolving edges in this snapshot.
        admitted = []
        for row in rows:
            record = _record(row)
            if row["observed_at"] > snapshot["completed_at"]:
                raise ValueError("observation postdates snapshot cutoff")
            try:
                location, path = _identity(record)
            except ValueError as exc:
                rejected.append({"snapshot_id": sid, "item_id": row["item_id"], "field_path": "identity",
                                 "reason": str(exc), "raw_record_sha256": row["raw_sha"]})
                continue
            by_locator[location["locator_id"]].add(row["item_id"])
            by_item[row["item_id"]].add(location["locator_id"])
            identity_receipt = _receipt(row, sid, path, _field(record, path))
            identities.append({"entity_id": row["item_id"], "locator": location,
                               "identity_basis": ("exact_opaque_feed_id_and_captured_url"
                                                  if row["item_id"].startswith("blog:")
                                                  else "exact_collected_id_consistent_locator"),
                               "external_identity_authenticated": False,
                               "receipt": identity_receipt})
            source_id_counts[row["source"]] += 1
            admitted.append((row, record, location))
        for row, record, source_location in admitted:
            fields = []
            links = record.get("links", {})
            if row["kind"] == "paper_metadata" and record["id"].startswith("arxiv:"):
                for key, relation in (("github", "captured_paper_github_link"),
                                      ("project", "captured_paper_project_link")):
                    if key in links:
                        fields.append((f"/links/{key}", relation))
                unsupported.update(key for key in links if key not in {"github", "project"})
            elif record["source"] == "Hacker News" and record["id"].startswith("hn:"):
                fields.append(("/url", "hn_submission_outbound_link"))
                unsupported.update(key for key in links if key != "discussion")
            else:
                unsupported.update(links.keys())
            for path, relation in fields:
                value = _field(record, path)
                try:
                    target = _locator(value)
                    if relation == "captured_paper_github_link" and target["kind"] != "github_repository_locator":
                        raise ValueError("github metadata field is not a typed repository root")
                except ValueError as exc:
                    rejected.append({"snapshot_id": sid, "item_id": row["item_id"], "field_path": path,
                                     "reason": str(exc), "raw_record_sha256": row["raw_sha"]})
                    continue
                candidates = sorted(by_locator[target["locator_id"]])
                if len(candidates) > 1:
                    resolution = "ambiguous_multiple_observed_ids"
                elif not candidates:
                    resolution = "not_observed_by_selected_snapshots_yet"
                elif len(by_item[candidates[0]]) > 1:
                    resolution = "ambiguous_observed_id_locator_conflict"
                else:
                    resolution = "one_exact_observed_locator_candidate"
                key = (row["item_id"], relation, target["locator_id"])
                occurrence = {
                    "snapshot_completed_at": snapshot["completed_at"],
                    "source_locator_id": source_location["locator_id"],
                    "source_identity_conflict_as_of": len(by_item[row["item_id"]]) > 1,
                    "target": target, "target_resolution_as_of": resolution,
                    "target_candidate_item_ids_as_of": candidates,
                    "target_existence_verified": False, "official_or_author_provided_verified": False,
                    "field_attribution": ("merged_collected_metadata_origin_unassessed"
                                          if path.startswith("/links/") else "collected_hn_outbound_field"),
                    "receipt": _receipt(row, sid, path, value),
                }
                edges[key].append(occurrence)
                edge_source_counts[row["source"]] += 1
    relation_edges = [
        {"from_item_id": source, "relation": relation, "to_locator_id": target,
         "relation_basis": "explicit_collected_metadata_field",
         "edge_id": "edge:" + sha(canonical([source, relation, target])),
         "occurrences": values}
        for (source, relation, target), values in sorted(edges.items())
    ]
    conflicts = [{"item_id": item, "locator_ids": sorted(locators)} for item, locators in sorted(by_item.items())
                 if len(locators) > 1]
    collisions = [{"locator_id": locator, "item_ids": sorted(items)} for locator, items in sorted(by_locator.items())
                  if len(items) > 1]
    all_occurrences = [o for edge in relation_edges for o in edge["occurrences"]]
    graph = {
        "schema_version": 1, "as_of": cutoff, "snapshot_ids": [s["snapshot_id"] for s in snapshots],
        "snapshots": snapshots, "identities": identities, "relation_edges": relation_edges,
        "identity_conflicts": conflicts, "locator_collisions": collisions, "rejected": rejected,
        "unsupported_link_fields_unassessed": dict(sorted(unsupported.items())),
        "unassessed_relations": ["citation", "causal", "semantic", "implementation", "official_attachment",
                                  "target_availability", "field_origin_identity"],
        "source_identity_occurrence_counts": dict(sorted(source_id_counts.items())),
        "source_relation_occurrence_counts": dict(sorted(edge_source_counts.items())),
        "counts": {"snapshot_count": len(snapshots), "memberships": sum(s["observation_count"] for s in snapshots),
                   "identity_occurrences": len(identities), "distinct_admitted_item_ids": len(by_item),
                   "distinct_locators": len([loc for loc, ids in by_locator.items() if ids]),
                   "unique_relation_edges": len(relation_edges), "relation_occurrences": len(all_occurrences),
                   "identity_conflicts": len(conflicts), "locator_collisions": len(collisions),
                   "rejected_items_or_fields": len(rejected)},
        "relation_type_counts": dict(sorted(Counter(edge["relation"] for edge in relation_edges).items())),
        "target_resolution_occurrence_counts": dict(sorted(Counter(
            o["target_resolution_as_of"] for o in all_occurrences).items())),
        "target_kind_occurrence_counts": dict(sorted(Counter(o["target"]["kind"] for o in all_occurrences).items())),
    }
    graph["graph_sha256"] = sha(canonical(graph))
    return graph


def summarize_relations(graph: dict, *, examples_per_kind: int = 2) -> dict:
    if not 0 <= examples_per_kind <= 20:
        raise ValueError("examples_per_kind requires 0..20")
    examples = defaultdict(list)
    for edge in graph["relation_edges"]:
        if len(examples[edge["relation"]]) < examples_per_kind:
            examples[edge["relation"]].append(edge)
    result = {k: v for k, v in graph.items() if k not in {"identities", "relation_edges"}}
    result["examples"] = dict(examples)
    result["example_selection"] = "exact-edge-key_order_not_significance"
    result["summary_sha256"] = sha(canonical(result))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--snapshot", action="append")
    inputs.add_argument("--archive", type=Path, action="append")
    parser.add_argument("--as-of")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    with Ledger(args.db) as ledger:
        ids = args.snapshot or [ledger.import_archive(path)["snapshot_id"] for path in args.archive]
        graph = build_explicit_relations(ledger, ids, as_of=args.as_of)
    result = summarize_relations(graph) if args.summary else graph
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"graph_sha256": graph["graph_sha256"], **graph["counts"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

