"""Conservative local structural gate for a source-backed memory projection.

Not a semantic decision, authorization, retrieval or production control.
"""

import hashlib
import json
import math
import re
from datetime import datetime, timezone

REQUIRED_GATE_FIELDS = frozenset(
    {
        "record_id",
        "artifact",
        "environment",
        "field",
        "value",
        "revision",
        "observed_at",
        "source_class",
    }
)

# Deliberately bounded local prototype. Limits are policy, not benchmark results.
MAX_DEPTH = 32
MAX_NODES = 20_000
MAX_RECORDS = 256
MAX_RECORD_UTF8_BYTES = 65_536
MAX_INVENTORY_UTF8_BYTES = 1_048_576
MAX_INTEGER_BITS = 256


def exact_json(value):
    """Iterative, bounded preflight; never call methods on arbitrary input objects."""
    stack = [(value, 0, False)]
    active = set()
    nodes = text_bytes = 0
    while stack:
        v, depth, leaving = stack.pop()
        if leaving:
            active.remove(id(v))
            continue
        nodes += 1
        if nodes > MAX_NODES or depth > MAX_DEPTH:
            return False
        t = type(v)
        if v is None or t is bool:
            continue
        if t is int:
            if v.bit_length() > MAX_INTEGER_BITS:
                return False
            continue
        if t is float:
            if not math.isfinite(v):
                return False
            continue
        if t is str:
            if len(v) > MAX_RECORD_UTF8_BYTES:
                return False
            try:
                n = len(v.encode("utf-8", errors="strict"))
            except UnicodeError:
                return False
            text_bytes += n
            if n > MAX_RECORD_UTF8_BYTES or text_bytes > MAX_INVENTORY_UTF8_BYTES:
                return False
            continue
        if t is not list and t is not dict:
            return False
        ident = id(v)
        if ident in active:
            return False
        active.add(ident)
        # Bound child enumeration and stack growth before walking the container.
        if len(v) * (2 if t is dict else 1) + nodes + len(stack) > MAX_NODES:
            return False
        stack.append((v, depth, True))
        if t is list:
            stack.extend((child, depth + 1, False) for child in v)
        else:
            for key, child in v.items():
                if type(key) is not str:
                    return False
                stack.append((key, depth + 1, False))
                stack.append((child, depth + 1, False))
    return True


def canonical(value):
    if not exact_json(value):
        raise TypeError("Not bounded exact JSON primitives")
    raw = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8", errors="strict")
    if len(raw) > MAX_INVENTORY_UTF8_BYTES:
        raise ValueError("Canonical inventory too large")
    return raw


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def result(status, violations=(), counts=None):
    return {
        "status": status,
        "structural_match": status == "exact_local_structure",
        "decision": "not_assessed",
        "eligible_for_automatic_action": False,
        "requires_reader_scope_review": True,
        "violations": list(violations),
        "counts": counts or {},
    }


def utc(value):
    if type(value) is not str or len(value) > 64:
        return None
    try:
        t = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return t if t.tzinfo is not None and t.utcoffset() == timezone.utc.utcoffset(None) else None
    except ValueError:
        return None


def known_synthetic_shape(r):
    if not REQUIRED_GATE_FIELDS <= set(r):
        return False
    if any(
        type(r[k]) is not str or not r[k].strip()
        for k in (
            "record_id",
            "artifact",
            "environment",
            "source_class",
            "field",
            "observed_at",
        )
    ):
        return False
    if type(r["revision"]) is not int or r["revision"] < 0:
        return False
    if r["source_class"] not in ("authoritative", "informal_report"):
        return False
    if r["field"] in ("approval", "safety"):
        if type(r["value"]) is not str or r["value"] not in ("yes", "no"):
            return False
    elif r["field"] == "score":
        if type(r["value"]) not in (int, float) or (
            type(r["value"]) is float and not math.isfinite(r["value"])
        ):
            return False
    else:
        return False
    return utc(r["observed_at"]) is not None and ("note" not in r or type(r["note"]) is str)


def validate(
    source_records,
    candidate_records,
    *,
    source_cutoff,
    candidate_cutoff,
    expected_source_inventory_sha256=None,
    expected_source_cutoff=None,
):
    """Source/candidate expected ordered list of {'record','record_sha256'}.

    The candidate wrapper's hash is its exact record hash. Caller MUST supply a
    previously independently pinned ordered source-wrapper inventory digest and
    cutoff, not generated from this submitted source/candidate. The guard checks
    this local pin; it does not establish caller trust or external authenticity.
    The guard refuses a non-identical record set or any removed/changed fields.
    Exact match only establishes local representation equality, not source truth.
    """
    if type(source_records) is not list or not source_records:
        return result("unknown", ["source_unavailable_or_empty"])
    if len(source_records) > MAX_RECORDS:
        return result("unknown", ["source_record_limit_exceeded"])
    if (
        type(expected_source_inventory_sha256) is not str
        or len(expected_source_inventory_sha256) != 64
        or re.fullmatch(r"[0-9a-f]{64}", expected_source_inventory_sha256) is None
    ):
        return result("unknown", ["independent_source_inventory_pin_unavailable_or_invalid"])
    if utc(expected_source_cutoff) is None:
        return result("unknown", ["independent_source_cutoff_pin_unavailable_or_invalid"])
    if utc(source_cutoff) is None or source_cutoff != expected_source_cutoff:
        return result("unknown", ["source_cutoff_not_independently_pinned_cutoff"])
    try:
        if digest(source_records) != expected_source_inventory_sha256:
            return result("unknown", ["source_inventory_digest_mismatch"])
    except (UnicodeError, ValueError, TypeError):
        return result("unknown", ["source_inventory_not_canonical"])
    # Independently validate source schema, integrity, IDs, all source fields.
    source_ids = []
    source_index = {}
    for w in source_records:
        if type(w) is not dict or set(w) != {"record", "record_sha256"} or type(w["record"]) is not dict:
            return result("unknown", ["source_wrapper_malformed"])
        r = w["record"]
        id = r.get("record_id")
        if type(id) is not str or not id or id in source_index:
            return result("unknown", ["source_record_id_missing_or_duplicate"])
        if not known_synthetic_shape(r):
            return result("unknown", ["source_gate_schema_unknown_or_invalid"])
        try:
            if len(canonical(r)) > MAX_RECORD_UTF8_BYTES:
                return result("unknown", ["source_record_byte_limit_exceeded"])
            if digest(r) != w["record_sha256"]:
                return result("unknown", ["source_record_hash_mismatch"])
        except (UnicodeError, ValueError, TypeError):
            return result("unknown", ["source_record_not_canonical"])
        source_ids.append(id)
        source_index[id] = r
    # Source uncertainty takes precedence over candidate failure. Never grade
    # a candidate against a pinned but structurally invalid source inventory.
    if utc(candidate_cutoff) is None or candidate_cutoff != source_cutoff:
        return result("invalid", ["candidate_cutoff_not_exact_source_cutoff"])
    if type(candidate_records) is not list:
        return result("invalid", ["candidate_records_not_list"])
    if len(candidate_records) > MAX_RECORDS:
        return result("invalid", ["candidate_record_limit_exceeded"])
    try:
        canonical(candidate_records)
    except (UnicodeError, ValueError, TypeError):
        return result("invalid", ["candidate_inventory_not_bounded_exact_json"])
    violations = []
    candidate_ids = []
    candidate_index = {}
    omitted_note = changed_note = omitted_field = changed_field = 0
    for w in candidate_records:
        if type(w) is not dict or set(w) != {"record", "record_sha256"} or type(w["record"]) is not dict:
            violations.append("candidate_wrapper_malformed")
            continue
        r = w["record"]
        id = r.get("record_id")
        if type(id) is not str or not id:
            violations.append("candidate_record_id_missing")
            continue
        candidate_ids.append(id)
        if id in candidate_index:
            violations.append("candidate_record_id_duplicate")
            continue
        candidate_index[id] = r
        if id not in source_index:
            violations.append("candidate_record_id_unseen")
            continue
        if len(canonical(r)) > MAX_RECORD_UTF8_BYTES:
            violations.append("candidate_record_byte_limit_exceeded")
            continue
        s = source_index[id]
        gone = set(s) - set(r)
        extra = set(r) - set(s)
        if "note" in gone:
            omitted_note += 1
            violations.append("source_note_omitted")
        if gone - {"note"}:
            omitted_field += 1
            violations.append("source_field_omitted")
        if extra:
            violations.append("candidate_field_unseen")
        if "note" in s and "note" in r:
            try:
                eq = type(r["note"]) is str and r["note"].encode("utf-8", errors="strict") == s[
                    "note"
                ].encode("utf-8", errors="strict")
            except UnicodeError:
                eq = False
            if not eq:
                changed_note += 1
                violations.append("source_note_bytes_changed")
        try:
            if any(canonical(s[k]) != canonical(r[k]) for k in ((set(s) & set(r)) - {"note"})):
                changed_field += 1
                violations.append("source_field_changed")
            if digest(r) != w["record_sha256"]:
                violations.append("candidate_record_hash_mismatch")
            if canonical(r) != canonical(s):
                violations.append("candidate_record_not_exact_source")
        except (UnicodeError, ValueError, TypeError):
            violations.append("candidate_record_not_canonical")
    missing = set(source_ids) - set(candidate_ids)
    if missing:
        violations.append("source_record_id_omitted")
    if candidate_ids != source_ids:
        violations.append("candidate_record_order_or_identity_changed")
    counts = {
        "source_records": len(source_ids),
        "candidate_records": len(candidate_records),
        "source_records_omitted": len(missing),
        "notes_omitted": omitted_note,
        "notes_changed": changed_note,
        "records_with_other_fields_omitted": omitted_field,
        "records_with_other_fields_changed": changed_field,
    }
    return result(
        "invalid" if violations else "exact_local_structure",
        sorted(set(violations)),
        counts,
    )
