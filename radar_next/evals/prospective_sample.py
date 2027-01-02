"""Deterministic source-only roster selection for the prospective Jan 2–4 protocol."""
from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

from radar_next.ledger import Ledger, utc

HERE = Path(__file__).parent
CONFIG = HERE / "prospective_protocol.json"
HISTORY = HERE / "open_dev_retrieval_questions.json"


def sha(value):
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def receipt_map(config, future_receipts, date):
    """Only accept the fixed history plus every target date through requested day."""
    history = json.loads(HISTORY.read_text())
    require(sha(HISTORY.read_bytes()) == config["historical_fixture_sha256"], "historical fixture hash differs")
    require(date in config["target_editions_utc"], "date outside prospective protocol")
    requested_dates = {d for d in config["target_editions_utc"] if d <= date}
    receipts = dict(history["snapshots"])
    for receipt in future_receipts:
        required = {
            "date", "artifact_id", "workflow_run_id", "server_created_at", "authorized_archive_reference",
            "archive_sha256", "manifest_sha256", "snapshot_id", "completed_at", "observation_count", "status",
        }
        require(required <= receipt.keys(), "future receipt missing required fields")
        day = receipt["date"]
        require(day in requested_dates and day not in receipts, "unexpected, duplicate or future receipt date")
        require(utc(receipt["completed_at"])[:10] == day, "receipt date does not match completed UTC day")
        require(utc(receipt["server_created_at"]) >= utc(receipt["completed_at"]), "artifact created before collection completed")
        receipts[day] = receipt
    require(set(receipts) == set(history["snapshots"]) | requested_dates, "missing receipt(s) through date")
    require(len({r["archive_sha256"] for r in receipts.values()}) == len(receipts), "duplicate archive identity")
    return receipts


def load_records(receipts, archive_paths):
    """Hash-check and import only declared archives; no network or ranking."""
    expected = {r["archive_sha256"]: (date, r) for date, r in receipts.items()}
    found = set()
    records_by_date = {}
    coverage = {}
    with Ledger(":memory:") as ledger:
        for path in archive_paths:
            digest = sha(path.read_bytes())
            require(digest in expected and digest not in found, "unexpected or duplicate archive")
            date, receipt = expected[digest]
            summary = ledger.import_archive(path)
            require(summary["snapshot_id"] == receipt["snapshot_id"], "snapshot ID mismatch")
            require(summary["completed_at"] == utc(receipt["completed_at"]), "cutoff mismatch")
            require(summary["observation_count"] == receipt["observation_count"], "count mismatch")
            require(summary["manifest_status"] == receipt["status"], "collection status mismatch")
            with zipfile.ZipFile(path) as archive:
                raw = archive.read("collection.json")
                require(sha(raw) == receipt["manifest_sha256"], "manifest hash mismatch")
                manifest = json.loads(raw)
                records = {}
                for member in archive.namelist():
                    if not member.startswith("raw/") or not member.endswith(".json"):
                        continue
                    blob = archive.read(member)
                    raw_record = json.loads(blob)
                    row = ledger._observation(raw_record, blob)
                    item_id = row[1]
                    require(item_id not in records, "duplicate item record in snapshot")
                    records[item_id] = {
                        "date": date,
                        "snapshot_id": receipt["snapshot_id"],
                        "archive_sha256": digest,
                        "archive_member": member,
                        "item_id": item_id,
                        "observation_id": row[0],
                        "observed_at": row[2],
                        "published_at": row[3],
                        "url": row[4],
                        "source": row[5],
                        "kind": row[6],
                        "title": row[7],
                        "body_characters": len(row[8]),
                        "body_sha256": row[9],
                        "record_sha256": row[10],
                        "links": raw_record.get("links") or {},
                        "signals": raw_record.get("signals") or {},
                    }
            require(len(records) == receipt["observation_count"], "record count does not match receipt")
            require(set(records) == set(manifest["item_ids"]), "manifest membership does not match records")
            records_by_date[date] = records
            coverage[date] = {
                "collection_status": receipt["status"],
                "observation_count": len(records),
                "external_coverage": "unassessed",
                "collectors": manifest["collectors"],
            }
            found.add(digest)
    require(found == set(expected), "missing receipt archive")
    return records_by_date, coverage


def https_artifacts(record, config):
    links = {}
    for field in config["sampling"]["links_fields"]:
        value = record["links"].get(field)
        if isinstance(value, str):
            parts = urlsplit(value)
            if parts.scheme == "https" and parts.hostname and not parts.username and not parts.password:
                if not any(c.isspace() or ord(c) < 32 for c in value):
                    links[field] = value
    return links


def eligible(stratum, current, prior, config):
    same = prior is not None and current["body_sha256"] == prior["body_sha256"]
    if stratum == "history_changed_body":
        return prior is not None and not same
    if stratum == "history_changed_signals_or_feed":
        return same and (current["signals"] != prior["signals"] or current["source"] != prior["source"])
    if stratum == "history_repeat_body":
        return same
    if stratum in ("artifact_links", "unknown_live_access"):
        return bool(https_artifacts(current, config))
    if stratum == "future_relative_to_prior_cutoff":
        return prior is None
    if stratum in ("paper_fact", "nonpaper_fact"):
        if current["body_characters"] < config["sampling"]["minimum_body_characters_for_fact"]:
            return False
        if stratum == "paper_fact":
            return current["kind"] == "paper_metadata"
        return current["kind"] not in {"paper_metadata", "community"}
    raise ValueError(f"unknown stratum {stratum}")


def source_ref(record):
    return {field: record[field] for field in (
        "date", "snapshot_id", "archive_sha256", "archive_member", "item_id",
        "observation_id", "record_sha256", "body_sha256", "observed_at", "published_at", "source", "kind", "title", "url",
    )}


def select_roster(config, date, receipts, records_by_date, previous_used):
    earlier_days = sorted(day for day in records_by_date if day < date)
    require(bool(earlier_days) and date in records_by_date, "missing current or preceding archive")
    previous = {}
    for day in earlier_days:
        previous.update(records_by_date[day])
    current = records_by_date[date]
    used = set(previous_used)
    roster = []
    strata = []
    seed = config["sampling"]["seed"]
    for stratum_cfg in config["sampling"]["process_order_and_quotas_per_date"]:
        name = stratum_cfg["stratum"]
        quota = stratum_cfg["quota"]
        matches = [item_id for item_id, record in current.items() if eligible(name, record, previous.get(item_id), config)]
        prefer_new = config["sampling"]["prefer_new_to_ledger_for_fact_and_artifact"] and name in {
            "paper_fact", "nonpaper_fact", "artifact_links",
        }
        ordered = sorted(
            matches,
            key=lambda item_id: (bool(prefer_new and item_id in previous), sha(f"{seed}|{date}|{name}|{item_id}"), item_id),
        )
        excluded = [item_id for item_id in ordered if item_id in used]
        available = [item_id for item_id in ordered if item_id not in used]
        chosen = available[:quota]
        strata.append({
            "stratum": name, "quota": quota, "eligible_count": len(ordered),
            "eligible_item_ids_sorted": ordered, "excluded_already_used_item_ids": excluded,
            "selected_item_ids": chosen, "shortfall": quota - len(chosen),
        })
        for item_id in chosen:
            record = current[item_id]
            past = previous.get(item_id)
            future = name == "future_relative_to_prior_cutoff"
            history = name.startswith("history_")
            positive = stratum_cfg["kind"] == "positive"
            refs = [source_ref(past), source_ref(record)] if history else [source_ref(record)]
            roster.append({
                "roster_id": f"{date}:{name}:{sha(item_id)[:16]}",
                "stratum": name,
                "kind": stratum_cfg["kind"],
                "item_id": item_id,
                "new_to_frozen_ledger": past is None,
                "as_of": receipts[earlier_days[-1] if future else date]["completed_at"],
                "requested_date": date,
                "source_refs_for_labeler": refs,
                "required_observation_ids": [ref["observation_id"] for ref in refs] if positive else None,
                "forbidden_observation_ids": [record["observation_id"]] if future else [],
                "captured_links_for_labeler": https_artifacts(record, config),
                "semantic_answerability_not_yet_assessed": True,
            })
            used.add(item_id)
    return roster, strata


def prior_rosters(config, date, paths):
    prior_target_dates = {d for d in config["target_editions_utc"] if d < date}
    consumed_dates = set()
    used = set()
    for path in paths:
        roster = json.loads(path.read_text())
        require(roster["protocol_sha256"] == sha(CONFIG.read_bytes()), "prior roster protocol mismatch")
        past_date = roster["date"]
        require(past_date in prior_target_dates and past_date not in consumed_dates, "invalid prior roster date")
        consumed_dates.add(past_date)
        for item in roster["roster"]:
            require(item["item_id"] not in used, "prior roster repeated item ID")
            used.add(item["item_id"])
    require(consumed_dates == prior_target_dates, "missing prior committed roster(s)")
    return used


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True)
    parser.add_argument("--receipts", type=Path, required=True, help="JSON list of committed prospective source receipts through target date.")
    parser.add_argument("--archives", type=Path, nargs="+", required=True)
    parser.add_argument("--used-rosters", type=Path, nargs="*", default=[])
    args = parser.parse_args()
    config = json.loads(CONFIG.read_text())
    receipts = receipt_map(config, json.loads(args.receipts.read_text()), args.date)
    records, coverage = load_records(receipts, args.archives)
    used = prior_rosters(config, args.date, args.used_rosters)
    roster, strata = select_roster(config, args.date, receipts, records, used)
    print(json.dumps({
        "status": "source_roster_frozen_before_labeling_and_ranking",
        "date": args.date,
        "protocol_sha256": sha(CONFIG.read_bytes()),
        "source_receipts": receipts,
        "source_coverage": coverage,
        "previous_used_item_ids": sorted(used),
        "roster": roster,
        "strata": strata,
        "shortfall": sum(s["shortfall"] for s in strata),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
