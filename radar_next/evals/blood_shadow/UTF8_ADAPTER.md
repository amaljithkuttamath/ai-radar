# Unicode codepoint → UTF-8 byte adapter (Python shadow only)

This detached prototype does not execute, compile, install or benchmark Blood.
The existing main.blood, Python reference and policy are unchanged. No source
corpus, provider, private data, external service, or publication/authentication
was accessed or activated.

## Exact coordinates and hashes

Radar stores zero-based Unicode codepoint ranges, inclusive start/exclusive
end. The adapter accepts strict UTF-8 bytes or a Python Unicode string and
checks the caller's exact source SHA-256, original codepoint range, caller's
exact expected excerpt text and SHA-256. It maps by encoding the exact prefix
and selected codepoints (no trimming, Unicode normalization, or grapheme
segmentation), verifies the exact byte slice and excerpt hash, and returns
the original codepoint coordinates alongside the newly derived UTF-8 byte
range. It never writes back or changes stored Radar coordinates. Optional
proposed byte coordinates from another adapter are validated as proper UTF-8
boundaries and must equal the original mapping; neither byte-splitting nor
a different valid byte range is accepted. UTF-16 coordinates are returned
only as an explicitly diagnostic field, never accepted as input or sent
to the byte kernel. Source is capped at 2,000,000 codepoints/UTF-8 bytes for
this local prototype, independent of the u64 representable numeric domain.
Malformed types, invalid u64 including bool/negative/overflow, invalid UTF-8
(incomplete, overlong, encoded surrogate), lone Unicode surrogate, invalid/
empty/reversed/out-of-range span, reference hashes or exact excerpt mismatch
raise sanitized AdapterError. Exact primitive types are required, including
plain str SHA-256 values (subclasses with overloaded equality are refused).
Unicode exceptions suppress their displayed exception chain; public error
codes and mapped output contain no raw text. Do not log traceback locals
or introspect suppressed exception contexts, which may still hold input bytes.

Example `Aé→🧪Z`, excerpt `é→🧪`: codepoints [1,4), UTF-16 code units
[1,5) (diagnostic), UTF-8 bytes [1,10), length 9 bytes, source bytes 11.
Byte cap 7 rejects (status 2); cap 9 with zero prior usage admits (status 0).
Combining marks, ZWJ and non-BMP emoji remain separate Unicode codepoints:
an exact codepoint span may intentionally split a visual grapheme, but never
an actual UTF-8 scalar encoding. This is not a visual selection library.

## Independent budgets

The mapped kernel argument tuple is (source byte length, start byte, end
byte, prior byte usage, byte cap). The Python shadow uses exactly original
reference policy (invalid prior budget =3; invalid span =1; budget exceeded
=2; admit =0), and subtracts rather than adding to avoid u64 overflow.
The separate character budget means Unicode codepoints rather than bytes,
UTF-16 units or graphemes. Token budget requires a separately measured,
caller-declared count, never inferred from byte/character length; unknown
token count is explicitly unassessed and cannot satisfy combined declared
checks. Even a declared count is unverified here; use the exact authorized
tokenizer/model to measure real LLM tokens. Budget-admitted is not semantic
support, source receipt authority, actual access, authentication or
publication. MappedSpan is a forgeable Python data object: use the return of
map_span on independently verified exact bytes, not a caller-constructed
mapping; assess_budgets checks only shape/geometry and arithmetic, not source
custody or byte provenance again. Source/excerpt expected SHA values are
caller claims, not authenticated source authority.

## Synthetic checks

From repository root:

    PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s radar_next/evals/blood_shadow -p 'test_*.py'

12 Python tests pass: 9 Unicode adapter tests incl 4,149 synthetic numeric
tuple comparisons against unchanged Python reference classifier (3,125
small-domain + 1,024 u64 boundary combinations), plus 3 original Python
reference tests with 60,073 oracle cases and million-record checksum 2000476.
No Blood runtime/parity, performance or compiler security claim. An actual
Blood adapter could only receive the five validated byte integers after a
separately approved isolated compiler experiment; never pass source text,
hash keys, provider credentials or private corpus into this kernel.
