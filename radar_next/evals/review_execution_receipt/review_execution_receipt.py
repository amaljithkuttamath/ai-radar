"""Offline, metadata-only review execution receipt v1. No live/auth/publication path."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256

MAX_BYTES = 2_000_000
HEX = re.compile(r"[a-f0-9]{64}")
LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/~-]{0,159}")
NONCE = re.compile(r"[a-f0-9]{32}")
UTC = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|\+00:00)")
POLICY = b"review_execution_receipt_v1: offline only; no trusted external verifier; no authenticated or semantic approval"
POLICY_SHA256 = sha256(POLICY).hexdigest()
ARTIFACTS = (
    "subject",
    "source_manifest",
    "challenge",
    "protocol",
    "request",
    "response",
)
ARTIFACT_KEYS = {name + "_sha256" for name in ARTIFACTS}
BINDING_KEYS = ARTIFACT_KEYS | {
    "operation_id",
    "nonce",
    "role",
    "parent_sha256",
    "requested_route",
    "requested_model",
    "family_map_sha256",
    "provider_metadata_sha256",
    "verifier_policy_sha256",
}
RECEIPT_KEYS = BINDING_KEYS | {
    "schema_version",
    "identity_basis",
    "claimed_principal",
    "started_at",
    "completed_at",
    "clock_basis",
    "reported_model",
    "reported_request_id",
    "reported_route",
    "attestation_issuer",
    "attestation_evidence_sha256",
}
METADATA_KEYS = {
    "schema_version",
    "reported_route",
    "reported_model",
    "reported_request_id",
    "observed_at",
}
BASES = {"synthetic_fixture", "caller_declared", "transport_observed"}


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(data):
    require(type(data) is bytes and len(data) <= MAX_BYTES, "invalid bounded byte artifact")
    return sha256(data).hexdigest()


def canonical(value):
    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode()


def valid(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def digest_value(value):
    return valid(HEX, value) and value != "0" * 64


def label(value):
    # Opaque local tags; URI/query/prose syntax disallowed. Caller must not encode secrets.
    return valid(LABEL, value) and "://" not in value


def stamp(value):
    require(valid(UTC, value), "invalid declared UTC timestamp")
    return datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)


def strict_json(data):
    sha(data)

    def pairs(rows):
        result = {}
        for key, value in rows:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result

    def invalid(_):
        raise ValueError("nonfinite JSON constant")

    try:
        return json.loads(data, object_pairs_hook=pairs, parse_constant=invalid)
    except (UnicodeError, RecursionError, TypeError, ValueError) as exc:
        raise ValueError("invalid strict JSON metadata") from exc


@dataclass(frozen=True)
class Pins:
    receipt_sha256: str
    binding: dict
    not_before: str
    as_of: str


@dataclass(frozen=True)
class Submission:
    receipt: bytes
    pins: Pins
    artifacts: dict
    provider_metadata: bytes | None = None


def _family_map(raw):
    value = strict_json(raw)
    require(
        type(value) is dict
        and set(value) == {"schema_version", "models"}
        and type(value["schema_version"]) is int
        and value["schema_version"] == 1
        and type(value["models"]) is dict
        and 0 < len(value["models"]) <= 1000,
        "invalid pinned model-family map",
    )
    require(
        all(label(k) and label(v) for k, v in value["models"].items()),
        "invalid model-family identifiers",
    )
    return value["models"]


def _check(submission, family_map):
    require(
        type(submission) is Submission and type(submission.pins) is Pins,
        "explicit local submission pins required",
    )
    pins = submission.pins
    require(
        digest_value(pins.receipt_sha256) and sha(submission.receipt) == pins.receipt_sha256,
        "receipt exact-byte pin mismatch",
    )
    receipt = strict_json(submission.receipt)
    require(
        type(receipt) is dict
        and set(receipt) == RECEIPT_KEYS
        and type(receipt["schema_version"]) is int
        and receipt["schema_version"] == 1,
        "unexpected receipt schema",
    )
    require(
        type(pins.binding) is dict and set(pins.binding) == BINDING_KEYS,
        "missing independently supplied expected binding",
    )
    require(
        canonical({k: receipt[k] for k in BINDING_KEYS}) == canonical(pins.binding),
        "declared receipt differs from caller-pinned binding",
    )
    require(
        isinstance(receipt["role"], str)
        and receipt["role"] in {"author", "reviewer"}
        and label(receipt["operation_id"])
        and valid(NONCE, receipt["nonce"])
        and receipt["nonce"] != "0" * 32
        and digest_value(receipt["parent_sha256"])
        and label(receipt["requested_route"])
        and label(receipt["requested_model"])
        and label(receipt["claimed_principal"]),
        "invalid role, operation, nonce or claimed identity",
    )
    require(
        receipt["verifier_policy_sha256"] == POLICY_SHA256,
        "wrong offline verifier policy",
    )
    require(
        isinstance(receipt["identity_basis"], str)
        and receipt["identity_basis"] in BASES
        and receipt["attestation_issuer"] is None
        and receipt["attestation_evidence_sha256"] is None,
        "external attestation unavailable under this offline policy",
    )
    require(
        receipt["clock_basis"] == "caller_declared_utc",
        "independent service clock verification unavailable",
    )
    start, finish = stamp(receipt["started_at"]), stamp(receipt["completed_at"])
    require(
        stamp(pins.not_before) <= start <= finish <= stamp(pins.as_of),
        "declared chronology invalid",
    )
    require(
        type(submission.artifacts) is dict and set(submission.artifacts) == set(ARTIFACTS),
        "missing exact artifact byte inputs",
    )
    for name in ARTIFACTS:
        pin = receipt[name + "_sha256"]
        require(
            digest_value(pin) and sha(submission.artifacts[name]) == pin,
            "artifact byte pin mismatch: " + name,
        )

    require(
        sha(family_map) == receipt["family_map_sha256"] and digest_value(receipt["family_map_sha256"]),
        "family-map exact-byte pin mismatch",
    )
    mapping = _family_map(family_map)
    meta_pin = receipt["provider_metadata_sha256"]
    if submission.provider_metadata is None:
        require(
            meta_pin is None
            and all(receipt[k] is None for k in ("reported_model", "reported_request_id", "reported_route"))
            and receipt["identity_basis"] != "transport_observed",
            "missing declared transport metadata bytes",
        )
    else:
        require(
            digest_value(meta_pin) and sha(submission.provider_metadata) == meta_pin,
            "provider metadata exact-byte pin mismatch",
        )
        meta = strict_json(submission.provider_metadata)
        require(
            type(meta) is dict
            and set(meta) == METADATA_KEYS
            and type(meta["schema_version"]) is int
            and meta["schema_version"] == 1,
            "unexpected provider metadata projection",
        )
        for key in ("reported_model", "reported_request_id", "reported_route"):
            require(
                (meta[key] is None or label(meta[key])) and meta[key] == receipt[key],
                "reported field differs from pinned metadata",
            )
        require(
            finish <= stamp(meta["observed_at"]) <= stamp(pins.as_of),
            "declared metadata chronology invalid",
        )

    return receipt, mapping


def _summary(receipt, mapping, pin):
    requested = mapping.get(receipt["requested_model"])
    reported = mapping.get(receipt["reported_model"]) if receipt["reported_model"] else None
    return {
        "receipt_sha256": pin,
        "role": receipt["role"],
        "operation_id": receipt["operation_id"],
        "declared_identity_basis": receipt["identity_basis"],
        "exact_caller_pin_and_input_bytes_match": True,
        "requested_family_from_pinned_local_mapping": requested,
        "reported_family_from_pinned_local_mapping": reported,
        "reported_model_matches_requested": (
            receipt["reported_model"] == receipt["requested_model"]
            if receipt["reported_model"] is not None
            else None
        ),
        "reported_route_matches_requested": (
            receipt["reported_route"] == receipt["requested_route"]
            if receipt["reported_route"] is not None
            else None
        ),
        "provider_metadata_authenticated": False,
        "reviewer_identity_authenticated": False,
        "author_identity_authenticated": False,
        "independent_clock_verified": False,
        "context_isolation_verified": False,
        "semantic_support": "unassessed",
        "external_attestation": "unavailable_no_trusted_verifier",
        "publication_eligible": False,
    }


def verify_receipt(submission, family_map):
    receipt, mapping = _check(submission, family_map)
    return _summary(receipt, mapping, submission.pins.receipt_sha256)


class LocalReplayGuard:
    """Guard-instance-local duplicate barrier; not shared, durable or external custody."""

    def __init__(self):
        self._nonces = set()
        self._operations = set()

    def verify_pair(self, author, reviewer, family_map):
        a, mapping = _check(author, family_map)
        r, _ = _check(reviewer, family_map)
        require(
            a["role"] == "author" and r["role"] == "reviewer",
            "wrong receipt role order",
        )
        require(
            r["parent_sha256"] == author.pins.receipt_sha256
            and r["subject_sha256"] == a["response_sha256"]
            and r["source_manifest_sha256"] == a["source_manifest_sha256"],
            "reviewer does not bind exact author receipt/output/source",
        )
        require(
            stamp(a["completed_at"]) <= stamp(r["started_at"]),
            "review predates author completion",
        )
        nonces = {a["nonce"], r["nonce"]}
        operations = {a["operation_id"], r["operation_id"]}
        require(
            len(nonces) == len(operations) == 2
            and not nonces & self._nonces
            and not operations & self._operations,
            "duplicate or replayed nonce/operation",
        )
        self._nonces |= nonces
        self._operations |= operations
        a_summary = _summary(a, mapping, author.pins.receipt_sha256)
        r_summary = _summary(r, mapping, reviewer.pins.receipt_sha256)
        af, rf = (
            a_summary["reported_family_from_pinned_local_mapping"],
            r_summary["reported_family_from_pinned_local_mapping"],
        )
        relation = "unassessed_missing_or_unknown_reported_family"
        if af is not None and rf is not None:
            relation = "same_family_reported_only" if af == rf else "different_families_reported_only"
        reasons = [
            "no trusted independent identity attestation verifier",
            "declared timestamp and context isolation unverified",
        ]
        if a["claimed_principal"] == r["claimed_principal"]:
            reasons.append("same claimed actor")
        if relation != "different_families_reported_only":
            reasons.append("distinct reported model family not established")
        if any(
            x["reported_model_matches_requested"] is not True
            or x["reported_route_matches_requested"] is not True
            for x in (a_summary, r_summary)
        ):
            reasons.append("requested/reported model or route not bound by declared metadata")
        return {
            "schema_version": 1,
            "mode": "offline_structural_receipt_pair",
            "author": a_summary,
            "reviewer": r_summary,
            "reported_family_relation": relation,
            "distinct_claimed_principals": a["claimed_principal"] != r["claimed_principal"],
            "local_pair_binding_checked": True,
            "replay_scope": "guard_instance_local_only",
            "status": "hold_unverified",
            "reasons": reasons,
            "author_identity_authenticated": False,
            "reviewer_identity_authenticated": False,
            "semantic_support": "unassessed",
            "owner_approval_verified": False,
            "publication_eligible": False,
        }
