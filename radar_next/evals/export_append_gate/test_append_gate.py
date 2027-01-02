import copy
import json
import pathlib
import unittest

from radar_next.evals.export_append_gate.append_gate import Hold, canonical, sha, verify_append


def snapshot(n, count):
    return {
        "id": "snapshot:" + sha(str(n).encode()),
        "date": f"2030-01-0{n}",
        "completed_at": f"2030-01-0{n}T12:00:00.000000+00:00",
        "status": "degraded",
        "count": count,
        "issues": [{"collector": "synthetic", "source": "synthetic", "status": "failed"}],
    }


def version(name, item, body, caps, day):
    oid = "obs:" + sha(name.encode())
    return {
        "id": oid,
        "item_id": item,
        "title": "fabricated " + name,
        "source": "arXiv cs.AI",
        "kind": "paper_metadata",
        "observed_at": f"2030-01-0{day}T10:00:00.000000+00:00",
        "published_at": None,
        "body_sha": sha(body.encode()),
        "body_status": "captured",
        "url": None,
        "links": [],
        "captures": caps,
    }


def pack(snapshots, rows, bodies):
    versions = {v["id"]: v for v in rows}
    entities = {}
    for v in rows:
        entities.setdefault(v["item_id"], []).append(v["id"])
    return {
        "schema_version": 1,
        "mode": "private_frozen_full_corpus_search",
        "external_coverage": "unassessed",
        "semantic_support": "unassessed",
        "snapshots": snapshots,
        "entities": entities,
        "versions": versions,
        "bodies": {sha(b.encode()): b for b in bodies},
        "counts": {
            "identities": len(entities),
            "unique_observations": len(rows),
            "memberships": sum(len(v["captures"]) for v in rows),
            "distinct_exported_bodies": len(set(bodies)),
            "withheld_sensitive_bodies": 0,
            "omitted_unsafe_links": 0,
        },
    }


def encoded(obj):
    obj = copy.deepcopy(obj)
    obj.pop("export_sha256", None)
    obj["export_sha256"] = sha(canonical(obj))
    return canonical(obj)


def inputs():
    a = version("a1", "item:a", "first", [0, 1], 1)
    b = version("b1", "item:b", "second", [1], 2)
    old = pack([snapshot(1, 1), snapshot(2, 2)], [a, b], ["first", "second"])
    ar = copy.deepcopy(a)
    ar["captures"].append(2)
    a2 = version("a2", "item:a", "third", [2], 3)
    # a1 and a2 cannot share same item in one capture: reobserve b instead.
    ar["captures"].pop()
    br = copy.deepcopy(b)
    br["captures"].append(2)
    c = version("c1", "item:c", "second", [2], 3)
    new = pack(
        [snapshot(1, 1), snapshot(2, 2), snapshot(3, 3)], [ar, br, a2, c], ["first", "second", "third"]
    )
    latest = new["snapshots"][-1]
    receipt = {
        "source_receipt_sha256": sha(b"source"),
        "stage_receipt_sha256": sha(b"stage"),
        "manifest_sha256": sha(b"manifest"),
        "archive_sha256": latest["id"][9:],
        "snapshot_id": latest["id"],
        "completed_at": latest["completed_at"],
        "status": latest["status"],
        "observation_count": latest["count"],
        "reported_source_issues": latest["issues"],
        "ordered_archive_sha256": [s["id"][9:] for s in new["snapshots"]],
    }
    return old, new, receipt


def case(name):
    old, new, r = inputs()
    a, b = list(old["versions"])
    newer = list(new["versions"])[2]
    pins = {}
    if name == "valid_empty_degraded_capture":
        new = copy.deepcopy(old)
        new["snapshots"].append(snapshot(3, 0))
        r["observation_count"] = 0
    elif name == "old_export_pin_mismatch":
        pins["old"] = "a" * 64
    elif name == "candidate_export_pin_mismatch":
        pins["new"] = "a" * 64
    elif name == "new_receipt_pin_mismatch":
        pins["receipt"] = "a" * 64
    elif name == "missing_new_receipt":
        r = {}
    elif name == "wrong_archive_roster":
        r["ordered_archive_sha256"][-1] = "f" * 64
    elif name == "reordered_archive_roster":
        r["ordered_archive_sha256"].reverse()
    elif name == "duplicate_archive_roster":
        r["ordered_archive_sha256"][1] = r["ordered_archive_sha256"][0]
    elif name == "missing_new_snapshot":
        new = copy.deepcopy(old)
    elif name == "extra_historical_snapshot":
        new["snapshots"].insert(1, copy.deepcopy(new["snapshots"][0]))
    elif name == "same_utc_date":
        new["snapshots"][-1]["date"] = new["snapshots"][1]["date"]
        new["snapshots"][-1]["completed_at"] = "2030-01-02T13:00:00+00:00"
    elif name == "earlier_cutoff":
        new["snapshots"][-1]["date"] = "2029-12-31"
        new["snapshots"][-1]["completed_at"] = "2029-12-31T12:00:00+00:00"
    elif name == "old_snapshot_changed":
        new["snapshots"][0]["status"] = "ok"
    elif name == "old_observation_changed":
        new["versions"][a]["title"] = "fabricated replacement"
    elif name == "old_membership_removed":
        new["versions"][a]["captures"] = [0]
        new["snapshots"][1]["count"] -= 1
        new["counts"]["memberships"] -= 1
    elif name == "new_observation_in_old_capture":
        new["versions"][newer]["captures"] = [0, 2]
    elif name == "duplicate_item_in_new_capture":
        new["versions"][a]["captures"].append(2)
        new["snapshots"][-1]["count"] += 1
        new["counts"]["memberships"] += 1
    elif name == "old_entity_projection_changed":
        new["entities"]["item:a"].reverse()
    elif name == "old_body_changed":
        new["bodies"][sha(b"first")] = "substitute"
    elif name == "new_body_hash_mismatch":
        new["bodies"][sha(b"third")] = "substitute"
    elif name == "manifest_receipt_status_mismatch":
        r["status"] = "ok"
    elif name == "manifest_receipt_count_mismatch":
        r["observation_count"] += 1
    elif name == "manifest_receipt_health_mismatch":
        r["reported_source_issues"] = []
    elif name == "counts_damaged":
        new["counts"]["identities"] += 1
    elif name == "duplicate_capture_index":
        new["versions"][a]["captures"] = [0, 0, 1]
    elif name == "future_observed_timestamp":
        new["versions"][newer]["observed_at"] = "2031-01-01T12:00:00+00:00"
    elif name == "source_receipt_hash_zero":
        r["source_receipt_sha256"] = "0" * 64
    elif name == "new_title_object":
        new["versions"][newer]["title"] = {"invalid": "label"}
    elif name == "new_title_secret":
        new["versions"][newer]["title"] = "contact researcher@example.org"
    elif name == "new_source_null":
        new["versions"][newer]["source"] = None
    elif name == "new_source_secret":
        new["versions"][newer]["source"] = "contact researcher@example.org"
    elif name == "new_kind_list":
        new["versions"][newer]["kind"] = ["paper_metadata"]
    elif name == "new_kind_unknown":
        new["versions"][newer]["kind"] = "fictional"
    elif name == "new_kind_source_mismatch":
        new["versions"][newer]["kind"] = "community"
    elif name == "new_published_invalid":
        new["versions"][newer]["published_at"] = "not a timestamp"
    elif name == "new_published_future_source_reported":
        new["versions"][newer]["published_at"] = "2031-01-01T10:00:00+00:00"
    elif name == "new_primary_credential_url":
        new["versions"][newer]["url"] = "https://username:password@example.org/"
    elif name == "new_primary_file_url":
        new["versions"][newer]["url"] = "file:///etc/passwd"
    elif name == "new_links_object":
        new["versions"][newer]["links"] = {}
    elif name == "new_link_file_url":
        new["versions"][newer]["links"] = [{"kind": "github", "url": "file:///etc/passwd"}]
    elif name == "new_link_extra_key":
        new["versions"][newer]["links"] = [
            {"kind": "github", "url": "https://example.org/repo", "other": "invalid"}
        ]
    elif name == "new_link_duplicate_kind":
        new["versions"][newer]["links"] = [
            {"kind": "github", "url": "https://example.org/repo"},
            {"kind": "github", "url": "https://example.org/another"},
        ]
    elif name == "new_link_unsorted":
        new["versions"][newer]["links"] = [
            {"kind": "project", "url": "https://example.org/p"},
            {"kind": "discussion", "url": "https://example.org/d"},
        ]
    elif name == "new_link_unsupported_kind":
        new["versions"][newer]["links"] = [{"kind": "other", "url": "https://example.org/repo"}]
    elif name == "new_valid_sorted_links":
        new["versions"][newer]["links"] = [
            {"kind": "discussion", "url": "https://example.org/d"},
            {"kind": "github", "url": "https://example.org/g"},
            {"kind": "project", "url": "https://example.org/p"},
        ]
    elif name == "new_captured_body_secret":
        source = "contact researcher@example.org"
        del new["bodies"][sha(b"third")]
        new["bodies"][sha(source.encode())] = source
        new["versions"][newer]["body_sha"] = sha(source.encode())
    elif name == "new_item_secret":
        new["versions"][newer]["item_id"] = "contact researcher@example.org"
        new["entities"]["contact researcher@example.org"] = [newer]
        new["entities"]["item:a"].remove(newer)
        new["counts"]["identities"] += 1
    elif name == "new_omission_exceeds_bound":
        new["counts"]["omitted_unsafe_links"] = 9
    elif name == "no_new_versions_omission_growth":
        new = copy.deepcopy(old)
        new["snapshots"].append(snapshot(3, 1))
        new["versions"][b]["captures"].append(2)
        new["counts"]["memberships"] += 1
        r["observation_count"] = 1
        new["counts"]["omitted_unsafe_links"] = 1
    elif name == "new_omission_at_bound":
        new["counts"]["omitted_unsafe_links"] = 8
    elif name in ("valid_reobserved_and_new_versions", "nonfinite_or_duplicate_json"):
        pass
    else:
        raise AssertionError(name)
    o, n, rb = encoded(old), encoded(new), canonical(r)
    if name == "nonfinite_or_duplicate_json":
        rb = b'{"stage_receipt_sha256":"x","stage_receipt_sha256":NaN}'
    return (o, pins.get("old", sha(o)), n, pins.get("new", sha(n)), rb, pins.get("receipt", sha(rb)))


class AppendTest(unittest.TestCase):
    def test_public_policy_pins(self):
        root = pathlib.Path(__file__).resolve().parents[2]
        self.assertEqual(
            sha((root / "ledger.py").read_bytes()),
            "432e3fc4e36935f72ed8a441228868bfb97ed1a5ec0669f551b8ee6d7ff7ee49",
        )
        self.assertEqual(
            sha((root / "preview/explorer/export_corpus.py").read_bytes()),
            "28d2663a0261184e7349afd87f36b4fa1d283cf487cd75387e814120b67294e5",
        )
        self.assertEqual(
            sha(pathlib.Path(__file__).with_name("fixture.json").read_bytes()),
            "5939e5f6367e85179220c5823d7b72953290bf5796c2f339f5a99ecef0615480",
        )

    def test_predeclared(self):
        fixture = json.loads(pathlib.Path(__file__).with_name("fixture.json").read_bytes())
        for row in fixture["cases"]:
            name = row["name"]
            with self.subTest(name=name):
                args = case(name)
                if row["ok"]:
                    result = verify_append(*args)
                    self.assertEqual(result["decision"], "HOLD")
                    self.assertFalse(result["publication_eligible"])
                    self.assertFalse(result["source_authentication"])
                    self.assertTrue(result["prior_projection_unchanged"])
                    if name != "valid_empty_degraded_capture":
                        self.assertEqual(
                            (
                                result["new_memberships"],
                                result["reobserved_exact_observations"],
                                result["new_observation_ids"],
                            ),
                            (3, 1, 2),
                        )
                    else:
                        self.assertEqual(result["new_memberships"], 0)
                    self.assertEqual(result, verify_append(*args))
                else:
                    with self.assertRaises(Hold):
                        verify_append(*args)
                # Pure validation cannot overwrite previous bytes.
                self.assertEqual(args, case(name))


if __name__ == "__main__":
    unittest.main()
