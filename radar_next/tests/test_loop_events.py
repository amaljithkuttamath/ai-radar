import copy
import json

import pytest

from radar_next.author_adapter import SYSTEM
from radar_next.loop.events import Journal, make_event
from radar_next.tests.test_author_adapter import fixture as fixture, response
from radar_next.tests.test_semantic_author_review import report


def start(journal, request):
    e = make_event("snapshot", None, {"request": request, "author_protocol": SYSTEM,
                                     "claimed_author": "test author"})
    return e, journal.append(e)


def proposal(journal, request, index, parent, *, obj=None):
    return make_event("proposal", parent, {"proposal_text": json.dumps(obj or response(request)),
                                          "challenge_id": f"challenge-{index}",
                                          "operation_id": f"author-{index}"})


def review(journal, parent, index, *, blocked=False, change=None):
    # Synthetic verdicts only; construct review from exact reconstructed challenge.
    obj = report(journal._replay().challenge)
    obj["claimed_request_id"] = f"review-claim-{index}"
    if blocked:
        obj["verdicts"][0]["verdict"] = "insufficient"
    if change:
        change(obj)
    return make_event("review", parent, {"report_text": json.dumps(obj), "operation_id": f"review-{index}"})


def test_idempotency_and_resume(tmp_path, fixture):
    ledger, _, req, _ = fixture
    path = tmp_path / "events.sqlite"
    with Journal(path, ledger) as j:
        root, state = start(j, req)
        e = proposal(j, req, 1, state["head"])
        prop = j.append(e)
        assert j.append(e) == prop
        assert j.append(root) == prop  # delayed exact retry returns current projection
        pinned = prop["head"]
    with Journal(path, ledger) as j:
        assert j.state(expected_head=pinned) == prop
        ev = review(j, pinned, 1)
        final = j.append(ev)
        assert final["phase"] == "nonpublishable_candidate"
        assert not final["publication_eligible"]
        assert final["verified_semantic_support"] == "unassessed"
        assert j.append(ev) == final
        with pytest.raises(ValueError, match="terminal"):
            j.append(make_event("hold", final["head"], {"reason": "operator_hold"}))


def test_two_repairs_and_hold(tmp_path, fixture):
    ledger, _, req, _ = fixture
    with Journal(tmp_path/"events.sqlite", ledger) as j:
        _, state = start(j, req)
        for i in range(1,4):
            obj = response(req)
            obj["cards"][0]["slots"]["scope"]["text"] += " " + ("Test wording" if i==2 else "Other wording" if i==3 else "Original wording")
            state = j.append(proposal(j, req, i, state["head"], obj=obj))
            state = j.append(review(j, state["head"], i, blocked=True))
        assert state["phase"] == "hold" and state["reason"] == "repair_budget_exhausted"
        assert state["repairs"] == 2 and state["proposals"] == 3
        with pytest.raises(ValueError, match="terminal"):
            j.append(proposal(j, req, 4, state["head"]))


def test_retry_failure_crash_before_commit(tmp_path, fixture):
    ledger, _, req, _ = fixture
    path=tmp_path/"events.sqlite"
    with Journal(path, ledger) as j:
        _, root = start(j, req)
        fail=make_event("attempt_failed", root["head"], {"stage":"await_proposal","operation_id":"failed-author",
                                                       "failure_kind":"interrupted"})
        state=j.append(fail)
        # Simulate process exiting with a transaction interrupted before commit.
        candidate=proposal(j,req,1,state["head"])
        from radar_next.ledger import canonical
        j.conn.execute("BEGIN IMMEDIATE")
        j.conn.execute("INSERT INTO events(seq,event_id,raw) VALUES(?,?,?)",(3,candidate["event_id"],canonical(candidate)))
        # close rolls back uncommitted transaction
    with Journal(path, ledger) as j:
        assert j.state() == state
        assert j.append(fail) == state
        assert j.append(candidate)["phase"] == "await_review"


def test_failure_budget_and_conflicting_operation(tmp_path, fixture):
    ledger, _, req, _=fixture
    with Journal(tmp_path/"e.sqlite",ledger) as j:
        _, root=start(j,req)
        fail=make_event("attempt_failed",root["head"],{"stage":"await_proposal","operation_id":"author-1","failure_kind":"timeout"})
        s=j.append(fail)
        with pytest.raises(ValueError,match="contradictory"):
            j.append(proposal(j,req,1,s["head"]))
        assert j.state()==s
        fail2=make_event("attempt_failed",s["head"],{"stage":"await_proposal","operation_id":"author-other","failure_kind":"external_error"})
        assert j.append(fail2)["reason"]=="failure_budget_exhausted"


def test_wrong_parent_identity_review_coverage_and_same_proposal(tmp_path, fixture):
    ledger, _, req, _=fixture
    with Journal(tmp_path/"e.sqlite",ledger) as j:
        _, root=start(j,req)
        p=proposal(j,req,1,root["head"])
        bad=copy.deepcopy(p)
        bad["payload"]["challenge_id"]="mutated"
        with pytest.raises(ValueError,match="identity"):
            j.append(bad)
        s=j.append(p)
        with pytest.raises(ValueError,match="stale"):
            j.append(proposal(j,req,2,root["head"]))
        for change in (lambda r:r["verdicts"].pop(),
                       lambda r:r.update(claimed_reviewer="TEST AUTHOR"),
                       lambda r:r.update(challenge_id="wrong")):
            with pytest.raises(ValueError):
                j.append(review(j,s["head"],1,change=change))
            assert j.state()==s
        s=j.append(review(j,s["head"],1,blocked=True))
        with pytest.raises(ValueError,match="same proposal"):
            j.append(proposal(j,req,2,s["head"]))
        assert j.state()==s


def test_head_pin_and_corruption(tmp_path, fixture):
    ledger, _, req, _=fixture
    with Journal(tmp_path/"e.sqlite",ledger) as j:
        _, s=start(j,req)
        with pytest.raises(ValueError,match="pinned"):
            j.state(expected_head="forged")
        j.conn.execute("UPDATE events SET raw=? WHERE seq=1",(b"{}",))
        with pytest.raises((ValueError,KeyError)):
            j.state()


@pytest.mark.parametrize("alias", [
    "test  author", "  TEST AUTHOR ", "test\u00a0author", "TEST\u2003AUTHOR",
    "test\u200bauthor", "test\u200dauthor", "test\ufeffauthor", "test\u202eauthor",
    "test\tauthor", "\u200b", "\u00a0", "test\x00author",
])
def test_claimed_reviewer_label_ambiguities(tmp_path, fixture, alias):
    ledger, _, req, _ = fixture
    with Journal(tmp_path/"identity.sqlite", ledger) as j:
        _, root = start(j, req)
        state = j.append(proposal(j, req, 1, root["head"]))
        with pytest.raises(ValueError):
            j.append(review(j, state["head"], 1, change=lambda r: r.update(claimed_reviewer=alias)))
        assert j.state() == state


def test_unsafe_claimed_author_and_safe_distinct_label(tmp_path, fixture):
    ledger, _, req, _ = fixture
    with Journal(tmp_path/"identity.sqlite", ledger) as j:
        bad = make_event("snapshot", None, {"request":req,"author_protocol":SYSTEM,"claimed_author":"test\u200bauthor"})
        with pytest.raises(ValueError, match="unsafe"):
            j.append(bad)
        assert j.state()["phase"] == "await_snapshot"
        _, root = start(j, req)
        state = j.append(proposal(j, req, 1, root["head"]))
        state = j.append(review(j, state["head"], 1, change=lambda r: r.update(claimed_reviewer="separate reviewer")))
        assert state["phase"] == "nonpublishable_candidate"
        assert not state["reviewer_identity_authenticated"] and not state["publication_eligible"]
