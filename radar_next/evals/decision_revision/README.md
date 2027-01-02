# Decision revision receipt: offline development prototype

One narrow artifact for existing Notebook/brief integrations, not a new UI or
an operational monitor. A reader pins a question, action, rationale and exact
typed criterion; a subsequent frozen snapshot is checked against that criterion.
The saved action never changes without a separate explicit reader event.

## Reproduce

From this directory with Python 3.10+ (standard library only):

    python replay.py | cmp - results.json
    python -m unittest discover -s . -p 'test_*.py'

The replay is deterministic and entirely synthetic, intentionally not held-out,
not a model test, not a clinical evaluation, and not a user trial. The synthetic
reader event is illustrative, not real human feedback. No live monitoring,
scheduled job, public source fetching, provider calls, or private corpus use.

## Contract

- Decision: ID, question, chosen action, rationale, one or more criteria. A
  criterion declares exact item, field, unit, source class, value type,
  comparison and threshold, plus exact pinned observation ID and full ref.
- Observation: ID, item, UTC observation time, source-class label, kind, unit,
  exact source body/span with SHA-256, Unicode character offsets. Source labels
  are supplied metadata, not authenticated provenance. This fixture supports
  only literal **one complete structured field line** in a known grammar;
  a real source needs a separately reviewed extraction contract.
- A/B snapshots: strictly ordered capture cutoffs, observation arrays. A later
  candidate must be strictly later than A's cutoff and no later than B's. Newest
  same-field/source capture is checked; no stale fallback, no missing-as-false.
  Reusing an observation ID with changed content or metadata across A/B
  rejects the comparison; identical recurrence is stale, not a new capture.
  Equally recent conflicting values and duplicate same-body field lines fail
  closed. No automatic cross-source comparison, conversion or inference.
- Receipt: exact before/after snapshot and decision digests, per-criterion
  before/after references, values/outcomes, status/reason, unchanged original
  action, content hash. A threshold crossing is `candidate_change`, not a
  decision or a verified semantic relation; observed value changes that do
  not alter the criterion remain `unchanged` with explicit old/new values.
  Missing, incompatible, ambiguous or invalid evidence stays `unknown`.
  Across criteria, candidate change is surfaced even alongside unknowns; all
  individual statuses are retained. A reader must inspect the remaining gaps.
- Separate explicit keep/revise event binds the receipt hash, reader-supplied
  (unauthenticated) actor label, rationale and UTC timestamp. Revision requires
  a distinct explicitly selected action. Receipt contents are not changed. The event references a content-hashed
  receipt but is not itself signed, authenticated or content-hashed.

The two synthetic snapshots have one decision "watch" and threshold 60 pct.
B variants: 65 crosses; 53 and 47 do not; missing, wrong unit/source, future,
conflicting and stale observations remain unknown. This is a hand-authored
adversarial contract check, not precision/recall or population-risk measurement.
No real capture example was used: forcing a numerical field onto prose without
a reviewed extraction contract would overstate evidence.

Integration: expose `status`, old/new values and reason in one inline row,
link the exact evidence references, and offer explicit keep/revise action. No new
dashboard, background telemetry, or claimed freshness outside a supplied A/B run.
A proper later reader task test should time actual consented readers, compare
manual notebook vs inline receipt and measure justified decision/correct
revisit rate, false triggers, abstentions, time; no simulated human outcomes.

Limitations: valid hash protects integrity only against mismatch, not malicious
substitution. No trusted timestamp/actor signature, external access check,
semantic extraction, reconciliation of differently timed conflicting sources,
or persistent storage. Same-source latest policy is a fixture convention,
not a universal research hierarchy. A real deployment needs authenticated
source/receipt binding and independent evaluation.
