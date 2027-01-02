"""Recorded-worker replay, not new generation or provider evaluation."""
import argparse
import json
from pathlib import Path

from radar_next.author_adapter import SYSTEM, build_request, wire_request
from radar_next.ledger import Ledger, canonical, sha
from radar_next.loop.events import Journal, make_event
from radar_next.loop.worker import Driver, Worker

TRIAL = Path(__file__).resolve().parents[1]/"author-repair-trial"
ORIGINAL = TRIAL.parent/"in_session_author_dec30_proposal.json"


def replay(archive,journal_path):
    fixtures=[(ORIGINAL,"original"),(TRIAL/"repaired-proposal.json","repaired"),
              (TRIAL/"repair2-proposal.json","repair2")]
    proposals=[p.read_bytes().decode() for p,_ in fixtures]
    reports=[(TRIAL/f"{label}-review.json").read_bytes().decode() for _,label in fixtures]
    parsed=[json.loads(r) for r in reports]
    author_calls,reviewer_calls=[],[]
    with Ledger(":memory:") as ledger:
        snap=ledger.import_archive(archive)
        req=build_request(ledger,snap["snapshot_id"])
        assert req["request_sha256"]=="495bac9eb97e3ec65c03050652d7b2b749a92844d00d758222f9ecbec1957a5e"
        with Journal(journal_path,ledger) as journal:
            journal.append(make_event("snapshot",None,{"request":req,"author_protocol":SYSTEM+"\n",
                                                       "claimed_author":"in-session agent author"}))
            def author(inv):
                i=len(author_calls)
                assert inv.role=="author" and inv.challenge_id==parsed[i]["challenge_id"]
                assert inv.wire_json==canonical(wire_request(req)).decode()
                if i:
                    repair=json.loads(inv.repair_feedback_json)
                    assert repair["previous_proposal_text"]==proposals[i-1]
                    assert repair["previous_review_text"]==reports[i-1]
                    assert repair["previous_challenge_sha256"]==parsed[i-1]["challenge_sha256"]
                else:
                    assert inv.repair_feedback_json is None
                author_calls.append(inv.operation_id)
                return proposals[i]
            def reviewer(inv):
                i=len(reviewer_calls)
                assert inv.role=="reviewer" and inv.repair_feedback_json is None
                assert inv.challenge_sha256==parsed[i]["challenge_sha256"]
                assert json.loads(inv.wire_json)["challenge_sha256"]==inv.challenge_sha256
                reviewer_calls.append(inv.operation_id)
                return reports[i]
            d=Driver(journal,author=Worker("in-session agent author",author),
                     reviewer=Worker("recorded context-isolated reviewer",reviewer),
                     challenge_ids=[p["challenge_id"] for p in parsed])
            out=d.run()
            assert len(author_calls)==len(reviewer_calls)==3
            state=out["journal_state"]
            assert state["phase"]=="nonpublishable_candidate" and state["repairs"]==2
            checks=[x for x in state["receipts"] if x["kind"]=="review"]
            assert [r["reported_blocker_count"] for r in checks]==[3,1,0]
            for check,(_,label) in zip(checks,fixtures):
                old=json.loads((TRIAL/f"{label}-review-check.json").read_text())
                assert check["check_sha256"]==old["check_sha256"]
            assert d.run()==out  # terminal run does not redispatch
        with Journal(journal_path,ledger) as journal:
            def must_not_call(_):
                raise AssertionError("terminal replay must not dispatch")
            # Two independent callable objects; terminal recovery should not call either.
            d=Driver(journal,author=Worker("in-session agent author",lambda x:must_not_call(x)),
                     reviewer=Worker("recorded context-isolated reviewer",lambda x:must_not_call(x)))
            assert d.run()==out
        return {"scope":"Historical open-development recorded-response worker replay; no new author or reviewer generation",
                "archive_sha256":snap["archive_sha"],"request_sha256":req["request_sha256"],
                "author_injected_calls":len(author_calls),"review_injected_calls":len(reviewer_calls),
                "actual_provider_calls":0,"reopened_terminal_no_dispatch":True,
                "all_original_review_check_hashes_exact":True,"driver_output":out,
                "private_journal_sha256":sha(Path(journal_path).read_bytes()),"publication_eligible":False}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",type=Path,required=True)
    parser.add_argument("--journal",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    if args.journal.exists():
        raise ValueError("refuse existing durable journal")
    result=replay(args.archive,args.journal)
    args.out.write_text(json.dumps(result,indent=2)+"\n")
