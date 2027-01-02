"""Detached, fail-closed semantic-review challenge for a reader preview.

A digest proves byte identity, not reviewer authentication or semantic support.
The review object is deliberately *untrusted*. Even a complete, structurally
valid report never authorizes publication. A separately governed attestation
service must authenticate reviewer and writer identities, review policy and
the exact challenge/response before that can change. The candidate must not
choose that trust root. This prototype never installs one or accepts a caller
boolean asserting trust.
"""
from __future__ import annotations

import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re

from .ledger import canonical, sha
from .preview.packet import full_finding, headline_value, issue_date, scope_line, validate

ARTIFACTS = ("edition.json", "index.html", "email.html", "email.txt", "style.css", "app.js")
HEX = re.compile(r"[a-f0-9]{64}\Z")
VERDICTS = {"supported", "contradicted", "insufficient", "abstain", "nonfactual"}


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"nonempty {name} required")
    return value


def _digest(value, name):
    if not isinstance(value, str) or not HEX.fullmatch(value):
        raise ValueError(f"invalid {name}")
    return value


class _ReviewText(HTMLParser):
    """Include hidden preview text, links and accessibility attributes.

    This is parser-derived review material, not a browser/visibility test.
    Source HTML bytes (and script/style/JSON) are separately hashed.
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        if data.strip():
            self.parts.append(data.strip())

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in {"alt", "aria-label", "title", "href", "src", "content"} and value:
                self.parts.append(f"[{tag} {name}: {value}]")


def _reviewable_text(raw):
    parser = _ReviewText()
    parser.feed(raw.decode("utf-8"))
    parser.close()
    return "\n".join(parser.parts)


def _leaves(value, path):
    """Flatten visible nested lists/records without allowing author-picked exemptions."""
    if isinstance(value, dict):
        for key in sorted(value):
            yield from _leaves(value[key], f"{path}/{key}")
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from _leaves(item, f"{path}/{i}")
    elif value is not None:
        yield path, value if isinstance(value, str) else canonical(value).decode()


def make_manifest(bundle: Path, *, challenge_id: str, rubric_sha256: str,
                  claimed_writer: str) -> dict:
    """Load the exact replay bundle and return a deterministic detached challenge.

    The caller supplies an issuance ID and externally pinned rubric digest.
    This merely describes their claimed values; their trust must be established
    outside this writable prototype. A real reviewer must inspect the original
    evidence sources rather than infer truth from fact tokens.
    """
    _text(challenge_id, "challenge ID")
    _digest(rubric_sha256, "rubric digest")
    _text(claimed_writer, "claimed writer")
    raw = {name: (bundle / name).read_bytes() for name in ARTIFACTS}
    packet = validate(json.loads(raw["edition.json"]))
    if packet["origin"] != "curated_source_span_preview":
        raise ValueError("review challenge requires a source-span preview")
    if not packet["cards"]:
        raise ValueError("empty preview has no semantic claim review")
    source = packet["provenance"]
    packet_sha = _digest(packet["packet_sha256"], "packet digest")
    refs = {}
    for card in packet["cards"]:
        for receipt in card["receipts"]:
            rid = receipt["receipt_id"]
            calculated = "fact:" + sha(canonical({
                k: v for k, v in receipt.items() if k != "receipt_id"
            }))
            if rid != calculated:
                raise ValueError("mismatched source receipt digest")
            # Receipt IDs pin *spans*, not merely the observation's identity.
            if rid in refs:
                raise ValueError("duplicate source receipt ID")
            refs[rid] = receipt

    units = []

    def add(surface, path, text, evidence_ids=(), critical=False):
        if not text:
            return
        unit = {"surface": surface, "path": path, "text": text,
                "evidence_ids": sorted(evidence_ids), "critical": critical}
        unit["unit_id"] = "review:" + sha(canonical({
            **unit, "snapshot_id": source["snapshot_id"], "packet_sha256": packet_sha,
        }))
        units.append(unit)

    # Whole-surface units catch unexpected claims introduced by a renderer,
    # including source URLs and hidden/preheader/accessibility text.
    all_ids = sorted(refs)
    for name, surface in (("index.html", "web"), ("email.html", "email_html"),
                          ("email.txt", "email_text")):
        rendered = _reviewable_text(raw[name]) if name.endswith(".html") else raw[name].decode("utf-8")
        add(surface, f"/artifacts/{name}", rendered, all_ids, critical=True)

    # Exact reader-visible fields; derived values use the production renderer's
    # formatting helpers rather than independently rounding percentages.
    for field in ("subject", "preheader", "email_lead", "email_status"):
        add("email", f"/{field}", packet[field], all_ids)
    for field in ("headline", "lead", "reader_trail", "status", "hero_label", "empty_message"):
        add("web", f"/{field}", packet[field], all_ids)
    add("shared", "/edition_label", issue_date(packet))
    add("shared", "/coverage", scope_line(packet))
    for field in ("collection", "edition_links", "critique", "corrections"):
        for path, value in _leaves(packet.get(field), f"/{field}"):
            add("web" if field in {"critique", "corrections"} else "shared", path, value, all_ids)

    for card in packet["cards"]:
        prefix = f'/cards/{card["id"]}'
        ids = sorted(r["receipt_id"] for r in card["receipts"])
        critical_ids = sorted(r["receipt_id"] for r in card["receipts"] if r["critical"])
        for field in ("action", "freshness", "topic", "title", "name", "metric_label",
                      "decision", "caveat", "evidence"):
            add("web", f"{prefix}/{field}", card[field], ids)
        add("web", f"{prefix}/display_metric", headline_value(card), ids)
        add("web", f"{prefix}/full_finding", full_finding(card), ids)
        for field in ("action", "freshness", "email_title", "email_decision"):
            add("email", f"{prefix}/{field}", card.get(field, ""), ids)
        add("email", f"{prefix}/full_finding", full_finding(card, email=True), ids)
        for field in ("sources", "comparisons", "headline_metric"):
            for path, value in _leaves(card.get(field), f"{prefix}/{field}"):
                add("shared", path, value, ids)
        for i, row in enumerate(card.get("comparisons", [])):
            if row["unit"] == "%":
                add("web", f"{prefix}/comparison/{i}/chart",
                    f'{row["label"]}: {row["before"]:g}% to {row["after"]:g}% '
                    f'({row["after"] - row["before"]:+.2f} pp)', ids)
        # Explicit per-surface must-not-omit qualification review. Presence
        # alone is insufficient (e.g. negation of “will be available”).
        for surface, fields in (
            ("web", ("title", "name", "metric_label", "finding", "caveat", "decision")),
            ("email", ("email_title", "email_finding", "email_decision")),
        ):
            combined = "\n".join(card.get(field, "") for field in fields)
            if surface == "web":
                combined += "\n" + headline_value(card) + "\n" + full_finding(card)
            else:
                combined += "\n" + full_finding(card, email=True)
            add(surface, f"{prefix}/material_qualifiers", combined, critical_ids, critical=True)

    result = {"schema_version": 1, "challenge_id": challenge_id,
              "rubric_sha256": rubric_sha256, "claimed_writer": claimed_writer,
              "packet_sha256": packet_sha, "snapshot_id": source["snapshot_id"],
              "archive_sha256": source["archive_sha256"], "as_of": source["as_of"],
              "artifact_sha256": {name: sha(data) for name, data in raw.items()},
              "source_receipts": refs, "units": units}
    result["manifest_sha256"] = sha(canonical(result))
    return result


def check_report(bundle: Path, manifest: dict, report: dict, *,
                 challenge_id: str, rubric_sha256: str, claimed_writer: str) -> dict:
    """Check untrusted report coverage and exact challenge bindings.

    No returned field represents authenticated semantic support. Require
    the challenge issuance parameters separately; a signed trust policy is
    *not* supplied by a candidate JSON field. No local trust shortcut exists.
    """
    expected = make_manifest(bundle, challenge_id=challenge_id,
                             rubric_sha256=rubric_sha256, claimed_writer=claimed_writer)
    if canonical(manifest) != canonical(expected):
        raise ValueError("manifest does not match exact bundle and issuance parameters")
    for key in ("challenge_id", "rubric_sha256", "manifest_sha256", "packet_sha256", "snapshot_id"):
        if report.get(key) != expected[key]:
            raise ValueError(f"report binding mismatch: {key}")
    reviewer = _text(report.get("claimed_reviewer"), "claimed reviewer")
    _text(report.get("claimed_request_id"), "claimed provider request ID")
    if reviewer.strip().casefold() == claimed_writer.strip().casefold():
        raise ValueError("claimed reviewer matches claimed writer")
    if not isinstance(report.get("verdicts"), list):
        raise ValueError("review verdict list required")
    expected_units = {u["unit_id"]: u for u in expected["units"]}
    seen = set()
    counts = dict.fromkeys(sorted(VERDICTS), 0)
    blockers = []
    for row in report["verdicts"]:
        if not isinstance(row, dict):
            raise ValueError("invalid review verdict")
        uid = row.get("unit_id")
        if uid not in expected_units or uid in seen:
            raise ValueError("unexpected or duplicate review unit")
        seen.add(uid)
        verdict = row.get("verdict")
        if verdict not in VERDICTS:
            raise ValueError("unsupported verdict")
        _text(row.get("rationale"), "rationale")
        evidence = row.get("evidence_ids")
        unit = expected_units[uid]
        if not isinstance(evidence, list) or not all(isinstance(x, str) for x in evidence):
            raise ValueError("review evidence must be a list of exact receipt IDs")
        if len(set(evidence)) != len(evidence) or not set(evidence).issubset(unit["evidence_ids"]):
            raise ValueError("review evidence ID outside expected unit")
        if unit["critical"] and verdict == "supported" and set(evidence) != set(unit["evidence_ids"]):
            raise ValueError("critical qualification review must cite all required receipts")
        if verdict == "supported" and unit["evidence_ids"] and not evidence:
            raise ValueError("supported review unit must cite required evidence")
        # No externally governed nonfactual allowlist is installed. Treat
        # nonfactual classifications as blockers rather than letting a report
        # exempt a candidate factual field by changing its verdict.
        if verdict != "supported":
            blockers.append(uid)
        counts[verdict] += 1
    if seen != set(expected_units):
        raise ValueError("incomplete review unit coverage")
    return {
        "schema_version": 1, "manifest_sha256": expected["manifest_sha256"],
        "structurally_complete": True, "reported_verdict_counts": counts,
        "reported_blockers": blockers, "review_identity_verified": False,
        "writer_identity_verified": False, "verified_semantic_support": "unassessed",
        "publication_eligible": False,
        "reasons": ["no independently governed authenticated attestation verifier configured"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("build", "check"))
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--challenge-id", required=True)
    parser.add_argument("--rubric-sha256", required=True)
    parser.add_argument("--claimed-writer", required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    options = {"challenge_id": args.challenge_id, "rubric_sha256": args.rubric_sha256,
               "claimed_writer": args.claimed_writer}
    if args.operation == "build":
        result = make_manifest(args.bundle, **options)
        args.manifest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
        print(json.dumps({"manifest_sha256": result["manifest_sha256"], "units": len(result["units"]),
                          "sources": len(result["source_receipts"]), "publication_eligible": False}))
    else:
        if args.report is None:
            parser.error("--report is required for check")
        result = check_report(args.bundle, json.loads(args.manifest.read_text()),
                              json.loads(args.report.read_text()), **options)
        print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

