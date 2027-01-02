# Synthetic release-intake falsification

Predeclared fixture SHA f28234b2c242222d2ec8c4a4fb8ad8a53cde513f3f53ed9dc7fe655ac56a933f
was written and reported to coordinator before execution. Candidate is the
exact audited v22 wrapper and previous parser copied unchanged. No fresh
release, existing corpus, network, configuration change, or production
activation. This is **synthetic contract falsification**, not a statistically
representative accuracy or source-recall study.

Seven captures, 26 predeclared rows: 3 in-window explicit event candidates,
6 activity, 9 unknown, 7 quarantine, 1 outside window. Compare a deliberately
naive timestamp proxy (published_at or pushed_at or lastModified or createdAt
or publication_date; date-only coerced to midnight UTC; no source/type/draft/
identity gates) with strict candidate promotion. "Abstain" here means **no
release-event promotion**, not a model-generated answer or end-user abstention.

| Outcome | Naive recent date | Strict event contract |
|---|---:|---:|
| Event candidate promotions | 15 | 3 |
| Correct promotions against fixture | 3 | 3 |
| False promotions against fixture | 12 | 0 |
| Expected event misses | 0 | 0 |
| Nonpromoted rows (abstentions) | 11 | 23 |

The naive proxy falsely promoted one draft, one malformed tag, two duplicate
GitHub release identities/tags, two repo activity rows, two HF trending rows,
two vendor notes with inadequate date precision/timezone, and two conflicting
vendor corrections. Strict candidate resisted all these specifically designed
tests. All 26 predeclared type/state/identity shapes matched; 25 retained
metadata rows, one rejected malformed tag; conflicting or invalid evidence
is visible but not promoted. Both GitHub synthetic response receipts report
page set exhausted as declared in fixture, not external recall. HF refs,
activity, and vendor coverage remain unassessed. Exact supplied bytes,
capture timestamp/source schema/provenance, event identity, unavailable
launch/semantic/authentication flags checked. The same HF tag moves between
two different commit fingerprints with no inferred release date/event.

**Negative findings / limitations:** The existing candidate represents
malformed publication date and missing publication date with the same
publication_unknown state (different fixture categories); it cannot expose
precise invalid-versus-null provenance without further field-state work.
Conflicting vendor note rows retain a "published" event-type label yet are
identity_conflict / primary_release_event_candidate=false; consumers must
respect these gate fields, never group by type alone. No cross-publisher
dedup, source completeness, real-world date coverage, deployment, model
availability, or semantic verification tested. The fixture includes cases
selected to stress contractual distinctions; the 0/23 false-promotion count
cannot estimate real-world rates. No quality, ranking or reader utility
measured.

Reproduce: python harness.py ; python -m unittest -v test_harness.py
Two offline verification tests and Ruff pass. Exact report SHA:
a9b17350904d41c4717904cb7cc469755c3ea359a16554f28fa282610a343351.

## Integrated replay

The original frozen fixture and original report remain byte-identical. The repository wrapper differs only in package imports, formatting and Python 3.10 UTC alias; an independent audit verified all seven full receipt dataclasses equal. `harness.py` pins the integrated source hashes separately, so the replay report input-pins differ, not the synthetic per-row outcome/provenance. This is not a new predeclaration or live test.
