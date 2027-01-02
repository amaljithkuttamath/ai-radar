"""Read-only archived collector census, separate from production collection.

Successful-empty, cap-hit and missing-date signals are observations; none is
by itself evidence of a failed source, missing paper, or external recall.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import zipfile

from .ledger import canonical, sha


def dt(value):
    if not value:
        return None
    try:
        d = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d.astimezone(timezone.utc) if d.tzinfo else None


def lane_flags(collector, status, item_count, arxiv_default_cap):
    """Classify reported status, not real outage, truncation, or actual recall."""
    flags = []
    if status in ("disabled", "skipped"):
        flags.append("source_disabled_or_skipped")
    elif status in ("failed", "degraded", "error", "timeout"):
        flags.append("source_failed_or_degraded")
    elif status in ("partial", "truncated", "unavailable"):
        flags.append("source_incomplete_or_unavailable")
    elif status in ("ok", "success", "complete"):
        if type(item_count) is not int or item_count < 0:
            flags.append("source_status_or_count_unknown")
        elif item_count == 0:
            flags.append("successful_empty")
        elif (collector == "arxiv" and type(arxiv_default_cap) is int
              and arxiv_default_cap > 0 and item_count >= arxiv_default_cap):
            flags.append("source_count_at_or_above_configured_default_cap")
    else:
        # "empty" alone, unknown, and unrecognized statuses do not prove a
        # successful query or a failure. Keep the original status in the row.
        flags.append("source_status_or_count_unknown")
    return flags


def _reported_text(value):
    return isinstance(value, str) and bool(value) and value == value.strip()


def _nonnegative_count(value):
    return type(value) is int and value >= 0


def collector_census(collectors, arxiv_default_cap):
    """Validate identities/status/count fields before computing any collector sums.

    Missing/null optional lane counts and source lists remain unreported.
    reported_lane_items is the sum of known reported counts, not complete
    coverage; null means there were no numeric lane counts. A known zero
    can coexist with unreported lanes, whose count remains null in the census.
    """
    if not isinstance(collectors, list):
        raise ValueError("invalid collector metadata list")
    seen_collectors = set()
    validated = []
    for collector in collectors:
        if not isinstance(collector, dict):
            raise ValueError("invalid collector metadata object")
        name, status, written = collector.get("collector"), collector.get("status"), collector.get("written")
        if not _reported_text(name) or not _reported_text(status) or not _nonnegative_count(written):
            raise ValueError("invalid required collector metadata identity/status/written")
        if name in seen_collectors:
            raise ValueError("duplicate collector identity")
        seen_collectors.add(name)
        lanes = collector.get("sources")
        if lanes is None:
            lanes = []
        if not isinstance(lanes, list):
            raise ValueError("invalid collector metadata source list")
        seen_lanes = set()
        for lane in lanes:
            if (
                not isinstance(lane, dict)
                or not _reported_text(lane.get("source"))
                or not _reported_text(lane.get("status"))
            ):
                raise ValueError("invalid required collector metadata lane identity/status")
            label = lane["source"]
            if label in seen_lanes:
                raise ValueError("duplicate lane identity within collector")
            seen_lanes.add(label)
            item_count = lane.get("items")
            if item_count is not None and not _nonnegative_count(item_count):
                raise ValueError("invalid collector metadata lane items")
        validated.append((name, status, written, lanes))

    lane_census = []
    collector_counts = {}
    for name, status, written, lanes in validated:
        numeric = [lane["items"] for lane in lanes if lane.get("items") is not None]
        reported = sum(numeric) if numeric else None
        collector_counts[name] = {"status": status, "reported_lane_items": reported, "written": written}
        for lane in lanes:
            item_count = lane.get("items")
            flags = lane_flags(name, lane["status"], item_count, arxiv_default_cap)
            lane_census.append(
                {
                    "collector": name,
                    "lane": lane["source"],
                    "status": lane["status"],
                    "eligible_items_reported": item_count,
                    "flags": flags,
                    "reported_error": lane.get("error"),
                }
            )
    return lane_census, collector_counts


def analyze(manifest: dict, rows: list[dict], *, arxiv_default_cap: int = 120) -> dict:
    if (
        not isinstance(manifest, dict)
        or not _nonnegative_count(manifest.get("item_count"))
        or not isinstance(manifest.get("item_ids"), list)
        or not all(_reported_text(i) for i in manifest["item_ids"])
        or not isinstance(rows, list)
        or not all(isinstance(r, dict) and _reported_text(r.get("id")) for r in rows)
    ):
        raise ValueError("invalid archive membership fields")
    ids = [r["id"] for r in rows]
    if (len(set(ids)) != len(ids) or len(rows) != manifest["item_count"]
            or len(set(manifest["item_ids"])) != len(manifest["item_ids"]) or set(ids) != set(manifest["item_ids"])):
        raise ValueError("archive membership mismatch")
    if not _reported_text(manifest.get("status")):
        raise ValueError("invalid manifest status")
    lane_census, collector_counts = collector_census(manifest.get("collectors"), arxiv_default_cap)
    finished = dt(manifest["finished_at"])
    if not finished:
        raise ValueError("missing manifest cutoff")
    window = manifest["window"]
    if not window.endswith("h") or not window[:-1].isdigit():
        raise ValueError("audit requires explicit hour window")
    horizon = timedelta(hours=int(window[:-1]))
    sources = defaultdict(list)
    for r in rows:
        sources[r["source"]].append(r)
    row_census = {}
    for name, rs in sorted(sources.items()):
        dated = [dt(r.get("published")) for r in rs]
        row_census[name] = {"count":len(rs), "missing_or_invalid_published":sum(v is None for v in dated),
            "blank_summary":sum(not str(r.get("raw_summary") or "").strip() for r in rs),
            "older_than_window_by_published_field":sum(finished-v > horizon for v in dated if v),
            "newest_published_field":max((v.isoformat() for v in dated if v),default=None)}
    arxiv = collector_counts.get("arxiv", {})
    hf = collector_counts.get("hf_papers", {})
    category_counts = dict(sorted(Counter(r["category"] for r in rows).items()))
    research_count = category_counts.get("research",0)
    research_collectors = ("arxiv" in collector_counts and "hf_papers" in collector_counts)
    final_hf_rows = row_census.get("HF Daily Papers",{}).get("count",0)
    arxiv_hf_signals = [r["id"] for r in rows if r["source"].startswith("arXiv")
                       and "hf_upvotes" in (r.get("signals") or {})]
    provenance = {"arxiv_written":arxiv.get("written",0),"hf_written":hf.get("written",0),
                  "final_research_rows":research_count, "final_hf_labeled_rows":final_hf_rows,
                  "arxiv_labeled_rows_with_hf_signals":len(arxiv_hf_signals),
                  "examples_arxiv_ids_preserving_hf_signal":arxiv_hf_signals[:10],
                  "inferred_overlap_hf_arxiv":arxiv.get("written",0)+hf.get("written",0)-research_count
                  if research_collectors else None}
    return {"date":finished.date().isoformat(),"started_at":manifest.get("started_at"),
            "finished_at":manifest["finished_at"],"collection_status":manifest["status"],
            "item_count":len(rows),"window":window,"arxiv_default_cap_assumption":arxiv_default_cap,
            "category_counts":category_counts,"source_lane_census":lane_census,"collector_counts":collector_counts,
            "archive_row_source_census":row_census,"metadata_merge_diagnostic":provenance,
            "exact_duplicate_url_count":sum(1 for n in Counter(r["url"] for r in rows).values() if n>1),
            "external_coverage":"unassessed"}


def inspect_archive(path: Path) -> tuple[dict,list[dict]]:
    archive = path.read_bytes()
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or names.count("collection.json")!=1:
            raise ValueError("invalid archive manifest")
        if sum(i.file_size for i in z.infolist())>100_000_000:
            raise ValueError("audit archive byte cap exceeded")
        raw=z.read("collection.json")
        manifest=json.loads(raw)
        rows=[json.loads(z.read(n)) for n in names if n.startswith("raw/") and n.endswith(".json")]
    result=analyze(manifest,rows)
    result["archive_sha256"]=sha(archive)
    result["manifest_sha256"]=sha(raw)
    return result,rows


def cross_day(reports: list[dict], observations: list[list[dict]]) -> dict:
    identities=defaultdict(list)
    for report,rows in zip(reports,observations):
        for r in rows:
            identities[r["id"]].append({"date":report["date"],"source":r["source"],
                                       "published":r.get("published"),"body_sha256":sha(r["raw_summary"].encode())})
    flips=[{"item_id":key,"observations":items} for key,items in sorted(identities.items())
           if len({i["source"] for i in items})>1]
    return {"unique_item_ids":len(identities),"recaptured_ids":sum(len(x)>1 for x in identities.values()),
            "source_label_changes":flips,"observations":sum(len(r) for r in observations),
            "external_coverage":"unassessed"}


def main() -> int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",action="append",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    results=[inspect_archive(path) for path in a.archive]
    reports,rows=zip(*results)
    chronology=sorted(zip(reports,rows),key=lambda x:x[0]["finished_at"])
    reports,rows=zip(*chronology)
    report={"schema_version":1,"scope":"historical archive diagnostic, not external coverage",
            "days":reports,"cross_day":cross_day(list(reports),list(rows))}
    report["report_sha256"]=sha(canonical(report))
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps({"report_sha256":report["report_sha256"],"days":[d["date"] for d in reports],
                      "observations":report["cross_day"]["observations"],"unique_ids":report["cross_day"]["unique_item_ids"]}))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
