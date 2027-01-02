# Typed literal evidence candidate (new open-development grammar)

Standalone deterministic parser and exact-evidence validator, separate from the
existing integer-only recovery code. Newly authored fictional examples only:
no sealed or scored evaluation set was opened or used. Run with Python 3.10+
(standard library):

    python -m unittest discover -s . -p 'test_*.py'

## Explicit narrow contract

A request supplies `item_id`, exact field name, unit, source class, and
fixed UTC as-of cutoff. A declared revision series is scoped to item + field.
Each observation supplies a unique observation/source-record ID, the same
item and field, explicit unit/source class, positive integer revision,
fixed UTC observation time, complete body and SHA-256 of UTF-8 body.

A supported field line is exactly `metric.delta: -12.50 pp\n`. Finite decimal
strings (unsigned positive/zero or minus-prefixed negative; explicit plus
sign is not supported), one explicit unit, no scientific notation,
locale conversion, arithmetic, implicit units or paraphrase. Body offsets
are Unicode code-point offsets, and body/span hashes are SHA-256 of UTF-8.
Exact decimal spelling is preserved; the proposal validator requires an
exact evidence object, even for numerically equivalent spellings. It does
not silently fix an altered proof.

Pick the unique newest admissible revision, and require the explicit source
class and both declared and literal units to match. No fallback from a
malformed or incompatible newest eligible record. Future-only evidence
abstains; a future revision is ineligible and therefore does not block a
unique older admissible record. Reject reused observation/source-record IDs
within a supplied input, duplicate eligible latest revisions (even equal
values), duplicate exact field candidates (including Unicode whitespace, format
characters such as zero-width space, and compatibility lookalikes detected
by NFKC; normalization is only for ambiguity detection, never acceptance), missing/malformed fields, invalid revision/date, and
body-hash mismatch. A higher revision with an earlier observation time in
the same source class is a contradiction; equal-time captures are allowed.
Do not retrieve or infer missing claims.

This revision-series policy is a development convention, not a universal
trust or source-precedence rule. Source classes are caller-provided metadata,
not authenticated identities or independence judgments. IDs, bodies and
metadata are only checked within one supplied input; nothing makes them
immutable across calls. No persistent ledger or authenticated source is used.
Unicode ambiguity checks do not claim universal homoglyph/confusable detection. A hash validates
consistency, not truth. No inference from a missing source, prose, synonyms,
conflicting publishers, unit conversions, or unstructured evidence.

## Actual checks

16 unit tests pass, covering negative/positive/zero decimals, Unicode duplicate-name and span
boundaries and hashes, malformed numbers, cutoff/revisions, duplicate source
IDs/revisions/fields, declared and literal incompatible units/sources,
missing/malformed fields, tampered body/proposal, invalid time/revision,
and abstention on unsupported prose. No precision/recall, comparative
superiority, real-model, clinical, held-out, or user-task performance claim.
A genuinely separate blinded dataset must establish whether this candidate
generalizes within its declared scope. The original literal algorithm remains
unchanged.
