"""Pinned public metadata linkage demonstration, no source requests."""
import json
from pathlib import Path

from radar_next.source_editorial_linkage import hf_context, link_event, pinned_json, target_events

HERE = Path(__file__).resolve().parent
REPLAYS = HERE.parent
PINS = {"target_projection.json": "b16cbc586228a3f3f0cff191ba79105c57e7b550760e455d904e5261fecccf4d",
        "github-issue-capture/actual_bounded_receipt_v3_2027-01-02.json": "31c50525f3741fd92f6d3407c011d5cb0f062867f3994aa174a0244315e6d0ad",
        "editorial-2027-01-02/result.json": "cf683c215a2b808c6c6637d014da6604af42870d93c866cea1134f3c3f19a238",
        "hf-daily-papers-2027-01-01/result.json": "18b3aa1f5ce8f5385caa65b8776e68154ffd3d95d8680a1db476f59c8361a65b",
        "hf-daily-papers-2027-01-02/result.json": "611d1ed9f7dac428d445e2a55cbff48997cd889db173adcd996615c9a232b539"}
AGGREGATE = "github-issue-capture/actual_bounded_receipt_v3_2027-01-02.json"
AUDIT = "2027-01-02T11:13:00.035026Z"


def load(name):
    root = HERE if name == "target_projection.json" else REPLAYS
    return pinned_json((root / name).read_bytes(), PINS[name])


def build():
    projection, aggregate = load("target_projection.json"), load(AGGREGATE)
    source = target_events(projection, aggregate, aggregate_sha=PINS[AGGREGATE])
    edition = load("editorial-2027-01-02/result.json")["candidate"]
    major = edition["major"][0]
    assert major["event_id"] == "codex-privacy-remediation"
    anchor_claim = {"receipt_id": "codex-comment", "mode": "collector_required",
                    "source_event_id": "github:openai/codex:new_comment:8294833502:2027-01-02T00:36:48Z"}
    related_claim = {"receipt_id": "codex-windows-followup", "mode": "collector_required",
                     "source_event_id": next(iter(source))}
    actual_manual = {"receipt_id": "codex-comment", "mode": "manual_source_check_declared", "source_event_id": None}
    arms = {"collector_only_counterfactual": link_event(major, claims=[anchor_claim, related_claim], source_events=source,
                                                        edition_cutoff=edition["cutoff"], audit_cutoff=AUDIT),
            "actual_mixed_source_provenance": link_event(major, claims=[actual_manual, related_claim], source_events=source,
                                                        edition_cutoff=edition["cutoff"], audit_cutoff=AUDIT)}
    hf = [load(f"hf-daily-papers-2027-01-0{day}/result.json")["adapter_result"] for day in (1, 2)]
    return {"schema": "source-editorial-linkage-demo-v1", "input_local_byte_pins": PINS,
            "original_target_raw_digest_reported_not_recomputed": projection["reported_target_receipt_sha256"],
            "edition_cutoff": edition["cutoff"], "linkage_audit_cutoff": AUDIT,
            "source_aggregate_counts": {"issue_projected_rows": aggregate["counts"]["issue_projected_rows"],
                                        "comment_projected_rows": aggregate["counts"]["comment_projected_rows"],
                                        "selected_target_events": aggregate["target_event_count"], "status": aggregate["status"]},
            "source_target_scope": "selected public event metadata only; original private target raw bytes and request locators not in portable replay",
            "codex": arms, "older_paper_curation_context": [hf_context(event, hf, edition_cutoff=edition["cutoff"], audit_cutoff=AUDIT) for event in edition["worth_reading"]],
            "source_authentication": "unassessed", "semantic_support": "unassessed", "publication_eligible": False}


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
