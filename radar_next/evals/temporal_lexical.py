"""Untuned temporal/entity-aware lexical alternative for open-development retrieval.

Group by existing exact item ID, score eligible row texts using the same BM25
baseline, order entities by normalized title/ID alias match then best row rank,
and choose distinct dated versions before a second pass. This is metadata
retrieval, not entity resolution, semantic QA, or held-out generalization.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit

from radar_next.evals.retrieval_benchmark import FIXTURE, bm25, corpus_before, load_and_verify
from radar_next.ledger import Ledger, utc

MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9, "oct": 10,
    "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}
MONTH = "|".join(sorted(MONTHS, key=len, reverse=True))
MONTH_FIRST = re.compile(
    rf"\b({MONTH})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s+(\d{{4}}))?\b",
    re.IGNORECASE,
)
DAY_FIRST = re.compile(
    rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({MONTH})\.?(?:,?\s+(\d{{4}}))?\b",
    re.IGNORECASE,
)
ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
TEMPORAL = re.compile(
    r"\b(?:between|since|previous|prior|earlier|later|changed?|changes|repeat(?:ed)?|again|first|latest|newest|oldest)\b",
    re.IGNORECASE,
)


def parse_dates(query, as_of):
    """Dates explicit in query; an omitted year uses the most recent real date <= cutoff."""
    cutoff = datetime.fromisoformat(utc(as_of)).date()
    dates = set()
    for token in ISO_DATE.findall(query):
        try:
            parsed = date.fromisoformat(token)
        except ValueError:
            continue
        if parsed <= cutoff:
            dates.add(parsed)

    def add(month, day, year):
        if year:
            years = [int(year)]
        else:
            years = [cutoff.year, cutoff.year - 1]
        for y in years:
            try:
                value = date(y, MONTHS[month.lower()], int(day))
            except ValueError:
                continue
            if value <= cutoff:
                dates.add(value)
                break

    for month, day, year in MONTH_FIRST.findall(query):
        add(month, day, year)
    for day, month, year in DAY_FIRST.findall(query):
        add(month, day, year)
    return sorted(d.isoformat() for d in dates)


def compact(text):
    return "".join(re.findall("[a-z0-9]+", text.lower()))


def aliases(row):
    """Identity-derived aliases only, excluding meaningless short/numeric labels."""
    external = row["item_id"].partition(":")[2]
    if external.startswith(("https://", "http://")):
        leaf = urlsplit(external).path.rstrip("/").rsplit("/", 1)[-1]
    else:
        leaf = external.rstrip("/").rsplit("/", 1)[-1]
    # A title often begins with the system name, then a colon, em dash or
    # parenthetical category; source-derived aliases, never manual overrides.
    title_prefix = re.split(r"[:—–(]", row["title"], maxsplit=1)[0]
    values = {compact(x) for x in (leaf, row["title"], title_prefix)}
    return {x for x in values if len(x) >= 6 and any(c.isalpha() for c in x)}


def direct_alias_strength(rows, query):
    query_compact = compact(query)
    return max((len(alias) for row in rows for alias in aliases(row) if alias in query_compact), default=0)


def temporal_rank(rows, query, as_of, k=10):
    """Input corpus must already enforce snapshot completion; defensively filter observations."""
    cutoff = utc(as_of)
    eligible = [row for row in rows if row["observed_at"] <= cutoff]
    if not eligible:
        return []
    by_entity = defaultdict(list)
    for row in eligible:
        by_entity[row["item_id"]].append(row)
    lexical_ids = bm25(eligible, query, k=len(eligible))
    rank = {oid: idx for idx, oid in enumerate(lexical_ids)}
    worst_rank = len(rank) + 1
    requested = parse_dates(query, cutoff)
    has_temporal_intent = bool(requested or TEMPORAL.search(query))
    entities = []
    for item_id, group in by_entity.items():
        strength = direct_alias_strength(group, query)
        best = min((rank.get(row["id"], worst_rank) for row in group))
        if not strength and best == worst_rank:
            continue
        # Stable descending observed time for the fallback of an alias-only row.
        group.sort(key=lambda row: row["id"])
        group.sort(key=lambda row: row["observed_at"], reverse=True)
        group.sort(key=lambda row: rank.get(row["id"], worst_rank))
        entities.append((strength, best, item_id, group))
    entities.sort(key=lambda entry: (-entry[0], entry[1], entry[2]))
    ranked = []
    tails = []
    for _, _, _, group in entities:
        chosen = []
        if requested:
            for requested_date in requested:
                exact = next((row for row in group if row["observed_at"][:10] == requested_date), None)
                if exact:
                    chosen.append(exact)
        elif has_temporal_intent and len(group) > 1:
            # A history/change question without precise dates needs endpoints.
            ordered = sorted(group, key=lambda row: (row["observed_at"], row["id"]))
            chosen = [ordered[0], ordered[-1]]
        if not chosen:
            chosen = [group[0]]
        used = {row["id"] for row in chosen}
        ranked.extend(row["id"] for row in chosen)
        tails.append([row["id"] for row in group if row["id"] not in used])
        if len(ranked) >= k:
            return ranked[:k]
    # Round-robin additional versions, so one repeated entity cannot crowd
    # out the first evidence version from unrelated matched entities.
    while any(tails) and len(ranked) < k:
        for tail in tails:
            if tail:
                ranked.append(tail.pop(0))
                if len(ranked) >= k:
                    break
    return ranked[:k]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, nargs="+", required=True)
    args = parser.parse_args()
    fixture = json.loads(FIXTURE.read_text())
    with Ledger(":memory:") as ledger:
        load_and_verify(args.archives, fixture, ledger)
        corpus = {}
        predictions = {}
        for question in fixture["queries"]:
            cutoff = question["as_of"]
            if cutoff not in corpus:
                corpus[cutoff] = corpus_before(ledger, cutoff)
            predictions[question["id"]] = temporal_rank(corpus[cutoff], question["query"], cutoff)
    print(json.dumps(predictions, indent=2))


if __name__ == "__main__":
    main()
