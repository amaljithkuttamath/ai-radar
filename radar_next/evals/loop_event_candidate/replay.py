"""Replay existing open-development author trial; no new author/review or model call."""
import argparse
import json
from pathlib import Path

from radar_next.author_adapter import SYSTEM, build_request
from radar_next.ledger import Ledger, sha
from radar_next.loop.events import Journal, make_event

TRIAL = Path(__file__).resolve().parents[1] / "author-repair-trial"
ORIGINAL = TRIAL.parent / "in_session_author_dec30_proposal.json"


def replay(archive, journal_path):
    with Ledger(":memory:") as ledger:
        snapshot = ledger.import_archive(archive)
        request = build_request(ledger, snapshot["snapshot_id"])
        assert request["request_sha256"] == "495bac9eb97e3ec65c03050652d7b2b749a92844d00d758222f9ecbec1957a5e"
        with Journal(journal_path, ledger) as journal:
            assert journal.state()["phase"] == "await_snapshot"
            state = journal.append(make_event("snapshot", None, {
                "request":request, "author_protocol":SYSTEM+"\n", "claimed_author":"in-session agent author"}))
            fixtures = [(ORIGINAL,"original"), (TRIAL/"repaired-proposal.json","repaired"),
                        (TRIAL/"repair2-proposal.json","repair2")]
            for i,(proposal,label) in enumerate(fixtures, 1):
                report_path = TRIAL/f"{label}-review.json"
                report_text = report_path.read_bytes().decode()
                report = json.loads(report_text)
                state = journal.append(make_event("proposal",state["head"],{
                    "proposal_text":proposal.read_bytes().decode(),"challenge_id":report["challenge_id"],
                    "operation_id":f"fixture-proposal-{i}"}))
                state = journal.append(make_event("review",state["head"],{
                    "report_text":report_text,"operation_id":f"fixture-review-{i}"}))
                checker = json.loads((TRIAL/f"{label}-review-check.json").read_text())
                assert state["receipts"][-1]["check_sha256"] == checker["check_sha256"]
            assert state["phase"] == "nonpublishable_candidate" and state["repairs"] == 2
            assert [r["reported_blocker_count"] for r in state["receipts"] if r["kind"]=="review"] == [3,1,0]
        with Journal(journal_path, ledger) as journal:
            assert journal.state(expected_head=state["head"]) == state
        return {"scope":"Frozen Dec30 open-development replay, existing agent-authored proposals and context-isolated same-family reported reviews; no new model or reviewer calls",
                "archive_sha256":snapshot["archive_sha"],"request_sha256":request["request_sha256"],
                "journal_state":state,"journal_bytes_sha256":sha(Path(journal_path).read_bytes()),
                "reopened_state_exact":True,"provider_calls":0,"publication_eligible":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--journal",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    if args.journal.exists():
        raise ValueError("refuse overwriting a durable event journal")
    report=replay(args.archive,args.journal)
    args.out.write_text(json.dumps(report,indent=2)+"\n")
