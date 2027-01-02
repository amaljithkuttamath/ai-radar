import json
import unittest

from contract import (
    canonical_digest,
    sha_bytes,
    validate_dataset,
    validate_gold,
    verify_chain,
    PHASES,
    calibration_grid,
)


def fixture():
    ds = {
        "profile": "synthetic_contract_test_only",
        "arm_roster": ["fictional", "retrieval_plus_review"],
        "families": [],
        "sources": [],
        "spans": [],
        "cases": [],
    }
    gold = {"target": [], "local": []}
    actors = [
        {"actor_id": "fictional-A", "roles": ["gold_annotator"]},
        {"actor_id": "fictional-B", "roles": ["gold_annotator"]},
        {"actor_id": "fictional-C", "roles": ["gold_adjudicator"]},
    ]

    def label(verdict, spans):
        return {
            "verdict": verdict,
            "annotations": [
                {"actor_id": a, "verdict": verdict, "reason": "synthetic"}
                for a in ("fictional-A", "fictional-B")
            ],
            "adjudicator_id": "fictional-C",
            "adjudication_reason": "synthetic",
            "sufficient_span_ids": spans,
            "attribution": "uncertain_or_not_applicable",
            "material_components": [],
            "qualifier_mapping": [],
            "relation_mapping": [],
            "counterevidence_span_ids": [],
            "independence_reason": "synthetic",
        }

    for split in ("development", "calibration", "sealed_test"):
        fid = "fictional:" + split
        source = fid + ":source"
        observation = fid + ":obs"
        body = "Fictional example, no real evidence.\n"
        bh = sha_bytes(body.encode())
        ds["families"].append({"family_id": fid, "split": split, "members": [source]})
        ds["sources"].append(
            {
                "observation_id": observation,
                "family_id": fid,
                "source_id": source,
                "version_id": "v1",
                "canonical_url": "https://example.invalid/fictional",
                "source_class": "synthetic",
                "body": body,
                "body_sha256": bh,
                "published_at_reported": "2025-01-01T00:00:00Z",
                "version_existed_at_evidenced": "2025-01-01T00:00:00Z",
                "captured_at": "2025-01-02T00:00:00Z",
                "version_existence_receipt": "fictional receipt",
                "version_existence_receipt_sha256": sha_bytes(b"fictional receipt"),
            }
        )
        sid = fid + ":span"
        ds["spans"].append(
            {
                "span_id": sid,
                "observation_id": observation,
                "body_sha256": bh,
                "start": 0,
                "end": len(body),
                "span_sha256": bh,
            }
        )
        for i, verdict in enumerate(("entailed", "insufficient")):
            cid = fid + str(i)
            pid = cid + ":packet"
            ds["cases"].append(
                {
                    "case_id": cid,
                    "family_id": fid,
                    "split": split,
                    "publication_as_of": "2025-01-01T00:00:00Z",
                    "claim_text": "Fictional claim",
                    "high_impact": False,
                    "variant_kind": f"fixture-{i}",
                    "target_span_ids": [sid],
                    "packets": [
                        {
                            "packet_id": pid,
                            "arm_id": "fictional",
                            "expected_ineligible": True,
                            "span_ids": [],
                        },
                        {
                            "packet_id": pid + ":candidate",
                            "arm_id": "retrieval_plus_review",
                            "expected_ineligible": False,
                            "span_ids": [sid],
                        },
                    ],
                }
            )
            # Common target entails case 0, while empty supplied packet is insufficient.
            gold["target"].append(dict(label(verdict, [sid] if i == 0 else []), case_id=cid))
            gold["local"].append(dict(label("insufficient", []), packet_id=pid))
            gold["local"].append(dict(label(verdict, [sid] if i == 0 else []), packet_id=pid + ":candidate"))
    return ds, gold, actors


def artifacts_and_chain(ds=None, gold=None, actors=None, threshold_policy="locked_threshold"):
    if ds is None:
        ds, gold, actors = fixture()

    def bytes_(x):
        return json.dumps(x, sort_keys=True).encode()

    artifacts = {
        "preregistration.json": bytes_({"profile": ds["profile"]}),
        "protocol.json": b'{"synthetic":true}',
        "dataset.json": bytes_(ds),
        "actors.json": bytes_(actors),
        "gold.json": bytes_(gold),
    }
    rows = []
    targets = {r["case_id"]: r for r in gold["target"]}
    locals_ = {r["packet_id"]: r for r in gold["local"]}
    for c in ds["cases"]:
        if c["split"] != "calibration":
            continue
        for p in c["packets"]:
            tg = targets[c["case_id"]]
            lg = locals_[p["packet_id"]]
            accept = (
                p["arm_id"] == "retrieval_plus_review"
                and lg["verdict"] == "entailed"
                and threshold_policy == "locked_threshold"
            )
            rows.append(
                dict(
                    packet_id=p["packet_id"],
                    case_id=c["case_id"],
                    arm_id=p["arm_id"],
                    packet_sha256=canonical_digest(p),
                    target_gold_sha256=canonical_digest(tg),
                    local_gold_sha256=canonical_digest(lg),
                    verdict="entailed" if accept else "hold",
                    review_agreement=accept,
                    accepted_support=accept,
                    material_components=[],
                    score=0.7 if accept else None,
                    sufficient_span_ids=lg["sufficient_span_ids"] if accept else [],
                    qualifier_mapping=[],
                    relation_mapping=[],
                    attribution=lg["attribution"],
                )
            )
    cal = {
        "split": "calibration",
        "dataset_sha256": sha_bytes(artifacts["dataset.json"]),
        "gold_sha256": sha_bytes(artifacts["gold.json"]),
        "scored_rows": rows,
    }
    cal["grid"], cal["arm_counts"] = calibration_grid(ds, gold, cal, return_arm_counts=True)
    artifacts["calibration.json"] = bytes_(cal)
    artifacts["threshold.json"] = bytes_(
        {
            "policy": threshold_policy,
            "value": 0.7 if threshold_policy == "locked_threshold" else None,
            "gold_sha256": sha_bytes(artifacts["gold.json"]),
            "calibration_sha256": sha_bytes(artifacts["calibration.json"]),
        }
    )
    stages = [
        ("preregistration.json", "protocol.json"),
        ("dataset.json", "actors.json"),
        ("gold.json",),
        ("threshold.json", "calibration.json"),
    ]
    chain = []
    hashes = {}
    parent = None
    for phase, files in zip(PHASES, stages):
        hashes.update({f: sha_bytes(artifacts[f]) for f in files})
        row = {"phase": phase, "previous_receipt_sha256": parent, "artifact_sha256": dict(hashes)}
        row["receipt_sha256"] = canonical_digest(row)
        parent = row["receipt_sha256"]
        chain.append(row)
    return artifacts, chain, parent


class ContractTest(unittest.TestCase):
    def test_full_local_chain_synthetic(self):
        a, c, h = artifacts_and_chain()
        self.assertEqual(verify_chain(c, a, h)["phase"], "threshold_frozen")
        with self.assertRaisesRegex(ValueError, "synthetic fixture"):
            verify_chain(c, a, h, requested_phase="test_predictions")

    def test_missing_phase(self):
        a, c, _ = artifacts_and_chain()
        with self.assertRaisesRegex(ValueError, "gold and threshold"):
            verify_chain(c[:3], a, c[2]["receipt_sha256"], requested_phase="test_predictions")

    def test_artifact_tamper(self):
        a, c, h = artifacts_and_chain()
        a["gold.json"] += b" "
        with self.assertRaisesRegex(ValueError, "artifact digest mismatch"):
            verify_chain(c, a, h)

    def test_wrong_external_head(self):
        a, c, _ = artifacts_and_chain()
        with self.assertRaisesRegex(ValueError, "head digest mismatch"):
            verify_chain(c, a, "0" * 64)

    def test_cross_family_alias(self):
        d, _, _ = fixture()
        d["families"][1]["members"].append(d["families"][0]["members"][0])
        with self.assertRaisesRegex(ValueError, "shared family"):
            validate_dataset(d)

    def test_wrong_split_count(self):
        d, _, _ = fixture()
        d["families"][0]["split"] = "calibration"
        with self.assertRaisesRegex(ValueError, "fixed family"):
            validate_dataset(d)

    def test_wrong_span_hash(self):
        d, _, _ = fixture()
        d["spans"][0]["span_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "span digest"):
            validate_dataset(d)

    def test_future_target(self):
        d, _, _ = fixture()
        d["cases"][0]["publication_as_of"] = "2024-01-01T00:00:00Z"
        with self.assertRaisesRegex(ValueError, "target future"):
            validate_dataset(d)

    def test_gold_roles_and_local_distinction(self):
        d, g, a = fixture()
        validate_gold(d, g, a)
        g["local"][0]["verdict"] = "entailed"
        g["local"][0]["sufficient_span_ids"] = d["cases"][0]["target_span_ids"]
        with self.assertRaisesRegex(ValueError, "non-packet"):
            validate_gold(d, g, a)

    def test_annotation_conflict(self):
        d, g, a = fixture()
        a[0]["roles"].append("system_author")
        with self.assertRaisesRegex(ValueError, "role conflict"):
            validate_gold(d, g, a)

    def test_same_annotator(self):
        d, g, a = fixture()
        g["target"][0]["annotations"][1]["actor_id"] = "fictional-A"
        with self.assertRaisesRegex(ValueError, "not distinct"):
            validate_gold(d, g, a)

    def test_quota(self):
        d, g, a = fixture()
        g["target"][0]["verdict"] = "insufficient"
        with self.assertRaisesRegex(ValueError, "quotas"):
            validate_gold(d, g, a)

    def test_real_shaped_synthetic_sources_blocked(self):
        d, _, _ = fixture()
        d["profile"] = "protocol_v0.2.1"
        d["arm_roster"] = [
            "literal_only",
            "ordinary_llm_equal_budget",
            "claim_only_control",
            "shuffled_evidence_control",
            "oracle_evidence",
            "retrieval_plus_review",
        ]
        first = d["families"][0]
        d["families"] = [first]
        for split, count in (("development", 11), ("calibration", 12), ("sealed_test", 24)):
            for i in range(count):
                fid = f"fixture:{split}:{i}"
                d["families"].append({"family_id": fid, "split": split, "members": [fid + ":source"]})
        d["sources"] = d["sources"][:1]
        with self.assertRaisesRegex(ValueError, "synthetic source in real"):
            validate_dataset(d)

    def test_forged_grid_even_rehashed_receipts_rejected(self):
        a, c, h = artifacts_and_chain()
        cal = json.loads(a["calibration.json"])
        cal["grid"][7]["accepted"] = 9999
        a["calibration.json"] = json.dumps(cal, sort_keys=True).encode()
        t = json.loads(a["threshold.json"])
        t["calibration_sha256"] = sha_bytes(a["calibration.json"])
        a["threshold.json"] = json.dumps(t, sort_keys=True).encode()
        final = c[-1]
        final["artifact_sha256"]["calibration.json"] = sha_bytes(a["calibration.json"])
        final["artifact_sha256"]["threshold.json"] = sha_bytes(a["threshold.json"])
        final["receipt_sha256"] = canonical_digest({k: v for k, v in final.items() if k != "receipt_sha256"})
        with self.assertRaisesRegex(ValueError, "grid is not recomputed"):
            verify_chain(c, a, final["receipt_sha256"])

    def test_rehashed_ineligible_declared_acceptance_blocks_threshold(self):
        d, g, _ = fixture()
        a, c, _ = artifacts_and_chain()
        cal = json.loads(a["calibration.json"])
        row = next(
            r for r in cal["scored_rows"] if r["arm_id"] == "retrieval_plus_review" and r["verdict"] == "hold"
        )
        row["accepted_support"] = True
        cal["grid"], cal["arm_counts"] = calibration_grid(d, g, cal, return_arm_counts=True)
        self.assertEqual(cal["arm_counts"]["retrieval_plus_review"]["accepted"], 2)
        self.assertEqual(cal["arm_counts"]["retrieval_plus_review"]["incorrect_accepted_proofs"], 1)
        self.assertEqual(cal["grid"][7]["accepted"], 1)
        self.assertEqual(cal["grid"][7]["candidate_process_violations"], 1)
        a["calibration.json"] = json.dumps(cal, sort_keys=True).encode()
        t = json.loads(a["threshold.json"])
        t["calibration_sha256"] = sha_bytes(a["calibration.json"])
        a["threshold.json"] = json.dumps(t, sort_keys=True).encode()
        final = c[-1]
        final["artifact_sha256"]["calibration.json"] = sha_bytes(a["calibration.json"])
        final["artifact_sha256"]["threshold.json"] = sha_bytes(a["threshold.json"])
        final["receipt_sha256"] = canonical_digest({k: v for k, v in final.items() if k != "receipt_sha256"})
        with self.assertRaisesRegex(ValueError, "recorded candidate acceptance inconsistent"):
            verify_chain(c, a, final["receipt_sha256"])

    def test_threshold_grid_records_declared_policy_mismatches(self):
        d, g, _ = fixture()
        a, _, _ = artifacts_and_chain()
        cal = json.loads(a["calibration.json"])
        grid = calibration_grid(d, g, cal)
        self.assertEqual([r["candidate_process_violations"] for r in grid], [0] * 8 + [1] * 3)

    def test_unknown_phase(self):
        a, c, h = artifacts_and_chain()
        with self.assertRaisesRegex(ValueError, "unknown requested phase"):
            verify_chain(c, a, h, requested_phase="test_prediction")

    def test_duplicate_span_and_blank_version(self):
        d, _, _ = fixture()
        d["sources"][0]["version_id"] = " "
        with self.assertRaisesRegex(ValueError, "invalid version"):
            validate_dataset(d)
        d, _, _ = fixture()
        p = d["cases"][0]["packets"][1]
        p["span_ids"] *= 2
        with self.assertRaisesRegex(ValueError, "duplicate packet span"):
            validate_dataset(d)

    def test_incomplete_arm_roster(self):
        d, _, _ = fixture()
        d["cases"][0]["packets"].pop()
        with self.assertRaisesRegex(ValueError, "incomplete case arm"):
            validate_dataset(d)

    def test_calibration_missing_rows(self):
        d, g, _ = fixture()
        a, _, _ = artifacts_and_chain()
        cal = json.loads(a["calibration.json"])
        cal["scored_rows"].pop()
        with self.assertRaisesRegex(ValueError, "incomplete calibration"):
            calibration_grid(d, g, cal)

    def test_calibration_counts_derived(self):
        d, g, _ = fixture()
        a, _, _ = artifacts_and_chain()
        cal = json.loads(a["calibration.json"])
        grid = calibration_grid(d, g, cal)
        self.assertEqual([r["accepted"] for r in grid], [1] * 8 + [0] * 3)
        self.assertEqual(max(r["accepted"] for r in grid), 1)

    def test_unknown_actor_role(self):
        d, g, a = fixture()
        a[0]["roles"].append("secret_operator")
        with self.assertRaisesRegex(ValueError, "unknown actor role"):
            validate_gold(d, g, a)

    def test_human_only_chain_is_valid_but_not_auto(self):
        a, c, h = artifacts_and_chain(threshold_policy="human_only")
        self.assertEqual(verify_chain(c, a, h)["phase"], "threshold_frozen")


if __name__ == "__main__":
    unittest.main()
