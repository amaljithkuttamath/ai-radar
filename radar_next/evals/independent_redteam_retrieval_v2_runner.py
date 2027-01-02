"""Exploratory red-team diagnostic, NOT a held-out benchmark.

Run from pristine d390d80 checkout with this runner+fixture copied in:
python -m radar_next.evals.independent_redteam_retrieval_runner --archives ZIP28 ZIP29 ZIP30 ZIP31 ZIP01
Original frozen fixture labels/cutoffs inherited unchanged. Some semantic
descriptions intentionally omit exact entity names; ambiguity not adjudicated.
No parameter tuning; variants are independently written, not random samples.
"""
import argparse
import json
from pathlib import Path
from radar_next.evals.retrieval_benchmark import FIXTURE, corpus_before, load_and_verify, bm25, score, sha
from radar_next.evals.temporal_lexical import temporal_rank, parse_dates, aliases
from radar_next.ledger import Ledger
from radar_next.evals import temporal_lexical_v2 as v2
from dataclasses import asdict


def record(oid, entity, title, day, text):
    return {"id": oid, "item_id": entity, "title": title, "body": text,
            "source": "test", "observed_at": f"{day}T12:00:00.000000+00:00",
            "raw_json": json.dumps({"links": {}, "signals": {}})}


def synthetic():
    cutoff = "2027-01-01T18:00:00Z"
    rows = [record("old", "repo:team/bluewidget", "Blue Widget", "2026-12-28", "old version"),
            record("new", "repo:team/bluewidget", "Blue Widget", "2027-01-01", "new version")]
    latest = "What is the latest Blue Widget version?"
    first = "What is the first Blue Widget version?"
    collision = [record("relevant", "repo:team/metamodel", "Neural metamodel", "2027-01-01", "neural metamodel"),
                 record("irrelevant", "repo:fake/metamodel", "Alien metamodel", "2027-01-01", "outer space"),
                 record("unrelated", "repo:team/neuralmeta", "Neural Meta", "2027-01-01", "outer space")]
    date_queries = ["between Dec 28–31", "between Dec 28 and 31", "2026/12/30 vs 2026/12/31", "Dec 30, 2026 to Jan 1, 2027", "Feb 29", "December 2026"]
    return {"first_latest": {"latest_query": latest, "latest_rank": temporal_rank(rows, latest, cutoff),
                             "first_query": first, "first_rank": temporal_rank(rows, first, cutoff),
                             "latest_rank_v2": v2.temporal_rank(rows, latest, cutoff), "first_rank_v2": v2.temporal_rank(rows, first, cutoff),
                             "expected_latest_first": "new", "expected_first_first": "old"},
            "date_parsing": {q: parse_dates(q, cutoff) for q in date_queries},
            "date_parsing_v2": {q: {"dates":v2.parse_dates(q, cutoff), "intent":asdict(v2.parse_intent(q,cutoff))} for q in date_queries},
            "substring_collision": {"query": "Neural metamodel", "ranked": temporal_rank(collision, "Neural metamodel", cutoff),
                                    "ranked_v2": v2.temporal_rank(collision, "Neural metamodel", cutoff), "aliases_v2": {r["id"]: sorted(v2.aliases(r)) for r in collision}, "alias_strength_v2": {r["id"]: v2.direct_alias_strength([r],"Neural metamodel") for r in collision}, "aliases": {r["id"]: sorted(aliases(r)) for r in collision}}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, nargs="+", required=True)
    args = parser.parse_args()
    source = json.loads(FIXTURE.read_text())
    fixture_path = Path(__file__).with_name("independent_redteam_retrieval_questions.json")
    fixture = json.loads(fixture_path.read_text())
    assert sha(FIXTURE.read_bytes()) == fixture["inherited_fixture_sha256"]
    corpus = {}
    results = {}
    with Ledger(":memory:") as ledger:
        checks = load_and_verify(args.archives, source, ledger)
        fixture["variants"]["original"] = [{"question_id":q["id"],"query":q["query"],"cutoff":q["as_of"],"inherited_gold_observation_ids":q["gold_observation_ids"]} for q in source["queries"]]
        for variant, paraphrases in fixture["variants"].items():
            assert len(paraphrases) == len(source["queries"])
            result = []
            for q,p in zip(source["queries"],paraphrases):
                assert p["question_id"] == q["id"] and p["cutoff"] == q["as_of"]
                assert p["inherited_gold_observation_ids"] == q["gold_observation_ids"]
                cutoff = q["as_of"]
                if cutoff not in corpus:
                    corpus[cutoff] = corpus_before(ledger, cutoff)
                rows = corpus[cutoff]
                eligible = {r["id"] for r in rows}
                b = bm25(rows,p["query"])
                t = temporal_rank(rows,p["query"],cutoff)
                t2 = v2.temporal_rank(rows,p["query"],cutoff)
                result.append({"question_id": q["id"], "query": p["query"], "eligible": len(eligible),
                               "bm25_ranked_ids": b, "temporal_ranked_ids": t,
                               "bm25_counts": score(q,b,eligible), "temporal_counts": score(q,t,eligible), "temporal_v2_ranked_ids":t2, "temporal_v2_counts":score(q,t2,eligible), "v2_intent":asdict(v2.parse_intent(p["query"],cutoff))})
            results[variant] = {"queries":result, "aggregate": {system: {
                str(k): {"gold_hits": sum(r[system+"_counts"][str(k)]["gold_hits"] for r in result),
                         "gold_total":sum(r[system+"_counts"][str(k)]["gold_total"] for r in result)}
                for k in [1,3,5,10]} for system in ["bm25","temporal","temporal_v2"]}}
    print(json.dumps({"status":"exploratory_open_development_redteam_not_held_out", "source_commit":"d390d809d2a581a7d03f8e51c5184f69c282a5f0", "v2_sha256":sha(Path(v2.__file__).read_bytes()), "fixture_sha256":sha(fixture_path.read_bytes()),"inherited_fixture_sha256":sha(FIXTURE.read_bytes()),"source_checks":checks,"synthetic":synthetic(),"variants":results},indent=2,default=str))


if __name__ == "__main__":
    main()
