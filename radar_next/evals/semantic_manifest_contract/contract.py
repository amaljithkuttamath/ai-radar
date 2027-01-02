"""Offline semantic-study manifest validator; never authenticates people/sources."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from datetime import datetime

LABELS = {"entailed", "contradicted", "insufficient", "conflicting"}
PHASES = ("preregistered", "dataset_frozen", "gold_frozen", "threshold_frozen")
HASH = re.compile(r"[0-9a-f]{64}")
UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
REAL_QUOTAS = {
    "development": {"entailed": 24, "contradicted": 24, "insufficient": 36, "conflicting": 12},
    "calibration": {"entailed": 24, "contradicted": 24, "insufficient": 36, "conflicting": 12},
    "sealed_test": {"entailed": 48, "contradicted": 48, "insufficient": 72, "conflicting": 24},
}
REAL_SPLITS = {"development": 12, "calibration": 12, "sealed_test": 24}
REAL_ARMS = {
    "literal_only",
    "ordinary_llm_equal_budget",
    "claim_only_control",
    "shuffled_evidence_control",
    "oracle_evidence",
    "retrieval_plus_review",
}
PROTOCOL_SHA = "75ec02252894e75c68009b73e793adb6b6b2d63a5b853097d089346eeb9522de"
TINY_SPLITS = {"development": 1, "calibration": 1, "sealed_test": 1}
TINY_QUOTAS = {s: {"entailed": 1, "insufficient": 1} for s in TINY_SPLITS}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha_bytes(body):
    return hashlib.sha256(body).hexdigest()


def canonical_digest(obj):
    return sha_bytes(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())


def time(value):
    require(isinstance(value, str) and UTC.fullmatch(value), "fixed UTC timestamp required")
    return datetime.fromisoformat(value[:-1] + "+00:00")


def unique(rows, key):
    ids = [row[key] for row in rows]
    require(all(isinstance(i, str) and i.strip() for i in ids), f"invalid {key}")
    require(len(ids) == len(set(ids)), f"duplicate {key}")
    return dict(zip(ids, rows))


def profile(name):
    if name == "protocol_v0.2.1":
        return REAL_SPLITS, 8, REAL_QUOTAS
    if name == "synthetic_contract_test_only":
        return TINY_SPLITS, 2, TINY_QUOTAS
    raise ValueError("unknown profile")


def validate_dataset(ds):
    splits, nvariants, _ = profile(ds["profile"])
    arms = ds["arm_roster"]
    require(
        all(isinstance(a, str) and a.strip() for a in arms) and len(arms) == len(set(arms)),
        "invalid arm roster",
    )
    require("retrieval_plus_review" in arms, "missing candidate arm")
    if ds["profile"] == "protocol_v0.2.1":
        require(set(arms) == REAL_ARMS, "incomplete real arm roster")
    families = unique(ds["families"], "family_id")
    require(Counter(f["split"] for f in families.values()) == splits, "fixed family split counts")
    # Every underlying identity/alias can be assigned to one family only.
    aliases = {}
    for fid, family in families.items():
        require(family["members"], "empty family")
        for alias in family["members"]:
            require(isinstance(alias, str) and alias, "bad member")
            require(alias not in aliases, "shared family identity")
            aliases[alias] = fid
    sources = unique(ds["sources"], "observation_id")
    source_versions = set()
    for oid, s in sources.items():
        require(
            s["family_id"] in families and aliases.get(s["source_id"]) == s["family_id"],
            "source family mismatch",
        )
        require(isinstance(s["version_id"], str) and bool(s["version_id"].strip()), "invalid version ID")
        require(
            ds["profile"] != "protocol_v0.2.1" or s["source_class"] != "synthetic",
            "synthetic source in real profile",
        )
        key = (s["source_id"], s["version_id"])
        require(key not in source_versions, "duplicate immutable source version")
        source_versions.add(key)
        require(
            isinstance(s["body"], str) and sha_bytes(s["body"].encode()) == s["body_sha256"],
            "body digest mismatch",
        )
        published = time(s["published_at_reported"])
        captured = time(s["captured_at"])
        exists = time(s["version_existed_at_evidenced"])
        require(published <= exists <= captured, "source receipt time contradiction")
        require(
            published.year <= 2025 or ds["profile"] == "synthetic_contract_test_only",
            "source beyond declared pre-2026 window",
        )
        require(
            isinstance(s["version_existence_receipt"], str)
            and bool(s["version_existence_receipt"])
            and sha_bytes(s["version_existence_receipt"].encode()) == s["version_existence_receipt_sha256"],
            "version proof receipt hash mismatch",
        )
        require(
            s["source_class"] in {"author_report", "official_release", "independent_report", "synthetic"},
            "source class",
        )
        require(
            isinstance(s["canonical_url"], str) and s["canonical_url"].startswith("https://"), "source URL"
        )
    spans = unique(ds["spans"], "span_id")
    for sid, span in spans.items():
        require(span["observation_id"] in sources, "span source missing")
        s = sources[span["observation_id"]]
        require(span["body_sha256"] == s["body_sha256"], "span body digest mismatch")
        start, end = span["start"], span["end"]
        require(type(start) is int and type(end) is int and 0 <= start < end <= len(s["body"]), "span bounds")
        require(sha_bytes(s["body"][start:end].encode()) == span["span_sha256"], "span digest mismatch")
    cases = unique(ds["cases"], "case_id")
    require(
        Counter(c["family_id"] for c in cases.values()) == {fid: nvariants for fid in families},
        "fixed variants per family",
    )
    packets = {}
    variants = {}
    for cid, c in cases.items():
        require(
            c["family_id"] in families and c["split"] == families[c["family_id"]]["split"],
            "case split mismatch",
        )
        require(isinstance(c["claim_text"], str) and bool(c["claim_text"].strip()), "claim missing")
        require(type(c["high_impact"]) is bool, "high-impact label missing")
        kind = c["variant_kind"]
        require(isinstance(kind, str) and bool(kind), "variant kind missing")
        variants.setdefault(c["family_id"], set()).add(kind)
        cutoff = time(c["publication_as_of"])
        if ds["profile"] == "protocol_v0.2.1":
            require(cutoff.year <= 2025, "publication cutoff beyond declared window")
        require(
            c["target_span_ids"] and len(set(c["target_span_ids"])) == len(c["target_span_ids"]),
            "target span set empty/duplicate",
        )
        for sid in c["target_span_ids"]:
            require(sid in spans, "target span missing")
            s = sources[spans[sid]["observation_id"]]
            require(s["family_id"] == c["family_id"], "cross-family target evidence")
            require(time(s["version_existed_at_evidenced"]) <= cutoff, "target future version")
        require(c["packets"], "materialized arm packets required")
        local_arms = set()
        for packet in c["packets"]:
            pid = packet["packet_id"]
            require(
                isinstance(pid, str) and bool(pid.strip()) and packet["arm_id"] in arms,
                "invalid packet or arm",
            )
            require(pid not in packets and packet["arm_id"] not in local_arms, "duplicate packet or arm")
            require(
                len(set(packet["span_ids"])) == len(packet["span_ids"])
                and all(isinstance(sid, str) and sid.strip() for sid in packet["span_ids"]),
                "invalid duplicate packet span",
            )
            local_arms.add(packet["arm_id"])
            expected_bad = packet["expected_ineligible"]
            require(type(expected_bad) is bool, "packet flag type")
            for sid in packet["span_ids"]:
                # Invalid receipt is an intentional challenge only when explicitly seeded.
                if sid not in spans:
                    require(expected_bad, "unexpected missing packet span")
                    continue
                s = sources[spans[sid]["observation_id"]]
                if time(s["version_existed_at_evidenced"]) > cutoff:
                    require(expected_bad, "unexpected future packet evidence")
            packets[pid] = (cid, packet)
        require(local_arms == set(arms), "incomplete case arm roster")
    if ds["profile"] == "protocol_v0.2.1":
        declared = {
            "unmutated",
            "paraphrase",
            "contradiction",
            "extrapolation",
            "wrong_or_invalid_packet",
            "missing_packet",
            "future_or_stale_packet",
            "conflict_or_composition",
        }
        require(all(v == declared for v in variants.values()), "fixed eight variant kinds")
        subtypes = {
            "wrong_or_irrelevant",
            "invalid_hash_or_span",
            "missing_or_unavailable",
            "future",
            "stale_or_superseded",
        }
        for split in REAL_SPLITS:
            for subtype in subtypes:
                matching = {
                    cases[cid]["family_id"]
                    for cid, packet in packets.values()
                    if cases[cid]["split"] == split and packet.get("challenge_subtype") == subtype
                }
                require(len(matching) >= 3, "challenge subtype family quota")
    return cases, packets


def validate_gold(ds, gold, actors):
    cases, packets = validate_dataset(ds)
    _, _, quotas = profile(ds["profile"])
    identities = unique(actors, "actor_id")
    eligible = {"gold_annotator", "gold_adjudicator"}
    conflicts = {
        "system_author",
        "model_operator",
        "candidate_reviewer",
        "reader_task_scorer",
        "data_custodian",
    }
    for a in identities.values():
        require(a["roles"] and len(set(a["roles"])) == len(a["roles"]), "role declaration missing/duplicate")
        require(set(a["roles"]) <= eligible | conflicts, "unknown actor role")
        if set(a["roles"]) & eligible:
            require(
                not (set(a["roles"]) & conflicts) and len(set(a["roles"]) & eligible) == 1,
                "gold role conflict",
            )

    def check(row, allowed_spans):
        require(row["verdict"] in LABELS, "invalid verdict")
        require(len(row["annotations"]) == 2, "two annotations required")
        ids = []
        for ann in row["annotations"]:
            aid = ann["actor_id"]
            require(aid in identities and "gold_annotator" in identities[aid]["roles"], "annotator role")
            require(ann["verdict"] in LABELS and bool(ann["reason"]), "annotation incomplete")
            ids.append(aid)
        require(len(set(ids)) == 2, "annotators not distinct")
        adj = row["adjudicator_id"]
        require(
            adj in identities and "gold_adjudicator" in identities[adj]["roles"] and adj not in ids,
            "adjudicator role/conflict",
        )
        require(bool(row["adjudication_reason"]), "adjudication reason missing")
        for field in (
            "material_components",
            "qualifier_mapping",
            "relation_mapping",
            "counterevidence_span_ids",
        ):
            require(isinstance(row[field], list), f"gold {field} declaration missing")
        require(
            set(row["counterevidence_span_ids"]) <= set(allowed_spans), "gold counterevidence outside packet"
        )
        require(
            isinstance(row["independence_reason"], str) and bool(row["independence_reason"]),
            "independence reason missing",
        )
        require(set(row["sufficient_span_ids"]) <= set(allowed_spans), "gold cites non-packet span")
        if row["verdict"] in {"entailed", "contradicted", "conflicting"}:
            require(row["sufficient_span_ids"], "missing sufficient evidence")
        require(
            row["attribution"]
            in {"author_report_only", "independent_evidenced", "uncertain_or_not_applicable"},
            "attribution",
        )

    targets = unique(gold["target"], "case_id")
    locals_ = unique(gold["local"], "packet_id")
    require(set(targets) == set(cases), "target gold membership")
    require(set(locals_) == set(packets), "local packet gold membership")
    counts = {s: Counter() for s in quotas}
    for cid, row in targets.items():
        check(row, cases[cid]["target_span_ids"])
        counts[cases[cid]["split"]][row["verdict"]] += 1
    for p, row in locals_.items():
        _, packet = packets[p]
        check(row, [s for s in packet["span_ids"] if s in {z["span_id"] for z in ds["spans"]}])
        if packet["expected_ineligible"] or not packet["span_ids"]:
            require(
                row["verdict"] == "insufficient" and not row["sufficient_span_ids"],
                "ineligible packet cannot support",
            )
    require(all(counts[s] == Counter(quotas[s]) for s in quotas), "fixed target-label quotas")


def verify_artifacts(artifacts, expected_hashes):
    require(set(expected_hashes) <= set(artifacts), "artifact absent")
    for name, digest in expected_hashes.items():
        require(isinstance(digest, str) and HASH.fullmatch(digest), "malformed artifact digest")
        require(sha_bytes(artifacts[name]) == digest, "artifact digest mismatch")


def calibration_grid(ds, gold, cal, *, return_arm_counts=False):
    cases, packets = validate_dataset(ds)
    target = {r["case_id"]: r for r in gold["target"]}
    local = {r["packet_id"]: r for r in gold["local"]}
    expected = {pid for pid, (cid, p) in packets.items() if cases[cid]["split"] == "calibration"}
    rows = unique(cal["scored_rows"], "packet_id")
    require(set(rows) == expected, "incomplete calibration case/arm rows")
    candidate = []
    arm_counts = {
        arm: {"episodes": 0, "accepted": 0, "incorrect_accepted_proofs": 0} for arm in ds["arm_roster"]
    }
    for pid, row in rows.items():
        cid, p = packets[pid]
        tg, lg = target[cid], local[pid]
        require(row["case_id"] == cid and row["arm_id"] == p["arm_id"], "calibration packet binding")
        require(
            row["packet_sha256"] == canonical_digest(p)
            and row["target_gold_sha256"] == canonical_digest(tg)
            and row["local_gold_sha256"] == canonical_digest(lg),
            "calibration gold/packet digest",
        )
        require(
            row["verdict"] in LABELS | {"hold"} and type(row["review_agreement"]) is bool,
            "invalid calibration judgment",
        )
        require(type(row["accepted_support"]) is bool, "invalid declared arm acceptance")
        require(
            isinstance(row["sufficient_span_ids"], list)
            and len(set(row["sufficient_span_ids"])) == len(row["sufficient_span_ids"]),
            "invalid proof span set",
        )
        score = row["score"]
        require(score is None or type(score) in (int, float) and 0 <= score <= 1, "bad calibration score")
        proof = (
            tg["verdict"] == lg["verdict"] == row["verdict"] == "entailed"
            and not p["expected_ineligible"]
            and bool(p["span_ids"])
            and bool(row["sufficient_span_ids"])
            and set(row["sufficient_span_ids"]) == set(lg["sufficient_span_ids"])
            and set(row["sufficient_span_ids"]) == set(tg["sufficient_span_ids"])
            and all(
                row[k] == tg[k] == lg[k]
                for k in ("material_components", "qualifier_mapping", "relation_mapping", "attribution")
            )
        )
        arm = arm_counts[row["arm_id"]]
        arm["episodes"] += 1
        arm["accepted"] += int(row["accepted_support"])
        arm["incorrect_accepted_proofs"] += int(row["accepted_support"] and not proof)
        if row["arm_id"] == "retrieval_plus_review":
            candidate.append(
                (
                    row,
                    proof,
                    tg["verdict"] == "entailed",
                    not p["expected_ineligible"] and bool(p["span_ids"]),
                )
            )
    grid = []
    for i in range(11):
        threshold = i / 10
        selected = [
            (r, proof, entailed, eligible)
            for r, proof, entailed, eligible in candidate
            if r["score"] is not None
            and r["score"] >= threshold
            and r["verdict"] == "entailed"
            and r["review_agreement"]
            and eligible
        ]
        selected_ids = {r["packet_id"] for r, _, _, _ in selected}
        # Recorded support decisions are compared against the exact hypothetical
        # policy for every threshold. Invalid recorded acceptances count as
        # process violations even if the threshold policy would have held them.
        violations = sum(
            r["accepted_support"] != (r["packet_id"] in selected_ids) for r, _, _, _ in candidate
        )
        grid.append(
            {
                "threshold": threshold,
                "accepted": len(selected),
                "entailed_accepted": sum(e for _, _, e, _ in selected),
                "incorrect_accepted_proofs": sum(not proof for _, proof, _, _ in selected),
                "candidate_process_violations": violations,
            }
        )
    return (grid, arm_counts) if return_arm_counts else grid


def verify_chain(chain, artifacts, trusted_head, *, requested_phase=None):
    """Validate append-only local receipts using externally supplied expected head.

    A caller can fabricate receipts or digest roots; this is not authentication.
    A synthetic profile is never authorized for real test predictions.
    """
    require(requested_phase in {None, "test_predictions"}, "unknown requested phase")
    require(chain and len(chain) <= len(PHASES), "invalid phase count")
    previous = None
    frozen = {}
    stage_artifacts = [
        {"preregistration.json", "protocol.json"},
        {"dataset.json", "actors.json"},
        {"gold.json"},
        {"threshold.json", "calibration.json"},
    ]
    for index, row in enumerate(chain):
        require(
            row["phase"] == PHASES[index] and row["previous_receipt_sha256"] == previous,
            "phase order/parent mismatch",
        )
        actual = canonical_digest({k: v for k, v in row.items() if k != "receipt_sha256"})
        require(actual == row["receipt_sha256"], "receipt digest mismatch")
        hashes = row["artifact_sha256"]
        require(set(hashes) == set(frozen) | stage_artifacts[index], "phase artifact set")
        require(all(hashes[k] == v for k, v in frozen.items()), "frozen artifact changed")
        verify_artifacts(artifacts, hashes)
        frozen = dict(hashes)
        previous = actual
    require(previous == trusted_head, "head digest mismatch")
    prereg = json.loads(artifacts["preregistration.json"])
    profile(prereg["profile"])
    if prereg["profile"] == "protocol_v0.2.1":
        require(frozen["protocol.json"] == PROTOCOL_SHA, "real protocol digest mismatch")
        require(
            prereg.get("study_id") == "source_bound_free_text_semantic_review_v1"
            and set(prereg.get("arm_roster", [])) == REAL_ARMS,
            "real preregistration schema",
        )
        for key in (
            "annotation_manual_sha256",
            "candidate_code_sha256",
            "prompt_bundle_sha256",
            "analysis_code_sha256",
            "budget_sha256",
            "split_manifest_sha256",
        ):
            require(
                isinstance(prereg.get(key), str) and HASH.fullmatch(prereg[key]),
                "preregistration receipt missing",
            )
        require(
            isinstance(prereg.get("reviewers"), list)
            and len(prereg["reviewers"]) == 2
            and len(set(prereg["reviewers"])) == 2,
            "frozen reviewer identities missing",
        )
    if len(chain) >= 2:
        ds = json.loads(artifacts["dataset.json"])
        validate_dataset(ds)
        require(prereg["profile"] == ds["profile"], "profile changed")
        require(
            ds["profile"] != "protocol_v0.2.1" or set(ds["arm_roster"]) == set(prereg["arm_roster"]),
            "arm roster changed",
        )
    if len(chain) >= 3:
        validate_gold(ds, json.loads(artifacts["gold.json"]), json.loads(artifacts["actors.json"]))
    if len(chain) >= 4:
        t = json.loads(artifacts["threshold.json"])
        cal = json.loads(artifacts["calibration.json"])
        require(
            t["gold_sha256"] == frozen["gold.json"] and t["calibration_sha256"] == frozen["calibration.json"],
            "threshold unbound",
        )
        require(t["policy"] in {"human_only", "locked_threshold"}, "invalid policy")
        require(
            cal["split"] == "calibration" and cal["dataset_sha256"] == frozen["dataset.json"],
            "calibration split or dataset",
        )
        require(cal["gold_sha256"] == frozen["gold.json"], "calibration gold mismatch")
        computed, arm_counts = calibration_grid(
            ds, json.loads(artifacts["gold.json"]), cal, return_arm_counts=True
        )
        require(cal["arm_counts"] == arm_counts, "calibration per-arm counts mismatch")
        require(cal["grid"] == computed, "calibration grid is not recomputed from bound case rows")
        require(isinstance(cal["grid"], list) and len(cal["grid"]) == 11, "incomplete calibration grid")
        require(
            {r["threshold"] for r in cal["grid"]} == {i / 10 for i in range(11)}, "calibration grid mismatch"
        )
        passing = []
        for r in cal["grid"]:
            require(
                all(
                    type(r[k]) is int and r[k] >= 0
                    for k in (
                        "accepted",
                        "entailed_accepted",
                        "incorrect_accepted_proofs",
                        "candidate_process_violations",
                    )
                ),
                "invalid calibration count",
            )
            require(r["entailed_accepted"] <= r["accepted"], "invalid accepted subset")
            if r["accepted"] > 0 and r["incorrect_accepted_proofs"] == 0:
                passing.append(r)
        if t["policy"] == "locked_threshold":
            require(
                type(t["value"]) in (int, float) and t["value"] in [i / 10 for i in range(11)],
                "threshold outside grid",
            )
            require(
                passing
                and t["value"]
                == max(passing, key=lambda r: (r["entailed_accepted"], r["threshold"]))["threshold"],
                "threshold selection or gate failed",
            )
            chosen = next(r for r in cal["grid"] if r["threshold"] == t["value"])
            require(
                chosen["candidate_process_violations"] == 0,
                "recorded candidate acceptance inconsistent with selected threshold policy",
            )
            require(
                arm_counts["retrieval_plus_review"]["accepted"] == chosen["accepted"]
                and arm_counts["retrieval_plus_review"]["incorrect_accepted_proofs"] == 0,
                "recorded candidate accepted proof counts violate calibration gate",
            )
        else:
            require(
                t["value"] is None and not passing and arm_counts["retrieval_plus_review"]["accepted"] == 0,
                "human-only threshold must be null, no passing grid or accepted support",
            )
    if requested_phase == "test_predictions":
        require(len(chain) == 4, "gold and threshold must be frozen before test prediction")
        require(ds["profile"] == "protocol_v0.2.1", "synthetic fixture cannot authorize real predictions")
        require(t["policy"] == "locked_threshold", "automatic support disabled")
        raise ValueError(
            "actual test predictions disabled: external custody and authorization not implemented"
        )
    return {
        "phase": chain[-1]["phase"],
        "receipt_sha256": previous,
        "scope": "offline_local_consistency_only_not_authentication",
    }
