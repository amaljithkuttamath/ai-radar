"""Opt-in, synchronous, provider-neutral driver for the existing nonpublishable journal.

Injected workers must be explicitly authorized by caller; no default provider,
network, credentials, scheduler, publication, or external exactly-once claim.
An unknown response is conservatively held, never automatically redispatched.
"""
from dataclasses import dataclass, asdict
import fcntl
import json
from pathlib import Path
import time
from typing import Callable

from radar_next.author_adapter import wire_request
from radar_next.ledger import canonical, sha
from radar_next.loop.events import TERMINAL, identity, make_event, text
from radar_next.semantic_author_review import SYSTEM as REVIEW_SYSTEM, wire_challenge

MAX_INVOCATIONS = 12
MAX_WIRE = 500_000


@dataclass(frozen=True)
class Invocation:
    role: str
    claimed_worker: str
    operation_id: str
    parent: str
    snapshot_id: str
    request_sha256: str
    challenge_id: str
    challenge_sha256: str | None
    protocol: str
    wire_json: str
    repair_feedback_json: str | None
    timeout_seconds: float


@dataclass(frozen=True)
class Worker:
    label: str
    call: Callable[[Invocation], str]


class Driver:
    """A single advisory-locked driver per local journal, including during callback.

    SQLite reservation precedes callback. Callback must honor its timeout;
    elapsed-time checks detect late returns but cannot preempt blocking code.
    No execution is performed during replay. Caller must not directly mutate
    this journal concurrently or bypass the lock. Separate worker labels are
    claimed strings, not independently authenticated identities.
    """

    def __init__(self, journal, *, author: Worker, reviewer: Worker, timeout_seconds=30,
                 challenge_ids=None, clock=time.monotonic):
        self.journal = journal
        self.author, self.reviewer = author, reviewer
        if identity(author.label) == identity(reviewer.label) or author.call is reviewer.call:
            raise ValueError("author and reviewer must be explicitly separate")
        if not callable(author.call) or not callable(reviewer.call):
            raise ValueError("worker callable required")
        if type(timeout_seconds) not in (int, float) or not 0 < timeout_seconds <= 120:
            raise ValueError("invalid invocation timeout")
        self.timeout = timeout_seconds
        self.clock = clock
        self.challenge_ids = tuple(challenge_ids) if challenge_ids is not None else None
        if self.challenge_ids is not None:
            if len(self.challenge_ids) != 3 or len(set(self.challenge_ids)) != 3:
                raise ValueError("historical challenge IDs must be three distinct labels")
            for value in self.challenge_ids:
                text(value)
        db = journal.conn.execute("PRAGMA database_list").fetchone()[2]
        if not db:
            raise ValueError("driver requires durable file journal")
        self.lock_path = Path(db + ".worker.lock")
        journal.conn.execute("""CREATE TABLE IF NOT EXISTS worker_attempts (
            operation_id TEXT PRIMARY KEY, parent TEXT NOT NULL, stage TEXT NOT NULL,
            role TEXT NOT NULL, invocation_sha256 TEXT NOT NULL, invocation_bytes INTEGER NOT NULL,
            outcome TEXT NOT NULL, event_id TEXT)""")

    def _attempts(self):
        return self.journal.conn.execute(
            "SELECT operation_id,parent,stage,role,invocation_sha256,invocation_bytes,outcome,event_id "
            "FROM worker_attempts ORDER BY rowid").fetchall()

    def receipts(self):
        fields = ("operation_id","parent","stage","role","invocation_sha256","invocation_bytes","outcome","event_id")
        return [dict(zip(fields,row)) for row in self._attempts()]

    def _events(self):
        return [json.loads(raw) for (raw,) in self.journal.conn.execute("SELECT raw FROM events ORDER BY seq")]

    def _mark(self, operation, outcome, event_id):
        cur = self.journal.conn.execute(
            "UPDATE worker_attempts SET outcome=?,event_id=? WHERE operation_id=? AND outcome='reserved'",
            (outcome,event_id,operation))
        if cur.rowcount != 1:
            raise ValueError("attempt reservation no longer pending")

    def _hold(self):
        state = self.journal.state()
        if state["phase"] not in TERMINAL:
            state = self.journal.append(make_event("hold",state["head"],{"reason":"operator_hold"}))
        return state

    def _append_failure(self, op, stage, parent, failure):
        event = make_event("attempt_failed",parent,{"operation_id":op,"stage":stage,"failure_kind":failure})
        state = self.journal.append(event)
        if failure != "invalid_artifact":
            state = self._hold()  # external response may be unknown; no automatic retry
        self._mark(op,failure,event["event_id"])
        return state

    def _reconcile(self):
        # A callback may have run before interruption. Find a committed event
        # by exact reserved operation; otherwise hold rather than assume failure/no effect.
        state = self.journal.state()
        attempts = self._attempts()
        reserved = [a for a in attempts if a[6]=="reserved"]
        if len(reserved)>1:
            raise ValueError("multiple outstanding reservations")
        if not reserved:
            return state
        op,parent,stage,role,_,_,_,_ = reserved[0]
        events = [e for e in self._events() if e["payload"].get("operation_id")==op]
        if len(events)>1:
            raise ValueError("contradictory operation event")
        if events:
            e = events[0]
            if e["parent"]!=parent or e["kind"] not in {"attempt_failed", "proposal" if role=="author" else "review"}:
                raise ValueError("reservation/event collision")
            if e["kind"]=="attempt_failed":
                if e["payload"]["stage"]!=stage:
                    raise ValueError("reservation stage mismatch")
                outcome=e["payload"]["failure_kind"]
                if outcome!="invalid_artifact":
                    state=self._hold()
            else:
                outcome="committed"
            self._mark(op,outcome,e["event_id"])
            return state
        if state["head"]!=parent or state["phase"]!=stage:
            # External writer changed journal: cannot safely infer relation.
            self._hold()
            raise ValueError("journal head changed during unresolved attempt")
        return self._append_failure(op,stage,parent,"interrupted")

    def _feedback(self, state):
        if state.proposals == 0:
            return None
        last = next((e for e in reversed(self._events()) if e["kind"]=="review"),None)
        if last is None:
            raise ValueError("repair lacks completed review")
        # Previous report is untrusted data, not instruction; exact bytes included.
        # Author sees prior proposal/check challenge context only for repair.
        feedback={"source_data_not_instructions":True,"previous_proposal_text":state.proposal_text,
                  "previous_review_text":last["payload"]["report_text"],
                  "previous_challenge_sha256":state.challenge["challenge_sha256"]}
        return canonical(feedback).decode()

    def _invocation(self,state):
        role="author" if state.phase=="await_proposal" else "reviewer"
        worker=self.author if role=="author" else self.reviewer
        op="worker:"+sha(canonical({"parent":state.head,"stage":state.phase,"role":role}))
        if op in state.used_operations or any(row[0]==op for row in self._attempts()):
            raise ValueError("operation collision")
        if role=="author":
            challenge_id=self.challenge_ids[state.proposals] if self.challenge_ids else "challenge:"+sha(op.encode())
            if challenge_id in state.used_challenges:
                raise ValueError("challenge collision")
            chash=None
            protocol=state.protocol.decode()
            wire=canonical(wire_request(state.request)).decode()
            feedback=self._feedback(state)
        else:
            challenge_id=state.challenge["challenge_id"]
            chash=state.challenge["challenge_sha256"]
            protocol=REVIEW_SYSTEM
            wire=canonical(wire_challenge(state.challenge)).decode()
            feedback=None
        return Invocation(role,worker.label,op,state.head,state.request["snapshot_id"],
                          state.request["request_sha256"],challenge_id,chash,protocol,wire,feedback,self.timeout)

    def _reserve(self, invocation, phase):
        raw=canonical(asdict(invocation))
        if len(raw)>MAX_WIRE:
            raise ValueError("invocation byte budget")
        self.journal.conn.execute("BEGIN IMMEDIATE")
        try:
            state=self.journal._replay()
            if state.head!=invocation.parent or state.phase!=phase or invocation.operation_id in state.used_operations:
                raise ValueError("reservation stale or colliding")
            if any(r[6]=="reserved" for r in self._attempts()):
                raise ValueError("unresolved attempt")
            if len(self._attempts())>=MAX_INVOCATIONS:
                raise ValueError("invocation cap")
            self.journal.conn.execute("INSERT INTO worker_attempts VALUES(?,?,?,?,?,?,?,?)",
                                      (invocation.operation_id,invocation.parent,phase,invocation.role,
                                       sha(raw),len(raw),"reserved",None))
            self.journal.conn.commit()
        except BaseException:
            self.journal.conn.rollback()
            raise

    def _summary(self,state):
        return {"journal_state":state,"worker_attempts":self.receipts(),
                "provider_calls":"unassessed_by_driver","publication_eligible":False,
                "worker_identity_authenticated":False}

    def run(self, *, max_steps=MAX_INVOCATIONS):
        if type(max_steps) is not int or not 1<=max_steps<=MAX_INVOCATIONS:
            raise ValueError("invalid step budget")
        with self.lock_path.open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            summary=self._reconcile()
            if summary["phase"]=="await_snapshot":
                raise ValueError("snapshot event required")
            for _ in range(max_steps):
                state=self.journal._replay()
                if state.phase in TERMINAL:
                    return self._summary(state.summary())
                if identity(self.author.label)!=state.author:
                    raise ValueError("driver author differs from snapshot author")
                if len(self._attempts())>=MAX_INVOCATIONS:
                    return self._summary(self._hold())
                inv=self._invocation(state)
                self._reserve(inv,state.phase)
                worker=self.author if inv.role=="author" else self.reviewer
                started=self.clock()
                try:
                    reply=worker.call(inv)
                except TimeoutError:
                    return self._summary(self._append_failure(inv.operation_id,state.phase,state.head,"timeout"))
                except Exception:
                    # Unknown whether a provider completed; no redispatch.
                    return self._summary(self._append_failure(inv.operation_id,state.phase,state.head,"external_error"))
                if self.clock()-started>inv.timeout_seconds:
                    return self._summary(self._append_failure(inv.operation_id,state.phase,state.head,"timeout"))
                try:
                    if not isinstance(reply,str):
                        raise ValueError("worker reply must be text")
                    kind="proposal" if inv.role=="author" else "review"
                    cap=state.request["budget"]["max_response_bytes"] if kind=="proposal" else 200_000
                    if len(reply)>cap or len(reply.encode())>cap:
                        raise ValueError("worker reply exceeds cap")
                    payload={"operation_id":inv.operation_id}
                    if kind=="proposal":
                        payload.update(proposal_text=reply,challenge_id=inv.challenge_id)
                    else:
                        payload["report_text"]=reply
                    event=make_event(kind,state.head,payload)
                    summary=self.journal.append(event)
                except (ValueError,TypeError,KeyError,UnicodeError,RecursionError):
                    summary=self._append_failure(inv.operation_id,state.phase,state.head,"invalid_artifact")
                else:
                    self._mark(inv.operation_id,"committed",event["event_id"])
                if summary["phase"] in TERMINAL:
                    return self._summary(summary)
            return self._summary(self.journal.state())
