# Temporal retrieval v2: rejected candidate (open development)

The candidate `temporal_lexical_v2.py` (SHA-256
`7482a68c7fc156913f007e68a10afa701dde6b2c763cef58f63dd7684155bf37`)
was developed using only generic synthetic cases before the original ten-query
development benchmark was opened. The independent hidden variant list was not
inspected or used for tuning.

It provides chronological latest/first selection, same-month shorthand range
endpoints, year-first slash and unambiguous year-last slash formats, last real
omitted-year leap day, exact token-sequence alias matching including short
alphanumeric versions, strict date bounds, and no date-only evidence promotion.
Ambiguous/invalid dates abstain. A missing requested exact date returns no
evidence for that date, not a claim about world-state absence. Version ordering
is within matched entities; independent entity resolution is unassessed.

Reproduce:
```sh
python -m radar_next.evals.temporal_lexical_v2 --archives "$DEC28" "$DEC29" "$DEC30" "$DEC31" "$JAN1" > /tmp/v2.json
python -m radar_next.evals.retrieval_benchmark --archives "$DEC28" "$DEC29" "$DEC30" "$DEC31" "$JAN1" --predictions /tmp/v2.json
pytest -q radar_next/tests/test_temporal_lexical_v2.py
```

Sixteen synthetic tests passed. **Do not promote this candidate.** It regressed
the original exact-observation ranking benchmark despite fixing the synthetic
cases:

| Open development measure | v1 | v2 |
|---|---:|---:|
| Exact anchors @3 | 13/15 | 9/15 |
| Exact anchors @5 | 14/15 | 9/15 |
| Exact anchors @10 | 15/15 | 9/15 |
| Questions with all anchors @10 | 10/10 | 7/10 |
| MRR @10 | 0.92 | 0.70 |
| Known distractor / out-of-cutoff hits @10 | 0/0 | 0/0 |

Three temporal multi-observation cases regressed (Selection Regret feed,
GLM task tag, and AI Skill Tree description). Their gold observations all
matched the new alias boundary rules; the added extra-content vocabulary gate
rejected them. Metadata/history questions ask about relations between
observations which may not include the query's exact vocabulary within the
title/body. Lexical morphology such as resource/resources also matters.
The correct architectural next question is separating identity/history
retrieval from claim support: exact identity can be relevant for a trajectory
or metadata comparison without the body itself proving the answer. This
diagnosis followed freezing and does not change the candidate or labels.

The source BM25 and v1 files remain unchanged. No semantic answer correctness,
representative recall, or held-out generalization was measured. No remote
writes or production promotion.
