"""Optional, offline ranking experiment: BM25, lexical MMR and exact version history.

The extractive eligibility filter is held fixed. This is a relevance/diversity
diagnostic, not semantic ranking validation or evidence of reader preference.
"""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import combinations
import json
import math
from pathlib import Path
import re

import yaml

from .evidence import Span
from .ledger import Ledger, canonical, sha
from .proposer import MAX_CARDS, build_proposal, candidate

TOKEN = re.compile(r"[a-z][a-z0-9]+")
STOP = frozenset("about across after also among and are can could for from had has have how into "
                 "its may more most not one our out over paper present proposed than that the their "
                 "them these they this those through under use using was were what when which who "
                 "will with within would".split())
K1 = 1.2
B = 0.75
PROFILE_WEIGHT = 0.6
EVIDENCE_WEIGHT = 0.4
MMR_WEIGHT = 0.7
UNCHANGED_PENALTY = 0.25
VERSION = "bm25-profile-mmr-exact-history-v1"


def tokens(text: str) -> list[str]:
    return [t for t in TOKEN.findall(text.lower()) if t not in STOP]


def profile_topics(text: str) -> dict[str, set[str]]:
    profile = yaml.safe_load(text)
    topics = {}
    for t in profile["topics"]:
        name = t["name"]
        if name in topics:
            raise ValueError("duplicate profile topic")
        query = set(tokens(" ".join([name, *t.get("aliases", [])])))
        if query:
            topics[name] = query
    if not topics:
        raise ValueError("profile must contain topics")
    # This experimental query treats alias phrases as lexical OR terms, not phrase matching.
    return topics


def corpus_vectors(rows: list[dict]) -> tuple[dict, dict, dict, float]:
    counts = {r["id"]: Counter(tokens(r["title"] + " " + r["title"] + " " + r["body"])) for r in rows}
    lengths = {oid: sum(c.values()) for oid, c in counts.items()}
    avg = sum(lengths.values()) / len(lengths) if lengths else 1.
    df = Counter()
    for c in counts.values():
        df.update(c.keys())
    idf = {t: math.log(1 + (len(rows) - n + .5) / (n + .5)) for t, n in df.items()}
    vectors = {}
    for oid, c in counts.items():
        weights = {t: (1 + math.log(n)) * idf[t] for t, n in c.items()}
        norm = math.sqrt(sum(v * v for v in weights.values()))
        vectors[oid] = {t: v / norm for t, v in weights.items()} if norm else {}
    return counts, idf, vectors, avg


def bm25(c: Counter, query: set[str], idf: dict, avg: float) -> float:
    if not c:
        return 0.
    length = sum(c.values())
    return sum(idf[t] * (c[t] * (K1 + 1)) / (c[t] + K1 * (1 - B + B * length / max(avg, 1.)))
               for t in sorted(query) if t in c)


def cosine(a: dict, b: dict) -> float:
    if len(a) > len(b):
        a, b = b, a
    return min(1., max(0., sum(v * b.get(t, 0.) for t, v in a.items())))


def history_index(ledger: Ledger, target: dict, prior_ids: list[str]) -> tuple[dict, list[dict]]:
    """Only strictly earlier *completed* snapshots, not newly available future versions."""
    if len(set(prior_ids)) != len(prior_ids):
        raise ValueError("duplicate prior snapshot")
    history = {}
    summaries = [ledger.summary(sid) for sid in prior_ids]
    for s in sorted(summaries, key=lambda v: (v["completed_at"], v["snapshot_id"])):
        if s["completed_at"] >= target["completed_at"]:
            raise ValueError("prior snapshot must complete strictly before target")
        for row in ledger.observations(s["snapshot_id"]):
            if row["published_at"] and row["published_at"] > s["completed_at"]:
                continue
            old = history.get(row["item_id"])
            if old is None or (row["observed_at"], row["id"]) > (old["observed_at"], old["id"]):
                history[row["item_id"]] = row
    return history, summaries


def novelty(row: dict, history: dict, prior_count: int) -> str:
    if not prior_count:
        return "no_prior_snapshot"
    before = history.get(row["item_id"])
    if before is None:
        return "not_in_available_prior_snapshots"
    return "unchanged_body" if before["body_sha"] == row["body_sha"] else "changed_body"


def greedy(cards: list[dict], utility_key: str, vectors: dict, *, mmr: bool) -> list[dict]:
    selected = []
    used_urls = set()
    while len(selected) < MAX_CARDS:
        choices = []
        for c in cards:
            if c["url"] in used_urls:
                continue
            redundancy = max((cosine(vectors[c["observation_id"]], vectors[x["observation_id"]])
                              for x in selected), default=0.)
            utility = c[utility_key]
            # Lexical MMR is a diagnostic: lower overlap isn't necessarily greater useful diversity.
            priority = MMR_WEIGHT * utility - (1 - MMR_WEIGHT) * redundancy if mmr else utility
            choices.append((priority, c["item_id"], c["observation_id"], c))
        if not choices:
            break
        chosen = sorted(choices, key=lambda x: (-x[0], x[1], x[2]))[0][-1]
        selected.append(chosen)
        used_urls.add(chosen["url"])
    return selected


def stats(cards: list[dict], vectors: dict) -> dict:
    pairwise = [cosine(vectors[a["observation_id"]], vectors[b["observation_id"]])
                for a, b in combinations(cards, 2)]
    n = len(cards)
    return {"selected_count": n, "mean_profile_bm25_normalized": round(
                    sum(c["profile_relevance"] for c in cards) / n, 6) if n else None,
            "mean_marker_rank": round(sum(c["rank"] for c in cards) / n, 6) if n else None,
            "mean_pairwise_lexical_cosine": round(sum(pairwise) / len(pairwise), 6) if pairwise else None,
            "max_pairwise_lexical_cosine": round(max(pairwise), 6) if pairwise else None,
            "distinct_urls": len({c["url"] for c in cards}), "distinct_heuristic_topics": len({c["topic"] for c in cards}),
            "novelty_counts": dict(sorted(Counter(c["novelty"] for c in cards).items()))}


def compare(ledger: Ledger, target_id: str, prior_ids: list[str], profile: str) -> dict:
    target = ledger.summary(target_id)
    hist, summaries = history_index(ledger, target, prior_ids)
    topics = profile_topics(profile)
    rows = [r for r in ledger.observations(target_id) if r["kind"] == "paper_metadata"
            and (r["published_at"] is None or r["published_at"] <= target["completed_at"])]
    counts, idf, vectors, avg = corpus_vectors(rows)
    # Normalize each topic against this target's complete eligible paper corpus (not future data).
    topic_scores = {topic: {oid: bm25(c, q, idf, avg) for oid, c in counts.items()}
                    for topic, q in topics.items()}
    topic_max = {t: max(v.values(), default=0.) for t, v in topic_scores.items()}
    baseline = build_proposal(ledger, target_id)
    cards = []
    for row in rows:
        card, _ = candidate(row, target["completed_at"])
        if card is None:
            continue
        normalized = {t: vals[row["id"]] / topic_max[t] if topic_max[t] else 0.
                      for t, vals in topic_scores.items()}
        card["profile_relevance"] = max(normalized.values(), default=0.)
        card["profile_topic"] = min(normalized, key=lambda t: (-normalized[t], t))
        card["profile_topic_scores"] = {t: round(v, 6) for t, v in normalized.items()}
        card["novelty"] = novelty(row, hist, len(summaries))
        cards.append(card)
    max_rank = max((c["rank"] for c in cards), default=1)
    for card in cards:
        card["utility"] = PROFILE_WEIGHT * card["profile_relevance"] + EVIDENCE_WEIGHT * card["rank"] / max_rank
        card["history_utility"] = card["utility"] * (1 - UNCHANGED_PENALTY if card["novelty"] == "unchanged_body" else 1.)
    indexed = {c["item_id"]: c for c in cards}
    if set(indexed) != set(baseline["candidate_ids"]):
        raise ValueError("ranker must preserve original extractive eligibility")
    methods = {
        "fixed_marker_baseline": [indexed[c["item_id"]] for c in baseline["cards"]],
        "profile_bm25": greedy(cards, "profile_relevance", vectors, mmr=False),
        "profile_mmr": greedy(cards, "profile_relevance", vectors, mmr=True),
        "profile_evidence": greedy(cards, "utility", vectors, mmr=False),
        "profile_evidence_mmr": greedy(cards, "utility", vectors, mmr=True),
        "profile_evidence_mmr_history": greedy(cards, "history_utility", vectors, mmr=True),
    }
    result = {
        "schema_version": 1, "method_version": VERSION, "target": target,
        "prior_snapshots": sorted(summaries, key=lambda s: s["completed_at"]),
        "profile_sha256": sha(profile.encode()), "profile_lexical_topics": {t: sorted(q) for t, q in topics.items()},
        "parameters": {"bm25_k1": K1, "bm25_b": B, "title_repetitions": 2, "profile_weight": PROFILE_WEIGHT,
                       "evidence_weight": EVIDENCE_WEIGHT, "mmr_weight": MMR_WEIGHT,
                       "unchanged_body_penalty": UNCHANGED_PENALTY},
        "paper_metadata_at_cutoff": len(rows), "all_candidate_count": len(cards),
        "all_candidate_novelty": dict(sorted(Counter(c["novelty"] for c in cards).items())),
        "fixed_eligibility_counts": baseline["eligibility_counts"], "model_calls": 0,
        "semantic_support": "unassessed", "publication_eligible": False, "methods": {},
    }
    for name, items in methods.items():
        for c in items:
            for ex in c["excerpts"]:
                Span(c["observation_id"], c["body_sha256"], ex["start"], ex["end"],
                     ex["text"]).check(ledger, target_id)
        result["methods"][name] = {"metrics": stats(items, vectors),
            "cards": [{k: c[k] for k in ("item_id", "title", "topic", "url", "observation_id", "body_sha256",
                                       "rank", "profile_topic", "profile_topic_scores", "novelty", "excerpts")}
                      for c in items]}
    result["comparison_sha256"] = sha(canonical(result))
    return result


def verify_comparison(ledger: Ledger, report: dict, profile: str) -> None:
    expected = compare(ledger, report["target"]["snapshot_id"], [s["snapshot_id"] for s in report["prior_snapshots"]], profile)
    if canonical(expected) != canonical(report):
        raise ValueError("ranking report differs from reproducible comparison")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", type=Path, required=True)
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--prior", type=Path, action="append", default=[])
    p.add_argument("--profile", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    with Ledger(args.db) as ledger:
        s = ledger.import_archive(args.archive)
        prior = [ledger.import_archive(a)["snapshot_id"] for a in args.prior]
        profile = args.profile.read_text()
        result = compare(ledger, s["snapshot_id"], prior, profile)
        verify_comparison(ledger, result, profile)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"comparison_sha256": result["comparison_sha256"], "all_candidate_novelty": result["all_candidate_novelty"],
                      "methods": {k: {"metrics": v["metrics"], "items": [c["item_id"] for c in v["cards"]]}
                                  for k,v in result["methods"].items()}}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
