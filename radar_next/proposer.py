"""Offline, extractive selection baseline; no model, paraphrase, or publication.

All excerpts are source-reported text, selected by fixed lexical heuristics.
A qualifier marker is not proof a caveat is relevant or that all caveats survived.
The proposer intentionally abstains rather than fabricate missing scope or context.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import re

from .evidence import Span
from .ledger import Ledger, canonical, sha
from .preview.packet import require_https

VERSION = "extractive-paper-baseline-v1"
SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\[(])")
SCOPE = re.compile(r"\b(benchmark|dataset|data set|tasks?|episodes?|rollouts?|participants?|subjects?|samples?|scenarios?|evaluation|test set|experiments?|policies|sites)\b", re.I)
QUANT = re.compile(r"\d[\d,.]*\s?(?:%|×|x\b|points?\b|fold\b|times\b|ms\b|seconds?\b|minutes?\b|hours?\b|cents?\b|dollars?\b|tasks?\b|benchmarks?\b|episodes?\b|sites?\b|models?\b|datasets?\b|samples?\b|tokens?\b)", re.I)
RESULT = re.compile(r"\b(?:achiev\w*|outperform\w*|improv\w*|reduc\w*|complet\w*|increase\w*|decreas\w*|surpass\w*|worse|success|costs?|accuracy|precision|recall|latency|throughput|performance)\b", re.I)
LIMIT = re.compile(r"\b(?:not enough|not significant|cannot rule out|exploratory|preliminary|limitations?|limited to|restricted to|only|under (?:the|an|a) assumption|in our (?:internal|synthetic)|internal (?:\w+ ){0,3}benchmark|synthetic (?:\w+ ){0,3}(?:benchmark|dataset)|on primary metrics|in controlled comparisons|at the GPU rental price|fails? to|worse|however|although|yet)\b", re.I)
AVAIL = re.compile(r"\b(?:will be (?:released|available)|(?:code|model|data|weights|checkpoint) (?:is|are|will be) (?:available|released)|we release|not (?:yet )?available|request access|beta access|upon acceptance)\b", re.I)
TOPICS = (
    ("Agents and evaluation", re.compile(r"\b(?:agents?|evaluators?|agentic|tool use|tool-use|computer-use|benchmarks?)\b", re.I)),
    ("Language and retrieval", re.compile(r"\b(?:LLMs?|language models?|retrieval|reasoning|questions?|RAG|text)\b", re.I)),
    ("Robotics and vision", re.compile(r"\b(?:robots?|robotics|video|vision|images?|embodied|multimodal)\b", re.I)),
    ("Efficiency and systems", re.compile(r"\b(?:inference|quantization|compression|hardware|latency|memory|throughput)\b", re.I)),
)
MAX_CARDS = 3
MAX_EXCERPT_WORDS = 295


@dataclass(frozen=True)
class Sentence:
    start: int
    end: int
    text: str


def sentences(body: str) -> list[Sentence]:
    """A simple exact-offset segmenter; not a linguistically complete tokenizer."""
    result = []
    start = 0
    for sep in [*SPLIT.finditer(body), None]:
        end = sep.start() if sep is not None else len(body)
        raw = body[start:end]
        trimmed = raw.strip()
        if trimmed:
            left = start + len(raw) - len(raw.lstrip())
            result.append(Sentence(left, left + len(trimmed), trimmed))
        if sep is not None:
            start = sep.end()
    return result


def topic(title: str, body: str) -> str:
    for label, rule in TOPICS:
        if rule.search(title):
            return label
    for label, rule in TOPICS:
        if rule.search(body):
            return label
    return "Other research"


def candidate(row: dict, cutoff: str) -> tuple[dict | None, str]:
    if row["kind"] != "paper_metadata":
        return None, "not_paper_metadata"
    if row["observed_at"] > cutoff or (row["published_at"] and row["published_at"] > cutoff):
        return None, "after_cutoff"
    try:
        source_url = require_https(row["url"])
    except ValueError:
        return None, "non_https_source"
    ss = sentences(row["body"])
    scope = {i for i, s in enumerate(ss) if SCOPE.search(s.text) and QUANT.search(s.text)}
    results = {i for i, s in enumerate(ss) if RESULT.search(s.text) and QUANT.search(s.text)}
    limits = {i for i, s in enumerate(ss) if LIMIT.search(s.text)}
    availability = {i for i, s in enumerate(ss) if AVAIL.search(s.text)}
    if not scope:
        return None, "no_quantified_scope_marker"
    if not results:
        return None, "no_quantified_result_marker"
    if not limits and not availability:
        return None, "no_qualifier_or_access_marker"
    # Preserve the complete selected sentences in their original order. Include all
    # detected qualifier/access clauses rather than silently extracting only positives.
    chosen = scope | results | limits | availability
    if sum(len(ss[i].text.split()) for i in chosen) > MAX_EXCERPT_WORDS:
        return None, "excerpts_exceed_budget"
    excerpts = []
    for i in sorted(chosen):
        s = ss[i]
        roles = [role for role, members in (
            ("scope_marker", scope), ("result_marker", results), ("qualifier_marker", limits),
            ("availability_marker", availability),
        ) if i in members]
        excerpts.append({"text": s.text, "start": s.start, "end": s.end, "roles": roles,
                         "span_sha256": sha(s.text.encode())})
    # Discrete, inspectable rank components rather than invented calibrated probabilities.
    score = (min(len(scope), 3) + min(len(results), 3) + min(len(limits), 3)
             + int(bool(availability)) + 2 * int(bool(scope & results)))
    return {"item_id": row["item_id"], "observation_id": row["id"], "body_sha256": row["body_sha"],
            "title": row["title"], "topic": topic(row["title"], row["body"]), "source": row["source"],
            "url": source_url, "observed_at": row["observed_at"], "published_at": row["published_at"],
            "excerpts": excerpts, "rank": score,
            "rank_components": {"scope_markers": len(scope), "result_markers": len(results),
                                "qualifier_markers": len(limits), "availability_markers": len(availability),
                                "joint_scope_result": bool(scope & results)},
            "next_action": "TEST SOURCE CLAIM: read the full source, check the benchmark and comparison, and reproduce on your own workload before adopting.",
            "semantic_support": "unassessed", "publication_eligible": False}, "candidate"


def build_proposal(ledger: Ledger, snapshot_id: str) -> dict:
    snapshot = ledger.summary(snapshot_id)
    counts = Counter()
    candidates = []
    for row in ledger.observations(snapshot_id):
        card, status = candidate(row, snapshot["completed_at"])
        counts[status] += 1
        if card:
            candidates.append(card)
    candidates.sort(key=lambda c: (-c["rank"], c["item_id"], c["observation_id"]))
    selected = []
    used_topics = set()
    used_urls = set()
    for diversify in (True, False):
        for card in candidates:
            if len(selected) >= MAX_CARDS:
                break
            if card["url"] in used_urls or (diversify and card["topic"] in used_topics):
                continue
            selected.append(card)
            used_topics.add(card["topic"])
            used_urls.add(card["url"])
    proposal = {"schema_version": 1, "origin": VERSION, "snapshot_id": snapshot_id,
                "archive_sha256": snapshot["archive_sha"], "as_of": snapshot["completed_at"],
                "collection_status": snapshot["manifest_status"],
                "source_issues": snapshot["reported_source_issues"], "observations": snapshot["observation_count"],
                "external_coverage": "unassessed", "eligibility_counts": dict(sorted(counts.items())),
                "candidate_ids": [c["item_id"] for c in candidates],
                "cards": selected, "semantic_support": "unassessed",
                "publication_eligible": False, "review_identity_verified": False, "model_calls": 0}
    for card in selected:
        for excerpt in card["excerpts"]:
            Span(card["observation_id"], card["body_sha256"], excerpt["start"], excerpt["end"],
                 excerpt["text"]).check(ledger, snapshot_id)
    proposal["proposal_sha256"] = sha(canonical(proposal))
    return proposal


def verify_proposal(ledger: Ledger, proposal: dict) -> None:
    expected = build_proposal(ledger, proposal["snapshot_id"])
    if canonical(proposal) != canonical(expected):
        raise ValueError("proposal differs from deterministic replay")


def render_text(proposal: dict) -> str:
    """Plain text diagnostic, not an email/publication packet."""
    lines = [f"AI RADAR | {proposal['as_of'][:10]} | AUTOMATIC EXTRACTIVE PREVIEW",
             "No writer or judge model. Captured paper assertions only; independent semantic review, external coverage and novelty unassessed. NOT SENDABLE.",
             f"Collection {proposal['collection_status']}; {proposal['observations']} captured observations; "
             f"{proposal['eligibility_counts'].get('candidate', 0)} matched the fixed marker heuristic.",
             ""]
    if not proposal["cards"]:
        lines += ["ABSTAIN: no paper matched the source-scope, result and qualifier heuristic.", ""]
    for card in proposal["cards"]:
        lines += [f"TEST | {card['topic']}", card["title"], card["url"]]
        for q in card["excerpts"]:
            lines += ["Source quote (" + ", ".join(q["roles"]) + "): " + q["text"]]
        lines += [card["next_action"], ""]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    with Ledger(args.db) as ledger:
        snapshot = ledger.import_archive(args.archive)
        proposal = build_proposal(ledger, snapshot["snapshot_id"])
        verify_proposal(ledger, proposal)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "proposal.json").write_text(json.dumps(proposal, ensure_ascii=False, indent=2) + "\n")
    (args.out / "preview.txt").write_text(render_text(proposal))
    print(json.dumps({"snapshot": proposal["snapshot_id"], "proposal_sha256": proposal["proposal_sha256"],
                      "eligibility_counts": proposal["eligibility_counts"],
                      "selected": [c["item_id"] for c in proposal["cards"]]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
