# Isolated evidence receipt sidecar candidate

Base: `f734c1eac50f0c6591b9713576372373ccd6d869`. Default off, offline,
metadata-only, nonpublishable. No production imports (the existing pure record
validator and hashing helpers are reused), workflow change, scheduling,
provider/network invocation, source collection, SMTP, repository write, or
legacy output write. This is an opt-in local prototype, not a production
delivery or authenticated producer attestation.

Run from repository root with Python 3.10+ / stdlib (explicit suite independent
of legacy pytest testpaths):

    PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s radar_next/tests -p test_receipt_sidecar.py -v

## Input contract and planned shadow use

Without `--enable-offline-shadow`, command exits success without reading any
inputs or writing any result. The explicit enabled path requires an authorized
archive, exact producer receipt bytes, separately pinned receipt SHA-256, run
ID, commit SHA and fixed UTC as-of cutoff; optional maximum age is 1–604800
seconds (default 86400). No latest artifact fallback. Receipt JSON keys:

- receipt_version: integer 1; provenance: synthetic_fixture or provided_unverified
- repository and head_repository: amaljithkuttamath/ai-radar
- workflow: .github/workflows/collect-corpus.yml; branch: main
- run_id and artifact_id: positive decimal strings; run_attempt: positive integer
- artifact_name: corpus-raw; head_sha: full lowercase commit hex
- run_started_at, run_completed_at: exact UTC timestamps; conclusion: success
- archive_sha256 and manifest_sha256: exact SHA-256 of the ZIP and original
  collection.json bytes (not JSON reserialization)

Example syntax with deliberately symbolic external pins (not an executable
production run):

    python -m radar_next.receipt_sidecar --enable-offline-shadow \
      --archive <authorized-local-zip> --producer-receipt <provided-receipt-json> \
      --expected-receipt-sha <pinned-receipt-sha> --expected-run <pinned-run-id> \
      --expected-head <pinned-head> --as-of <fixed-utc-cutoff>

Expected receipt SHA and run/head pin are caller-supplied: they bind bytes but
do not authenticate a GitHub workflow or artifact, establish authority, or
guarantee origin. Run/manifest start/finish and record observation times must
be nested and recent relative to the explicit cutoff. A user can choose a
historical cutoff; this is intentional offline replay, not evidence of real-time
freshness. In a future production shadow, trusted external scheduler and
verified producer records must pin current cutoffs and receipts.

Validate ZIP on exact bounded input bytes opened nonblocking/no-follow and
checked as regular files before reading, without extraction: expected member
paths only, regular files, no symlinks/encrypted or unexpected compression,
unique decoded names/JSON keys, bounded member count and actual expansion.
Strict classic single-disk ZIP end-of-central-directory record must occupy
exactly the final 22 bytes with zero archive comment. Directory offset/size,
disk and entry counts must match independently enumerated central records
and the library's parser. No central extra fields/entry comments,
ZIP64, trailing bytes or directory padding. Strict ZIP local headers
must agree with central metadata; stored or raw
DEFLATE only, only UTF-8 and signed data-descriptor flags, no ZIP64 or extra
fields, no gaps/overlaps between local members. DEFLATE is incrementally
bounded by declared size and aggregate byte budget, requires exact EOF,
no unused or unconsumed data, exact actual length and CRC. This rejects forged
valid prefix length/CRC with larger actual expansion. Unknown format fails
closed rather than falling back to ZipExtFile. Valid archive has
manifest/time/status and exact logical ID membership with one item per ID.
Hashes, source class counts, aggregate collector/source status counts,
timestamp ranges, body present counts and aggregate membership digest only.
No raw record, title, URL, name list or source text in output. Failed
validation exits nonzero with generic diagnostic and produces no new receipt.
A manifest claiming ok despite an unhealthy reported lane is rejected.
Source-reported publication time is metadata, not a trusted publication event;
non-string/empty values fail closed except explicit null or absent field,
which are separately counted.
external coverage and semantic support remain unassessed.

Default output is stdout metadata only. Optional --store writes a private
content-addressed file named SHA-256(exact output bytes including newline) in
/tmp/radar-next-sidecar-UID, no caller-selected output path via CLI. Existing
same bytes reused without overwriting, differing existing bytes fail closed;
atomic same-directory publish from fsynced temporary file, no latest pointer.
Storage is local and ephemeral, not remote durable custody. Rollback is
disable/omit the explicit flag and retain the externally pinned last-good
receipt; there is no active output pointer, mutation of legacy files, or
automatic replacement. Temporary pending files can survive a killed writer;
they are never valid receipt filenames. Same-user malicious filesystem access
is outside this prototype's trust boundary. No backwards migration required.

## Actual evidence, not a migration claim

21 synthetic unittest methods exercised valid receipts, malformed/stale/wrong
producer and manifest, duplicate and missing records, tampered bytes, unsafe
ZIP member names/modes, actual bounded expansion, forged central count/end comment/trailing junk/disk/offset/size, forged valid-prefix size/CRC, EOF/CRC/trailing
DEFLATE, signed descriptor, FIFO/non-follow reads, explicit null vs absent
publication type, manifest/lane inconsistency, duplicate decoded nested JSON
and nonfinite values, default off, metadata non-disclosure, local immutable
repeat/conflict handling and symlink refusal. Historical integrity-only replay
used authorized exact Dec30 archive (provided ID 18264138797; no independent
producer receipt/run/head available), explicit historical as-of and exact
provided ZIP/manifest pins. The separate historical_unverified helper
does **not** satisfy the producer-bound CLI contract and cannot establish
producer identity; no fabricated run/head/time/receipt and no raw export.
See dec30-integrity-only.json: strict ZIP-envelope and actual-size/CRC revision explicitly
supersedes earlier receipt SHA c37fa7e7e2f71e3636d9c8fef6d045c880a9c94a0e07f526558340e4340dd369
(which superseded 87349cfe5dded116dad5790e4765df8d6a767f7f07bd251473d8dafb56d26d3a).
Replayed twice again, byte-identical metadata:
572 observations; 567 nonempty bodies; 15 missing reported publication
timestamps; degraded; 6 ok/1 degraded collectors; 46 ok/1 failed reported
source lanes. External coverage unassessed, publication false. The reported
aggregate counts are captured manifest counts, not external coverage.

Still required: authenticated producer receipt and independently governed
custody, explicitly wired CI (both Python versions), bounded real scheduler
shadow with no effects on delivery and resource budget, 14 consecutive
independently checked delivery/receipt results including honest degradation,
comparison to untouched main outputs, and an operational rollback drill.
No semantic, human reader, reliability, parity or production approval from
these local checks. No current-corpus capture or dispatch.
