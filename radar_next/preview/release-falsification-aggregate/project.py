"""Project only fixed aggregate counts from pinned synthetic report."""

import hashlib
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = Path("/workspace/scratch/0718251a2449/radar-next-event-falsification-swarm/report.json")
PIN = "a9b17350904d41c4717904cb7cc469755c3ea359a16554f28fa282610a343351"


def project(raw):
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("Unexpected synthetic report hash")
    x = json.loads(raw)
    rows = x["rows"]
    n = len(rows)
    positives = sum(r["expected_category"] == "event" for r in rows)
    assert (
        n == 26
        and positives == 3
        and x["shape_matches"] == sum(r["expected_shape_match"] is True for r in rows) == 26
    )
    assert (
        x["verified_launches"] == x["production_accuracy"] == x["external_recall"] == "unassessed"
        and x["publication_eligible"] is False
    )
    cats = dict(Counter(r["expected_category"] for r in rows))
    assert cats == x["expected_categories"]
    scores = {}
    for arm in ("naive", "strict"):
        p = arm + "_promote"
        tp = sum(r[p] and r["expected_category"] == "event" for r in rows)
        fp = sum(r[p] and r["expected_category"] != "event" for r in rows)
        abstain = sum(not r[p] for r in rows)
        assert (
            tp == x[arm]["true_promotions"]
            and fp == x[arm]["false_promotions"]
            and abstain == x[arm]["all_abstentions"]
            and tp + fp + abstain == n
        )
        scores[arm] = {
            "expected_event_promotions": tp,
            "expected_non_event_promotions": fp,
            "abstentions": abstain,
        }
    retained = sum(r["retained"] is True for r in rows)
    rejected = n - retained
    assert retained == sum(r["retained_rows"] for r in x["capture_receipts"].values()) == 25
    assert rejected == sum(r["rejected_rows"] for r in x["capture_receipts"].values()) == 1
    assert (
        x["hf_ref_comparison"]["target_changed"] is True
        and x["hf_ref_comparison"]["release_event_inferred"] is False
        and x["hf_ref_comparison"]["semantic_change"] == "unassessed"
    )
    return {
        "schema_version": 1,
        "report_sha256": PIN,
        "scope": "deliberately constructed synthetic falsification cases only",
        "rows": n,
        "expected_event_rows": positives,
        "expected_non_event_rows": n - positives,
        "shape_matches": x["shape_matches"],
        "retained_rows": retained,
        "rejected_rows": rejected,
        "comparison": scores,
        "expected_categories": cats,
        "changed_ref_release_inferred": False,
        "changed_ref_semantic_change": "unassessed",
        "production_accuracy": "unassessed",
        "external_recall": "unassessed",
        "verified_launches": "unassessed",
        "publication_eligible": False,
    }


def canonical(v):
    return json.dumps(v, sort_keys=True, indent=2) + "\n"


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    s = canonical(project(SOURCE.read_bytes()))
    f = HERE / "aggregate.json"
    if a.check:
        assert f.read_text() == s
    else:
        f.write_text(s)
