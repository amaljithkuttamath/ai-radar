# Open-development evaluation fixtures

These fixtures are **not held-out data**. They identify selected decision-making
failure modes using captured production source archives, and pin exact output
artifacts. Never use them to claim overall factual accuracy, reader speed, or
production eligibility.

- `dec30_reader_questions.json`: eight manually labelled questions comparing
  the old December 30 production digest to the initial curated replay.
- `dec30_reader_questions_decision_first.json`: same frozen questions, scored on
  the revised decision-first replay (8/8 fully answerable; 320 visible email words).
- `dec30_semantic_controls.json`: five source-backed positive/negative pairs
  whose numeric values or source references may be identical despite changed
  semantic relationships.
- `dec30_semantic_control_results.json`: two actual, context-isolated
  in-session reviewer outputs on all ten claims, presented in reverse order.
  Each accepted 5/5 scoped claims and rejected 5/5 misleading variants;
  three-way verdict agreement was 9/10 (unsupported generalization versus
  contradiction), and accept/reject agreement was 10/10. Expected labels were
  withheld, but both reviewers saw all claims and could infer pairs. They were
  **not** independently authenticated providers, and the actual production
  semantic publication gate remains closed. The supplied source context was
  shortened and does not replace individual literal anchors.

Verify the original raw/case artifacts and exact pinned output bytes with
`verify_reader_fixture.py`. A literal match and a diagnostic reviewer verdict
do not establish support for every statement. Freeze new time-ordered editions
before inspecting or evaluating them to measure generalization.

## Retrieval: do not promote the experimental temporal rankers

A context-isolated adversarial agent independently reproduced the three original
committed retrieval outputs byte-for-byte from five exact archives. The prior
15/15 at rank ten was a curated open-development result: only two queries drove
the gain and the labels/ranker entered version control in the same commit.
Prior in-session predeclaration is not independently evidenced by Git history.

The agent's alternate descriptive paraphrases yielded BM25 9/15, v1 8/15,
v2 11/15 evidence hits. Its named-format variants yielded BM25 14/15,
v1 12/15, v2 7/15. Original fixture: BM25 11/15, v1 15/15, v2 9/15.
No representative held-out conclusions: the variants inherit selected gold
labels and sometimes adjust wording; they are targeted red-team diagnostics.
A second author-created stress set found v1 26/30 vs BM25 21/30, but incomplete
queries and top-one regressions remain. Full ranked outcomes are retained.

V1 returns oldest then newest for both earliest and latest. V2 fixes that
mechanic, date formats and several alias boundaries but regresses broad recall,
rejects cross-entity questions containing “between”, and drops some future
endpoints. Neither is a universal default. Preserve BM25 for ordinary lexical
retrieval; evaluate intent-specific entity/date lookup and explicit abstention
separately. Do not publish from these evaluator-only algorithms.

The prospective Jan 2–4 protocol is separately precommitted before new
collection. Freeze exact archive, source membership, roster and gold commits
before either system's predictions. No promotion based on development data.
