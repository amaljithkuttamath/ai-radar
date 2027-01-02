"""Verify frozen Dec30 draw, literal manual anchors, membership, and filter costs.

This verifies source identity and counting, not semantic truth or independent
human importance labels. No ranker or network fetch.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import zipfile
from collections import defaultdict
from pathlib import Path

from radar_next.ledger import Ledger

HERE = Path(__file__).parent


def sha(value):
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(archive, discovery_path, repo):
    sample_file = HERE / "dec30_coverage_sample.json"
    sample = json.loads(sample_file.read_text())
    result_file = HERE / "dec30_coverage_results.json"
    result = json.loads(result_file.read_text())
    require(sha(sample_file.read_bytes()) == result["sample_fixture_sha256"], "sample hash mismatch")
    require(sha(archive.read_bytes()) == sample["archive"]["archive_sha256"], "archive hash mismatch")
    records = {}
    by_source = defaultdict(list)
    with Ledger(":memory:") as ledger:
        summary = ledger.import_archive(archive)
        require(summary["observation_count"] == sample["archive"]["population_observations"], "population count mismatch")
    with zipfile.ZipFile(archive) as z:
        require(sha(z.read("collection.json")) == sample["archive"]["manifest_sha256"], "manifest hash mismatch")
        for member in z.namelist():
            if member.startswith("raw/") and member.endswith(".json"):
                raw = z.read(member)
                record = json.loads(raw)
                item_id = record["id"]
                require(item_id not in records, "duplicate record")
                row = Ledger._observation(record, raw)
                records[item_id] = (member, record, sha(raw), row[0], row[9])
                by_source[record["source"]].append(item_id)
    expected_ids = []
    for stratum in sample["strata"]:
        source = stratum["source"]
        ids = by_source[source]
        require(len(ids) == stratum["n_population"], "stratum population mismatch")
        expected_ids.extend(sorted(
            ids, key=lambda item: (sha(f"{sample['seed']}|{source}|{item}"), item)
        )[:stratum["n_sample"]])
    require(expected_ids == [r["item_id"] for r in sample["sample_items"]], "draw differs from frozen sample")
    require(expected_ids == [r["item_id"] for r in result["labels"]], "label order or membership differs")
    for s, label in zip(sample["sample_items"], result["labels"], strict=True):
        member, record, raw_sha, obs_id, body_sha = records[s["item_id"]]
        require(member == s["archive_member"] and raw_sha == s["record_sha256"], "record hash mismatch")
        require(obs_id == s["observation_id"] == label["observation_id"], "observation ID mismatch")
        require(body_sha == s["body_sha256"], "body hash mismatch")
        anchor = label["anchor"]
        if anchor is None:
            require(not record["raw_summary"].strip(), "missing excerpt for substantive record")
        else:
            source_field = record[anchor["source_field"]]
            text = source_field[anchor["start"]:anchor["end"]]
            require(text == anchor["text"] and sha(text) == anchor["span_sha256"], "literal manual anchor mismatch")
    baseline = subprocess.check_output([
        "git", "-C", str(repo), "show",
        f"{result['baseline_commit']}:reports/2026-12-30-digest.md",
    ])
    require(sha(baseline) == result["baseline_published_sha256"], "baseline digest hash mismatch")
    discovery = json.loads(discovery_path.read_text())
    require(sha(discovery_path.read_bytes()) == result["discovery_fixture_file_sha256"], "discovery fixture hash mismatch")
    require(discovery["discovery_sha256"] == result["discovery_sha256"], "discovery packet ID mismatch")
    coverage = result["summary"]["observed_full_corpus_membership"]
    old = set(coverage["old_main_watch_still_current_exact_ids"])
    observed_urls = {r["url"]: item for item, (_, r, _, _, _) in records.items()}
    old_urls = {
        entry["url"] for entry in result["old_entries"]
        if entry["section"] in ("Main list", "Watch-list", "Still developing")
    }
    require({observed_urls[url] for url in old_urls if url in observed_urls} == old, "baseline membership mismatch")
    curated = set(coverage["curated_three"])
    extra = {item["item_id"] for item in discovery["items"]}
    expanded = set(coverage["curated_plus_discovery"])
    require(expanded == curated | extra, "expanded item membership mismatch")
    require(expanded <= set(records), "expanded item absent from archive")
    for label in result["labels"]:
        item_id = label["item_id"]
        require(label["present_in"] == {
            "old_main_watch_still": item_id in old,
            "curated_three": item_id in curated,
            "curated_plus_four_discovery": item_id in expanded,
        }, "sample coverage membership mismatch")
    rubric = sample["rubric"]["census_proxies"]
    percent = re.compile(rubric["percentage_lexeme"].split('r"')[1].split('"')[0], re.I)
    cue = re.compile(rubric["result_language"].split('r"')[1].split('"')[0], re.I)
    filters = {
        "literal_percentage": lambda r: bool(percent.search(r["raw_summary"])),
        "possible_result_language": lambda r: bool(cue.search(r["raw_summary"])),
        "structured_github_project": lambda r: bool(r.get("links", {}).get("github") or r.get("links", {}).get("project")),
        "body_url": lambda r: bool(re.search(r"https?://", r["raw_summary"])),
        "nonempty": lambda r: bool(r["raw_summary"].strip()),
    }
    paper_labels = [r for r in result["labels"] if r["source_group"] == "paper"]
    paper_records = [r for _, r, _, _, _ in records.values() if r["category"] == "research"]
    total_decision = sum(r["eligibility"] == "decision_evidence_candidate" for r in paper_labels)
    filter_costs = {}
    for name, fn in filters.items():
        population_kept = sum(fn(r) for r in paper_records)
        sample_kept = [label for label in paper_labels if fn(records[label["item_id"]][1])]
        decision_kept = sum(r["eligibility"] == "decision_evidence_candidate" for r in sample_kept)
        filter_costs[name] = {
            "research_population_kept": population_kept,
            "research_population_total": len(paper_records),
            "research_sample_kept": len(sample_kept), "research_sample_total": len(paper_labels),
            "manual_decision_candidate_omitted": total_decision - decision_kept,
            "manual_decision_candidate_total": total_decision,
        }
    return {
        "status": "literal_identity_and_counting_only",
        "population": len(records), "sample": len(expected_ids),
        "manual_literal_anchors_verified": sum(label["anchor"] is not None for label in result["labels"]),
        "verified_empty_anchor_rows": sum(label["anchor"] is None for label in result["labels"]),
        "small_edition_membership_exact": {"old": len(old), "curated": len(curated), "expanded": len(expanded)},
        "filter_costs": filter_costs,
        "not_measured": ["semantic truth", "global importance", "external coverage", "held-out selection recall"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--discovery", type=Path, required=True)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, args.discovery, args.repo), indent=2))


if __name__ == "__main__":
    main()
