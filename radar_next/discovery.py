"""Curated, source-quoted discovery strip from a frozen corpus.

This is a short list of pointers, not autonomous news selection, complete
paper summaries, a semantic judge, or permission to publish.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

from .evidence import find_span
from .ledger import Ledger, canonical, sha
from .preview.packet import require_https
from .proposer import sentences, verify_proposal
from .reader import verify_against_plan

VERSION = "curated-frozen-discovery-v1"
MAX_ITEMS = 4
MIN_WORDS = 25
MAX_WORDS = 40
FUTURE = re.compile(r"\b(?:will (?:be (?:available|released|published)|release|publish|make available)"
                    r"|not yet available|upon acceptance|coming soon|planned release)\b", re.I)
SPONSOR = re.compile(r"\b(?:sponsored(?: by)?|paid partnership|advertorial|advertisement)\b", re.I)
ARXIV = re.compile(r"^(https://arxiv\.org/(?:abs|pdf)/[\w.\-/]+?)(?:v\d+)?(?:\.pdf)?/?$")
MARKUP = re.compile(r"<[/!a-z]", re.I)


def canonical_url(url: str) -> str:
    url = require_https(url).rstrip("/")
    m = ARXIV.fullmatch(url)
    if m:
        return m.group(1).replace("/pdf/", "/abs/")
    return url


def lead_exclusions(proposal: dict, packet: dict) -> dict:
    """Use both actual reader variants; exact source identity, not semantic dedup."""
    item_ids = {c["item_id"] for c in proposal["cards"]}
    urls = {canonical_url(c["url"]) for c in proposal["cards"]}
    for c in packet["cards"]:
        item_ids.update(r["item_id"] for r in c["receipts"])
        urls.update(canonical_url(s["url"]) for s in c["sources"])
    return {"item_ids": sorted(item_ids), "urls": sorted(urls),
            "source_proposal_sha256": proposal["proposal_sha256"], "curated_packet_sha256": packet["packet_sha256"]}


def render_item(item: dict) -> str:
    quotes = " ".join('“' + q["text"] + '”' for q in item["quotes"])
    return f'{item["label"]} · {item["provenance_label"]}\n{quotes}\n{item["url"]}'


def candidate(ledger: Ledger, snapshot_id: str, cutoff: str, spec: dict, exclusions: dict) -> tuple[dict | None, str]:
    matches = ledger.observations(snapshot_id, spec["item_id"])
    if len(matches) != 1:
        return None, "missing_or_ambiguous_source"
    row = matches[0]
    if row["body_sha"] != spec["expected_body_sha256"]:
        return None, "source_body_changed"
    if row["observed_at"] > cutoff or (row["published_at"] and row["published_at"] > cutoff):
        return None, "source_after_cutoff"
    try:
        url_key = canonical_url(row["url"])
    except ValueError:
        return None, "invalid_source_url"
    if row["item_id"] in exclusions["item_ids"] or url_key in exclusions["urls"]:
        return None, "selected_lead_duplicate"
    raw = json.loads(row["raw_json"])
    if raw.get("sponsored") is True or SPONSOR.search(row["source"] + " " + row["title"] + " " + row["body"]):
        return None, "explicit_promotion_marker"
    if MARKUP.search(row["title"]) or MARKUP.search(row["body"]):
        return None, "untrusted_markup_in_source"
    # A popularity-only observation is not evidence of the headline claim.
    # No generic community link without meaningful source evidence earns scarce space.
    if row["kind"] == "community":
        return None, "community_activity_not_claim_evidence"
    label = spec["label"]
    if not isinstance(label, str) or not label.strip() or label not in row["title"]:
        return None, "label_not_exact_source_title_fragment"
    if row["kind"] == "paper_metadata":
        provenance_label = "Paper abstract · self-reported · access unverified"
    elif row["kind"] == "unassessed":
        # Captured provider-labelled statement; neither independently authenticated,
        # nor a reported/verified research result. Require the entire short source body.
        provenance_label = "Unassessed feed · sponsorship, date/access unverified"
        if spec["quotes"] != [row["body"].strip()]:
            return None, "unassessed_source_requires_complete_short_statement"
    else:
        return None, "unsupported_source_class"
    exact_sentences = {s.text for s in sentences(row["body"])}
    required_availability = {s.text for s in sentences(row["body"]) if FUTURE.search(s.text)}
    if not required_availability.issubset(set(spec["quotes"])):
        return None, "future_access_qualifier_missing"
    if not spec["quotes"] or len(set(spec["quotes"])) != len(spec["quotes"]):
        return None, "missing_or_duplicate_quote"
    receipts = []
    for text in spec["quotes"]:
        if row["kind"] == "paper_metadata" and text not in exact_sentences:
            return None, "paper_quote_not_full_source_sentence"
        try:
            span = find_span(row, text)
            span.check(ledger, snapshot_id)
        except ValueError:
            return None, "source_quote_not_unique_or_exact"
        receipts.append({"text": span.quote, "start": span.start, "end": span.end,
                         "span_sha256": sha(span.quote.encode())})
    if sorted(receipts, key=lambda r: r["start"]) != receipts:
        return None, "source_quote_order_changed"
    item = {"item_id": row["item_id"], "observation_id": row["id"], "body_sha256": row["body_sha"],
            "source": row["source"], "source_kind": row["kind"], "label": label,
            "source_title": row["title"], "url": row["url"], "observed_at": row["observed_at"],
            "published_at": row["published_at"], "provenance_label": provenance_label,
            "quotes": receipts, "sponsorship": "unassessed_no_explicit_marker_in_captured_record",
            "access_status": "source_future_statement_included" if required_availability else "unverified",
            "semantic_support": "unassessed", "publication_eligible": False}
    words = len(render_item(item).split())
    if not MIN_WORDS <= words <= MAX_WORDS:
        return None, "word_budget_outside_25_40"
    item["words"] = words
    return item, "selected"


def build_discovery(ledger: Ledger, plan: dict, exclusions: dict) -> dict:
    if plan.get("schema_version") != 1 or len(plan["items"]) > MAX_ITEMS:
        raise ValueError("invalid/beyond budget curated discovery plan")
    s = ledger.summary(plan["snapshot_id"])
    if plan["edition"] != s["completed_at"][:10]:
        raise ValueError("plan edition/snapshot mismatch")
    result = {"schema_version": 1, "origin": VERSION, "snapshot_id": s["snapshot_id"],
              "archive_sha256": s["archive_sha"], "as_of": s["completed_at"],
              "collection_status": s["manifest_status"], "observations": s["observation_count"],
              "source_issues": s["reported_source_issues"], "plan_sha256": sha(canonical(plan)),
              "lead_exclusions": exclusions, "items": [], "abstained": [], "semantic_support": "unassessed",
              "publication_eligible": False, "model_calls": 0}
    used_ids, used_urls = set(), set()
    for spec in plan["items"]:
        item, reason = candidate(ledger, s["snapshot_id"], s["completed_at"], spec, exclusions)
        if item and (item["item_id"] in used_ids or canonical_url(item["url"]) in used_urls):
            item, reason = None, "discovery_duplicate"
        if item:
            result["items"].append(item)
            used_ids.add(item["item_id"])
            used_urls.add(canonical_url(item["url"]))
        else:
            result["abstained"].append({"item_id": spec["item_id"], "reason": reason})
    result["metrics"] = {"selected": len(result["items"]), "abstained": len(result["abstained"]),
                         "item_words": sum(i["words"] for i in result["items"]),
                         "paper_metadata": sum(i["source_kind"] == "paper_metadata" for i in result["items"]),
                         "unassessed_feed": sum(i["source_kind"] == "unassessed" for i in result["items"]),
                         "community": sum(i["source_kind"] == "community" for i in result["items"])}
    result["discovery_sha256"] = sha(canonical(result))
    return result


def render(result: dict) -> str:
    heading = "Worth a glance · Curated source pointers, not full summaries or independently assessed claims. Popularity excluded; sponsorship unassessed."
    if not result["items"]:
        return heading + "\nNo eligible pointers.\n"
    return heading + "\n\n" + "\n\n".join(render_item(item) for item in result["items"]) + "\n"


def verify_discovery(ledger: Ledger, plan: dict, exclusions: dict, result: dict) -> None:
    if canonical(result) != canonical(build_discovery(ledger, plan, exclusions)):
        raise ValueError("discovery strip differs from deterministic curated plan replay")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--proposal", required=True, type=Path)
    parser.add_argument("--packet", required=True, type=Path)
    parser.add_argument("--packet-plan", required=True, type=Path)
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text())
    proposal = json.loads(args.proposal.read_text())
    packet = json.loads(args.packet.read_text())
    packet_plan = json.loads(args.packet_plan.read_text())
    with Ledger(args.db) as ledger:
        ledger.import_archive(args.archive)
        verify_proposal(ledger, proposal)
        verify_against_plan(ledger, packet, packet_plan)
        if proposal["snapshot_id"] != plan["snapshot_id"] or packet["provenance"]["snapshot_id"] != plan["snapshot_id"]:
            raise ValueError("lead exclusions must use same frozen snapshot")
        exclusions = lead_exclusions(proposal, packet)
        result = build_discovery(ledger, plan, exclusions)
        verify_discovery(ledger, plan, exclusions, result)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "discovery.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    (args.out / "discovery.txt").write_text(render(result))
    print(json.dumps({"discovery_sha256": result["discovery_sha256"], "metrics": result["metrics"],
                      "abstained": result["abstained"], "render_words": len(render(result).split())}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
