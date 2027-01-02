"""Join a compact lexical graph to the exact frozen Explorer observations.

The local/private title map exports no bodies, raw records or links. Always
verify both canonical input digests and matching snapshot/observation IDs.
"""
import argparse
import json
from pathlib import Path

from radar_next.ledger import canonical, sha


def verify_digest(data, key):
    if data.get(key) != sha(canonical({k: v for k, v in data.items() if k != key})):
        raise ValueError("input digest mismatch: " + key)


def build(graph, catalog):
    verify_digest(graph, "compact_sha256")
    verify_digest(catalog, "export_sha256")
    if graph["snapshot_ids"] != [s["id"] for s in catalog["snapshots"]]:
        raise ValueError("graph and explorer window differ")
    snapshots = {s["id"]: i for i, s in enumerate(catalog["snapshots"])}
    nodes = [(n["id"], n) for n in graph["nodes"]] + [(n["item_id"], n) for n in graph["excluded"]]
    if len(nodes) != len({item_id for item_id, _ in nodes}) or {item_id for item_id, _ in nodes} != set(catalog["entities"]):
        raise ValueError("graph/explorer exact identity coverage differs")
    titles = {}
    for item_id, n in nodes:
        v = catalog["versions"][n["observation_id"]]
        s = snapshots[n["snapshot_id"]]
        if v["item_id"] != item_id or v["source"] != n["source"] or s not in v["captures"]:
            raise ValueError("graph node refers to nonmatching captured observation")
        titles[item_id] = {"title": v["title"], "source": v["source"], "kind": v["kind"],
                           "date": catalog["snapshots"][s]["date"], "observation_id": v["id"]}
    result = {"schema_version": 1, "mode": "private_exact_explorer_title_map", "graph_compact_sha256": graph["compact_sha256"],
              "explorer_export_sha256": catalog["export_sha256"], "identities": len(titles), "titles": titles}
    result["title_map_sha256"] = sha(canonical(result))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--graph", type=Path, required=True)
    p.add_argument("--catalog", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    d = build(json.loads(args.graph.read_text()), json.loads(args.catalog.read_text()))
    args.out.write_bytes(canonical(d))
    print(json.dumps({k: v for k, v in d.items() if k != "titles"}, sort_keys=True))


if __name__ == "__main__":
    main()
