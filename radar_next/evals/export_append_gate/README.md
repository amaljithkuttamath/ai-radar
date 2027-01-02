# Offline append gate, preview only

This is a pure validation prototype for a future separately authorized daily
refresh, not a source collector, new data retrieval, live feed, deployment
command or a claim that a fresh archive exists. The existing exporter already
rebuilds the explicit roster via a new in-memory Ledger. Use that rather than
mutating the live or historical ledger. Keep owner-private bytes private.

1. Separately verify the immutable source/stage/manifest receipts and exact
   bounded archive bytes using the existing prospective bridge, only after
   its source freeze/authorization. Stage authorized history plus exactly
   one later-day archive in private custody. Existing bridge code checks
   raw ZIP/manifest receipt and membership; this gate does not.
2. Obtain the exact prior private export file digest, not merely its internal
   canonical export digest. Rebuild the candidate via existing
   `export_corpus.build` in a separate fresh in-memory Ledger. Retain the
   previous bytes unchanged. Pin the candidate bytes and a narrow receipt
   projection made by the already authorized verification stage.
3. Call `verify_append(previous_bytes,previous_pin,candidate_bytes,candidate_pin,
   receipt_bytes,receipt_pin)`. All byte pins SHA256. Receipt projection keys
   are in RECEIPT_KEYS; source/stage/manifest SHA values are independently
   supplied pins, ordered_archive_sha256 is the exact chronological roster,
   reported_source_issues is the new ledger summary's issue metadata. This
   projection is not itself the actual provider or archive receipt and the
   gate cannot prove its origin or authenticate service time.
4. Only on successful HOLD preview candidate, use a separate owner-private
   preview assembly and review; no automatic owner-only deploy. A failure
   returns no candidate authorization. The actual deployed files remain
   untouched. Any owner-only activation requires a separate binding to the
   reviewed candidate bytes and static asset revision. No automatic fallback,
   selective source replacement, backfill or forced fresh-data claim.

V2 reuses the public exporter exact policy: `export_corpus.py` SHA256
28d2663a0261184e7349afd87f36b4fa1d283cf487cd75387e814120b67294e5
and `ledger.py` SHA256 432e3fc4e36935f72ed8a441228868bfb97ed1a5ec0669f551b8ee6d7ff7ee49
at public local commit ceaa55daea2ad609568d52e80968edd978f9e178 and
unchanged on package base 041cc3ddee819e7ca21676dc756d9d05d9c97124.
The gate imports their safe_url, SECRET, ALLOWED_LINKS and source_class
rather than copying an approximate URL policy; caller must preserve the
exact policy revision/pins. It validates label/type/kind, no unredacted
secret-pattern text, publication timestamp syntax (source-reported future
publication is not evidence of future observation), safe primary and unique
sorted allowlisted related links. A withheld source label cannot establish
the original classification. These are exporter structural checks, not an
independent verification of source data or access.

The gate checks exact old snapshot prefix, one strictly later UTC date and
completion, immutable prior observations/body/entity projection after removing
new memberships, exact source projection status/count/issues and ordered
roster, unique capture membership per item, internal canonical export hashes,
body fingerprints and reconciled aggregate counts. Reobserved exact observation
IDs may gain the new membership; distinct body versions may be appended. A
reported empty/degraded later capture can be valid but is not complete
coverage or external absence. The exporter already tracks omitted links
without per-version counts; the aggregate must be nondecreasing and cannot
increase by more than four per new observation ID (one primary plus three
allowlisted unique links; reused IDs bypass link processing). It must stay
unchanged if no new IDs. This necessary bound is not exact per-version
omission proof; the exact old retained links are protected by version equality. This is not a
duplication of archive validation, a full source census or source authenticity
check. Stable item identity does not prove scientific equivalence. Inputs are
already safely staged bounded byte buffers; no filesystem or network I/O.

Original 29 fabricated cases retain their labels; 23 further schema/omission
cases were predeclared before V2 (52 total): genuine two-to-three-day append,
reobserved and changed versions, empty degraded capture, pin/receipt/roster
mismatches, date/cutoff/counter/old state damage, duplicate item/membership,
body substitution, invalid JSON. Results deterministic; pure function does
not overwrite old bytes. No actual corpus, fresh capture, preview or deploy.

Run from repository root:

    python -m pytest -q radar_next/evals/export_append_gate/test_append_gate.py

The test checks exact exporter, ledger and fixture pins against the local
repo files; no absolute scratch paths or duplicate exporter logic.
