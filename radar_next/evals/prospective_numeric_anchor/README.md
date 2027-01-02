# Prototype: exact numeric signal token anchors (synthetic only)

Portable separate research candidate, no scorer/protocol/lock changes, actual record,
fresh corpus, prospective gold, network or provider. Not authorized for real
label generation until the supplemental schema, custodian and scorer/labeler
agree and independently retest **before** any real gold freeze.

## Exact bytes authority is available conditionally

The pinned original ledger `ledger.py` SHA
432e3fc4e36935f72ed8a441228868bfb97ed1a5ec0669f551b8ee6d7ff7ee49
imports each ZIP member as `raw = z.read(n)`, parses value from raw, computes
`raw_sha = sha(raw)`, binds observation identity to canonical parsed value
**plus exact original raw_sha**, and stores `raw.decode("utf-8")` as
observation.raw_json separately from raw_sha (not canonical JSON).
The locked sampler names this record_sha256 in the source reference. This
prototype's actual synthetic ZIP import through that exact SHA-pinned ledger
confirms stored raw_json UTF-8 re-encodes byte-identically, including whitespace,
non-ASCII and original numeric exponent spelling; canonical reserialization's
SHA differs. Thus exact byte provenance can be reconstructed from the stored
raw_json only after strict authorized ZIP/manifest, observation identity,
archive/member/source receipt and membership verification, and rehashing UTF-8
bytes against the **independently verified exact archived record SHA**. No source
publisher authentication, external version assertion or true numeric evidence
claim follows from this structural check. If any actual row does not round-trip
exactly, HOLD that row; never reserialize, normalize, repair or borrow a field.

## Proposed supplementary numeric anchor encoding

Existing source-anchor identity and membership fields remain as already required
by the locked MD. This prototype validates the following **numeric subset** of an
anchor object, separate from outer independently checked identity/membership:

- source_field = "$raw_record_utf8"
- numeric_field_path = ["signals", "literalKey", ...] (new supplemental key;
  object-only, ASCII letters/digits/underscore/hyphen, no dotted-key ambiguity)
- field_sha = exact archived record_sha; the whole raw record is the source field
- offset_start / offset_end = zero-based Unicode codepoints in original decoded
  UTF-8 record, end-exclusive. They bind the exact complete JSON number token,
  not whitespace, a string, a partial number, canonical reserialization or the
  same value at another field.
- text = exact number spelling; excerpt_sha = SHA256 of its UTF-8 bytes.
  The parser itself proves the named path owns those token offsets, including
  decoded key handling; no key/value substring search. No full record in public
  results. This adds numeric_field_path and must be explicitly agreed/pinned;
  do not translate already-frozen gold or alter lock fields.

Bound raw records to 2,000,000 UTF-8 bytes, depth 48, 100,000 parsed nodes,
number token length 256, decimal exponent absolute <=10,000. Strict JSON object,
duplicate decoded key rejection across all objects, exact string decoding,
valid JSON number grammar, no BOM/invalid UTF8/unpaired surrogates, no trailing
bytes, and finite Decimal **and** finite ordinary Python JSON numeric (int or
float, never bool). Arrays and ambiguous or non-ASCII/dotted object paths are
not supported numeric anchors; conservative refusal is explicit.

History pairing requires two separately verified exact observations of the
same roster item, correct past/current memberships, the identical numeric field
path and a differing **Decimal** value AND differing original locked sampler
Python JSON value. This refuses lexical-only changes (1 vs 1.0; -0 vs 0), float
rounding/underflow-equal changes, different fields, absent fields, unsupported
numeric values, duplicate IDs and nonfinite values. The outer scorer is
responsible for same-item and verified membership/roster/date checks;
**require_differing_pair only checks distinct supplied IDs, the same supplied
token path and differing values.** It does not establish same item, archive
membership, token origin or authenticity. NumericToken is a forgeable internal
data object, not an authorization receipt. The caller must independently pin
and validate each record/membership, then obtain both tokens through
verify_numeric_anchor of those verified bytes, rather than instantiate tokens
from caller claims.
For multiple changed signals, this establishes only the paired anchored field,
not all changed fields or semantic claims. Any unsupported actual numeric row
must be blocked before freeze, no replacement or altered date/threshold.

## Checks

From repository root:

    PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s radar_next/evals/prospective_numeric_anchor -p 'test_*.py'

The synthetic ZIP roundtrip test loads the existing repository
`radar_next/ledger.py` only if its exact original lock hash matches; it
executes those pinned bytes in a standalone temporary synthetic module, not
through an import of an already-loaded radar_next package. If the repository
ledger changes, the test fails closed; supply no alternative bytes or
reconstructed lock.

Six synthetic tests plus Ruff pass: exact Unicode offsets and escaped key,
 exponent-spelling preservation, strict duplicate/global malformed JSON rejection,
path/offset/token/hash reciprocal mismatch, numeric-vs-lexical/different field/
rounding cases, complexity bounds, actual disposable synthetic ZIP roundtrip
through the exact SHA-pinned original ledger code. No archived real record was
opened. Integrating this into the portable scorer, agreeing supplemental schema
and independent custody, and actual source-label validation remain explicitly
unimplemented here.
