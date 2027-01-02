"""Build an explicitly curated UI fixture from the five frozen snapshots."""
import argparse
from difflib import SequenceMatcher
import json
from pathlib import Path

from radar_next.ledger import Ledger, canonical, sha
from radar_next.temporal_graph import PRESENT, build_temporal_graph


def make(ledger, graph):
    entities = {e["entity_id"]: e for e in graph["entities"]}
    dates = {s["snapshot_id"]: s["completed_at"][:10] for s in graph["snapshots"]}

    def track(item):
        e = entities[item]
        result = []
        for t in e["timeline"]:
            entry = {"date": dates[t["snapshot_id"]], "state": t["state"], "body_change": t["body_change"]}
            if t["state"] in PRESENT:
                row = ledger.observation(t["snapshot_id"], t["source_observation_id"])
                entry.update(observation=row["id"], body_sha256=row["body_sha"], source=row["source"],
                             url=row["url"], snapshot=t["snapshot_id"], observed_at=row["observed_at"])
            result.append(entry)
        return result

    def quote(t, literal):
        row = ledger.observation(t["snapshot"], t["observation"])
        if row["body"].count(literal) != 1:
            raise ValueError("fixture text no longer has one exact source match")
        i = row["body"].index(literal)
        return {"text": literal, "start": i, "end": i + len(literal), "sha256": sha(literal.encode()),
                "observation": row["id"], "body_sha256": row["body_sha"], "date": t["date"],
                "source": row["source"]}

    loop = track("arxiv:2612.49111")
    old, new = loop
    a = ledger.observation(old["snapshot"], old["observation"])["body"].split()
    b = ledger.observation(new["snapshot"], new["observation"])["body"].split()
    changes = [{"before": " ".join(a[i:j]), "after": " ".join(b[k:stop])}
               for op, i, j, k, stop in SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op != "equal"]
    if changes != [{"before": "", "after": "thus"}, {"before": "therefore suggest", "after": "recommend"}]:
        raise ValueError("unexpected abstract changes; review the fixture instead of asserting no result change")
    regret = track("arxiv:2612.47170")
    nav = track("arxiv:2612.43893")
    if [t["body_change"] for t in regret][:2] != ["no_prior_observation", "same_body"] or len(regret) != 3:
        raise ValueError("unexpected Selection Regret trajectory")
    if regret[-1]["state"] != "not_observed_partial_collection" or any(t["state"] in PRESENT for t in nav[1:]):
        raise ValueError("changed capture state requires a new editorial review")
    queries = [
        {"id": "loopnpo", "label": "Did the unlearning result change?",
         "topic": "Model safety · LoopNPO", "question": "Does the Jan 1 text establish a new unlearning result?",
         "verdict": "Wording changed; new result not established", "tone": "watch",
         "prior": "Dec 31: Authors reported uneven forgetting across loops and proposed LoopNPO with supervision at multiple depths.",
         "delta": "Jan 1: Both captured abstracts contain the same numerical claims. The word-level comparison found only two wording edits. The captured body hash changed, but this does not establish a new paper version or research result.",
         "changes": changes,
         "action": "Proposed: reopen the versioned paper or replication when a measured forgetting outcome, evaluation condition, or new evidence changes.",
         "unknown": "Full paper revisions, independently reproduced results, and global novelty were not assessed.",
         "url": "https://arxiv.org/abs/2612.49111", "source_label": "Paper reference (version unassessed)",
         "timeline": loop, "receipts": [quote(old, "On Huginn, supervising only loops 1, 2, 4 and 8 induces forgetting across all 64 loops, saving 62% in GPU time compared to NPO at loop 32."), quote(new, "On Huginn, supervising only loops 1, 2, 4 and 8 induces forgetting across all 64 loops, saving 62% in GPU time compared to NPO at loop 32.")]}
        ,
        {"id": "regret", "label": "Is Selection Regret new again?", "topic": "Agent evaluation · Selection Regret",
         "question": "Does the December 31 recurrence change our evaluator decision?",
         "verdict": "No captured change; January 1 unknown", "tone": "steady",
         "prior": "Dec 30: Authors reported the wrong-pick loss on ArmnetBench, with nonsignificant correlations. Proposed practice: instrument selection regret beside correlation.",
         "delta": "Dec 31: The same item ID and identical captured abstract returned. Jan 1: not observed while collection was partial. Neither recurrence nor missing capture establishes a new result.",
         "changes": [],
         "action": "Proposed: keep the metric experiment; revisit if new independent data show which evaluator succeeds and quantify uncertainty. Abstain when the human reference is absent or unreliable.",
         "unknown": "Cross-domain generalization, live repository availability and later source changes were not verified.",
         "url": "https://arxiv.org/abs/2612.47170v1", "source_label": "Captured paper reference (manually pinned in Dec 30 packet)",
         "timeline": regret, "receipts": [quote(regret[0], "a policy 12.5 success points worse"), quote(regret[0], "Neither correlation is significant under an exact permutation test")]},
        {"id": "naver", "label": "Can I deploy NAVER now?", "topic": "Web agents · HyperCLOVA X OMNI",
         "question": "Did the captured window establish access to NAVER's web agent?",
         "verdict": "Watch; access not established", "tone": "watch",
         "prior": "Dec 30: A report described future availability in NAVER services and conditional policy compliance. GPU rental cost is not customer pricing.",
         "delta": "Dec 31 and Jan 1: no observation of this exact item in the selected partial snapshots. No later availability or policy change was captured; current status is unknown.",
         "changes": [],
         "action": "Proposed: wait for confirmed access and commercial pricing, then evaluate completion, cost and policy adherence on approved workflows. Reject adoption if policy requirements fail.",
         "unknown": "Live availability, retail pricing, independent validation and global source coverage were not verified.",
         "url": "https://arxiv.org/abs/2612.43893v2", "source_label": "Captured paper reference (manually pinned in Dec 30 packet)",
         "timeline": nav, "receipts": [quote(nav[0], "will be available in NAVER services"), quote(nav[0], "follows the policy in 47.2% of episodes, up from 34.4%")]}
    ]
    output = {"schema_version": 1, "mode": "curated_frozen_question_tracks", "as_of": graph["as_of"],
              "window_start": graph["window_start"], "window_end": graph["window_end"], "graph_sha256": graph["graph_sha256"],
              "snapshot_ids": [s["snapshot_id"] for s in graph["snapshots"]], "external_coverage": "unassessed",
              "semantic_review": "unassessed", "queries": queries}
    output["fixture_sha256"] = sha(canonical(output))
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, action="append", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with Ledger(":memory:") as ledger:
        ids = [ledger.import_archive(path)["snapshot_id"] for path in args.archive]
        graph = build_temporal_graph(ledger, ids)
        args.out.write_text(json.dumps(make(ledger, graph), ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
