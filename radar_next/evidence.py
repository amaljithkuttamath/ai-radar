"""Claim-level contracts: span integrity is necessary, not semantic verification."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from .ledger import Ledger, canonical, sha


@dataclass(frozen=True)
class Span:
    observation_id: str
    body_sha: str
    start: int
    end: int
    quote: str

    def check(self, ledger: Ledger, snapshot_id: str) -> dict:
        row = ledger.observation(snapshot_id, self.observation_id)
        if row["body_sha"] != self.body_sha or sha(row["body"].encode()) != self.body_sha:
            raise ValueError("evidence body hash mismatch")
        if type(self.start) is not int or type(self.end) is not int:
            raise ValueError("offsets must be integers")
        if not 0 <= self.start < self.end <= len(row["body"]):
            raise ValueError("evidence offsets out of bounds")
        if not self.quote.strip() or row["body"][self.start:self.end] != self.quote:
            raise ValueError("evidence excerpt mismatch")
        return {k: row[k] for k in ("id", "item_id", "url", "observed_at", "published_at", "source", "kind")}


@dataclass(frozen=True)
class Claim:
    text: str
    evidence: tuple[Span, ...]
    author: str
    kind: str = "source_assertion"

    @property
    def id(self):
        return "claim:" + sha(canonical(asdict(self)))


@dataclass(frozen=True)
class Review:
    claim_id: str
    reviewer: str
    verdict: str
    rationale: str
    evidence_ids: tuple[str, ...]

    # A local receipt does not authenticate the reviewer; no external identity claim.


def evaluate(ledger: Ledger, snapshot_id: str, claim: Claim, review: Review | None = None) -> dict:
    """Validate exact evidence, temporal membership, and documented review; fail closed.

    A source assertion stays attributed. A reviewer can assess entailment, not establish
    underlying research validity. No independently verified label is synthesized here.
    """
    reasons = []
    sources = []
    if not claim.text.strip() or not claim.author.strip():
        reasons.append("empty claim or author")
    if claim.kind not in {"source_assertion", "analysis", "observation"}:
        reasons.append("unsupported claim kind")
    if not claim.evidence:
        reasons.append("missing evidence")
    for span in claim.evidence:
        try:
            sources.append(span.check(ledger, snapshot_id))
        except (KeyError, ValueError) as exc:
            reasons.append(str(exc))
    if len({span.observation_id for span in claim.evidence}) != len(claim.evidence):
        # Multiple spans may eventually be supported; do not inflate this prototype's count.
        reasons.append("duplicate evidence observation")
    result = {"claim_id": claim.id, "span_integrity": "fail" if reasons else "pass",
              "semantic_support": "unassessed", "reasons": reasons, "sources": sources,
              "publication_eligible": False, "review_identity_verified": False}
    if reasons:
        return result
    if review is None:
        return result
    allowed = {"supported", "contradicted", "insufficient"}
    if (review.claim_id != claim.id or review.reviewer == claim.author or not review.reviewer.strip()
            or review.verdict not in allowed or not review.rationale.strip()
            or set(review.evidence_ids) != {span.observation_id for span in claim.evidence}):
        result["reasons"].append("invalid or non-independent review receipt")
        return result
    result["semantic_support"] = review.verdict
    result["review_receipt"] = asdict(review)
    # This prototype cannot authenticate reviewer identity or source origin, so publication
    # stays disabled even when a supplied receipt describes a supported claim.
    return result


def find_span(row: dict, quote: str) -> Span:
    if not quote or row["body"].count(quote) != 1:
        raise ValueError("quote must occur exactly once")
    start = row["body"].index(quote)
    return Span(row["id"], row["body_sha"], start, start + len(quote), quote)


def scorecard(results: list[dict]) -> dict:
    total = len(results)
    def count(verdict):
        return sum(r["semantic_support"] == verdict for r in results)
    return {"claims": total, "exact_span_pass": sum(r["span_integrity"] == "pass" for r in results),
            "supported": count("supported"), "contradicted": count("contradicted"),
            "insufficient": count("insufficient"), "unassessed": count("unassessed"),
            "publishable": sum(r["publication_eligible"] for r in results),
            "support_rate": count("supported") / total if total else None}
