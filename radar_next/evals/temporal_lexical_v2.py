"""Untuned, cutoff-bound metadata retrieval candidate with explicit time intent.

A ranking diagnostic, not a claim about external novelty, absence or semantic
answers. Original BM25 and v1 are unchanged. Unsupported/ambiguous dates or
requests with no meaningful lexical/identity evidence yield no predictions.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from radar_next.evals.retrieval_benchmark import FIXTURE, bm25, corpus_before, load_and_verify, tokens
from radar_next.evals.temporal_lexical import MONTH, MONTHS
from radar_next.ledger import Ledger, utc

ORDINAL = r"(?:st|nd|rd|th)?"
SEP = r"(?:[-–—]|to|through)"
MONTH_RANGE = re.compile(
    rf"\b({MONTH})\.?\s+(\d{{1,2}}){ORDINAL}\s*{SEP}\s*(\d{{1,2}}){ORDINAL}(?:,?\s+(\d{{4}}))?\b",
    re.I,
)
DAY_RANGE = re.compile(
    rf"\b(\d{{1,2}}){ORDINAL}\s*{SEP}\s*(\d{{1,2}}){ORDINAL}\s+({MONTH})\.?(?:,?\s+(\d{{4}}))?\b",
    re.I,
)
MONTH_FIRST = re.compile(
    rf"\b({MONTH})\.?\s+(\d{{1,2}}){ORDINAL}(?:,?\s+(\d{{4}}))?\b", re.I,
)
DAY_FIRST = re.compile(
    rf"\b(\d{{1,2}}){ORDINAL}\s+({MONTH})\.?(?:,?\s+(\d{{4}}))?\b", re.I,
)
YEAR_FIRST = re.compile(r"\b(\d{4})([-/])(\d{1,2})\2(\d{1,2})\b")
YEAR_LAST_SLASH = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
EARLIEST = re.compile(r"\b(?:first|earliest|oldest|initial)\b", re.I)
LATEST = re.compile(r"\b(?:latest|newest|most recent|last)\b", re.I)
HISTORY = re.compile(r"\b(?:between|since|previous|prior|earlier|later|changed?|changes|repeat(?:ed)?|again|history|compare|comparison|from)\b", re.I)
# Remove question boilerplate and explicit temporal words before relevance ranking.
# Content terms (e.g., release, pricing, benchmark, metric, code) are retained.
STOP = set("""
a an the of to on at by for from in into with without about and or as
is are was were be been being did do does can could would will should has have had
what when where who which why how any all this that these those it its they them their
me my our us we i you your there here
first earliest oldest initial latest newest most recent last previous prior earlier later
between since after before until through changes change changed compare comparison
repeat repeated again history date dates day days time times
captured capture observed observation observations seen found appear appears appeared
source sources record records tell show find look check
""".split())


@dataclass(frozen=True)
class DateMention:
    value: date
    start: int
    end: int


@dataclass(frozen=True)
class TemporalIntent:
    mode: str
    direction: str
    start: date | None
    end: date | None
    exact_dates: tuple[date, ...]
    content: str
    error: str | None = None


def _resolve(month: int, day: int, year: str | None, cutoff: date) -> date:
    if year:
        return date(int(year), month, day)
    # Gregorian leap years are at most eight years apart, including century
    # transitions. Never guess a future omitted-year date.
    for y in range(cutoff.year, max(0, cutoff.year - 9), -1):
        try:
            d = date(y, month, day)
        except ValueError:
            continue
        if d <= cutoff:
            return d
    raise ValueError("no valid omitted-year date")


def _date_mentions(query: str, cutoff: date) -> tuple[list[DateMention], str, bool]:
    found = []
    consumed = []
    range_shorthand = False

    def accept(m, values):
        if any(m.start() < end and start < m.end() for start, end in consumed):
            return
        found.extend(DateMention(v, m.start(), m.end()) for v in values)
        consumed.append(m.span())

    def free(m):
        return not any(m.start() < end and start < m.end() for start, end in consumed)

    for rx, reversed_order in ((MONTH_RANGE, False), (DAY_RANGE, True)):
        for m in rx.finditer(query):
            if not free(m):
                continue
            month, first, last, year = m.groups() if not reversed_order else (m[3], m[1], m[2], m[4])
            one = _resolve(MONTHS[month.lower()], int(first), year, cutoff)
            two = date(one.year, one.month, int(last))
            if one > two:
                raise ValueError("reversed same-month date range")
            accept(m, (one, two))
            range_shorthand = True
    for m in YEAR_FIRST.finditer(query):
        if free(m):
            accept(m, (date(int(m[1]), int(m[3]), int(m[4])),))
    for m in YEAR_LAST_SLASH.finditer(query):
        if not free(m):
            continue
        first, second, year = int(m[1]), int(m[2]), int(m[3])
        if first <= 12 and second <= 12 and first != second:
            raise ValueError("ambiguous month/day ordering")
        month, day = (second, first) if first > 12 else (first, second)
        accept(m, (date(year, month, day),))
    for rx, reversed_order in ((MONTH_FIRST, False), (DAY_FIRST, True)):
        for m in rx.finditer(query):
            if free(m):
                month, day, year = m.groups() if not reversed_order else (m[2], m[1], m[3])
                accept(m, (_resolve(MONTHS[month.lower()], int(day), year, cutoff),))
    content = query
    for start, end in sorted(consumed, reverse=True):
        content = content[:start] + " " + content[end:]
    return sorted(found, key=lambda item: (item.start, item.value)), content, range_shorthand


def parse_intent(query: str, as_of: str) -> TemporalIntent:
    cutoff = datetime.fromisoformat(utc(as_of)).date()
    try:
        mentions, content, shorthand = _date_mentions(query, cutoff)
        first, latest = bool(EARLIEST.search(content)), bool(LATEST.search(content))
        direction = "ends" if first and latest else "asc" if first else "desc" if latest else "ends" if HISTORY.search(content) else "relevance"
        start, end = None, cutoff
        exact = ()
        explicit = []
        for mention in mentions:
            prefix = query[:mention.start]
            bound = re.search(r"\b(as of|on or before|before|until|through|by|since|on or after|after)\s*$", prefix, re.I)
            # Treat individual range end introduced by "through" as its endpoint,
            # not a different as-of modifier.
            if bound and not (bound[1].lower() == "through" and explicit):
                word = bound[1].lower()
                if word in {"as of", "on or before", "before", "until", "through", "by"}:
                    value = mention.value - timedelta(days=1) if word == "before" else mention.value
                    end = min(end, value)
                else:
                    value = mention.value + timedelta(days=1) if word == "after" else mention.value
                    start = max(start, value) if start else value
            else:
                explicit.append(mention.value)
        interval = shorthand or bool(re.search(r"\b(?:between|from)\b", content, re.I) and len(explicit) >= 2)
        if re.search(r"\bbetween\b", content, re.I) and len(explicit) != 2:
            raise ValueError("between requires two date endpoints")
        if interval:
            if len(explicit) != 2:
                raise ValueError("ambiguous date range")
            if explicit[0] > explicit[1]:
                raise ValueError("reversed date range")
            start = max(start, explicit[0]) if start else explicit[0]
            end = min(end, explicit[1])
            exact = ()
            mode = "range"
            if direction == "relevance":
                direction = "ends"
        elif explicit:
            exact = tuple(sorted(set(v for v in explicit if (not start or v >= start) and v <= end)))
            if not exact:
                raise ValueError("explicit dates are outside the eligible cutoff")
            mode = "exact_dates"
        elif start or end < cutoff:
            mode = "bounded"
        else:
            mode = "history" if direction != "relevance" else "default"
        if start and start > end:
            raise ValueError("empty temporal interval")
        return TemporalIntent(mode, direction, start, end, exact, content)
    except (ValueError, OverflowError) as ex:
        return TemporalIntent("abstain", "relevance", None, None, (), "", str(ex))


def parse_dates(query, as_of):
    """Compatibility diagnostic: valid explicitly mentioned dates within cutoff."""
    cutoff = datetime.fromisoformat(utc(as_of)).date()
    try:
        mentions, _, _ = _date_mentions(query, cutoff)
    except (ValueError, OverflowError):
        return []
    return sorted({m.value.isoformat() for m in mentions if m.value <= cutoff})


def aliases(row):
    external = row["item_id"].partition(":")[2]
    leaf = urlsplit(external).path.rstrip("/").rsplit("/", 1)[-1] if external.startswith(("https://", "http://")) else external.rstrip("/").rsplit("/", 1)[-1]
    prefix = re.split(r"[:—–(]", row["title"], maxsplit=1)[0]
    values = {"".join(tokens(text)) for text in (leaf, row["title"], prefix)}
    return {value for value in values if any(c.isalpha() for c in value) and
            (len(value) >= 6 or (len(value) >= 4 and any(c.isdigit() for c in value)))}


def _match_spans(terms, values):
    matches = []
    max_len = max(map(len, values), default=0)
    for i in range(len(terms)):
        joined = ""
        for j in range(i, len(terms)):
            joined += terms[j]
            if len(joined) > max_len:
                break
            if joined in values:
                matches.append((len(joined), i, j + 1))
    return matches


def direct_alias_strength(rows, query):
    values = set().union(*(aliases(row) for row in rows))
    return max((span[0] for span in _match_spans(tokens(query), values)), default=0)


def _ordered(group, direction):
    ordered = sorted(group, key=lambda row: (row["observed_at"], row["id"]))
    return ordered[::-1] if direction == "desc" else ordered


def temporal_rank(rows, query, as_of, k=10):
    """Rank eligible captured rows; never imply absence or a live answer."""
    if k <= 0:
        return []
    cutoff = utc(as_of)
    intent = parse_intent(query, cutoff)
    if intent.error:
        return []
    # Corpus caller must already enforce snapshot completion. Defensively
    # enforce absolute observation time + user-requested bounds here.
    eligible = []
    for row in rows:
        if utc(row["observed_at"]) > cutoff:
            continue
        day = datetime.fromisoformat(utc(row["observed_at"])).date()
        if (intent.start and day < intent.start) or (intent.end and day > intent.end):
            continue
        if intent.exact_dates and day not in intent.exact_dates:
            continue
        eligible.append(row)
    if not eligible:
        return []
    terms = tokens(intent.content)
    meaningful = {i for i, term in enumerate(terms) if term not in STOP}
    if not meaningful:
        return []
    lexical_query = " ".join(terms[i] for i in sorted(meaningful))
    by_entity = defaultdict(list)
    for row in eligible:
        by_entity[row["item_id"]].append(row)
    lexical_ids = bm25(eligible, lexical_query, k=len(eligible))
    rank = {oid: idx for idx, oid in enumerate(lexical_ids)}
    worst = len(rank) + 1

    # Match only at whole normalized token-sequence boundaries, never within a
    # longer token. Remove the union of actually matched identities when
    # deciding if a multi-entity lookup has additional content requirements.
    spans = {item_id: _match_spans(terms, set().union(*(aliases(r) for r in group)))
             for item_id, group in by_entity.items()}
    matched_positions = {i for matches in spans.values() for _, start, stop in matches for i in range(start, stop)}
    extra = {terms[i] for i in meaningful - matched_positions}
    entities = []
    for item_id, group in by_entity.items():
        strength = max((m[0] for m in spans[item_id]), default=0)
        # A recognized alias alone suffices for explicit identity lookup only.
        # If the question contains other content, require evidence of at least
        # one such term in captured title/body, rather than boosting by identity
        # or coincidental date/metadata matches alone.
        text_terms = set().union(*(set(tokens(row["title"] + " " + row["body"])) for row in group))
        if strength and extra and not extra.intersection(text_terms):
            continue
        best = min((rank.get(r["id"], worst) for r in group))
        if not strength and best == worst:
            continue
        if not strength and not text_terms.intersection({terms[i] for i in meaningful}):
            continue
        lexical = sorted(group, key=lambda row: (rank.get(row["id"], worst), row["id"]))
        entities.append((strength, best, item_id, lexical))
    entities.sort(key=lambda entry: (-entry[0], entry[1], entry[2]))

    ranked, tails = [], []
    for _, _, _, group in entities:
        ordered = _ordered(group, intent.direction)
        if intent.exact_dates:
            dates = sorted(intent.exact_dates, reverse=intent.direction == "desc")
            # One observation per requested day before repeat evidence.
            chosen = []
            for day in dates:
                rows_on_day = [r for r in ordered if r["observed_at"][:10] == day.isoformat()]
                if rows_on_day:
                    chosen.append(rows_on_day[0])
        elif intent.direction == "ends" and len(group) > 1:
            chosen = [ordered[0], ordered[-1]]
        elif intent.direction in {"asc", "desc"}:
            chosen = [ordered[0]]
        else:
            chosen = [group[0]]
        used = {row["id"] for row in chosen}
        ranked.extend(row["id"] for row in chosen)
        tail = ordered if intent.direction in {"asc", "desc", "ends"} else group
        tails.append([row["id"] for row in tail if row["id"] not in used])
        if len(ranked) >= k:
            return ranked[:k]
    while any(tails) and len(ranked) < k:
        for tail in tails:
            if tail:
                ranked.append(tail.pop(0))
                if len(ranked) >= k:
                    break
    return ranked[:k]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", nargs="+", type=Path, required=True)
    args = parser.parse_args()
    fixture = json.loads(FIXTURE.read_text())
    with Ledger(":memory:") as ledger:
        load_and_verify(args.archives, fixture, ledger)
        predictions = {q["id"]: temporal_rank(corpus_before(ledger, q["as_of"]), q["query"], q["as_of"]) for q in fixture["queries"]}
    print(json.dumps(predictions, indent=2))


if __name__ == "__main__":
    main()
