"""Provider-neutral, local-only event journal around existing author/review checks.

The local journal is an integrity/replay boundary, NOT an authentication or
publication boundary. No provider is contacted, no scheduler is started, and
no event permits publication. Caller must preserve and pin journal head and
immutable ledger externally; a writable DB is not a trust root.
"""
from dataclasses import dataclass, field
import json
from pathlib import Path
import sqlite3
import unicodedata

from radar_next.author_adapter import SYSTEM, verify_in_session_author_file, verify_request
from radar_next.ledger import canonical, sha
from radar_next.semantic_author_review import build_challenge, check_report

VERSION = 1
MAX_REPAIRS = 2
MAX_FAILURES_PER_PHASE = 2
MAX_EVENTS = 32
MAX_EVENT_BYTES = 1_000_000
TERMINAL = {"nonpublishable_candidate", "hold"}


def text(value, limit=200):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError("invalid identity or receipt")
    return value


def identity(value):
    """Conservative claimed-label comparison only; never identity authentication."""
    raw = text(value)
    normalized = unicodedata.normalize("NFKC", raw)
    # Do not silently drop invisible format/control/surrogate/private/unassigned
    # characters: rejecting ambiguous labels preserves the fail-closed gate.
    if any(unicodedata.category(c).startswith("C") for c in raw + normalized):
        raise ValueError("unsafe claimed identity characters")
    normalized = " ".join(normalized.split()).casefold()
    normalized = unicodedata.normalize("NFKC", normalized)
    if not normalized or len(normalized) > 200:
        raise ValueError("invalid normalized identity")
    return normalized


def keys(obj, expected):
    if not isinstance(obj, dict) or set(obj) != expected:
        raise ValueError("event payload schema mismatch")


def make_event(kind, parent, payload):
    body = {"version": VERSION, "kind": kind, "parent": parent, "payload": payload}
    raw = canonical(body)
    if len(raw) > MAX_EVENT_BYTES:
        raise ValueError("event exceeds byte budget")
    return {**body, "event_id": "event:" + sha(raw)}


@dataclass
class State:
    head: str | None = None
    phase: str = "await_snapshot"
    reason: str = ""
    request: dict | None = None
    protocol: bytes | None = None
    author: str | None = None
    proposals: int = 0
    failures: int = 0
    proposal_text: str | None = None
    validation: dict | None = None
    challenge: dict | None = None
    proposal_semantics: set = field(default_factory=set)
    used_challenges: set = field(default_factory=set)
    used_operations: set = field(default_factory=set)
    used_reviewer_requests: set = field(default_factory=set)
    receipts: list = field(default_factory=list)

    def summary(self):
        return {"version": VERSION, "head": self.head, "phase": self.phase, "reason": self.reason,
                "request_sha256": self.request["request_sha256"] if self.request else None,
                "snapshot_id": self.request["snapshot_id"] if self.request else None,
                "proposals": self.proposals, "repairs": max(0, self.proposals-1),
                "failures_in_phase": self.failures,
                "receipts": list(self.receipts), "publication_eligible": False,
                "author_identity_authenticated": False, "reviewer_identity_authenticated": False,
                "verified_semantic_support": "unassessed", "provider_calls": 0}


def apply(state, event, ledger):
    keys(event, {"version", "kind", "parent", "payload", "event_id"})
    kind, payload = event["kind"], event["payload"]
    if canonical(event) != canonical(make_event(kind, event["parent"], payload)):
        raise ValueError("event identity mismatch")
    if event["parent"] != state.head:
        raise ValueError("stale or wrong parent")
    if state.phase in TERMINAL:
        raise ValueError("terminal state has no further events")
    receipt = {"event_id": event["event_id"], "kind": kind}
    if kind == "snapshot":
        if state.phase != "await_snapshot":
            raise ValueError("snapshot must start journal")
        keys(payload, {"request", "author_protocol", "claimed_author"})
        verify_request(ledger, payload["request"])
        protocol = text(payload["author_protocol"], 20_000).encode()
        if protocol not in {SYSTEM.encode(), (SYSTEM+"\n").encode()}:
            raise ValueError("wrong author protocol")
        state.request = payload["request"]
        state.protocol = protocol
        state.author = identity(payload["claimed_author"])
        state.phase = "await_proposal"
        receipt.update(request_sha256=state.request["request_sha256"],
                       snapshot_id=state.request["snapshot_id"],
                       archive_sha256=state.request["archive_sha256"],
                       author_protocol_sha256=sha(protocol))
    elif kind == "proposal":
        if state.phase != "await_proposal" or state.proposals >= MAX_REPAIRS + 1:
            raise ValueError("proposal not authorized by state/repair limit")
        keys(payload, {"proposal_text", "challenge_id", "operation_id"})
        operation = text(payload["operation_id"])
        challenge_id = text(payload["challenge_id"])
        if operation in state.used_operations or challenge_id in state.used_challenges:
            raise ValueError("contradictory operation or challenge identity")
        proposal = text(payload["proposal_text"], 60_000)
        valid = verify_in_session_author_file(ledger, state.request, proposal, protocol_bytes=state.protocol)
        semantic_id = sha(canonical(valid["proposal"]))
        if semantic_id in state.proposal_semantics:
            raise ValueError("same proposal content is not a repair")
        state.proposal_semantics.add(semantic_id)
        state.used_operations.add(operation)
        state.used_challenges.add(challenge_id)
        state.proposals += 1
        state.failures = 0
        state.validation, state.proposal_text = valid, proposal
        receipt.update(response_sha256=valid["response_sha256"],
                       validation_sha256=valid["validation_sha256"], proposal_semantic_sha256=semantic_id)
        if valid["proposal"]["status"] == "abstain":
            state.phase, state.reason = "hold", "author_abstained"
        else:
            state.challenge = build_challenge(ledger, state.request, proposal, valid,
                                              challenge_id=challenge_id, protocol_bytes=state.protocol)
            receipt["challenge_sha256"] = state.challenge["challenge_sha256"]
            state.phase = "await_review"
    elif kind == "review":
        if state.phase != "await_review":
            raise ValueError("review not authorized by state")
        keys(payload, {"report_text", "operation_id"})
        operation = text(payload["operation_id"])
        if operation in state.used_operations:
            raise ValueError("contradictory operation identity")
        report_text = text(payload["report_text"], 200_000)
        checked = check_report(ledger, state.request, state.proposal_text, state.validation, state.challenge,
                               report_text, challenge_id=state.challenge["challenge_id"],
                               protocol_bytes=state.protocol)
        report = json.loads(report_text)  # earlier check rejects duplicate keys and verifies binding
        reviewer = identity(report["claimed_reviewer"])
        reviewer_request = text(report["claimed_request_id"])
        if reviewer == state.author:
            raise ValueError("claimed reviewer contradicts separate author identity")
        if reviewer_request in state.used_reviewer_requests:
            raise ValueError("contradictory reviewer request identity")
        state.used_operations.add(operation)
        state.used_reviewer_requests.add(reviewer_request)
        state.failures = 0
        blockers = checked["reported_blockers"]
        receipt.update(report_sha256=checked["report_sha256"], check_sha256=checked["check_sha256"],
                       challenge_sha256=checked["challenge_sha256"], reported_blocker_count=len(blockers),
                       unknown_author_slots=len(checked["unknown_author_slots"]))
        if not blockers:
            state.phase, state.reason = "nonpublishable_candidate", "structural_review_has_no_reported_blockers"
        elif state.proposals >= MAX_REPAIRS + 1:
            state.phase, state.reason = "hold", "repair_budget_exhausted"
        else:
            state.phase = "await_proposal"
    elif kind == "attempt_failed":
        if state.phase not in {"await_proposal", "await_review"}:
            raise ValueError("failure not authorized by state")
        keys(payload, {"stage", "operation_id", "failure_kind"})
        operation = text(payload["operation_id"])
        if payload["stage"] != state.phase or operation in state.used_operations:
            raise ValueError("wrong stage or contradictory failed operation")
        if payload["failure_kind"] not in {"external_error", "invalid_artifact", "timeout", "interrupted"}:
            raise ValueError("unknown failure kind")
        state.used_operations.add(operation)
        state.failures += 1
        receipt.update(failure_kind=payload["failure_kind"], failed_stage=payload["stage"])
        if state.failures >= MAX_FAILURES_PER_PHASE:
            state.phase, state.reason = "hold", "failure_budget_exhausted"
    elif kind == "hold":
        if state.phase == "await_snapshot":
            raise ValueError("no snapshot")
        keys(payload, {"reason"})
        if payload["reason"] not in {"operator_hold", "insufficient_evidence", "identity_unverified"}:
            raise ValueError("unknown hold reason")
        state.phase, state.reason = "hold", payload["reason"]
    else:
        raise ValueError("unsupported event")
    state.head = event["event_id"]
    state.receipts.append(receipt)
    return state


class Journal:
    """Single-run SQLite event log, atomic append, whole-chain replay on every append.

    Replay requires original immutable ledger, not a mutable cached projection.
    External attempt execution is deliberately absent; no exactly-once external
    call claims are made. A committed identical event is an idempotent retry.
    """

    def __init__(self, path: str | Path, ledger):
        self.ledger = ledger
        self.conn = sqlite3.connect(str(path), isolation_level=None)
        self.conn.execute("PRAGMA synchronous=FULL")
        self.conn.execute("CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, event_id TEXT UNIQUE NOT NULL, raw BLOB NOT NULL)")

    def close(self):
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def _replay(self):
        rows = self.conn.execute("SELECT seq,event_id,raw FROM events ORDER BY seq LIMIT ?", (MAX_EVENTS+1,)).fetchall()
        if len(rows) > MAX_EVENTS:
            raise ValueError("journal exceeds event budget")
        state = State()
        for expected, (seq, eid, raw) in enumerate(rows, 1):
            if seq != expected or not isinstance(raw, bytes) or len(raw) > MAX_EVENT_BYTES:
                raise ValueError("corrupt or oversized journal row")
            event = json.loads(raw)
            if canonical(event) != raw or event["event_id"] != eid:
                raise ValueError("journal byte identity mismatch")
            apply(state, event, self.ledger)
        return state

    def state(self, *, expected_head=None):
        state = self._replay()
        if expected_head is not None and expected_head != state.head:
            raise ValueError("head differs from externally pinned receipt")
        return state.summary()

    def append(self, event):
        raw = canonical(event)
        if len(raw) > MAX_EVENT_BYTES:
            raise ValueError("event exceeds byte budget")
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            state = self._replay()
            existing = self.conn.execute("SELECT raw FROM events WHERE event_id=?", (event["event_id"],)).fetchone()
            if existing:
                if existing[0] != raw:
                    raise ValueError("contradictory event ID")
                self.conn.commit()
                return state.summary()
            if len(state.receipts) >= MAX_EVENTS:
                raise ValueError("event cap")
            apply(state, event, self.ledger)
            self.conn.execute("INSERT INTO events(seq,event_id,raw) VALUES(?,?,?)",
                              (len(state.receipts),event["event_id"],raw))
            self.conn.commit()
            return state.summary()
        except BaseException:
            self.conn.rollback()
            raise
