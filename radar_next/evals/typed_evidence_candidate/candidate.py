"""Standalone typed literal evidence candidate. Not a semantic parser or model."""
from __future__ import annotations
import hashlib
import re
import unicodedata
from datetime import datetime
from decimal import Decimal, InvalidOperation

NAME=re.compile(r"[A-Za-z][A-Za-z0-9_.-]*")
# Explicit finite base-10 decimal only; no scientific notation, commas or implicit units.
NUMBER=re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?")
UNIT=re.compile(r"[A-Za-z%][A-Za-z0-9%./_-]*")
LINE=re.compile(r"([A-Za-z][A-Za-z0-9_.-]*): (-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?) ([A-Za-z%][A-Za-z0-9%./_-]*)(?:\n)?")
UTC=re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
SOURCE_CLASSES={"synthetic","author_report","official_release","independent_report"}
SHA256=re.compile(r"[0-9a-f]{64}")

def sha(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def time(value):
    if not isinstance(value,str) or not UTC.fullmatch(value):
        raise ValueError("bad_utc_timestamp")
    return datetime.fromisoformat(value[:-1]+"+00:00")

def numeric(value):
    if not isinstance(value,str) or not NUMBER.fullmatch(value):
        raise ValueError("bad_decimal")
    try:
        return Decimal(value)
    except InvalidOperation:
        raise ValueError("bad_decimal") from None

def identifier(value):
    return isinstance(value,str) and bool(value.strip())

def validate_request(request):
    if not identifier(request.get("item_id")) or not isinstance(request.get("field"),str) or not NAME.fullmatch(request["field"]):
        raise ValueError("bad_identity_or_field")
    if not isinstance(request.get("unit"),str) or not UNIT.fullmatch(request["unit"]):
        raise ValueError("bad_unit")
    if request.get("source_class") not in SOURCE_CLASSES:
        raise ValueError("bad_source_class")
    return time(request["as_of"])

def field_like(line, field):
    """Conservative duplicate detector, never used to accept a field.

    Normalize compatibility characters and remove Unicode whitespace and
    format characters in the name solely to identify suspicious candidates.
    The exact ASCII grammar still decides whether a candidate is admissible.
    This is not a universal Unicode confusable detector.
    """
    normalized=unicodedata.normalize("NFKC",line)
    name,sep,_=normalized.partition(":")
    if not sep:
        return False
    stripped="".join(ch for ch in name if not ch.isspace() and unicodedata.category(ch)!="Cf")
    return stripped==field

def resolve(request,documents):
    """Choose a unique admissible newest exact field. Metadata supplied, not authenticated.

    Revisions are a single declared series scoped by item_id + field; no
    cross-source inference. A newer incompatible source/field unit blocks
    fallback within that series. Future observations are ineligible.
    """
    def abstain(reason):
        return {"disposition":"abstain","reason":reason,"evidence":None}
    try:
        cutoff=validate_request(request)
        ids=[d.get("observation_id") for d in documents]
        if any(not identifier(i) for i in ids) or len(set(ids))!=len(ids):
            return abstain("duplicate_or_invalid_observation_id")
        eligible=[]
        for d in documents:
            if d.get("item_id")!=request["item_id"] or d.get("field")!=request["field"]:
                continue
            if time(d["observed_at"])>cutoff:
                continue
            if type(d.get("revision")) is not int or d["revision"]<1:
                return abstain("invalid_revision")
            eligible.append(d)
        if not eligible:
            return abstain("no_admissible_observation")
        # The declared series is local to this supplied input. An increasing
        # revision cannot have an earlier observation time within its source
        # class; same-time captures are allowed. Reject contradictions, not infer
        # an alternative chronology.
        for left in eligible:
            for right in eligible:
                if (left.get("source_class")==right.get("source_class") and
                    left["revision"]<right["revision"] and
                    time(left["observed_at"])>time(right["observed_at"])):
                    return abstain("revision_time_contradiction")
        latest=max(d["revision"] for d in eligible)
        newest=[d for d in eligible if d["revision"]==latest]
        if len(newest)!=1:
            return abstain("ambiguous_latest_revision")
        d=newest[0]
        if d.get("source_class")!=request["source_class"]:
            return abstain("incompatible_source_class")
        if d.get("unit")!=request["unit"]:
            return abstain("incompatible_declared_unit")
        body=d.get("body")
        body_hash=d.get("body_sha256")
        if not isinstance(body,str) or not isinstance(body_hash,str) or not SHA256.fullmatch(body_hash) or sha(body)!=body_hash:
            return abstain("body_hash_mismatch")
        # A literal field may occur once. The scoped field name must be exact,
        # and even a malformed duplicate line (e.g. missing space) blocks selection.
        # Text in other lines is not interpreted, and paraphrases are unsupported.
        spans=[]
        offset=0
        for line in body.splitlines(keepends=True):
            if field_like(line,request["field"]):
                spans.append((offset,offset+len(line),line))
            offset+=len(line)
        if not spans:
            return abstain("missing_field")
        if len(spans)!=1:
            return abstain("ambiguous_field")
        start,end,line=spans[0]
        match=LINE.fullmatch(line)
        if not match or match[1]!=request["field"]:
            return abstain("malformed_field_line")
        if match[3]!=request["unit"]:
            return abstain("incompatible_literal_unit")
        numeric(match[2])
        return {"disposition":"answer","reason":"unique_admissible_literal_field","evidence":{
            "observation_id":d["observation_id"],"item_id":d["item_id"],"field":request["field"],
            "value":match[2],"unit":match[3],"source_class":d["source_class"],"revision":latest,
            "observed_at":d["observed_at"],"as_of":request["as_of"],
            "body_sha256":body_hash,"start":start,"end":end,"span":line,"span_sha256":sha(line)}}
    except (AttributeError,KeyError,TypeError,ValueError,OverflowError) as e:
        return abstain("invalid_input:"+str(e))

def validate_proposal(request,documents,proposal):
    """Validate exact returned evidence tuple, not paraphrase or semantic claims.

    No recovery from altered proof. Use resolve separately if explicitly desired.
    """
    resolved=resolve(request,documents)
    if resolved["disposition"]!="answer":
        return resolved
    target=resolved["evidence"]
    # Exact equality, including decimal spelling, body/span hashes, offsets,
    # cutoff, and source metadata. Reject extras instead of accepting unstated claims.
    if not isinstance(proposal,dict) or set(proposal)!=set(target) or any(
            type(proposal[k]) is not type(target[k]) or proposal[k]!=target[k] for k in target):
        return {"disposition":"abstain","reason":"proposal_exact_evidence_mismatch","evidence":None}
    return resolved
