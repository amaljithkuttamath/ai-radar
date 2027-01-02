"""Build a fail-closed, source-span-attested *preview* from a curated evidence plan.

Literal source extraction and display are deterministic. This is not a semantic
judge, a provider-authenticated review, or automatic editorial selection.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from string import Formatter

from .evidence import find_span
from .ledger import Ledger, canonical, sha, utc
from .preview.packet import packet_digest, require_https, validate as validate_reader

ROLES = {"scope", "result", "cost", "limit", "negative", "availability", "method", "baseline", "uncertainty"}
SAFE_FIELD = re.compile(r"[a-z][a-z0-9_]*\Z")


def render_template(template: str, values: dict[str, str]) -> tuple[str, set[str]]:
    """Substitute exact source tokens only; no attribute access or literal quantitative claims."""
    used = set()
    parts = []
    for literal, field, format_spec, conversion in Formatter().parse(template):
        # The curated template provides language/logic, but every numeric token in material
        # finding/caveat/metric text must come from source-attested fact slots.
        if any(c.isdigit() for c in literal):
            raise ValueError("numerical content must come from an exact source fact")
        parts.append(literal)
        if field is not None:
            if not SAFE_FIELD.fullmatch(field) or format_spec or conversion or field not in values:
                raise ValueError("unknown or unsafe fact placeholder")
            parts.append(values[field])
            used.add(field)
    return "".join(parts), used


def source_version(row: dict, plan: dict, cutoff: str) -> dict:
    url = require_https(plan["url"])
    observed_url = row["url"].rstrip("/")
    # A pinned arXiv version can derive from the observed paper identity; it is a
    # manually inspected version reference, not a captured/authenticated origin.
    if not (url.rstrip("/") == observed_url or
            (observed_url.startswith("https://arxiv.org/abs/") and
             re.fullmatch(re.escape(observed_url) + r"v[1-9][0-9]*", url))):
        raise ValueError("source version does not match observed identity")
    published = utc(plan["version_at"]) if plan.get("version_at") else None
    if published and published > cutoff:
        raise ValueError("source version postdates snapshot")
    if url.rstrip("/") != observed_url and not published:
        raise ValueError("versioned source needs a dated version reference")
    return {"captured_url": row["url"], "version_url": url, "version_at": published,
            "version_basis": "manually inspected reference; not independently authenticated"}


def extract_facts(row: dict, specs: list[dict], ledger: Ledger, snapshot_id: str, version: dict) -> tuple:
    values = {}
    receipts = []
    critical = set()
    roles = set()
    for spec in specs:
        key = spec["id"]
        role = spec["role"]
        if not SAFE_FIELD.fullmatch(key) or key in values or role not in ROLES:
            raise ValueError("invalid/duplicate fact ID or role")
        if type(spec.get("critical")) is not bool:
            raise ValueError("fact must explicitly declare whether critical")
        text = spec["value"]
        quote = spec["anchor"]
        if not isinstance(text, str) or not text.strip() or quote.count(text) != 1:
            raise ValueError("fact value must occur exactly once in its source anchor")
        span = find_span(row, quote)
        checked = span.check(ledger, snapshot_id)
        values[key] = text
        roles.add(role)
        if spec["critical"]:
            critical.add(key)
        receipt = {"fact_id": key, "value": text, "role": role, "critical": spec["critical"],
                   "observation_id": row["id"], "item_id": row["item_id"], "body_sha256": span.body_sha,
                   "start": span.start, "end": span.end, "span_sha256": sha(span.quote.encode()),
                   "observed_at": checked["observed_at"], "published_at": checked["published_at"],
                   "source": row["source"], "source_kind": row["kind"], **version,
                   "span_integrity": "pass", "semantic_support": "unassessed",
                   "review_identity_verified": False}
        # Receipt does not reproduce arbitrary long source excerpts.
        receipt["receipt_id"] = "fact:" + sha(canonical(receipt))
        receipts.append(receipt)
    if not {"scope", "result"}.issubset(roles) or not roles.intersection({"limit", "negative", "uncertainty", "availability"}):
        raise ValueError("each card requires scope/result and explicit limitation or availability")
    if not critical:
        raise ValueError("each card needs critical reader facts")
    return values, receipts, critical


def build_packet(ledger: Ledger, snapshot_id: str, plan: dict) -> dict:
    if plan.get("schema_version") != 1 or plan.get("snapshot_id") != snapshot_id:
        raise ValueError("curated plan does not identify the selected snapshot")
    snapshot = ledger.summary(snapshot_id)
    cutoff = snapshot["completed_at"]
    edition = cutoff[:10]
    if edition != plan["edition"]:
        raise ValueError("plan date does not match captured edition")
    packet = {
        "schema_version": 2, "origin": "curated_source_span_preview", "edition": edition, "subject": plan["subject"], "preheader": plan["preheader"],
        "headline": plan["headline"], "lead": plan["lead"], "email_lead": plan["email_lead"],
        "hero_label": "DEVELOPMENT REPLAY · CURATED EVIDENCE", "reader_trail": plan["reader_trail"],
        "empty_message": "No evidence-backed decision cards available; this preview is not sendable.",
        "status": "Ledger-backed development replay; curated selection and templates. Exact source spans checked; independent semantic support unassessed. Not sent.",
        "email_status": "Development replay · source spans checked, semantic review unassessed · not sent.",
        "collection": {
            "status": {"degraded": "partial", "complete": "ok", "ok": "ok", "failed": "failed"}[snapshot["manifest_status"]],
            "observations": snapshot["observation_count"],
            "issues": [f'{i["source"]}: {i["status"]}' for i in snapshot["reported_source_issues"]],
            "external_coverage": "unassessed",
        },
        "edition_links": plan["edition_links"], "cards": [],
        "critique": plan.get("critique", {}), "corrections": [],
        "provenance": {"mode": "curated_source_span_preview", "snapshot_id": snapshot_id,
                       "archive_sha256": snapshot["archive_sha"], "as_of": cutoff,
                       "plan_sha256": sha(canonical(plan)), "semantic_support": "unassessed",
                       "review_identity_verified": False, "publication_eligible": False}
    }
    for spec in plan["cards"]:
        rows = ledger.observations(snapshot_id, spec["item_id"])
        if len(rows) != 1:
            raise ValueError("plan source observation absent or ambiguous")
        row = rows[0]
        if row["body_sha"] != spec["expected_body_sha256"]:
            raise ValueError("curated plan refers to a different captured source body")
        if row["kind"] != "paper_metadata":
            raise ValueError("community headlines are not admissible research result evidence")
        if row["observed_at"] > cutoff:
            raise ValueError("observation postdates cutoff")
        version = source_version(row, spec["source_version"], cutoff)
        values, receipts, critical = extract_facts(row, spec["facts"], ledger, snapshot_id, version)
        card = {k: spec[k] for k in ("id", "action", "topic", "title", "name", "decision", "email_title",
                                    "email_role", "metric_label")}
        # Freshness is observation/version scoped; without a prior edition identity check
        # we cannot call the source new.
        card["freshness"] = "CAPTURED " + row["observed_at"][:10] + " · NOVELTY UNASSESSED"
        card["sources"] = [{"label": "Captured paper reference", "url": version["version_url"]}]
        card["evidence"] = f'{len(receipts)} exact source spans in captured abstract; {row["source"]}. Semantic support independently unassessed.'
        card["receipts"] = receipts
        web_used = set()
        email_used = set()
        for field in ("finding", "caveat", "metric", "email_finding"):
            rendered, used = render_template(spec[field + "_template"], values)
            card[field] = rendered
            (email_used if field == "email_finding" else web_used).update(used)
        if card["email_role"] == "primary":
            card["email_decision"] = spec["email_decision"]
        if not critical.issubset(web_used) or not critical.issubset(email_used):
            raise ValueError("critical material facts must appear in both web and email")
        packet["cards"].append(card)
    packet["packet_sha256"] = packet_digest(packet)
    validate_reader(packet)
    verify_packet(ledger, packet)
    return packet


def verify_packet(ledger: Ledger, packet: dict) -> None:
    """Verify the packet digest and all literal spans against the same frozen snapshot.

    This detects changes to the recorded evidence and presentation packet. It does not
    validate the semantics or provenance of human/assistant-authored templates.
    """
    p = packet["provenance"]
    if packet.get("packet_sha256") != packet_digest(packet):
        raise ValueError("packet digest mismatch")
    if p["mode"] != "curated_source_span_preview" or p["publication_eligible"] is not False:
        raise ValueError("unauthenticated preview must not publish")
    s = ledger.summary(p["snapshot_id"])
    if (s["archive_sha"] != p["archive_sha256"] or s["completed_at"] != p["as_of"]
            or packet["edition"] != s["completed_at"][:10]):
        raise ValueError("snapshot receipt mismatch")
    for card in packet["cards"]:
        if not card.get("receipts"):
            raise ValueError("missing fact receipts")
        for r in card["receipts"]:
            row = ledger.observation(p["snapshot_id"], r["observation_id"])
            if r["receipt_id"] != "fact:" + sha(canonical({k: v for k, v in r.items() if k != "receipt_id"})):
                raise ValueError("modified receipt")
            if row["body_sha"] != r["body_sha256"] or row["observed_at"] != r["observed_at"]:
                raise ValueError("body or observation receipt mismatch")
            if not 0 <= r["start"] < r["end"] <= len(row["body"]):
                raise ValueError("receipt range out of bounds")
            literal = row["body"][r["start"]:r["end"]]
            if sha(literal.encode()) != r["span_sha256"] or literal.count(r["value"]) != 1:
                raise ValueError("span receipt mismatch")
            if r["semantic_support"] != "unassessed" or r["review_identity_verified"] is not False:
                raise ValueError("receipt cannot claim authenticated semantic judgment")


def verify_against_plan(ledger: Ledger, packet: dict, plan: dict) -> None:
    """Rebuild from the separately retained plan; compare full packet bytes canonically."""
    if packet["provenance"]["plan_sha256"] != sha(canonical(plan)):
        raise ValueError("pinned curated plan mismatch")
    verify_packet(ledger, packet)
    expected = build_packet(ledger, packet["provenance"]["snapshot_id"], plan)
    if canonical(expected) != canonical(packet):
        raise ValueError("packet differs from reproducible curated source plan")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text())
    with Ledger(args.db) as ledger:
        result = build_packet(ledger, plan["snapshot_id"], plan)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"edition": result["edition"], "cards": len(result["cards"]),
                      "fact_receipts": sum(len(c["receipts"]) for c in result["cards"]),
                      "packet_sha256": result["packet_sha256"], "publication_eligible": False}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
