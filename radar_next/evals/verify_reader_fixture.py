"""Check frozen open-development fixture identity and literal evidence, not semantic answers."""
import argparse
import hashlib
import json
import subprocess
import zipfile
from collections import Counter
from pathlib import Path


def digest(value):
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def github_blob(repo, commit, path):
    return subprocess.check_output(["git", "-C", str(repo), "show", f"{commit}:{path}"])


def field_value(obj, field):
    for segment in field.split("."):
        obj = obj[segment]
    return obj


def validate_spans(archive, source_anchors):
    for anchor in source_anchors:
        blob = archive.read(anchor["archive_member"])
        source = json.loads(blob)
        require(source["id"] == anchor["record_id"], "source ID mismatch")
        require(digest(blob) == anchor["record_sha256"], "source record hash mismatch")
        value = field_value(source, anchor["field"])
        require(digest(value) == anchor["field_sha256"], "source field hash mismatch")
        excerpt = value[anchor["start"]:anchor["end"]]
        require(excerpt == anchor["text"] and digest(excerpt) == anchor["sha256"], "source span mismatch")
    return len(source_anchors)


def validate_excerpts(excerpts, baseline, email, cards):
    for anchor in excerpts:
        if anchor["artifact"] == "baseline":
            value = baseline
        elif anchor["artifact"] == "candidate_email":
            value = email
        elif anchor["artifact"] == "candidate_card":
            card, field = anchor["field"].split(".", 1)
            value = cards[card][field]
            if not isinstance(value, str):
                value = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        else:
            raise ValueError("unknown artifact")
        excerpt = value[anchor["start"]:anchor["end"]]
        require(excerpt == anchor["text"] and digest(excerpt) == anchor["sha256"], "artifact excerpt mismatch")
    return len(excerpts)


def verify(repo, raw_path, case_path):
    here = Path(__file__).resolve().parent
    fixture = json.loads((here / "dec30_reader_questions.json").read_text())
    controls = json.loads((here / "dec30_semantic_controls.json").read_text())
    require(fixture["status"] == "post_hoc_open_development", "development status mismatch")
    require(controls["status"] == "post_hoc_open_development_unexecuted_reviewer", "control status mismatch")
    require(controls["raw_archive"] == fixture["raw_archive"], "fixture archive mismatch")
    require(controls["candidate"] == fixture["candidate"], "fixture candidate mismatch")
    require(digest(raw_path.read_bytes()) == fixture["raw_archive"]["sha256"], "raw archive hash mismatch")
    old = fixture["baseline"]
    require(digest(case_path.read_bytes()) == old["case_archive_sha256"], "case archive hash mismatch")
    with zipfile.ZipFile(case_path) as case:
        case_report = json.loads(case.read(old["case_member"]))["report"]
        require(digest(case_report) == old["case_report_sha256"], "original case report hash mismatch")
    baseline = github_blob(repo, old["published_commit"], old["published_path"]).decode()
    require(digest(baseline) == old["published_sha256"], "published digest hash mismatch")
    require(case_report in baseline, "generation case is not in published digest")
    candidate = fixture["candidate"]
    email = github_blob(repo, candidate["commit"], candidate["email_path"]).decode()
    packet_bytes = github_blob(repo, candidate["commit"], candidate["packet_path"])
    require(digest(email) == candidate["email_sha256"], "candidate email hash mismatch")
    require(digest(packet_bytes) == candidate["packet_file_sha256"], "candidate packet file hash mismatch")
    packet = json.loads(packet_bytes)
    require(packet["packet_sha256"] == candidate["packet_sha256"], "candidate packet ID mismatch")
    require(packet["origin"] == candidate["origin"], "candidate origin mismatch")
    require(not packet["provenance"]["publication_eligible"], "candidate publication status mismatch")
    cards = {card["id"]: card for card in packet["cards"]}
    counts = {k: dict(Counter(q[k]["label"] for q in fixture["questions"])) for k in ("baseline", "candidate")}
    require(counts == fixture["manual_counts"], "manual labels/counts mismatch")
    require(len(fixture["questions"]) == len({q["id"] for q in fixture["questions"]}), "duplicate question ID")
    source_count = artifact_count = control_count = 0
    with zipfile.ZipFile(raw_path) as raw:
        for question in fixture["questions"]:
            source_count += validate_spans(raw, question["source_anchors"])
            for side in ("baseline", "candidate"):
                artifact_count += validate_excerpts(question[side]["excerpts"], baseline, email, cards)
        for diagnostic in fixture["separate_diagnostics"]:
            source_count += validate_spans(raw, diagnostic.get("source_anchors", []))
            artifact_count += validate_excerpts(diagnostic.get("baseline_excerpts", []), baseline, email, cards)
            artifact_count += validate_excerpts(diagnostic.get("candidate_excerpts", []), baseline, email, cards)
            if "source_anchor" in diagnostic:
                anchor = diagnostic["source_anchor"]
                blob = raw.read(anchor["archive_member"])
                require(digest(blob) == anchor["record_sha256"], "collection hash mismatch")
                collection = json.loads(blob)
                require(collection["status"] == anchor["expected_status"], "collection status mismatch")
                require(collection["item_count"] == anchor["expected_item_count"], "collection count mismatch")
                require(any(
                    item["source"] == anchor["failed_source"] and item["status"] == "failed"
                    for collector in collection["collectors"] for item in collector["sources"]
                ), "collection source failure not found")
        for pair in controls["controls"]:
            control_count += validate_spans(raw, pair["source_anchors"])
            require(pair["correct"]["expected_label"] == "entailed", "unexpected positive label")
            require(pair["negative"]["expected_label"] == "contradicted_or_materially_unsupported", "unexpected negative label")
            require(pair["correct"]["claim"] != pair["negative"]["claim"], "control claims identical")
    print(json.dumps({
        "status": "literal_identity_verified_only",
        "source_anchor_occurrences": source_count,
        "artifact_excerpt_occurrences": artifact_count,
        "semantic_control_anchor_occurrences": control_count,
        "questions": len(fixture["questions"]),
        "manual_answerability_counts": counts,
        "unexecuted_semantic_control_pairs": len(controls["controls"]),
        "not_measured": ["semantic reviewer performance", "human task success", "reader time/clicks", "heldout accuracy"],
    }, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--raw-archive", type=Path, required=True)
    parser.add_argument("--case-archive", type=Path, required=True)
    args = parser.parse_args()
    verify(args.repo, args.raw_archive, args.case_archive)
