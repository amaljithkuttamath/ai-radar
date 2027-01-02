"""Offline, deliberately narrow decision-revision evidence receipt.

Evidence is a structured fixture field, not a semantic extraction or review.
No fetching, monitoring, medical inference, or automatic decisions.
"""
from __future__ import annotations
import hashlib
import json
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

FIELD = re.compile(r"([A-Za-z][A-Za-z0-9_.]*): ([^\n]+)\n?")
NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?")
TYPES = {"decimal", "boolean", "enum"}
OPS = {"eq", "ge", "le"}
SOURCE_CLASSES = {"author_report", "independent_report", "official_release", "synthetic"}
SHA = re.compile(r"[0-9a-f]{64}")


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def object_digest(obj) -> str:
    return digest(json.dumps(obj,sort_keys=True,separators=(",",":")))


def timestamp(value: str) -> datetime:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", value):
        raise ValueError("expected fixed UTC timestamp")
    return datetime.fromisoformat(value[:-1] + "+00:00")


def typed(value: str, kind: str):
    if not isinstance(value, str):
        raise ValueError("typed values must be explicit strings")
    if kind == "decimal" and NUMBER.fullmatch(value):
        try:
            return Decimal(value)
        except InvalidOperation:
            pass
    if kind == "boolean" and value in {"true", "false"}:
        return value == "true"
    if kind == "enum" and re.fullmatch(r"[A-Za-z0-9_-]+", value):
        return value
    raise ValueError("invalid typed value")


def validate_condition(c: dict) -> None:
    for name in ("criterion_id", "item_id", "field", "unit", "kind", "operator", "source_class", "threshold"):
        if not isinstance(c.get(name), str) or not c[name]:
            raise ValueError("missing criterion field " + name)
    if c["kind"] not in TYPES or c["operator"] not in OPS or c["source_class"] not in SOURCE_CLASSES:
        raise ValueError("unsupported criterion type/operator/source")
    if c["kind"] != "decimal" and c["operator"] != "eq":
        raise ValueError("non-numeric comparisons require eq")
    typed(c["threshold"], c["kind"])


def observation_value(o: dict, c: dict, cutoff: str):
    """Return canonical typed field only when exact bounded fixture evidence matches."""
    if not isinstance(o, dict):
        raise ValueError("observation must be object")
    for name in ("observation_id", "item_id", "observed_at", "source_class", "field", "unit", "kind",
                 "body", "body_sha256", "span_sha256"):
        if not isinstance(o.get(name), str) or not o[name]:
            raise ValueError("missing observation field " + name)
    if any(o[k] != c[k] for k in ("item_id", "source_class", "field", "unit", "kind")):
        raise ValueError("incompatible identity, source class, field, unit or kind")
    if timestamp(o["observed_at"]) > timestamp(cutoff):
        raise ValueError("outside snapshot cutoff")
    body = o["body"]
    start, end = o.get("start"), o.get("end")
    if type(start) is not int or type(end) is not int or not (0 <= start < end <= len(body)):
        raise ValueError("invalid span")
    if (start and body[start-1] != "\n") or (end < len(body) and body[end-1] != "\n"):
        raise ValueError("not a full field line")
    span = body[start:end]
    if not SHA.fullmatch(o["body_sha256"]) or digest(body) != o["body_sha256"]:
        raise ValueError("body hash mismatch")
    if not SHA.fullmatch(o["span_sha256"]) or digest(span) != o["span_sha256"]:
        raise ValueError("span hash mismatch")
    match = FIELD.fullmatch(span)
    if not match or match[1] != c["field"]:
        raise ValueError("unsupported field syntax or identity")
    # Reject ambiguous repeated fields even if only one is cited.
    if sum(line.startswith(c["field"] + ":") for line in body.splitlines()) != 1:
        raise ValueError("ambiguous duplicate field")
    raw = match[2]
    if c["unit"] != "none":
        suffix = " " + c["unit"]
        if not raw.endswith(suffix):
            raise ValueError("explicit source unit mismatch")
        raw = raw[:-len(suffix)]
    return typed(raw, c["kind"])


def compare(value, c):
    target = typed(c["threshold"], c["kind"])
    if c["operator"] == "eq":
        return value == target
    return value >= target if c["operator"] == "ge" else value <= target


def ref(o):
    return {k: o[k] for k in ("observation_id", "item_id", "observed_at", "source_class",
                             "body_sha256", "span_sha256", "start", "end")}


def display(value):
    return str(value).lower() if type(value) is bool else str(value)


def evaluate(decision: dict, before: dict, after: dict) -> dict:
    """Compare exact pinned evidence with later same-item captures.

    No mutation, no source lookups, and no automatic decision changes.
    """
    if decision.get("action") not in {"adopt", "test", "watch", "reject"}:
        raise ValueError("bad action")
    if not decision.get("decision_id") or not decision.get("question") or not decision.get("rationale"):
        raise ValueError("decision identity, question, rationale required")
    if timestamp(after["as_of"]) <= timestamp(before["as_of"]):
        raise ValueError("after cutoff must follow before")
    criteria = decision["criteria"]
    if not criteria or len({c["criterion_id"] for c in criteria}) != len(criteria):
        raise ValueError("empty or duplicate criteria")
    for snapshot in (before, after):
        ids = [o["observation_id"] for o in snapshot["observations"]]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate observation ids")
    # Observation IDs are immutable across snapshots. A repeated identical
    # observation is permitted (and is stale, not a new capture); any changed
    # content or metadata under an existing ID invalidates the comparison.
    before_by_id = {o["observation_id"]:o for o in before["observations"]}
    for o in after["observations"]:
        old = before_by_id.get(o["observation_id"])
        if old is not None and object_digest(old) != object_digest(o):
            raise ValueError("observation ID reused with different immutable content")
    rows = []
    for c in criteria:
        validate_condition(c)
        row = {"criterion_id": c["criterion_id"], "criterion": dict(c), "status": "unknown", "reason": "",
               "old_ref": None, "new_ref": None, "old_value": None, "new_value": None,
               "old_criterion_met": None, "new_criterion_met": None}
        try:
            old = next((o for o in before["observations"] if o["observation_id"] == c["pinned_observation_id"]), None)
            if old is None or ref(old) != c["pinned_ref"]:
                raise ValueError("pinned evidence absent or changed")
            old_value = observation_value(old, c, before["as_of"])
            row.update(old_ref=ref(old), old_value=display(old_value), old_criterion_met=compare(old_value,c))
            # No fallback to incompatible source/units, stale or future captures.
            candidates = [o for o in after["observations"]
                          if o.get("item_id") == c["item_id"] and o.get("field") == c["field"]
                          and o.get("source_class") == c["source_class"]
                          and timestamp(o["observed_at"]) > timestamp(before["as_of"])
                          and timestamp(o["observed_at"]) <= timestamp(after["as_of"])]
            if not candidates:
                raise ValueError("no new eligible field observation")
            latest = max(timestamp(o["observed_at"]) for o in candidates)
            newest = [o for o in candidates if timestamp(o["observed_at"]) == latest]
            values = [observation_value(o,c,after["as_of"]) for o in newest]
            if len(set(values)) != 1:
                raise ValueError("conflicting equally recent field observations")
            selected = sorted(newest,key=lambda o:o["observation_id"])[0]
            value = values[0]
            row.update(new_ref=ref(selected), new_value=display(value), new_criterion_met=compare(value,c))
            crossed = row["old_criterion_met"] != row["new_criterion_met"]
            row["status"] = "candidate_change" if crossed else "unchanged"
            row["reason"] = ("explicit threshold outcome changed" if crossed else
                             "threshold outcome unchanged; values may differ")
        except (ValueError, KeyError, TypeError) as error:
            row["reason"] = str(error)
        rows.append(row)
    status = "candidate_change" if any(r["status"] == "candidate_change" for r in rows) else (
        "unknown" if any(r["status"] == "unknown" for r in rows) else "unchanged")
    receipt = {"decision_id":decision["decision_id"], "original_action":decision["action"],
               "before_as_of":before["as_of"],"after_as_of":after["as_of"],
               "decision_sha256":object_digest(decision), "before_sha256":object_digest(before),
               "after_sha256":object_digest(after),
               "status":status,"criteria":rows,
               "decision_state":"awaiting_reader" if status=="candidate_change" else "not_revised",
               "scope":"offline_structured_field_comparison_not_semantic_verification",
               "human_revision":None}
    receipt["receipt_sha256"] = object_digest(receipt)
    return receipt


def human_record(receipt:dict, *, choice:str, actor:str, note:str, recorded_at:str, revised_action:str|None=None):
    """Explicit reader event, never automatic or authenticated identity."""
    if receipt.get("receipt_sha256") != object_digest({k:v for k,v in receipt.items() if k!="receipt_sha256"}):
        raise ValueError("invalid revision receipt digest")
    if choice not in {"keep","revise"} or not actor.strip() or not note.strip():
        raise ValueError("explicit keep/revise, reader and rationale required")
    if timestamp(recorded_at) < timestamp(receipt["after_as_of"]):
        raise ValueError("reader record predates evidence")
    if choice == "revise" and (revised_action not in {"adopt","test","watch","reject"} or
                                 revised_action == receipt["original_action"]):
        raise ValueError("revision requires a distinct explicit action")
    if choice=="keep" and revised_action is not None:
        raise ValueError("keep cannot set revised action")
    return {"receipt_sha256":receipt["receipt_sha256"],"choice":choice,
            "actor_label_unverified":actor,"note":note,"recorded_at":recorded_at,
            "resulting_action":revised_action if choice=="revise" else receipt["original_action"]}
