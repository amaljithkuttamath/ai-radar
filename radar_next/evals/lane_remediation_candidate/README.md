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
