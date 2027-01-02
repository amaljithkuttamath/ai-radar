# Offline prospective receipt ↔ neutral runner integration candidate

Synthetic-only cut of the original unexecuted neutral runner and the final
receipt-contract helper. The fixed protocol commit/tree, 11 public lock-file
hashes, sampler, BM25 baseline, candidate ranker, k, and thresholds are unchanged.
No fresh source archive, prospective gold body, provider, network, remote Git,
credential, workflow, publication or actual run was accessed or authorized.

The final enhanced receipt helper is copied verbatim (SHA-256
ee3daa3c4af56bd3bce4d475790113f81ff20b9c9f779c88d38b19288c3aa6b4);
strict ZIP sidecar e58ab1aa042fe46448014a2600be67e04af055efb85a8f7ca109d422f4889098
and historical snapshot pins are unchanged. Both helper implementations are
hash-checked before loading exact verified bytes. Source receipt bytes are
verified exactly against their SHA-256 and actual committed Git blob bytes;
every enhanced field is passed unchanged as a parsed object into the original
locked sampler. The roster output retains the original sampler schema.

## Input bridge

Existing neutral stage plan retains its exact outer schema and roster/query/gold
slots. Each **source** slot additionally has
`source_stage_receipt_sha256` (the independently recorded SHA-256 of the exact
separate source-stage receipt JSON). Supply the following additional arguments
in either mode:

    --lock-receipt <exact-lock.json> --lock-receipt-sha <pin>
    --source-stage-receipt <date>=<exact-source-stage.json> ...

The lock receipt uses the final helper schema. Lock service observation and digest
must exactly match the stage plan. For every target date supply the enhanced
source receipt under `--source-receipt` and its separate source-stage receipt,
not a reduced old shape. The plan source slot commit, tree, observed timestamp,
service evidence digest, source payload SHA-256 and actual local regular blob
must match both receipt bindings. Required chronology is lock observed <
run started <= collection completion <= artifact upload <= source stage observed.
Service evidence digests must be nonzero; service manifest evidence remains
explicitly optional/null and is not substituted for the ZIP manifest hash.
All claims of remote service observation remain declared, not authenticated.

Local Git verification disables replacement objects, lazy fetch and every
transport protocol. It validates raw SHA-1 commit and each path tree object,
requires exact regular blob path/type and walks actual hashed parent headers
within bounded traversal rather than merge-base/grafts. Distinct stages and
declared chronology are retained. All stage payload SHA-256 pins must be
nonzero, including sealed gold and roster pins. Each date-stage must have its
own distinct committed path, blob SHA-1 and declared payload SHA-256 across
the whole plan. This is a conservative local custody safeguard: byte-identical
placeholders or any reused path hold the plan rather than silently counting
them as separate date-specific artifacts. A genuinely intended byte-identical
sealed file is an unresolved custody case for independent review, not a reason
to edit, replace or relabel a frozen artifact. Gold/query may share the sealing
commit with different paths and blobs. Prediction checks gold/roster blob
identity and type only, never their prospective byte bodies; frozen public historical
fixture lock bytes are checked but historical question/gold data is not parsed
by prediction. Source and query payload bytes are separately hash-pinned.
Both sealed roster and gold SHA-256 pins must be checked against the actual
committed bytes by the separate custody/scoring process after prediction
freeze; the neutral prediction receipt explicitly records that neither was
rechecked here.
Roster mode pins every supplied prior roster's exact bytes before opening ZIPs,
then compares their full contents against deterministic replay without reread.
Malformed or altered input holds, never advances.

## Actual ZIP checks before roster/rank

Stage-plan, lock, source/stage receipts, and mode-specific query/prior-roster
pins must all pass before the source ZIPs are opened. Bounded regular
nonfollowing descriptor reads retain exact metadata and archive bytes; strict
ZIP envelope, member and actual expansion checks remain. For enhanced current
receipts, manifest status, membership count, completion, and start not before
the declared run are checked before private staging. Derive sanitized
collection_health from the exact ZIP manifest bytes: keep explicit recognized
collector/source labels, otherwise null; recognized statuses otherwise unknown;
failed/degraded issues are reported_failure_unclassified; unknown issues are
unknown; successful/disabled issues null. Nonnegative integer written/items
retained, unavailable counts null; failed source items null; missing sources
list null rather than an invented empty success. Aggregate is recomputed with
the exact final helper. Compare canonical projection SHA-256 against the
declared receipt projection, including collector order and manifest SHA pin.
Mismatch, duplicate normalized lanes (including two unresolved null lanes),
or structurally unrepresentable manifest blocks without changing the receipt.
Do not infer error cause or include raw error text in projection. The locked
sampler/ledger still independently verifies exact ZIP receipt membership and
status. Predictions carry projection hashes/check flag and source/stage pins;
no row bodies or query text.

## Offline checks

    PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_neutral.py

Twelve synthetic tests include actual local Git receipt commit/tree/exact source
blob and explicit stage equivalence, grafted-parent denial, metadata chronology,
nonzero service and payload digests, cross-date stage collisions, coherent false health projection, prior-roster pin
before ZIP, exact fixed rankers on synthetic ZIPs, future exclusion, query-only
labels and sealed-gold object identity. Tests use a local disposable Git repo
and synthetic data, no actual Jan2–4 archive. No authenticated source origin,
stage service timestamps, real label custody, source access, run, scoring,
shortfall resolution or promotion demonstrated. Integration still requires
separate independent audit and actual authorized primary receipts.
