# Offline daily delta receipt

Backend-only candidate for the daily-first workflow. Intended integration
base: public branch commit 3ad915257f72c77eeb3e21cd471619c79505ac76.
No UI, deployment, live refresh or collector activation.

The module imports the existing temporal_graph state vocabulary and
ledger.source_class, rather than introducing a new graph or ranking method.
The full existing graph loads observation text; this thin projection instead
selects only exact snapshot/observation/membership metadata. Keep the caller's
public helper revisions pinned: ledger.py SHA-256
432e3fc4e36935f72ed8a441228868bfb97ed1a5ec0669f551b8ee6d7ff7ee49,
temporal_graph.py SHA-256
deb1f2a59716ea4947c172335e441e743317b86786a2f8fb007235d679b308f4.
This module does not load, authenticate or independently reconstruct sources.

## Custody and invocation

Only after the authorized ordinary capture's source/stage/manifest, archive
bytes, and exact local ledger have been separately verified, build a
chronological JSON projection schema_version=1 and snapshots (prior plus
current). Each snapshot carries exact snapshot_id, archive_sha256,
manifest_sha256, completed_at, status, observation_count, evidence_basis,
source_receipt_sha256 and stage_receipt_sha256. Historical metadata uses
the independently pinned history-file SHA as source_receipt_sha256, null
stage, and historical_pinned_snapshot_metadata; verified source-stage
projection uses caller_verified_source_stage_projection and both nonzero
exact receipt pins. These are declarations, not service authentication.
Missing authorized custody is HOLD; do not substitute a source or run.

Call `daily_delta(ledger_path, independently_verified_ledger_sha,
exact_lineage_bytes, independent_lineage_sha,
prior_lineage_bytes=previous_admitted_frozen_lineage,
prior_lineage_pin=independent_previous_lineage_sha)`.
The previous hash must come from the separately preserved approved/frozen
prior prefix, not from the candidate submission. Candidate lineage must be
that exact ordered prefix plus one strictly later UTC snapshot. The function
checks readonly immutable ledger bytes and metadata, parses snapshot times
before inclusive window filtering, rejects equivalent equal cutoffs and
missing intervening admitted ledger snapshots, checks membership uniqueness,
counts, observed-at cutoffs and source type, then compares each current
stable item ID with its most recent preceding captured observation.
The scope starts at the explicitly admitted prior-window start, not global
first publication. No title/body/raw_json/URL SELECT, no network.

The first returned object is aggregate-only (source types, count bins,
status, lineage pins; no item/observation IDs or source text). The second
contains exact local candidate item/observation IDs, prior references and
reported body hashes but no rank or source text; keep it owner-private and
never publish it. All outcomes remain HOLD/no automatic action; missing
dates and degraded/empty captures do not imply external absence. A change
in captured body SHA is not source revision or semantic novelty. Legacy
GitHub/HF publication fields may describe activity/registry timestamps,
not announcements. Lane health is assessed separately from the authorized
manifest receipt, not inferred by this projection.

For eventual daily-first use, show first-captured / changed captured body
counts within the latest admitted window, with same-body and activity
counts separately labeled. Any selected editorial evidence needs independent
authorized source review. No semantic, publication, launch, coverage,
authentication, heldout or production claim.

## Offline evidence

From repository root:

    PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s radar_next/evals/daily_delta_receipt -p 'test_*.py'

Six original fabricated cases and ten frozen additional datetime/prior-prefix
subcases exercise exact membership, empty/degraded, invalid source pins,
future observation, wrong lineage, fractional-second/Z interval, equal
cutoff aliases, valid mixed UTC forms, dropped/altered prior prefix and
outside/invalid window metadata. These are synthetic only. The packaged
`jan1_historical_aggregate.json` is an aggregate-only projection of the
separately verified historical Jan1 regression (590 = 475 first captured,
3 changed body, 112 same body, matching all previously audited source/date
buckets). The actual historical database, source receipts, lineage, item or
observation IDs, body bytes and private candidate projection are not shipped;
historical regression cannot be run from this package alone. No Jan2 or
current source data was opened or included.
