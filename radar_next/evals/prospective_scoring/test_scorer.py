import tempfile
import unittest
from pathlib import Path

import scorer as s

n = s.n


class FakeGit:
    def __init__(self):
        self.objects = {}

    def object_bytes(self, oid, kind):
        assert kind == "blob"
        return self.objects[oid]

    def object_binding(self, stage):
        assert stage["blob_sha1"] in self.objects

    def ancestor(self, first, second):
        if int(first, 16) > int(second, 16):
            raise ValueError("reverse ancestry")


def cases():
    bound = {}
    r = {a: {} for a in s.ARM}
    for day in n.DAYS:
        for i in range(12):
            q = f"{day}:{i}"
            kind = "positive" if i < 10 else "negative"
            g = [q + ":gold"] if kind == "positive" else []
            bound[q] = {
                "day": day,
                "stratum": "paper_fact" if kind == "positive" else "negative",
                "kind": kind,
                "scoreable": True,
                "gold": g,
                "forbidden": [q + ":future"] if i == 10 else [],
                "distractors": [],
            }
            r["baseline"][q] = g if i < 8 else []
            r["candidate"][q] = g
    return bound, r


def stage(git, root, name, serial):
    b = n.sha(name.encode()).encode()
    p = root / name
    p.write_bytes(b)
    oid = n.blob_sha(b)
    git.objects[oid] = b
    meta = {
        "commit": f"{serial:040x}",
        "tree": "f" * 40,
        "path": name,
        "blob_sha1": oid,
        "payload_sha256": n.sha(b),
        "service_observed_at": "2027-01-04T18:00:00Z",
        "service_evidence_sha256": "a" * 64,
    }
    return meta, p


class Tests(unittest.TestCase):
    def test_paired_metrics_and_negative_safety(self):
        b, r = cases()
        result = s.calculate(b, r, [], 0)
        self.assertEqual(result["retrieval_gate"], "LOCAL_METRIC_GATE_ONLY")
        self.assertEqual(result["positive"]["candidate"]["at_k"]["10"]["all_gold_count"], 30)
        self.assertEqual(result["paired"]["wins"], 6)
        self.assertEqual(result["negative_retrieval_safety"]["candidate"]["safe_count"], 6)
        self.assertFalse(result["publication_eligible"])
        self.assertEqual(result["semantic_gate"], "unassessed")
        q = next(q for q, g in b.items() if g["forbidden"])
        r["candidate"][q] = b[q]["forbidden"]
        result = s.calculate(b, r, [], 0)
        self.assertEqual(result["retrieval_gate"], "REJECT_HARD_FAILURE")
        self.assertEqual(result["negative_retrieval_safety"]["candidate"]["safe_count"], 5)

    def test_context_requires_differing_and_full_literals(self):
        refs = [{"observation_id": "old"}, {"observation_id": "new"}]
        with self.assertRaisesRegex(ValueError, "differing full literal"):
            s.require_differing_full_field(refs, {("old", "source"): "same", ("new", "source"): "same"})
        s.require_differing_full_field(
            refs,
            {("old", "signals.label"): "before", ("new", "signals.label"): "after"},
        )
        with self.assertRaisesRegex(ValueError, "full exact"):
            s.require_future_full_fields(["future"], {("future", "id"): "synthetic"})
        s.require_future_full_fields(
            ["future"],
            {
                ("future", "id"): "synthetic",
                ("future", "fetched"): "2030-01-01T00:00:00Z",
            },
        )

    def test_fabricated_eligible_reorder_fails_exact_replay(self):
        frozen = {
            a: [
                {
                    "query_id": "q",
                    "ranked": [{"observation_id": "a"}, {"observation_id": "b"}],
                }
            ]
            for a in s.ARM
        }
        replayed = {
            a: [
                {
                    "query_id": "q",
                    "ranked": [{"observation_id": "a"}, {"observation_id": "b"}],
                }
            ]
            for a in s.ARM
        }
        self.assertEqual(s.replay_mismatches(frozen, replayed), [])
        frozen["candidate"][0]["ranked"].reverse()
        self.assertEqual(
            s.replay_mismatches(frozen, replayed),
            [
                {
                    "arm": "candidate",
                    "query_id": "q",
                    "failure": "exact_pinned_ranker_replay_mismatch",
                }
            ],
        )

    def test_shortfall_and_low_grade(self):
        b, r = cases()
        self.assertEqual(
            s.calculate(b, r, ["blocked"], 1)["retrieval_gate"],
            "INCONCLUSIVE_SHORTFALL",
        )
        q = next(q for q, g in b.items() if g["kind"] == "positive")
        b[q]["scoreable"] = False
        self.assertEqual(s.calculate(b, r, [], 0)["retrieval_gate"], "INCONCLUSIVE_SHORTFALL")
        b, r = cases()
        r["candidate"] = r["baseline"].copy()
        self.assertEqual(s.calculate(b, r, [], 0)["retrieval_gate"], "GATES_NOT_MET")

    def test_sealed_exact_bytes_and_zero_pin(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            git = FakeGit()
            plan = {"days": {}}
            roster = {}
            gold = {}
            for i, d in enumerate(n.DAYS):
                a, roster[d] = stage(git, root, d + "-roster", 2 * i + 1)
                b, gold[d] = stage(git, root, d + "-gold", 2 * i + 2)
                plan["days"][d] = {"roster": a, "gold": b}
            self.assertEqual(len(s.sealed_bytes(git, plan, roster, gold)), 6)
            gold[n.DAYS[-1]].write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError, "SHA mismatch"):
                s.sealed_bytes(git, plan, roster, gold)
            plan["days"][n.DAYS[0]]["gold"]["payload_sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "SHA mismatch"):
                s.sealed_bytes(git, plan, roster, gold)

    def test_prediction_freeze_order_and_exact_bytes(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            git = FakeGit()
            last, _ = stage(git, root, "gold", 5)
            plan = {"days": {n.DAYS[-1]: {"gold": last}}}
            pp = {"schema_version": 1, "stage_plan_sha256": "a" * 64, "predictions": {}}
            paths = {}
            for i, a in enumerate(s.ARM):
                pp["predictions"][a], paths[a] = stage(git, root, a, 6 + i)
            self.assertEqual(set(s.freeze_predictions(git, plan, "a" * 64, pp, paths)), set(s.ARM))
            pp["predictions"]["candidate"]["commit"] = "0" * 39 + "4"
            with self.assertRaisesRegex(ValueError, "reverse ancestry"):
                s.freeze_predictions(git, plan, "a" * 64, pp, paths)


if __name__ == "__main__":
    unittest.main()
