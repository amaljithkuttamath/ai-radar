"""Conservative exact-ID captured-text change triage, not a semantic judge.

Compare only consecutive available captured observations of the same exact
item ID in an explicitly selected, temporal window. Missing membership,
missing/empty body, wording/numeric-token changes and source revision are
different concepts. No URL/network/model call, no source-authority inference.
"""
from __future__ import annotations

import argparse
from collections import Counter
from difflib import SequenceMatcher
from html.parser import HTMLParser
import json
from pathlib import Path
import re

from .ledger import Ledger, canonical, sha, utc

DIFF_BUDGET = 120_000_000
FRAGMENT_LIMIT = 240
WORD = re.compile(r"\S+")
HTML_MARKUP = re.compile(r"<(?:html|body|p|div|img|span|a|ul|li|figure|br|article|section|h[1-6])\b", re.I)
# Exact lexical tokens; not normalized quantities. Version IDs and dates
# can be included. Units are a bounded list, not general quantity parsing.
UNITS = (r"US cents?|GPU[- ]hours?|GPU[- ]time|model[- ]time|wall[- ]clock(?:[- ]time)?|"
         r"percentage points?|milliseconds?|seconds?|minutes?|hours?|tokens?(?:/s)?|"
         r"tasks?|sites?|episodes?|loops?|dollars?|days?|years?|pp|ms|sec|s|min|h|"
         r"GB|MB|TB|GiB|MiB|TiB|GHz|MHz|kHz|Hz|B|M|K|USD|EUR|INR|%|‰|°C|°F|条")
NUMBER = re.compile(
    r"(?<![A-Za-z0-9_.])(?:[+\-−]?(?:[vV]\d+(?:\.\d+)*|\d{1,3}(?:,\d{3})+(?:\.\d+)?|"
    r"\d+(?:\.\d+)*(?:[eE][+\-]?\d+)?|\.\d+))"
    r"(?:[ \t]*(?:" + UNITS + r")(?![A-Za-z]))?", re.I
)
# Single-letter units are meaningful only when adjoining a number; avoid
# counting normal words/case as units independently.
STANDALONE_UNIT = re.compile(
    r"(?<![A-Za-z])(?:GPU[- ](?:hours?|time)|model[- ]time|wall[- ]clock(?:[- ]time)?|"
    r"US cents?|percentage points?|milliseconds?|seconds?|minutes?|hours?|tokens?/s|"
    r"tasks?|sites?|episodes?|loops?|USD|EUR|INR|GiB|MiB|TiB|GHz|MHz|kHz|GB|MB|TB)(?![A-Za-z])", re.I
)


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate captured JSON field")
        result[key] = value
    return result


def _raw_body_state(row):
    raw = row["raw_json"].encode()
    if sha(raw) != row["raw_sha"] or sha(row["body"].encode()) != row["body_sha"]:
        raise ValueError("captured raw/body hash mismatch")
    value = json.loads(raw, object_pairs_hook=_unique_json_object)
    if row["id"] != "obs:" + sha(canonical({"record": value, "raw_sha": row["raw_sha"]})):
        raise ValueError("captured observation ID mismatch")
    if value["id"] != row["item_id"] or utc(value["fetched"]) != row["observed_at"]:
        raise ValueError("captured record identity/time mismatch")
    for field in ("source", "url", "title"):
        if value[field] != row[field]:
            raise ValueError("captured source field mismatch")
    if (utc(value["published"]) if value.get("published") else None) != row["published_at"]:
        raise ValueError("captured publication metadata mismatch")
    if "raw_summary" not in value:
        state = "missing_body_field"
    elif value["raw_summary"] is None:
        state = "null_body_field"
    elif not isinstance(value["raw_summary"], str):
        raise ValueError("captured body type mismatch")
    elif not value["raw_summary"]:
        state = "empty_body"
    elif not value["raw_summary"].strip():
        state = "whitespace_only_body"
    else:
        state = "nonempty_body"
    if (value.get("raw_summary") or "") != row["body"]:
        raise ValueError("captured raw/body representation mismatch")
    return state


class _TextOnly(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.ignored = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.ignored += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.ignored = max(self.ignored - 1, 0)

    def handle_data(self, text):
        if not self.ignored:
            self.parts.append(text)


def _lexical_text(body):
    if HTML_MARKUP.search(body):
        parser = _TextOnly()
        parser.feed(body)
        parser.close()
        return " ".join(" ".join(parser.parts).split()), "html_parser_text"
    return body, "raw_text"


def _fragment(body, start, end):
    value = body[start:end]
    fragment = {"start": start, "end": end, "sha256": sha(value.encode()), "codepoints": len(value)}
    if len(value) <= FRAGMENT_LIMIT:
        fragment["text"] = value
    else:
        fragment["text_prefix"] = value[:FRAGMENT_LIMIT]
        fragment["truncated"] = True
    return fragment


def _edits(a, b, *, mode):
    # Trim equal prefixes/suffixes before matching, bounding quadratic work.
    if mode == "character":
        aa, bb = a, b
        a_spans, b_spans = None, None
    else:
        a_matches, b_matches = list(WORD.finditer(a)), list(WORD.finditer(b))
        a_spans, b_spans = [(m.start(), m.end()) for m in a_matches], [(m.start(), m.end()) for m in b_matches]
        aa, bb = [m.group() for m in a_matches], [m.group() for m in b_matches]
    n, m = len(aa), len(bb)
    left = 0
    while left < min(n, m) and aa[left] == bb[left]:
        left += 1
    right = 0
    while right < min(n - left, m - left) and aa[n - 1 - right] == bb[m - 1 - right]:
        right += 1
    x, y = aa[left:n-right if right else n], bb[left:m-right if right else m]
    if len(x) * len(y) > DIFF_BUDGET:
        return {"status": "unassessed_diff_budget", "old_count": n, "new_count": m,
                "equal_prefix_count": left, "equal_suffix_count": right}
    counts = Counter()
    changes = []

    def bounds(spans, start, end, size):
        if spans is None:
            return start, end
        if start == end:
            offset = spans[start][0] if start < len(spans) else size
            return offset, offset
        return spans[start][0], spans[end - 1][1]

    for tag, i, j, k, end_new in SequenceMatcher(None, x, y, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        i, j, k, end_new = i + left, j + left, k + left, end_new + left
        a0, a1 = bounds(a_spans, i, j, len(a))
        b0, b1 = bounds(b_spans, k, end_new, len(b))
        counts["old_changed"] += j - i
        counts["new_changed"] += end_new - k
        counts[tag] += 1
        changes.append({"operation": tag, "old_token_start": i, "old_token_end": j,
                        "new_token_start": k, "new_token_end": end_new,
                        "old": _fragment(a, a0, a1), "new": _fragment(b, b0, b1)})
    return {"status": "assessed_lexically", "old_count": n, "new_count": m,
            "old_changed_count": counts["old_changed"], "new_changed_count": counts["new_changed"],
            "changed_opcodes": len(changes), "operations": dict(sorted(counts.items())),
            "diff_method": "SequenceMatcher opcodes; not minimum edit distance",
            "changes": changes}


def _token_values(text, regex):
    return [match.group() for match in regex.finditer(text)]


def _token_delta(before, after, regex):
    old, new = _token_values(before, regex), _token_values(after, regex)
    old_count, new_count = Counter(old), Counter(new)
    return {"sequence_changed": old != new,
            "removed": dict(sorted((old_count - new_count).items())),
            "added": dict(sorted((new_count - old_count).items())),
            "old_count": len(old), "new_count": len(new),
            "same_ordered_sequence": old == new}


def _anchor_result(old, new, phrase):
    """Check exact retained literal passage, not the truth of the passage."""
    if not isinstance(phrase, str) or not phrase.strip() or len(phrase) > FRAGMENT_LIMIT:
        raise ValueError("anchor must be nonempty and within fragment budget")
    if old.count(phrase) != 1 or new.count(phrase) != 1:
        return {"phrase": phrase, "status": "missing_or_ambiguous_literal_anchor",
                "old_count": old.count(phrase), "new_count": new.count(phrase)}
    i, j = old.index(phrase), new.index(phrase)
    return {"phrase": phrase, "status": "exact_literal_retained_once_each",
            "old": _fragment(old, i, i + len(phrase)), "new": _fragment(new, j, j + len(phrase)),
            "semantic_support": "unassessed"}


def _reference(row, sid, state):
    return {"snapshot_id": sid, "observation_id": row["id"], "item_id": row["item_id"],
            "raw_record_sha256": row["raw_sha"], "body_sha256": row["body_sha"], "body_state": state,
            "captured_at": row["observed_at"], "source_reported_published_at": row["published_at"],
            "source_label": row["source"], "url": row["url"], "title": row["title"]}


def triage_transition(old, new, old_sid, new_sid, *, gap_snapshot_count=0, anchors=()):
    if old["item_id"] != new["item_id"]:
        raise ValueError("cannot compare different exact item IDs")
    old_state, new_state = _raw_body_state(old), _raw_body_state(new)
    result = {"item_id": old["item_id"], "old": _reference(old, old_sid, old_state),
              "new": _reference(new, new_sid, new_state), "gap_snapshot_count": gap_snapshot_count,
              "captured_body_hash_changed": old["body_sha"] != new["body_sha"],
              "source_label_changed": old["source"] != new["source"],
              "source_reported_published_at_changed": old["published_at"] != new["published_at"],
              "source_revision_or_content_date": "unassessed", "source_authority": "unassessed",
              "materiality": "unassessed", "semantic_support": "unassessed"}
    if "nonempty_body" not in {old_state, new_state} or old_state != new_state:
        result["triage"] = "body_unavailable_in_one_or_both_observations"
    elif old["body_sha"] == new["body_sha"]:
        result["triage"] = "identical_nonempty_captured_body"
    else:
        a, b = old["body"], new["body"]
        a_lex, amode = _lexical_text(a)
        b_lex, bmode = _lexical_text(b)
        char_diff, word_diff = _edits(a, b, mode="character"), _edits(a, b, mode="whitespace_token")
        raw_numeric = _token_delta(a, b, NUMBER)
        numeric = _token_delta(a_lex, b_lex, NUMBER)
        unit = _token_delta(a_lex, b_lex, STANDALONE_UNIT)
        if amode == bmode == "html_parser_text" and a_lex == b_lex:
            triage = "html_parser_text_unchanged_markup_change_candidate"
        elif amode == bmode == "raw_text" and a.split() == b.split():
            triage = "whitespace_only_change_candidate"
        elif numeric["sequence_changed"] or unit["sequence_changed"]:
            triage = "numeric_or_unit_token_change_candidate"
        else:
            triage = "wording_or_structure_change_candidate"
        result.update({"triage": triage, "character_diff": char_diff, "whitespace_token_diff": word_diff,
                       "raw_numeric_token_delta": raw_numeric, "lexical_numeric_token_delta": numeric,
                       "lexical_standalone_unit_delta": unit, "old_lexical_mode": amode,
                       "new_lexical_mode": bmode, "exact_retained_anchors": [
                           _anchor_result(a, b, phrase) for phrase in anchors]})
    result["transition_sha256"] = sha(canonical(result))
    return result


def build_material_changes(ledger: Ledger, snapshot_ids: list[str], *, as_of=None, anchors=None):
    if not snapshot_ids or len(set(snapshot_ids)) != len(snapshot_ids):
        raise ValueError("explicit unique snapshots required")
    cutoff = utc(as_of) if as_of else None
    snapshots = sorted((ledger.summary(sid) for sid in snapshot_ids), key=lambda s: s["completed_at"])
    snapshots = [s for s in snapshots if cutoff is None or s["completed_at"] <= cutoff]
    if not snapshots or len({s["completed_at"] for s in snapshots}) != len(snapshots):
        raise ValueError("empty or ambiguous snapshot window")
    cutoff = cutoff or snapshots[-1]["completed_at"]
    anchors = anchors or {}
    last = {}
    comparisons = []
    state_counts = Counter()
    snapshot_counts = []
    for pos, snapshot in enumerate(snapshots):
        sid = snapshot["snapshot_id"]
        rows = ledger.observations(sid)
        ids = {r["item_id"] for r in rows}
        if len(ids) != len(rows) or len(rows) != snapshot["observation_count"]:
            raise ValueError("duplicate exact item IDs or membership discrepancy")
        stats = Counter()
        stats["previously_seen_not_observed_existence_unknown"] = len(last.keys() - ids)
        for row in rows:
            item = row["item_id"]
            if row["observed_at"] > snapshot["completed_at"]:
                raise ValueError("observation postdates snapshot completion")
            state = _raw_body_state(row)
            state_counts[state] += 1
            if item in last:
                prior, psid, ppos = last[item]
                change = triage_transition(prior, row, psid, sid, gap_snapshot_count=pos - ppos - 1,
                                           anchors=anchors.get(item, ()))
                comparisons.append(change)
                stats[change["triage"]] += 1
            else:
                stats["first_seen_in_window"] += 1
            last[item] = row, sid, pos
        snapshot_counts.append({**snapshot, "triage_counts": dict(sorted(stats.items()))})
    changes = [c for c in comparisons if c["captured_body_hash_changed"]]
    result = {"schema_version": 1, "as_of": cutoff, "snapshots": snapshot_counts,
              "snapshot_ids": [s["snapshot_id"] for s in snapshots], "transitions": comparisons,
              "body_state_membership_counts": dict(sorted(state_counts.items())),
              "transition_triage_counts": dict(sorted(Counter(c["triage"] for c in comparisons).items())),
              "counts": {"memberships": sum(s["observation_count"] for s in snapshots),
                         "distinct_item_ids": len(last), "consecutive_observed_transitions": len(comparisons),
                         "body_hash_changed_transitions": len(changes),
                         "body_hash_changed_item_ids": len({c["item_id"] for c in changes})},
              "interpretation": "captured lexical change candidates only; external novelty, revision date, "
                                "authority and materiality remain unassessed"}
    result["graph_sha256"] = sha(canonical(result))
    return result


def verify_transition(ledger: Ledger, transition: dict, snapshot_ids: list[str]) -> None:
    """Recompute a detached transition and its gap using the selected window."""
    if len(set(snapshot_ids)) != len(snapshot_ids):
        raise ValueError("duplicate selected snapshot")
    selected = sorted((ledger.summary(sid) for sid in snapshot_ids), key=lambda s: s["completed_at"])
    if len({s["completed_at"] for s in selected}) != len(selected):
        raise ValueError("ambiguous selected snapshot chronology")
    ordered = [s["snapshot_id"] for s in selected]
    refs = transition["old"], transition["new"]
    old, new = [ledger.observation(r["snapshot_id"], r["observation_id"]) for r in refs]
    old_date, new_date = [ledger.summary(r["snapshot_id"])["completed_at"] for r in refs]
    if old_date >= new_date or old["observed_at"] > old_date or new["observed_at"] > new_date:
        raise ValueError("transition snapshot chronology invalid")
    try:
        older, newer = [ordered.index(r["snapshot_id"]) for r in refs]
    except ValueError as exc:
        raise ValueError("transition snapshot outside selected window") from exc
    if any(ledger.observations(sid, old["item_id"]) for sid in ordered[older + 1:newer]):
        raise ValueError("transition skips intermediate captured identity")
    gap = newer - older - 1
    anchors = [x["phrase"] for x in transition.get("exact_retained_anchors", [])]
    expected = triage_transition(old, new, refs[0]["snapshot_id"], refs[1]["snapshot_id"],
                                 gap_snapshot_count=gap, anchors=anchors)
    if canonical(expected) != canonical(transition):
        raise ValueError("transition differs from captured body and exact diff")


def summarize_changes(graph):
    result = {k: v for k, v in graph.items() if k != "transitions"}
    result["changed_or_unavailable_transitions"] = [
        t for t in graph["transitions"] if t["triage"] != "identical_nonempty_captured_body"]
    result["summary_sha256"] = sha(canonical(result))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--snapshot", action="append")
    inputs.add_argument("--archive", type=Path, action="append")
    parser.add_argument("--as-of")
    parser.add_argument("--anchor", action="append", default=[], help="exact ITEM_ID|TEXT")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    anchors = {}
    for pair in args.anchor:
        item, separator, phrase = pair.partition("|")
        if not separator or not item or not phrase.strip():
            parser.error("--anchor requires ITEM_ID|TEXT")
        anchors.setdefault(item, []).append(phrase)
    with Ledger(args.db) as ledger:
        ids = args.snapshot or [ledger.import_archive(path)["snapshot_id"] for path in args.archive]
        graph = build_material_changes(ledger, ids, as_of=args.as_of, anchors=anchors)
    result = summarize_changes(graph) if args.summary else graph
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"graph_sha256": graph["graph_sha256"], **graph["counts"],
                      "transition_triage_counts": graph["transition_triage_counts"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

