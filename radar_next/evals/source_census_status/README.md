# Offline source-census status labels (synthetic contract + public aggregate replay)

Packaged from the separately independently audited, predeclared 17-case
synthetic fixture and frozen receipt. Exact original fixture and receipt bytes
are retained. Baseline source SHA ec0bf5d172bf86c83624e89fe26e6d14e3f582a3e1bed6bf8c38218a8155e48a
was unchanged at local Git base e7fa5c3f435292adc029c9b435efb44ea8bbedee.
Only its lane-flag block was replaced by the audited classifier; candidate
source SHA 38768be80fc3f44edf1129131db47c47582e9656cb0ac6cfe1030626e3492c4b.
No duplicate baseline implementation is packaged. The frozen receipt records
the prior baseline decisions; baseline-nonflag.json was reproduced using the
exact pinned original source on the same synthetic manifest, stripping only
lane flags. This adds a nonflag-data comparison, not new evaluation labels.

Explicit disabled/skipped statuses are distinct from failed/degraded;
success/complete with explicit zero count is successful-empty, while empty
alone is ambiguous. Partial/truncated/unavailable is separately incomplete;
unknown/unrecognized remains unknown. Default-cap suspicion applies only
to reported explicit successful nonempty counts at/above the configured
default, not proven truncation. All classifications are reported diagnostics,
not a source outage claim, true launch count, external recall or authenticity.

Four repo-root synthetic/public-metadata tests reproduce the frozen receipt:
baseline 6/17, candidate 17/17; exact nonflag inventory metadata unchanged;
wrong counts and duplicate/mismatched item membership refused. Recalculate
flags only over the already-public historical census aggregate (exact SHA
cc6bc03be682a092867ca3469f8720dbf2b486520ba0abb001e95d1445d557fc).
All five days, 235 lane rows and flags match exactly (111 successful-empty,
14 default-cap suspects, 5 failure/degraded flags), item counts
132/555/572/595/590 unchanged. This is metadata-only parity, not a raw archive
replay, independently authenticated capture, or representative accuracy.

Inherited limitations remain out of scope: the existing collector sum may
reject malformed/null counts before classification; a missing required lane
status can fail rather than be classified; duplicate collector/lane identities
are not newly validated (item-membership duplicates are). No archive parser,
collector count, date, source configuration, activation, gate, workflow or
production change. No fresh archive or network/provider calls.

Run offline from repository root:

    PYTHONDONTWRITEBYTECODE=1 python -m pytest -q radar_next/evals/source_census_status
