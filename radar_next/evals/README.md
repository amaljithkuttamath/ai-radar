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
