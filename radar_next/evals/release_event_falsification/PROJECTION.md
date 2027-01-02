# Consumer-safe publication projection (offline)

Independent layer atop the existing v22 release-event parser and previously
frozen synthetic falsification fixture/report. All four originals pinned,
unchanged; no production edits or network, new releases, real corpora, source
activation, deployment, or event accuracy claim.

The projection recomputes the exact original parser receipt from supplied
input bytes rather than trusting caller event flags. A separately supplied
receipt must equal recomputation in full or fail closed. An admitted
publication candidate requires all of: known primary source schema, matching
explicit published event type, appropriate stability (GitHub) or explicit
release-note semantics (vendor), true original candidate flag, conflict-free
in-window status, valid timestamp/date field and precision, exact entity/event
identity, version and locator. An absent/malformed/unknown/future date,
identity conflict, activity/ref, draft or outside-window observation cannot
be promoted. Date precision and source provenance remain explicit; no launch
or availability authentication.

Returned publication_candidates contains only record_type=publication_candidate
and candidate_kind fields. All others are source_observations with
record_type=source_observation_only, publication_candidate=false; no
event_type or candidate_kind key. Any inherited published-type label remains
under reported_observation_kind *only*, together with original time state,
version or reported publication value, activity fields, source receipt
SHA/entry/time/schema/locator, provenance and unknown status. This prevents
type-only promotion through even the candidate-kind key. Timestamp field
states distinguish absent, explicit null, malformed, reported UTC/dated
value, timezone unknown and no date schema; preserved unknown semantics do
not imply absence or non-release. A rejected source row has only capture
receipt, entry index and rejected status, not fabricated source lookup.

No relabel of frozen gold/expectations. Recomputed projection over the
predeclared 26 rows matched both all 26 original strict predictions and
expectations: three publication candidates and 23 source observations.
Adversarial tests verify type-only candidate selection, duplicate conflict
separation, absent/null/invalid timestamp distinctions and rejection of
forged receipt flags/types/status/date. This is a consumer-shape contract
falsification, not representative event accuracy or coverage. Consumers
must use the validated projection rather than arbitrarily trusted JSON.
Four synthetic tests and Ruff pass; projection bytes reproducible.

    python consumer_projection.py
    python -m unittest -v test_projection.py

Integrated replay uses Python 3.10-compatible ISO parsing and pins the repository parser hash rather than a duplicate. The private `_is_admissible_recomputed_receipt_only` helper is only used by `project()` after exact receipt recomputation; it is not a generic validator for arbitrary external event objects. Original projection report stays frozen, replay pins differ.
