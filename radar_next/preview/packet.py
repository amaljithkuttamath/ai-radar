"""Reader-packet validation and formatting. Not a claim or reviewer authenticator."""
from __future__ import annotations

from datetime import date
import math
import hashlib
import json
import re
from urllib.parse import urlsplit

ACTIONS = ("ADOPT", "TEST", "WATCH")
COLLECTION_STATES = {
    "partial": "PARTIAL COVERAGE",
    "ok": "COLLECTION REPORTED OK",
    "failed": "COLLECTION FAILED",
    "unknown": "COVERAGE UNASSESSED",
}



def packet_digest(packet: dict) -> str:
    value = {k: v for k, v in packet.items() if k != "packet_sha256"}
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


def require_https(url: str) -> str:
    if not isinstance(url, str) or any(c.isspace() or ord(c) < 32 for c in url):
        raise ValueError("invalid citation URL")
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise ValueError("citation/edition target must be an absolute HTTPS URL")
    return url


def string_fields(obj, fields):
    for key in fields:
        if not isinstance(obj.get(key), str) or not obj[key].strip():
            raise ValueError(f"missing text field {key}")


def validate(packet: dict) -> dict:
    if packet.get("schema_version") != 2:
        raise ValueError("unsupported reader packet version")
    origin = packet.get("origin")
    if origin not in {"manual_preview", "curated_source_span_preview"}:
        raise ValueError("explicit packet origin required")
    if origin == "curated_source_span_preview":
        receipt = packet.get("provenance")
        if (not isinstance(receipt, dict) or receipt.get("mode") != origin
                or receipt.get("publication_eligible") is not False
                or receipt.get("semantic_support") != "unassessed"
                or receipt.get("review_identity_verified") is not False
                or packet.get("packet_sha256") != packet_digest(packet)):
            raise ValueError("untrusted or modified source-span preview packet")
    elif "provenance" in packet or "packet_sha256" in packet:
        raise ValueError("manual sample cannot carry ledger receipt claims")
    if date.fromisoformat(packet["edition"]).isoformat() != packet["edition"]:
        raise ValueError("edition date must be YYYY-MM-DD")
    string_fields(packet, ("subject", "preheader", "headline", "lead", "email_lead", "status",
                            "email_status", "hero_label", "reader_trail", "empty_message"))
    collection = packet["collection"]
    if collection["status"] not in COLLECTION_STATES:
        raise ValueError("unknown collection status")
    number = collection["observations"]
    if number is not None and (type(number) is not int or number < 0):
        raise ValueError("observation count must be nonnegative integer or null")
    issues = collection["issues"]
    if not isinstance(issues, list) or not all(isinstance(i, str) and i.strip() for i in issues):
        raise ValueError("collection issues must be explicit text")
    if collection.get("external_coverage") != "unassessed":
        raise ValueError("preview cannot claim externally verified coverage")
    for link in packet["edition_links"]:
        string_fields(link, ("label", "url"))
        require_https(link["url"])
    cards = packet["cards"]
    ids = set()
    for card in cards:
        string_fields(card, ("id", "action", "topic", "freshness", "title", "name", "metric_label",
                              "finding", "decision", "caveat", "evidence", "email_title",
                              "email_finding", "email_role"))
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", card["id"]) or card["id"] in ids:
            raise ValueError("card IDs must be safe and unique")
        ids.add(card["id"])
        if card["action"] not in ACTIONS or card["email_role"] not in {"primary", "compact"}:
            raise ValueError("invalid action or email presentation role")
        if card["email_role"] == "primary":
            string_fields(card, ("email_decision",))
        if not card["sources"]:
            raise ValueError("card missing source")
        if origin == "curated_source_span_preview":
            if not card.get("receipts") or any(
                r.get("span_integrity") != "pass" or r.get("semantic_support") != "unassessed"
                or r.get("review_identity_verified") is not False for r in card["receipts"]
            ):
                raise ValueError("source-span preview is missing a valid local receipt")
        elif "receipts" in card:
            raise ValueError("manual sample cannot carry ledger fact receipts")
        for source in card["sources"]:
            string_fields(source, ("label", "url"))
            require_https(source["url"])
        source_urls = {s["url"] for s in card["sources"]}
        named = set()
        for row in card.get("comparisons", []):
            string_fields(row, ("id", "label", "unit", "source"))
            if row["id"] in named:
                raise ValueError("duplicate comparison ID")
            named.add(row["id"])
            if row["source"] not in source_urls:
                raise ValueError("comparison must reference a card source")
            if row["unit"] not in {"%", "s"}:
                raise ValueError("unknown comparison unit")
            for val in (row["before"], row["after"]):
                if type(val) not in (int, float) or not math.isfinite(val) or val < 0:
                    raise ValueError("comparison must be a finite nonnegative number")
                if row["unit"] == "%" and val > 100:
                    raise ValueError("percentage exceeds bounds")
        metric = card.get("headline_metric")
        if metric is not None:
            if metric.get("kind") != "ratio" or metric.get("comparison") not in named:
                raise ValueError("headline must reference a comparison ratio")
            row = next(r for r in card["comparisons"] if r["id"] == metric["comparison"])
            if row["after"] <= 0:
                raise ValueError("ratio requires positive denominator")
        else:
            string_fields(card, ("metric",))
    for correction in packet.get("corrections", []):
        string_fields(correction, ("title", "text", "source"))
        require_https(correction["source"])
    return packet


def issue_date(packet: dict) -> str:
    return date.fromisoformat(packet["edition"]).strftime("%b %d, %Y").upper()


def scope_line(packet: dict) -> str:
    c = packet["collection"]
    pieces = list(c["issues"])
    if c["observations"] is not None:
        pieces.append(f"{c['observations']} observations")
    pieces.append("External coverage unassessed")
    return " · ".join(pieces)


def metrics_text(card: dict) -> str:
    return "; ".join(
        f"{r['label']}: {r['before']:g} → {r['after']:g}{r['unit']}"
        for r in card.get("comparisons", [])
    )


def headline_value(card: dict) -> str:
    if "headline_metric" not in card:
        return card["metric"]
    ref = card["headline_metric"]["comparison"]
    row = next(r for r in card["comparisons"] if r["id"] == ref)
    # Display an explicitly rounded ratio, avoid false precision from rounded timings.
    return f"~{row['before'] / row['after']:.1f}×"


def full_finding(card: dict, email: bool = False) -> str:
    text = card["email_finding" if email else "finding"]
    metric = metrics_text(card)
    return f"{text} {metric}." if metric else text
