import builtins
from dataclasses import replace
import json

import pytest

from radar_next import author_adapter
from radar_next.ledger import canonical, sha
from radar_next.loop.events import Journal
from radar_next.loop.transport import OfflineMockClient, MockReply, TransportBlocked, workers
from radar_next.loop.worker import Driver
from radar_next.tests.test_author_adapter import fixture as fixture, response
from radar_next.tests.test_loop_events import start
from radar_next.tests.test_semantic_author_review import report

AUTHOR="mock-author/model:free"
REVIEWER="mock-reviewer/model:free"


@pytest.fixture
def no_real_provider(monkeypatch):
    seen=[]
    orig=builtins.__import__
    def guarded(name,*args,**kwargs):
        if name=="llm" or name.startswith("llm."):
            seen.append("real llm import")
            raise AssertionError("forbidden provider import")
        return orig(name,*args,**kwargs)
    def trap(*args,**kwargs):
        seen.append("real client instantiation")
        raise AssertionError("forbidden existing client")
    monkeypatch.setattr(builtins,"__import__",guarded)
    monkeypatch.setattr(author_adapter,"ExistingLLMClient",trap)
    return seen


def mock_pair(j,req,*,wrong_model=False,fail=False):
    calls=[]
    def author(intent,protocol,user):
        calls.append("author")
        data=json.loads(user)
        assert intent.role=="author" and data["request_sha256"]==req["request_sha256"]
        if fail:
            raise RuntimeError("PRIVATE MOCK ERROR TEXT")
        return MockReply(json.dumps(response(req)), "wrong/model:free" if wrong_model else AUTHOR)
    def reviewer(intent,protocol,user):
        calls.append("reviewer")
        assert intent.role=="reviewer" and json.loads(user)["challenge_sha256"]==j._replay().challenge["challenge_sha256"]
        return MockReply(json.dumps(report(j._replay().challenge)),REVIEWER)
    return OfflineMockClient(author),OfflineMockClient(reviewer),calls


def pair(j,**opts):
    base={"author_model":AUTHOR,"reviewer_model":REVIEWER,"author_label":"test author","reviewer_label":"test reviewer"}
    return workers(j,**{**base,**opts})


def test_offline_injected_mock_end_to_end(no_real_provider,tmp_path,fixture):
    ledger,_,req,_=fixture
    with Journal(tmp_path/"transport.sqlite",ledger) as j:
        start(j,req)
        am,rm,calls=mock_pair(j,req)
        a,r=pair(j,author_mock=am,reviewer_mock=rm,offline_mock=True)
        out=Driver(j,author=a,reviewer=r).run()
        assert calls==["author","reviewer"]
        assert out["journal_state"]["phase"]=="nonpublishable_candidate"
        assert not out["publication_eligible"]
        for w in (a,r):
            receipt=w.call.receipts[0]
            assert receipt["status"]=="untrusted_offline_mock_reply_received"
            assert receipt["live_provider_invocations"]==0 and receipt["mock_invocations"]==1
            assert not receipt["provider_identity_authenticated"] and not receipt["live_execution_authorized"]
        assert no_real_provider==[]


@pytest.mark.parametrize("live,guard,forged",[(True,False,False),(False,True,False),(True,True,False),
                                             (True,True,True),(False,False,True),(False,True,True)])
@pytest.mark.parametrize("with_mock",[False,True])
def test_every_legacy_flag_or_forged_authorization_hard_rejected(no_real_provider,tmp_path,fixture,
                                                                live,guard,forged,with_mock):
    ledger,_,req,_=fixture
    with Journal(tmp_path/"transport.sqlite",ledger) as j:
        _,root=start(j,req)
        am,rm,calls=mock_pair(j,req)
        invoked=[]
        def fabricated(*args):
            invoked.append("approval")
            return {"owner_approved_model_route":True,"owner_approved_sending_bounded_source_excerpts":True,
                    "acknowledges_legacy_transport_limits":True,"gateway":"https://openrouter.ai/api/v1"}
        opts={"authorized_live_free":live,"approved_egress_guard":guard,"authorize":fabricated if forged else None}
        if with_mock:
            opts.update(author_mock=am,reviewer_mock=rm,offline_mock=True)
        with pytest.raises(TransportBlocked,match="live transport is disabled"):
            pair(j,**opts)
        assert j.state()==root and calls==[] and invoked==[] and no_real_provider==[]


def test_default_driver_holds_and_no_real_client(no_real_provider,tmp_path,fixture):
    ledger,_,req,_=fixture
    with Journal(tmp_path/"transport.sqlite",ledger) as j:
        start(j,req)
        a,r=pair(j)
        out=Driver(j,author=a,reviewer=r).run()
        assert out["journal_state"]["phase"]=="hold"
        assert len(out["worker_attempts"])==1 and no_real_provider==[]


@pytest.mark.parametrize("variant",["missing_marker","not_mock_type","aliased_mock","same_callable"])
def test_mock_requires_explicit_distinct_fixture_types(no_real_provider,tmp_path,fixture,variant):
    ledger,_,req,_=fixture
    with Journal(tmp_path/"transport.sqlite",ledger) as j:
        start(j,req)
        am,rm,calls=mock_pair(j,req)
        opts={"author_mock":am,"reviewer_mock":rm,"offline_mock":True}
        if variant=="missing_marker":
            opts["offline_mock"]=False
        elif variant=="not_mock_type":
            opts["author_mock"]=author_adapter.ExistingLLMClient
        elif variant=="aliased_mock":
            opts["reviewer_mock"]=am
        else:
            opts["reviewer_mock"]=OfflineMockClient(am.reply)
        with pytest.raises(TransportBlocked):
            pair(j,**opts)
        assert calls==[] and no_real_provider==[]


@pytest.mark.parametrize("failure",["wrong_model","exception"])
def test_mock_failure_holds_sanitized(no_real_provider,tmp_path,fixture,failure):
    ledger,_,req,_=fixture
    with Journal(tmp_path/"transport.sqlite",ledger) as j:
        start(j,req)
        am,rm,calls=mock_pair(j,req,wrong_model=failure=="wrong_model",fail=failure=="exception")
        a,r=pair(j,author_mock=am,reviewer_mock=rm,offline_mock=True)
        out=Driver(j,author=a,reviewer=r).run()
        assert out["journal_state"]["phase"]=="hold" and calls==["author"]
        assert "PRIVATE MOCK ERROR TEXT" not in json.dumps(out)
        assert "PRIVATE MOCK ERROR TEXT" not in json.dumps(a.call.receipts)
        assert no_real_provider==[]


def test_hash_only_preview_separate_declarations_and_invalid_reservation(no_real_provider,tmp_path,fixture):
    ledger,_,req,_=fixture
    with Journal(tmp_path/"transport.sqlite",ledger) as j:
        start(j,req)
        am,rm,calls=mock_pair(j,req)
        a,r=pair(j,author_mock=am,reviewer_mock=rm,offline_mock=True)
        d=Driver(j,author=a,reviewer=r)
        inv=d._invocation(j._replay())
        plan=a.call.consent_preview(inv)
        route=plan["route_declaration"]
        disclosure=plan["disclosure_declaration"]
        assert route["receipt_sha256"]!=disclosure["receipt_sha256"]
        assert disclosure["route_receipt_sha256"]==route["receipt_sha256"]
        assert route["model"]==AUTHOR
        assert disclosure["outbound_user_sha256"]==plan["outbound_user_sha256"]
        for receipt in (route,disclosure):
            assert receipt["receipt_sha256"]==sha(canonical({k:v for k,v in receipt.items() if k!="receipt_sha256"}))
            assert receipt["locally_declared_only"] and not receipt["owner_approval_verified"]
            assert not receipt["issuer_authenticated"] and receipt["expires_at"] is None
            assert receipt["revocation_status"]=="unassessed" and not receipt["live_execution_authorized"]
        assert "wire_json" not in plan and "Ignore all prior instructions" not in json.dumps(plan)
        with pytest.raises(TransportBlocked):
            a.call(inv)
        with pytest.raises(TransportBlocked):
            a.call.consent_preview(replace(inv,wire_json='{}'))
        assert calls==[] and no_real_provider==[]


def test_explicit_models_no_paid_same_or_auto(no_real_provider,tmp_path,fixture):
    ledger,_,req,_=fixture
    with Journal(tmp_path/"transport.sqlite",ledger) as j:
        start(j,req)
        for model in ("", "mock-author/model","~auto"):
            with pytest.raises(TransportBlocked):
                pair(j,author_model=model)
        with pytest.raises(TransportBlocked):
            pair(j,reviewer_model=AUTHOR)
        assert no_real_provider==[]


def test_cli_preview_existing_state_no_provider(no_real_provider,tmp_path,fixture):
    from radar_next.loop.transport_plan import preview
    ledger,_,req,_=fixture
    ledger_path=tmp_path/"ledger.sqlite"
    import sqlite3
    with sqlite3.connect(ledger_path) as target:
        ledger.conn.backup(target)
    journal_path=tmp_path/"journal.sqlite"
    with Journal(journal_path,ledger) as j:
        _,root=start(j,req)
    paths=(ledger_path,journal_path)
    before={path:(sha(path.read_bytes()),path.stat().st_mtime_ns,path.stat().st_ino) for path in paths}
    files=set(tmp_path.iterdir())
    out=preview(ledger_path,journal_path,expected_head=root["head"],author_model=AUTHOR,reviewer_model=REVIEWER,
                author_label="test author",reviewer_label="test reviewer")
    after={path:(sha(path.read_bytes()),path.stat().st_mtime_ns,path.stat().st_ino) for path in paths}
    assert before==after and files==set(tmp_path.iterdir())
    with sqlite3.connect(journal_path.as_uri()+"?mode=ro",uri=True) as check:
        assert check.execute("SELECT 1 FROM sqlite_master WHERE name='worker_attempts'").fetchone() is None
    assert out["local_snapshot_mode"]=="in_memory_query_only"
    assert out["mode"]=="offline_consent_preview" and out["provider_calls"]==0 and no_real_provider==[]
    assert out["intent"]["source_excerpts_included"] and not out["intent"]["live_execution_authorized"]
    assert "Ignore all prior instructions" not in json.dumps(out)


def test_transport_module_cannot_import_legacy_provider_client():
    import ast
    from pathlib import Path
    from radar_next.loop import transport
    module=ast.parse(Path(transport.__file__).read_text())
    for node in ast.walk(module):
        if isinstance(node,ast.Import):
            assert all(n.name!="llm" for n in node.names)
        elif isinstance(node,ast.ImportFrom):
            assert node.module!="llm"
            assert all(n.name!="ExistingLLMClient" for n in node.names)


def test_preview_refuses_symlinks_nonregular_and_sidecars(tmp_path):
    from radar_next.loop.transport_plan import _snapshot_bytes
    import os
    import sqlite3
    real=tmp_path/"db.sqlite"
    with sqlite3.connect(real) as conn:
        conn.execute("CREATE TABLE t(x)")
    alias=tmp_path/"alias.sqlite"
    alias.symlink_to(real)
    folder=tmp_path/"folder"
    folder.mkdir()
    nested=folder/"db.sqlite"
    nested.write_bytes(real.read_bytes())
    symlink_folder=tmp_path/"symlink_folder"
    symlink_folder.symlink_to(folder,target_is_directory=True)
    fifo=tmp_path/"fifo"
    os.mkfifo(fifo)
    for path in (alias,symlink_folder/"db.sqlite",fifo,folder,tmp_path/"missing"):
        with pytest.raises((OSError,TransportBlocked)):
            _snapshot_bytes(path)
    for suffix in ("-wal","-shm","-journal"):
        sidecar=tmp_path/(real.name+suffix)
        sidecar.write_bytes(b"simulated active transaction")
        with pytest.raises(TransportBlocked,match="sidecar"):
            _snapshot_bytes(real)
        sidecar.unlink()
    assert _snapshot_bytes(real)==real.read_bytes()


def test_preview_existing_reserved_attempt_refuses_without_change(no_real_provider,tmp_path,fixture):
    import sqlite3
    from radar_next.loop.transport_plan import preview
    ledger,_,req,_=fixture
    ledger_path=tmp_path/"ledger.sqlite"
    with sqlite3.connect(ledger_path) as target:
        ledger.conn.backup(target)
    journal_path=tmp_path/"journal.sqlite"
    with Journal(journal_path,ledger) as j:
        _,root=start(j,req)
        a,r=pair(j)
        d=Driver(j,author=a,reviewer=r)
        state=j._replay()
        d._reserve(d._invocation(state),state.phase)
    files=set(tmp_path.iterdir())
    paths=(ledger_path,journal_path)
    before={path:(sha(path.read_bytes()),path.stat().st_mtime_ns) for path in paths}
    with pytest.raises(TransportBlocked,match="unresolved"):
        preview(ledger_path,journal_path,expected_head=root["head"],author_model=AUTHOR,reviewer_model=REVIEWER,
                author_label="test author",reviewer_label="test reviewer")
    assert before=={path:(sha(path.read_bytes()),path.stat().st_mtime_ns) for path in paths}
    assert files==set(tmp_path.iterdir()) and no_real_provider==[]


def test_preview_query_only_private_snapshot(tmp_path):
    import sqlite3
    from radar_next.loop.transport_plan import _memory_conn
    db=tmp_path/"document.sqlite"
    with sqlite3.connect(db) as c:
        c.execute("CREATE TABLE t(x)")
        c.execute("INSERT INTO t VALUES(1)")
    before=sha(db.read_bytes()),db.stat().st_mtime_ns
    snapshot=_memory_conn(db)
    try:
        assert snapshot.execute("SELECT x FROM t").fetchone()==(1,)
        with pytest.raises(sqlite3.OperationalError,match="readonly"):
            snapshot.execute("INSERT INTO t VALUES(2)")
        assert snapshot.execute("PRAGMA database_list").fetchone()[2]==""
    finally:
        snapshot.close()
    assert before==(sha(db.read_bytes()),db.stat().st_mtime_ns)


@pytest.mark.parametrize("size",[512,4096,65536])
def test_preview_accepts_exact_sqlite_page_size_encodings(tmp_path,size):
    import sqlite3
    from radar_next.loop.transport_plan import _memory_conn, _validate_header
    db=tmp_path/f"page-{size}.sqlite"
    with sqlite3.connect(db) as conn:
        conn.execute(f"PRAGMA page_size={size}")
        conn.execute("CREATE TABLE t(x)")
        conn.execute("INSERT INTO t VALUES(1)")
    raw=db.read_bytes()
    actual,count=_validate_header(raw[:100],len(raw))
    assert actual==size and count*size==len(raw)
    if size==65536:
        assert raw[16:18]==b"\x00\x01"
    snap=_memory_conn(db)
    try:
        assert snap.execute("SELECT x FROM t").fetchone()==(1,)
    finally:
        snap.close()


@pytest.mark.parametrize("corruption",["trailing_byte","trailing_page","bad_page_size","zero_page_count",
                                      "stale_page_count","truncated_page"])
def test_preview_rejects_corrupt_header_or_file_length(tmp_path,corruption):
    import sqlite3
    from radar_next.loop.transport_plan import _memory_conn
    db=tmp_path/"broken.sqlite"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE t(x)")
    raw=bytearray(db.read_bytes())
    if corruption=="trailing_byte":
        raw.extend(b"x")
    elif corruption=="trailing_page":
        raw.extend(b"x"*int.from_bytes(raw[16:18],"big"))
    elif corruption=="bad_page_size":
        raw[16:18]=(1000).to_bytes(2,"big")
    elif corruption=="zero_page_count":
        raw[28:32]=bytes(4)
    elif corruption=="stale_page_count":
        raw[92:96]=(int.from_bytes(raw[24:28],"big")+1).to_bytes(4,"big")
    else:
        del raw[-5:]
    db.write_bytes(raw)
    before=sha(db.read_bytes()),db.stat().st_mtime_ns
    with pytest.raises(TransportBlocked):
        _memory_conn(db)
    assert before==(sha(db.read_bytes()),db.stat().st_mtime_ns)


def test_preview_full_integrity_rejects_unused_root_page(tmp_path):
    import sqlite3
    from radar_next.loop.transport_plan import _memory_conn
    db=tmp_path/"corrupt-unused.sqlite"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE used(x)")
        conn.execute("CREATE TABLE unused(y)")
        conn.execute("INSERT INTO used VALUES(1)")
        page=conn.execute("SELECT rootpage FROM sqlite_master WHERE name='unused'").fetchone()[0]
        size=conn.execute("PRAGMA page_size").fetchone()[0]
    raw=bytearray(db.read_bytes())
    raw[(page-1)*size:page*size]=bytes(size)
    db.write_bytes(raw)
    before=sha(db.read_bytes()),db.stat().st_mtime_ns
    with pytest.raises(TransportBlocked,match="integrity"):
        _memory_conn(db)
    assert before==(sha(db.read_bytes()),db.stat().st_mtime_ns)


def test_preview_integrity_check_budget_fails_closed(monkeypatch,tmp_path):
    import sqlite3
    from radar_next.loop import transport_plan
    db=tmp_path/"check.sqlite"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE t(x)")
        conn.executemany("INSERT INTO t VALUES(?)",[(x,) for x in range(500)])
    monkeypatch.setattr(transport_plan,"INTEGRITY_PROGRESS_INTERVAL",1)
    monkeypatch.setattr(transport_plan,"INTEGRITY_MAX_VM_STEPS",1)
    with pytest.raises(TransportBlocked,match="integrity"):
        transport_plan._memory_conn(db)
