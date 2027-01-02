"""Python-only adapter from Radar codepoint coordinates to the byte kernel.

No Blood execution, tokenizer, source authority, storage, network or provider.
"""

from dataclasses import dataclass
import hashlib
import re

MAX_U64 = 2**64 - 1
MAX_SOURCE_BYTES = 2_000_000  # local prototype resource bound, not kernel's u64 limit
SHA256 = re.compile(r"[a-f0-9]{64}")


class AdapterError(ValueError):
    """Sanitized fail-closed malformed input code, no source text."""


def need(ok, code):
    if not ok:
        raise AdapterError(code)


def u64(value):
    need(type(value) is int and 0 <= value <= MAX_U64, "invalid_u64")
    return value


def digest(value):
    return hashlib.sha256(value).hexdigest()


def valid_sha(value):
    return type(value) is str and SHA256.fullmatch(value) is not None


def decode_exact(source):
    if type(source) is str:
        need(len(source) <= MAX_SOURCE_BYTES, "source_input_budget_exceeded")
        try:
            raw = source.encode("utf-8", errors="strict")
        except UnicodeError:
            raise AdapterError("invalid_unicode_scalar") from None
        text = source
    elif type(source) is bytes:
        raw = source
        need(len(raw) <= MAX_SOURCE_BYTES, "source_input_budget_exceeded")
        try:
            text = raw.decode("utf-8", errors="strict")
        except UnicodeError:
            raise AdapterError("invalid_utf8") from None
    else:
        raise AdapterError("invalid_source_type")
    need(len(raw) <= MAX_SOURCE_BYTES, "source_input_budget_exceeded")
    return text, raw


@dataclass(frozen=True)
class MappedSpan:
    codepoint_range: tuple[int, int]
    utf8_byte_range: tuple[int, int]
    utf16_range_diagnostic_only: tuple[int, int]
    source_codepoints: int
    source_bytes: int
    excerpt_sha256: str
    source_sha256: str


def map_span(
    source,
    start,
    end,
    expected_source_sha256,
    expected_excerpt,
    expected_excerpt_sha256,
    *,
    proposed_byte_range=None,
):
    start, end = u64(start), u64(end)
    text, raw = decode_exact(source)
    need(
        valid_sha(expected_source_sha256) and digest(raw) == expected_source_sha256, "source_sha256_mismatch"
    )
    need(0 <= start < end <= len(text), "invalid_or_empty_codepoint_span")
    need(
        type(expected_excerpt) is str and 0 < len(expected_excerpt) <= MAX_SOURCE_BYTES,
        "invalid_expected_excerpt",
    )
    try:
        expected_bytes = expected_excerpt.encode("utf-8", errors="strict")
    except UnicodeError:
        raise AdapterError("invalid_expected_excerpt_unicode") from None
    need(
        valid_sha(expected_excerpt_sha256) and digest(expected_bytes) == expected_excerpt_sha256,
        "reference_excerpt_sha256_mismatch",
    )
    before = text[:start]
    selected = text[start:end]
    bstart = len(before.encode("utf-8"))
    bend = bstart + len(selected.encode("utf-8"))
    u64(bstart)
    u64(bend)
    u64(len(raw))
    u64(len(text))
    if proposed_byte_range is not None:
        need(
            type(proposed_byte_range) in (list, tuple) and len(proposed_byte_range) == 2,
            "invalid_proposed_byte_range",
        )
        ps, pe = map(u64, proposed_byte_range)
        need(0 <= ps < pe <= len(raw), "invalid_proposed_byte_span")
        # Verifies each proposed boundary independently, including interior
        # continuation bytes; then requires the original codepoint mapping.
        try:
            raw[:ps].decode("utf-8", errors="strict")
            raw[:pe].decode("utf-8", errors="strict")
        except UnicodeError:
            raise AdapterError("split_utf8_boundary") from None
        need((ps, pe) == (bstart, bend), "byte_range_not_codepoint_mapping")
    exact = raw[bstart:bend]
    need(
        exact == selected.encode("utf-8")
        and exact == expected_bytes
        and digest(exact) == expected_excerpt_sha256,
        "mapped_excerpt_mismatch",
    )
    # This diagnostic is never accepted as a coordinate input or sent to kernel.
    utf16_start = len(before.encode("utf-16-le")) // 2
    utf16_end = utf16_start + len(selected.encode("utf-16-le")) // 2
    return MappedSpan(
        (start, end),
        (bstart, bend),
        (utf16_start, utf16_end),
        len(text),
        len(raw),
        expected_excerpt_sha256,
        expected_source_sha256,
    )


def classify_shadow(source_len, start, end, used, cap):
    """The exact original synthetic byte policy for validated u64 scalars."""
    source_len, start, end, used, cap = map(u64, (source_len, start, end, used, cap))
    if used > cap:
        return 3
    if start >= end or end > source_len:
        return 1
    if end - start > cap - used:
        return 2
    return 0


def token_budget_status(used, cap, declared_count):
    used, cap = map(u64, (used, cap))
    if declared_count is not None:
        u64(declared_count)
    if used > cap:
        return "invalid_prior_budget"
    if declared_count is None:
        return "unassessed_no_token_count"
    return "admit_declared_count" if declared_count <= cap - used else "budget_exceeded"


def assess_budgets(
    span,
    *,
    byte_used,
    byte_cap,
    character_used,
    character_cap,
    token_used,
    token_cap,
    declared_token_count=None,
):
    """Independent budgets. Character is Unicode codepoints, not graphemes.

    A caller-declared token count is not measured or authenticated here. Require
    separate exact tokenizer/model accounting for any actual LLM token policy.
    """
    need(type(span) is MappedSpan, "invalid_mapped_span")
    # A dataclass is forgeable; callers must supply the return from map_span.
    # Basic shape consistency is helpful but is not repeat proof of the bytes.
    need(
        type(span.codepoint_range) is tuple
        and len(span.codepoint_range) == 2
        and type(span.utf8_byte_range) is tuple
        and len(span.utf8_byte_range) == 2,
        "invalid_mapped_span_range",
    )
    cstart, cend = map(u64, span.codepoint_range)
    bstart, bend = map(u64, span.utf8_byte_range)
    source_codepoints, source_bytes = map(u64, (span.source_codepoints, span.source_bytes))
    need(
        0 <= cstart < cend <= source_codepoints
        and 0 <= bstart < bend <= source_bytes
        and source_codepoints <= source_bytes <= 4 * source_codepoints
        and cend - cstart <= bend - bstart <= 4 * (cend - cstart),
        "invalid_mapped_span_geometry",
    )
    args = (source_bytes, bstart, bend, u64(byte_used), u64(byte_cap))
    byte_status = classify_shadow(*args)
    character_status = classify_shadow(source_codepoints, cstart, cend, character_used, character_cap)
    token_status = token_budget_status(token_used, token_cap, declared_token_count)
    return {
        "byte_kernel_args": args,
        "byte_shadow_status": byte_status,
        "codepoint_budget_status": character_status,
        "token_budget_status": token_status,
        "token_count_basis": "caller_declared_unverified"
        if declared_token_count is not None
        else "unassessed",
        "all_declared_budgets_admit": byte_status == character_status == 0
        and token_status == "admit_declared_count",
        "blood_executed": False,
        "authorization_verified": False,
        "publication_eligible": False,
    }
