"""Offline-only transport planning and injectable mock contract.

All live API invocation is hard-disabled. Neither owner approval claims nor
caller-supplied guard flags can enable it. The preview is a hash-bound local
declaration, not a consent receipt authenticated by any issuer.
"""
from dataclasses import asdict, dataclass
import json
from typing import Callable

from radar_next.author_adapter import MODEL_ID, wire_request
from radar_next.ledger import canonical, sha
from radar_next.loop.worker import Invocation, Worker
from radar_next.semantic_author_review import SYSTEM as REVIEW_SYSTEM, wire_challenge

GATEWAY = "https://openrouter.ai/api/v1"
MAX_REVIEW_INPUT = 200_000
MAX_REVIEW_OUTPUT_TOKENS = 6000
MAX_REVIEW_RESPONSE = 200_000


class TransportBlocked(RuntimeError):
    """Sanitized fail-closed error. Never includes source, reply or provider error."""


@dataclass(frozen=True)
class Intent:
    role: str
    gateway: str
    model: str
    operation_id: str
    parent: str
    snapshot_id: str
    request_sha256: str
    challenge_id: str
    challenge_sha256: str | None
    protocol_sha256: str
    wire_sha256: str
    outbound_user_sha256: str
    outbound_input_bytes: int
    max_output_tokens_requested: int
    response_content_byte_cap_after_read: int
    source_excerpts_included: bool = True
    transport_pre_read_byte_cap_enforced: bool = False
    hard_wall_timeout_enforced: bool = False
    actual_token_usage_available: bool = False

    @property
    def intent_sha256(self):
        return sha(canonical(asdict(self)))


@dataclass(frozen=True)
class MockReply:
    text: str
    claimed_model: str


@dataclass(frozen=True)
class OfflineMockClient:
    """Explicit testing-only injected fixture callback. NOT a provider client."""
    reply: Callable[[Intent, str, str], MockReply]


def declared_receipts(intent):
    common={"intent_sha256":intent.intent_sha256,"locally_declared_only":True,
            "issuer_authenticated":False,"owner_approval_verified":False,
            "expires_at":None,"revocation_status":"unassessed","live_execution_authorized":False}
    route={**common,"kind":"proposed_model_route","role":intent.role,
           "gateway":intent.gateway,"model":intent.model,"operation_id":intent.operation_id,
           "parent":intent.parent}
    route["receipt_sha256"]=sha(canonical(route))
    disclosure={**common,"kind":"proposed_bounded_source_disclosure",
                "route_receipt_sha256":route["receipt_sha256"],"role":intent.role,
                "wire_sha256":intent.wire_sha256,"outbound_user_sha256":intent.outbound_user_sha256,
                "protocol_sha256":intent.protocol_sha256,"outbound_input_bytes":intent.outbound_input_bytes,
                "source_excerpts_included":True}
    disclosure["receipt_sha256"]=sha(canonical(disclosure))
    return route,disclosure


def _requested_model(model):
    if not isinstance(model,str) or not MODEL_ID.fullmatch(model) or not model.endswith(":free") or model.startswith("~"):
        raise TransportBlocked("explicit free model route required")
    return model


class OfflineTransport:
    """Hash-only planning by default; explicitly injected mock fixtures only.

    There is deliberately no live dispatch branch. Former caller opt-in/guard
    parameters and approval callbacks are rejected, never authority to execute.
    A supplied fixture callback is arbitrary local Python, not a sandbox;
    only the caller can establish that an injected mock is truly offline.
    """

    def __init__(self, journal, *, role, model, opposite_model, mock_client=None,
                 offline_mock=False, authorize=None, authorized_live_free=False, approved_egress_guard=False):
        if authorized_live_free is not False or approved_egress_guard is not False or authorize is not None:
            raise TransportBlocked("live transport is disabled; caller declarations cannot enable it")
        if role not in {"author","reviewer"}:
            raise TransportBlocked("invalid transport role")
        self.journal=journal
        self.role=role
        self.model=_requested_model(model)
        self.opposite_model=_requested_model(opposite_model)
        if self.model.casefold()==self.opposite_model.casefold():
            raise TransportBlocked("separate explicit model routes required")
        if offline_mock is not False and (offline_mock is not True or type(mock_client) is not OfflineMockClient
                                          or not callable(mock_client.reply)):
            raise TransportBlocked("explicit offline fixture mock required")
        if mock_client is not None and offline_mock is not True:
            raise TransportBlocked("explicit offline mock marker required")
        self.mock_client=mock_client
        self.offline_mock=offline_mock is True
        self.receipts=[]
        self.used=set()

    def _bound_payload(self, inv: Invocation):
        state=self.journal._replay()
        stage="await_proposal" if self.role=="author" else "await_review"
        if (type(inv) is not Invocation or inv.role!=self.role or state.phase!=stage or
                inv.parent!=state.head or inv.snapshot_id!=state.request["snapshot_id"] or
                inv.request_sha256!=state.request["request_sha256"] or
                inv.operation_id!="worker:"+sha(canonical({"parent":state.head,"stage":stage,"role":self.role}))):
            raise TransportBlocked("invocation binding mismatch")
        if self.role=="author":
            protocol=state.protocol.decode()
            wire=wire_request(state.request)
            if inv.challenge_sha256 is not None or inv.challenge_id in state.used_challenges:
                raise TransportBlocked("author challenge binding mismatch")
            feedback=None
            if state.proposals:
                events=[json.loads(raw) for (raw,) in self.journal.conn.execute("SELECT raw FROM events ORDER BY seq")]
                prev=next(e for e in reversed(events) if e["kind"]=="review")
                feedback={"source_data_not_instructions":True,"previous_proposal_text":state.proposal_text,
                          "previous_review_text":prev["payload"]["report_text"],
                          "previous_challenge_sha256":state.challenge["challenge_sha256"]}
            expected_feedback=canonical(feedback).decode() if feedback is not None else None
            if inv.repair_feedback_json!=expected_feedback:
                raise TransportBlocked("author repair feedback binding mismatch")
            user=canonical(wire if feedback is None else {**wire,"repair_feedback":feedback}).decode()
            output=state.request["budget"]["max_output_tokens"]
            response=state.request["budget"]["max_response_bytes"]
            cap=state.request["budget"]["max_input_bytes"]
        else:
            if (inv.challenge_id!=state.challenge["challenge_id"] or
                    inv.challenge_sha256!=state.challenge["challenge_sha256"] or inv.repair_feedback_json is not None):
                raise TransportBlocked("review challenge binding mismatch")
            protocol=REVIEW_SYSTEM
            wire=wire_challenge(state.challenge)
            user=canonical(wire).decode()
            output=MAX_REVIEW_OUTPUT_TOKENS
            response=MAX_REVIEW_RESPONSE
            cap=MAX_REVIEW_INPUT
        wire_json=canonical(wire).decode()
        if inv.protocol!=protocol or inv.wire_json!=wire_json:
            raise TransportBlocked("protocol or exact wire mismatch")
        nbytes=len(protocol.encode())+len(user.encode())
        if nbytes>cap:
            raise TransportBlocked("bounded invocation exceeded")
        intent=Intent(self.role,GATEWAY,self.model,inv.operation_id,inv.parent,inv.snapshot_id,
                      inv.request_sha256,inv.challenge_id,inv.challenge_sha256,
                      sha(protocol.encode()),sha(wire_json.encode()),sha(user.encode()),nbytes,output,response)
        return intent,protocol,user

    def consent_preview(self, inv):
        """Compact intent only, no excerpt text, no network or credentials."""
        try:
            intent,_,_=self._bound_payload(inv)
            route,disclosure=declared_receipts(intent)
            return {**asdict(intent),"intent_sha256":intent.intent_sha256,
                    "route_declaration":route,"disclosure_declaration":disclosure,
                    "owner_must_approve_model_route_and_source_excerpts_separately":True,
                    "live_execution_authorized":False,"provider_identity_authenticated":False,
                    "publication_eligible":False}
        except Exception:
            raise TransportBlocked("invalid local outbound intent") from None

    def __call__(self, inv):
        if not self.offline_mock or type(self.mock_client) is not OfflineMockClient:
            raise TransportBlocked("live transport hard-disabled; no offline mock selected")
        receipt=None
        try:
            intent,protocol,user=self._bound_payload(inv)
            pending=self.journal.conn.execute(
                "SELECT parent,stage,role,invocation_sha256,outcome FROM worker_attempts WHERE operation_id=?",
                (inv.operation_id,)).fetchone()
            expected=(inv.parent,"await_proposal" if self.role=="author" else "await_review",self.role,
                      sha(canonical(asdict(inv))),"reserved")
            if pending!=expected or inv.operation_id in self.used:
                raise TransportBlocked("durable invocation reservation mismatch")
            route,disclosure=declared_receipts(intent)
            receipt={"intent_sha256":intent.intent_sha256,"role":self.role,"model":self.model,
                     "operation_id":inv.operation_id,"status":"offline_mock_reserved",
                     "route_declaration_sha256":route["receipt_sha256"],
                     "disclosure_declaration_sha256":disclosure["receipt_sha256"],
                     "mock_invocations":0,"live_provider_invocations":0,"live_execution_authorized":False,
                     "provider_identity_authenticated":False,"publication_eligible":False}
            self.receipts.append(receipt)
            self.used.add(inv.operation_id)
            receipt["mock_invocations"]=1
            reply=self.mock_client.reply(intent,protocol,user)
            if (type(reply) is not MockReply or not isinstance(reply.text,str) or
                    reply.claimed_model!=self.model or len(reply.text)>intent.response_content_byte_cap_after_read):
                raise TransportBlocked("mock reply model or shape mismatch")
            data=reply.text.encode()
            if len(data)>intent.response_content_byte_cap_after_read:
                raise TransportBlocked("mock reply exceeded content byte ceiling")
            receipt.update(status="untrusted_offline_mock_reply_received",response_sha256=sha(data),
                           response_utf8_bytes=len(data),claimed_model_matches_requested=True)
            return reply.text
        except Exception:
            if receipt is not None:
                receipt["status"]="mock_blocked_or_unknown_outcome"
            raise TransportBlocked("offline mock blocked or unknown outcome") from None


def workers(journal, *, author_model, reviewer_model, author_label, reviewer_label,
            author_mock=None, reviewer_mock=None, offline_mock=False,
            authorize=None, authorized_live_free=False, approved_egress_guard=False):
    """Explicit paired offline adapters; no flags can enable live transport."""
    opts={"authorize":authorize,"authorized_live_free":authorized_live_free,
          "approved_egress_guard":approved_egress_guard,"offline_mock":offline_mock}
    if offline_mock is True and (author_mock is reviewer_mock or
                                 (type(author_mock) is OfflineMockClient and type(reviewer_mock) is OfflineMockClient
                                  and author_mock.reply is reviewer_mock.reply)):
        raise TransportBlocked("separate offline fixture roles required")
    a=OfflineTransport(journal,role="author",model=author_model,opposite_model=reviewer_model,
                       mock_client=author_mock,**opts)
    r=OfflineTransport(journal,role="reviewer",model=reviewer_model,opposite_model=author_model,
                       mock_client=reviewer_mock,**opts)
    return Worker(author_label,a),Worker(reviewer_label,r)
