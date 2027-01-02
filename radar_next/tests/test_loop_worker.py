import json

import pytest

from radar_next.loop.events import Journal
from radar_next.loop.worker import Driver, Worker
from radar_next.tests.test_author_adapter import fixture as fixture, response
from radar_next.tests.test_loop_events import start
from radar_next.tests.test_semantic_author_review import report


def callbacks(j, req):
    def author(inv):
        assert inv.role=="author" and inv.challenge_sha256 is None
        assert inv.request_sha256==req["request_sha256"]
        assert json.loads(inv.wire_json)["request_sha256"]==req["request_sha256"]
        return json.dumps(response(req))
    def reviewer(inv):
        state=j._replay()
        assert inv.role=="reviewer" and inv.repair_feedback_json is None
        assert json.loads(inv.wire_json)["challenge_sha256"]==state.challenge["challenge_sha256"]
        return json.dumps(report(state.challenge))
    return Worker("test author",author),Worker("test reviewer",reviewer)


def test_injected_workers_run_and_terminal_no_redispatch(tmp_path,fixture):
    ledger,_,req,_=fixture
    with Journal(tmp_path/"run.sqlite",ledger) as j:
        start(j,req)
        a,r=callbacks(j,req)
        d=Driver(j,author=a,reviewer=r)
        out=d.run()
        assert out["journal_state"]["phase"]=="nonpublishable_candidate"
        assert not out["publication_eligible"] and out["provider_calls"]=="unassessed_by_driver"
        assert [x["outcome"] for x in out["worker_attempts"]]==["committed","committed"]
        assert d.run()==out


def test_invalid_artifact_retry_and_failure_cap(tmp_path,fixture):
    ledger,_,req,_=fixture
    with Journal(tmp_path/"run.sqlite",ledger) as j:
        start(j,req)
        a,r=callbacks(j,req)
        calls=[]
        def invalid(inv):
            calls.append(inv.operation_id)
            return "not JSON"
        d=Driver(j,author=Worker(a.label,invalid),reviewer=r)
        out=d.run()
        assert len(calls)==len(set(calls))==2
        assert out["journal_state"]["reason"]=="failure_budget_exhausted"
        assert [x["outcome"] for x in out["worker_attempts"]]==["invalid_artifact"]*2


@pytest.mark.parametrize("failure,outcome",[(TimeoutError,"timeout"),(RuntimeError,"external_error")])
def test_unknown_callback_failure_holds_no_retry(tmp_path,fixture,failure,outcome):
    ledger,_,req,_=fixture
    with Journal(tmp_path/"run.sqlite",ledger) as j:
        start(j,req)
        a,r=callbacks(j,req)
        def fail(inv):
            raise failure("unknown remote state")
        d=Driver(j,author=Worker(a.label,fail),reviewer=r)
        out=d.run()
        assert out["journal_state"]["phase"]=="hold"
        assert len(out["worker_attempts"])==1 and out["worker_attempts"][0]["outcome"]==outcome
        assert d.run()==out


def test_interruption_reservation_before_callback_reopen(tmp_path,fixture):
    ledger,_,req,_=fixture
    path=tmp_path/"run.sqlite"
    with Journal(path,ledger) as j:
        start(j,req)
        a,r=callbacks(j,req)
        def stop(inv):
            assert len(d.receipts())==1 and d.receipts()[0]["outcome"]=="reserved"
            raise KeyboardInterrupt()
        d=Driver(j,author=Worker(a.label,stop),reviewer=r)
        with pytest.raises(KeyboardInterrupt):
            d.run()
    with Journal(path,ledger) as j:
        a,r=callbacks(j,req)
        out=Driver(j,author=a,reviewer=r).run()
        assert out["journal_state"]["phase"]=="hold"
        assert len(out["worker_attempts"])==1 and out["worker_attempts"][0]["outcome"]=="interrupted"


def test_reconcile_commit_before_attempt_mark(tmp_path,fixture):
    ledger,_,req,_=fixture
    path=tmp_path/"run.sqlite"
    with Journal(path,ledger) as j:
        start(j,req)
        a,r=callbacks(j,req)
        d=Driver(j,author=a,reviewer=r)
        def crash(*args):
            raise KeyboardInterrupt()
        d._mark=crash
        with pytest.raises(KeyboardInterrupt):
            d.run()
        assert j.state()["phase"]=="await_review"
    with Journal(path,ledger) as j:
        a,r=callbacks(j,req)
        def no_author(inv):
            pytest.fail("committed proposal must not be redispatched")
        d=Driver(j,author=Worker(a.label,no_author),reviewer=r)
        out=d.run()
        assert out["journal_state"]["phase"]=="nonpublishable_candidate"
        assert len(out["worker_attempts"])==2 and all(x["outcome"]=="committed" for x in out["worker_attempts"])


def test_role_collision_and_late_return(tmp_path,fixture):
    ledger,_,req,_=fixture
    with Journal(tmp_path/"run.sqlite",ledger) as j:
        start(j,req)
        a,r=callbacks(j,req)
        with pytest.raises(ValueError,match="separate"):
            Driver(j,author=a,reviewer=Worker("TEST  AUTHOR",r.call))
        with pytest.raises(ValueError,match="separate"):
            Driver(j,author=a,reviewer=Worker(r.label,a.call))
        clock=iter([0,31])
        d=Driver(j,author=a,reviewer=r,clock=lambda:next(clock),timeout_seconds=30)
        out=d.run()
        assert out["journal_state"]["phase"]=="hold"
        assert out["worker_attempts"][0]["outcome"]=="timeout"


def test_review_binding_invalid_then_retry(tmp_path,fixture):
    ledger,_,req,_=fixture
    with Journal(tmp_path/"run.sqlite",ledger) as j:
        start(j,req)
        a,r=callbacks(j,req)
        calls=[]
        def reviewer(inv):
            calls.append(inv.operation_id)
            obj=json.loads(r.call(inv))
            if len(calls)==1:
                obj["challenge_id"]="wrong"
            return json.dumps(obj)
        d=Driver(j,author=a,reviewer=Worker(r.label,reviewer))
        out=d.run()
        assert out["journal_state"]["phase"]=="nonpublishable_candidate"
        assert [x["outcome"] for x in out["worker_attempts"]]==["committed","invalid_artifact","committed"]


def test_concurrent_driver_lock_and_step_resume(tmp_path,fixture):
    import fcntl
    ledger,_,req,_=fixture
    with Journal(tmp_path/"run.sqlite",ledger) as j:
        start(j,req)
        a,r=callbacks(j,req)
        d=Driver(j,author=a,reviewer=r)
        with d.lock_path.open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with pytest.raises(BlockingIOError):
                d.run()
            assert d.receipts()==[]
        out=d.run(max_steps=1)
        assert out["journal_state"]["phase"]=="await_review"
        out=d.run()
        assert out["journal_state"]["phase"]=="nonpublishable_candidate"
        assert len(out["worker_attempts"])==2
