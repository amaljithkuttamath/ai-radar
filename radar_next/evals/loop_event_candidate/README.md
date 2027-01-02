# Provider-neutral bounded research-loop event journal

Local-only candidate on base **b84632551bed5ffa32282f5c612ba00deb049b27**. No provider, scheduler, remote push, source activation, publication, email, website or production changes.

## What is actually automated

`radar_next/loop/events.py` builds an atomic, single-run SQLite journal of canonical content-addressed events with parent hash. It reconstructs the exact ledger request and existing frozen author/review contracts, pins the supplied expected author protocol, verifies each proposal against exact ledger spans, reconstructs the semantic challenge, and validates every returned review unit through the existing `check_report`. A successful zero-blocker structural report results in **nonpublishable_candidate**, not pass/publish/verified semantic support. An abstention, operator hold, two failed attempts in the same phase, or still-reported blockers after at most two repair proposals results in explicit `hold`. All committed attempts remain in the chain. An external author must create proposal text, and a context-isolated reviewer must produce report text; neither is invoked here. The claimed distinct identities are string checks only, not authentication/provider independence.

The state machine permits:
- snapshot → await proposal; single exact snapshot/request/protocol receipt;
- bounded proposal → await review or abstention hold;
- structurally complete review → await repair when it reports blockers, nonpublishable candidate when it reports none, or exhausted-repair hold;
- explicit attempt_failed receipt with stage/operation identity and failure kind; first failed attempt leaves pending phase, second holds;
- explicit hold, terminal (except idempotent duplicate committed event retries).

An original proposal and two repairs maximum, per-stage failure cap of two, max 32 events and 1 MB canonical event bound, existing author/review byte and card limits preserved. Exact duplicate committed event returns current projection; different bytes with same identity, wrong parent, stale stage, repeated operation/challenge/reviewer-request identity, same claimed reviewer as author, repeated identical canonical proposal, malformed review coverage, and contradictory ledger/request bindings are rejected. Matching canonical proposal bytes catches exact duplicate content, not semantic equivalence or quality improvement. Review unit IDs and report reconstruction are existing protocol safeguards, not independent adjudication.

SQLite transaction (BEGIN IMMEDIATE, synchronous FULL) journals one event atomically; uncommitted interrupted transaction is rolled back on reopen. Replay derives the full chain from stored canonical bytes and original ledger, not a mutable cached status. Optional externally pinned expected head detects truncation/replacement; directly writable DB/ledger is **not** an authenticated store. Externally issued operation IDs are only local bookkeeping; no external invocation or exactly-once guarantee. A crash before external response persistence may require caller reconciliation; rejected artifacts are not retained automatically, and a caller records bounded failures explicitly. No event accepts a publication token. No same-family reviewer claims are upgraded to independently authenticated.

## Actual frozen Dec30 replay

`replay.py` reconstructs the original 12-candidate default request using the exact authorized historical ZIP and existing `build_request`. Three previously stored in-session author proposals and three context-isolated reviewer reports are revalidated from their exact bytes, with the same protocol newline and all exact original check SHA256 values. The journal records seven events, two repairs, review blocker counts 3 → 1 → 0, explicit unknowns always five. Terminal state is **nonpublishable_candidate**, author and reviewer identity unverified, semantic support unassessed, provider calls zero. Reopen with pinned head reproduced identical state. This is open-development replay, not a new author/reviewer run, benchmark, prospectively evaluated quality, or proof of independent verification. See `dec30-replay.json` for compact event and original artifact hashes (no raw source bodies). Private journal DB stored separately, not packaged or uploaded; it contains exact request/source-span text and review artifacts. The SQLite byte digest is capture-specific; deterministic event head is the integrity/replay identity.

Replay command from checkout root:
```
PYTHONPATH=. python radar_next/evals/loop_event_candidate/replay.py --archive /authorized/frozen-dec30.zip --journal /private/new-loop.sqlite --out /private/replay.json
```
Requires original immutable ledger/archive and same code/contracts. Never overwrite a journal.

Synthetic tests exercise duplicate retries before and after terminal result, exactly two repairs, failed stage and retry with contradictory operation identity, uncommitted interruption rollback and reopen, wrong parent or tampered event, incomplete/wrong-binding/self-claimed review, repeated unchanged proposal, pinned-head mismatch and corrupted stored bytes. These synthetic reports explicitly do not adjudicate evidence. No automatic dispatch, provider identity, source truth or publication inferred.

Independent identity-label hardening: NFKC normalization, Unicode whitespace collapsing, casefold, and rejection of format/control/surrogate/private/unassigned characters fail closed on ambiguous claimed author/reviewer aliases. This is only a lexical separation check; distinct labels are not authenticated distinct people or providers. Adversarial tests include repeated/Unicode spaces, zero-width characters, bidi format controls, BOM, tabs and NUL, and unsafe author labels. The original seven-event Dec30 replay was rerun from exact source/proposal/review bytes and the entire original compact replay report reproduced byte-for-byte (unchanged event head). No publication gate changed.
