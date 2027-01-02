"""Offline exact-observation retrieval diagnostic for frozen open-development queries."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import zipfile
from collections import Counter
from pathlib import Path

from radar_next.ledger import Ledger, utc

K = (1, 3, 5, 10)
FIXTURE = Path(__file__).with_name("open_dev_retrieval_questions.json")


def sha(value):
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def load_and_verify(archives, fixture, ledger):
    expected = {item["archive_sha256"]: (date, item) for date, item in fixture["snapshots"].items()}
    found = {}
    manifests = {}
    for path in archives:
        digest = sha(path.read_bytes())
        require(digest in expected and digest not in found, "unexpected or duplicate archive")
        date, snapshot = expected[digest]
        summary = ledger.import_archive(path)
        require(summary["snapshot_id"] == snapshot["snapshot_id"], "snapshot ID mismatch")
        require(summary["observation_count"] == snapshot["observation_count"], "snapshot count mismatch")
        require(summary["completed_at"] == snapshot["completed_at"], "snapshot cutoff mismatch")
        require(summary["manifest_status"] == snapshot["status"], "snapshot status mismatch")
        with zipfile.ZipFile(path) as archive:
            raw = archive.read("collection.json")
        require(sha(raw) == snapshot["manifest_sha256"], "manifest hash mismatch")
        manifests[date] = json.loads(raw)
        found[digest] = path
    require(set(found) == set(expected), "missing fixture archive")
    checks = 0
    for question in fixture["queries"]:
        for item in question["gold_source_anchors"] + question["known_distractors"]:
            ref = item["observation"]
            snap = fixture["snapshots"][ref["date"]]
            require(snap["snapshot_id"] == ref["snapshot_id"], "observation snapshot mismatch")
            require(snap["completed_at"] <= question["as_of"], "gold/distractor snapshot after cutoff")
            with zipfile.ZipFile(found[snap["archive_sha256"]]) as archive:
                raw = archive.read(ref["archive_member"])
            require(sha(raw) == ref["record_sha256"], "record hash mismatch")
            record = json.loads(raw)
            require(record["id"] == ref["item_id"], "record ID mismatch")
            require(utc(record["fetched"]) == ref["observed_at"], "observation time mismatch")
            require(ref["observed_at"] <= question["as_of"], "gold/distractor observed after cutoff")
            row = ledger.observation(ref["snapshot_id"], ref["observation_id"])
            require(row["body_sha"] == ref["body_sha256"], "body hash mismatch")
            require(row["raw_sha"] == ref["record_sha256"], "ledger record hash mismatch")
            if "field" in item:
                value = record
                for component in item["field"].split("."):
                    value = value[component]
                if not isinstance(value, str):
                    value = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
                require(sha(value) == item["field_sha256"], "source field hash mismatch")
                text = value[item["start"]:item["end"]]
                require(text == item["text"] and sha(text) == item["sha256"], "source anchor mismatch")
            checks += 1
        require(
            set(question["gold_observation_ids"])
            == {a["observation"]["observation_id"] for a in question["gold_source_anchors"]},
            "gold IDs/anchors mismatch",
        )
        for check in question["manifest_checks"]:
            snap = fixture["snapshots"][check["date"]]
            require(check["manifest_sha256"] == snap["manifest_sha256"], "membership manifest mismatch")
            require(check["snapshot_id"] == snap["snapshot_id"], "membership snapshot mismatch")
            require(snap["completed_at"] <= question["as_of"], "membership snapshot after cutoff")
            require(
                (check["item_id"] in manifests[check["date"]]["item_ids"]) == check["present"],
                "membership presence differs",
            )
            checks += 1
    return checks


def corpus_before(ledger, cutoff):
    cursor = ledger.conn.execute(
        """SELECT DISTINCT o.* FROM observation o
        JOIN membership m ON o.id=m.observation_id JOIN snapshot s ON s.id=m.snapshot_id
        WHERE o.observed_at<=? AND s.completed_at<=? ORDER BY o.id""",
        (cutoff, cutoff),
    )
    return [dict(row) for row in cursor]


def tokens(text):
    return re.findall("[a-z0-9]+", text.lower())


def tokenize_row(row):
    raw = json.loads(row["raw_json"])
    metadata = json.dumps({
        "links": raw.get("links", {}),
        "signals": raw.get("signals", {}),
    }, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return tokens(" ".join((
        row["title"], row["body"], row["item_id"], row["source"],
        row["observed_at"][:10], metadata,
    )))


def bm25(rows, query, k=10):
    """Standard BM25, with ID tie-break; no learned/tuned question-dependent features."""
    k1 = 1.2
    b = .75
    terms = set(tokens(query))
    docs = [(row["id"], tokenize_row(row)) for row in rows]
    df = Counter(term for _, doc in docs for term in set(doc))
    average_length = sum(len(doc) for _, doc in docs) / len(docs)
    scored = []
    for oid, doc in docs:
        counts = Counter(doc)
        score = 0.0
        for term in sorted(terms):
            f = counts[term]
            if f:
                idf = math.log(1 + (len(docs) - df[term] + .5) / (df[term] + .5))
                score += idf * (f * (k1 + 1)) / (f + k1 * (1 - b + b * len(doc) / average_length))
        if score > 0:
            scored.append((oid, score))
    return [oid for oid, _ in sorted(scored, key=lambda pair: (-pair[1], pair[0]))[:k]]


def literal(ledger, fixture, question, k=10):
    """Diagnostic union of existing snapshot-scoped literal-search results."""
    seen = {}
    query = question["query"]
    for item in fixture["snapshots"].values():
        if item["completed_at"] <= question["as_of"]:
            for row in ledger.search(item["snapshot_id"], query, limit=k):
                if row["observed_at"] <= question["as_of"]:
                    seen[row["id"]] = row
    ranked = sorted(
        sorted(seen.values(), key=lambda row: row["id"]),
        key=lambda row: (query.lower() in row["title"].lower(), row["observed_at"]),
        reverse=True,
    )
    return [row["id"] for row in ranked[:k]]


def score(question, ranked_ids, eligible):
    require(len(set(ranked_ids)) == len(ranked_ids), f"duplicate prediction IDs: {question['id']}")
    gold = set(question["gold_observation_ids"])
    distractors = {item["observation"]["observation_id"] for item in question["known_distractors"]}
    counts = {}
    for k in K:
        top = ranked_ids[:k]
        hits = gold.intersection(top)
        first = next((1 / rank for rank, oid in enumerate(top, 1) if oid in gold), 0)
        counts[str(k)] = {
            "gold_hits": len(hits), "gold_total": len(gold), "recall": len(hits) / len(gold),
            "all_gold": int(hits == gold), "rr": first,
            "known_distractor_hits": len(distractors.intersection(top)),
            "out_of_cutoff_or_unknown_hits": sum(oid not in eligible for oid in top),
        }
    return counts


def evaluate(ledger, fixture, predictions=None):
    systems = {"bm25": [], "existing_literal_union": []} if predictions is None else {"external_predictions": []}
    corpus = {}
    for question in fixture["queries"]:
        cutoff = question["as_of"]
        if cutoff not in corpus:
            corpus[cutoff] = corpus_before(ledger, cutoff)
        rows = corpus[cutoff]
        eligible = {row["id"] for row in rows}
        require(set(question["gold_observation_ids"]) <= eligible, "gold not before cutoff")
        if predictions is None:
            ranked = {"bm25": bm25(rows, question["query"]), "existing_literal_union": literal(ledger, fixture, question)}
        else:
            ranked = {"external_predictions": predictions[question["id"]]}
        for system, ids in ranked.items():
            systems[system].append({
                "question_id": question["id"], "eligible_document_count": len(eligible),
                "top_10_observation_ids": ids[:10], "counts": score(question, ids, eligible),
            })
    results = {}
    for system, rows in systems.items():
        aggregate = {}
        for k in K:
            parts = [row["counts"][str(k)] for row in rows]
            hits = sum(part["gold_hits"] for part in parts)
            total = sum(part["gold_total"] for part in parts)
            aggregate[str(k)] = {
                "gold_hits": hits, "gold_total": total, "micro_recall": hits / total,
                "macro_recall": sum(part["recall"] for part in parts) / len(parts),
                "all_gold_questions": sum(part["all_gold"] for part in parts),
                "question_count": len(parts), "mrr": sum(part["rr"] for part in parts) / len(parts),
                "known_distractor_hits": sum(part["known_distractor_hits"] for part in parts),
                "out_of_cutoff_or_unknown_hits": sum(part["out_of_cutoff_or_unknown_hits"] for part in parts),
            }
        results[system] = {"aggregate": aggregate, "queries": rows}
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, nargs="+", required=True)
    parser.add_argument("--predictions", type=Path, help="Optional JSON mapping frozen question ID to ranked observation IDs.")
    args = parser.parse_args()
    fixture = json.loads(FIXTURE.read_text())
    require(fixture["status"] == "predeclared_open_development_retrieval_queries_before_ranking", "fixture status mismatch")
    predictions = json.loads(args.predictions.read_text()) if args.predictions else None
    if predictions is not None:
        require(set(predictions) == {q["id"] for q in fixture["queries"]}, "prediction question IDs mismatch")
    with Ledger(":memory:") as ledger:
        checks = load_and_verify(args.archives, fixture, ledger)
        results = evaluate(ledger, fixture, predictions)
    print(json.dumps({
        "status": "exact_observation_id_retrieval_open_development_only",
        "fixture_sha256": sha(FIXTURE.read_bytes()),
        "literal_source_distractor_membership_checks": checks,
        "manifest_checks_passed": sum(len(q["manifest_checks"]) for q in fixture["queries"]),
        "not_measured": ["semantic answer accuracy", "reader speed", "random sample recall", "heldout accuracy"],
        "systems": results,
    }, indent=2))


if __name__ == "__main__":
    main()
