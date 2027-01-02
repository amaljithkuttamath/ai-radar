# Historical source-lane remediation candidate

Offline metadata-only diagnostic using the existing five Dec 28–Jan 1
coverage census captures (`../source_coverage_audit/census.json`). No Jan 2
probe results, raw record bodies, external queries, config activation,
publisher contacting, provider calls or remote changes. The recorded report
binds exact census bytes and each historical archive/manifest digest.

    PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s . -p 'test_*.py'
    python -B prioritize.py ../source_coverage_audit/census.json | cmp - historical.json

## Policy and actual historical observations

The ranking is a transparent ordered diagnostic queue, not a quality or
recall score. Explicit observed failure first; unknown status/count integrity
next; known runtime cap at/above boundary if metadata includes explicit
positive configured cap and supporting receipt; default-cap matching only
as a **candidate**; membership/provenance loss; repeated successful-empty
(at least three observed captures); timestamp/summary metadata; external
coverage unknown. Within each tier, sort by number of matching captures then
collector/lane label. Missing captures remain missing, not zeros. All lane
histories are included without arbitrary count truncation.

| Investigation | Historical metadata |
|---|---|
| Import AI fetch | HTTP 403 on all 5 observed captures; no successful recovery inferred. |
| arXiv cap candidate | cs.AI / cs.CV / cs.LG each match default 120 on 4 of 5 days; cs.CL on 2 of 5; 14 lane-days total. Runtime resolved cap and total eligible inventory are absent. |
| Membership retention | arXiv 2,244 reported lane hits vs 1,741 writes, difference 503; HF overlap inference 45 based on existing merge metadata. Neither is an external recall estimate. |
| Repeated empty | 21 distinct lanes show ≥3 successful-empty captures; 111 successful-empty lane-days overall. Inspect date/filter/parser eligibility, not blanket outage. |
| Across five archives | 2,444 captured observations, 1,979 distinct item IDs, 208 recaptured IDs; 9 observed source-label changes. Not external topic/entity completeness. |
| Publisher/parser coverage | External inventory denominator absent; no supported recall claim. |

There are 51 distinct collector/lane identities and 235 observed lane-days
in the input. Rolling date-keyed HF paper lanes remain distinct keys, not a
manufactured repeated fixed feed trend. Actual cap crossing is never claimed
from a source-count-at-default-cap flag. Nonempty unknown-cap, explicitly
uncapped, explicit cap-below and explicit cap-at/above are distinct states.
An explicit runtime cap receipt is caller-supplied metadata, not independently
authenticated; conflicting uncapped/cap declarations remain unknown.
Only numeric HTTP status extracted from failure detail, never raw exception
text. Historical aggregate row metadata are missing/invalid dates, blank
summaries and published-field age, not source bodies or release validation.

## Next investigation (not automatic action)

1. Inspect Import AI HTTP failure and configured endpoint from owner-approved
   historical receipts. Preserve visible degradation until verified recovery.
2. Resolve actual arXiv runtime cap, total result counts, pagination and lane
   coverage per archived window; do not back-infer current publisher inventory.
3. Retain original query/source membership and version-specific provenance
   before deduplication; report row/write/identity distinctions.
4. Inspect persistent empty lanes' feed timestamps, raw item counts,
   eligibility/filter and parser outcomes with new authorized evidence later.
5. Establish frozen comparable publisher/window inventories before claiming
   missed or covered external research.

Discover should enumerate all captured eligible identities, with pagination
if needed, never truncate to an arbitrary editorial top-N. This offline
candidate makes no UI or production changes.

Eight synthetic boundary tests passed, plus actual historical replay
byte-identical. Scope is historical metadata-only, not a new coverage audit,
collection run, validated current diagnosis or external recall estimate.

## Separate synthetic overlap guard candidate

Exact local base commit `91e1a9e767d36be1098330da2dba952e0ecfd07c`;
original source SHA-256
`3232a09316c9137ca2945f33e97f614c4bf269579699da209bd0233be708c1a7`.
The ten-case synthetic fixture was frozen first, before baseline execution
and before patching. Baseline receipt records 2/10 contract matches; candidate
records 10/10. This is a designed stress check, not representative accuracy.

A known numeric sum no longer qualifies for hit/write diagnostics without
nonempty visible lane metadata, successful reported collector/lane status,
explicit nonnegative integer counts, exact sum reconciliation and a
nonnegative hit-minus-written. Mixed, absent, contradictory or invalid
collector-days are omitted; the inferred HF/arXiv overlap is omitted unless
both corresponding collector-day diagnostics qualify. If any collector-days
are omitted or absent, the existing meaning string explicitly gives each
observed collector's eligible day count over all captured days and the
eligible inferred-overlap day count. The existing schema is unchanged;
per-capture records permit computing the same denominators. This establishes
only sufficiency of the reported metadata, not source completeness or recall.

The exact pinned five-day public census produced the exact historical JSON
output (byte-for-byte) before and after the change. Neither frozen file was
rewritten. All 5 unknown lane counts there are for lab_blogs, not a collector
eligible for overlap totals. The old synthetic overlap test previously used
no lane evidence; it is now explicitly supplied with a known lane record.

No source archive, new corpus, producer, protected gate, external recall,
publication, or production activation is part of this candidate.

    python -m pytest -q radar_next/evals/lane_remediation_candidate

### V2 adversarial follow-up (separate frozen fixture)

The v2 fixture was frozen before running the exact v1 candidate baseline.
14 designed cases detect misaligned status synonyms and impossible,
negative, boolean, missing-operand or inconsistent inferred overlap.
V1 matches 2/14; v2 matches 14/14. Collector and lane status must now be
exactly `ok`, matching the local lane taxonomy rather than silently
accepting other success synonyms. Inferred HF/arXiv overlap also requires
all three merge operands (arXiv written, HF written and final research
rows), consistent written counts and exact nonnegative arithmetic, with
overlap no larger than either written count. This is feasibility of supplied
arithmetic, not proof of actual overlap.

The original ten-case fixture and receipts remain byte-identical; v2's
separate replay of that fixture has 8/10 old-label matches, with identical
per-collector eligibility and hit/write totals in every case. Two formerly
positive inferred-overlap results are intentionally omitted because the old
synthetic cases omitted the operands. They are not relabeled or represented
as unchanged. Exact historical five-day public output remains unchanged
because its supplied merge operands all reconcile.
