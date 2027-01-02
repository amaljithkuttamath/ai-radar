# Synthetic manifest red-team (offline source census)

Separate narrow candidate following the frozen status taxonomy. Local base
190f78ef676afd125e0549ace53fff2dc2335024, source SHA
38768be80fc3f44edf1129131db47c47582e9656cb0ac6cfe1030626e3492c4b.
The 42-case fixture was frozen and reported to the coordinator before
the baseline and candidate were run. Baseline decisions were independently
frozen before editing the source. No actual archive, real source, credentials,
provider, network, activation, production or external recall claim.

Outcome: 9/42 baseline matches the predeclared contract; 42/42 candidate.
Cases deliberately stress known failure modes; these are contract checks,
not representative accuracy. Duplicate collector or duplicate exact source
identity within one collector is rejected (same lane label in two collectors
is allowed). Required collector/lane identity and status must be explicit
nonblank trimmed text; a present unrecognized status is preserved and
classified by the existing status taxonomy, never inferred successful.
Written and manifest item count must be explicit nonnegative integers
(not bool/float); optional lane items may be absent/null (unreported), but
present malformed, negative, bool or noninteger counts reject. The sources
list may be absent/null/empty (no known lane counts, reported sum null);
a present non-list rejects. Validate all collector/lane required fields
and item membership identities before computing sums. No duplicate
collector overwrite or duplicate lane double count.

Reported lane items is explicitly the sum of *known reported numeric lane
counts*, or null if there are none. For mixed known/unknown lanes, retain
the known sum and preserve each unreported lane count as null; no imputed
zero, complete-hit total, actual outage, source authority or recall claim.
An explicit zero on another lane can yield a known sum of zero while an
unknown lane remains unknown. Optional missing/null values cannot be
distinguished in the legacy lane row shape and are both unreported. Row
membership, timestamps, archive code, other reporting logic and existing
taxonomy flags are otherwise unchanged. No generic parser expansion.

Reconstruct only lane/collector metadata already present in the exact
public census aggregate SHA cc6bc03be682a092867ca3469f8720dbf2b486520ba0abb001e95d1445d557fc.
All 235 lane records and 35 collector count records match exactly, including
five unknown lane item counts; five day item counts 132/555/572/595/590 and
flag totals 111 successful-empty, 14 cap suspects, 5 reported failures/degraded
unchanged. This is not raw original manifest validation or source authentication.

The older frozen taxonomy receipt remains untouched: its historical full-source
hash assertion intentionally refers to the older source. A separate compatibility
test verifies its exact fixture flags and full nonflag metadata under the new
validator. If integrating, adapt that test's historical source-pin check without
rewriting its receipt or labels; the new source has a separate pin and replay.
No previous frozen files or gates are edited by this scratch candidate.

Run from repository root:

    PYTHONDONTWRITEBYTECODE=1 python -m pytest -q radar_next/evals/source_census_manifest_validation radar_next/tests/test_source_coverage.py
