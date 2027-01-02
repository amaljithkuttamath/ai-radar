"""Offline, loss-auditable compact preview of an extractive proposal.

The budget is hard. A selected card is either shown with every original quote
(and necessary local antecedent repair), or withheld in full and labeled. A
lexical antecedent check is not proof of semantic completeness.
"""
from __future__ import annotations

import argparse
from itertools import product
import json
from pathlib import Path
import re

from .evidence import Span
from .ledger import Ledger, canonical, sha
from .proposer import render_text, sentences, verify_proposal

VERSION = "compact-quote-guard-v1"
# Only syntactic transition phrases. Do not remove uncertainty, negations,
# author attribution, constraints, comparison, availability or any quantity.
TRANSITION = re.compile(r"^(?:In conclusion|In summary|To summarize|Furthermore|Moreover),\s+")
# Conservative explicit cross-sentence deictic references, not general coreference.
ANTECEDENT = re.compile(r"^(?:To address this limitation|This (?:comes|means|suggests|indicates|is|shows)|"
                        r"These (?:results|findings|observations)|Both (?:are|were)|"
                        r"The (?:former|latter)|It\b|Its\b)", re.I)


def quote_id(card: dict, start: int, end: int, text: str) -> str:
    return "quote:" + sha(canonical({"observation_id": card["observation_id"], "body_sha256": card["body_sha256"],
                                     "start": start, "end": end, "text": text}))


def protected_phrases(source: dict, excerpt: dict, *, contextual: bool) -> dict:
    """Link exact original sentence receipt and exact displayed phrase receipt.

    Removing a small explicit discourse transition is the only permitted phrase
    transformation; all substantive source words stay intact.
    """
    text = excerpt["text"]
    start, end = excerpt["start"], excerpt["end"]
    original_id = quote_id(source, start, end, text)
    match = TRANSITION.match(text)
    omitted = None
    if match and text[match.end():].strip():
        offset = match.end()
        omitted = {"start": start, "end": start + offset, "text": text[:offset],
                   "reason": "explicit discourse-transition prefix only"}
        text = text[offset:]
        start += offset
    roles = excerpt.get("roles", ["antecedent_context"])
    return {"original_quote_id": original_id, "quote_id": quote_id(source, start, end, text),
            "original_start": excerpt["start"], "original_end": excerpt["end"],
            "start": start, "end": end, "text": text, "span_sha256": sha(text.encode()),
            "roles": roles, "contextual": contextual, "omitted_prefix": omitted,
            "semantic_support": "unassessed"}


def expand_card(ledger: Ledger, proposal: dict, card: dict) -> dict:
    row = ledger.observation(proposal["snapshot_id"], card["observation_id"])
    exact = sentences(row["body"])
    positions = {(s.start, s.end): i for i, s in enumerate(exact)}
    original = {}
    for q in card["excerpts"]:
        idx = positions.get((q["start"], q["end"]))
        if idx is None:
            raise ValueError("original excerpt is not an exact current sentence receipt")
        original[idx] = q
    active = set(original)
    # Chase explicit antecedents recursively, but only within the same captured body.
    frontier = list(active)
    while frontier:
        idx = frontier.pop()
        if idx > 0 and ANTECEDENT.match(exact[idx].text) and idx - 1 not in active:
            active.add(idx - 1)
            frontier.append(idx - 1)
    quotes = []
    for idx in sorted(active):
        s = exact[idx]
        original_quote = original.get(idx, {"text": s.text, "start": s.start, "end": s.end})
        q = protected_phrases(card, original_quote, contextual=idx not in original)
        Span(card["observation_id"], card["body_sha256"], q["start"], q["end"], q["text"]).check(
            ledger, proposal["snapshot_id"])
        if q["omitted_prefix"]:
            dropped = q["omitted_prefix"]
            Span(card["observation_id"], card["body_sha256"], dropped["start"], dropped["end"], dropped["text"]).check(
                ledger, proposal["snapshot_id"])
        quotes.append(q)
    return {k: card[k] for k in ("item_id", "observation_id", "body_sha256", "title", "url")} | {
        "original_quote_ids": [quote_id(card, q["start"], q["end"], q["text"]) for q in card["excerpts"]],
        "quotes": quotes, "display_status": "all_original_excerpts_retained",
        "semantic_support": "unassessed"}


def render(compact: dict) -> str:
    lines = [f"AI RADAR | {compact['as_of'][:10]} | EXTRACTIVE PREVIEW",
             "Captured paper assertions, not established findings. Exact excerpts are checked; semantic support, material completeness and external coverage are unassessed. Nothing published.",
             f"Collection: {compact['collection_status']} · {compact['observations']} observations.",
             "Unavailable source lanes: " + (", ".join(f"{i['source']} ({i['status']})" for i in compact["source_issues"])
                                             if compact["source_issues"] else "none reported") + ".",
             ""]
    for item in compact["cards"]:
        lines += ["Source title: " + item["title"], item["url"]]
        if item["display_status"] == "withheld_budget":
            lines += ["Details withheld: evidence and context do not safely fit this budget. Read the complete source before making a decision."]
        else:
            lines += ["Source quotes:"]
            lines += ['“' + q["text"] + '”' for q in item["quotes"]]
        lines += [""]
    lines += ["All displayed claims are source-reported; test scope, comparison and limitations before adoption."]
    return "\n".join(lines) + "\n"


def build_compact(ledger: Ledger, proposal: dict, budget: int = 320) -> dict:
    if type(budget) is not int or not 50 <= budget <= 2000:
        raise ValueError("word budget must be integer 50..2000")
    verify_proposal(ledger, proposal)
    full_cards = [expand_card(ledger, proposal, c) for c in proposal["cards"]]
    compact = {"schema_version": 1, "origin": VERSION, "snapshot_id": proposal["snapshot_id"],
               "source_proposal_sha256": proposal["proposal_sha256"], "as_of": proposal["as_of"],
               "collection_status": proposal["collection_status"], "observations": proposal["observations"],
               "source_issues": proposal["source_issues"],
               "semantic_support": "unassessed", "material_completeness": "unassessed",
               "publication_eligible": False, "external_coverage": "unassessed", "model_calls": 0,
               "word_budget": budget, "cards": []}
    # The upstream extractor caps the list at three. Enumerating the eight
    # possible subsets avoids a false failure when a tiny complete card is
    # shorter than its mandatory abstention label. Retain as many complete
    # cards as fit, breaking ties in original ranking order.
    if len(full_cards) > 3:
        raise ValueError("unexpected unbounded card count")
    withheld = [{**c, "quotes": [], "display_status": "withheld_budget"} for c in full_cards]
    possibilities = sorted(product((False, True), repeat=len(full_cards)),
                           key=lambda flags: (sum(flags), flags), reverse=True)
    for flags in possibilities:
        compact["cards"] = [full if show else old for show, full, old in zip(flags, full_cards, withheld)]
        if len(render(compact).split()) <= budget:
            break
    else:
        raise ValueError("budget cannot fit even the explicit abstentions and source labels")
    compact["metrics"] = {"full_preview_words": len(render_text(proposal).split()),
        "compact_preview_words": len(render(compact).split()),
        "original_quotes": sum(len(c["original_quote_ids"]) for c in full_cards),
        "displayed_original_quotes": sum(len(c["original_quote_ids"]) for c in compact["cards"]
                                          if c["display_status"] == "all_original_excerpts_retained"),
        "displayed_context_quotes": sum(q["contextual"] for c in compact["cards"] for q in c["quotes"]),
        "displayed_prefix_removals": sum(q["omitted_prefix"] is not None for c in compact["cards"] for q in c["quotes"]),
        "fully_displayed_cards": sum(c["display_status"] == "all_original_excerpts_retained" for c in compact["cards"]),
        "withheld_cards": sum(c["display_status"] == "withheld_budget" for c in compact["cards"])}
    compact["compact_sha256"] = sha(canonical(compact))
    return compact


def verify_compact(ledger: Ledger, proposal: dict, compact: dict) -> None:
    if canonical(build_compact(ledger, proposal, compact["word_budget"])) != canonical(compact):
        raise ValueError("compact preview differs from deterministic source-anchored replay")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--proposal", required=True, type=Path)
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--budget", default=320, type=int)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    proposal = json.loads(args.proposal.read_text())
    with Ledger(args.db) as ledger:
        ledger.import_archive(args.archive)
        compact = build_compact(ledger, proposal, args.budget)
        verify_compact(ledger, proposal, compact)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "compact.json").write_text(json.dumps(compact, indent=2, ensure_ascii=False) + "\n")
    (args.out / "compact.txt").write_text(render(compact))
    print(json.dumps({"compact_sha256": compact["compact_sha256"], "metrics": compact["metrics"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
