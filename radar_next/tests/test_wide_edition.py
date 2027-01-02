import copy
import json
import zipfile

import pytest

from radar_next.ledger import Ledger
from radar_next.wide_edition import build_item, temporal


BODY = "We test 90 tasks in a controlled benchmark. The source reports 42% completion."
FUTURE = "We will release the code later."


def archive(tmp_path, day, body, kind="arXiv cs.AI"):
    raw = {"id":"arxiv:test", "title":"Controlled test", "source":kind, "category":"research",
           "url":"https://arxiv.org/abs/0000.12345", "fetched":f"2030-01-{day:02}T10:00:00Z",
           "published":"2030-01-01T08:00:00Z", "raw_summary":body,
           "links":{"code":"https://example.org/repo"}}
    path = tmp_path / f"{day}-{kind.replace(' ','')}.zip"
    with zipfile.ZipFile(path,"w") as z:
        z.writestr(f"raw/research/2030-01-{day:02}/a.json",json.dumps(raw))
        z.writestr("collection.json",json.dumps({"version":1,"finished_at":f"2030-01-{day:02}T10:01:00Z",
                   "status":"degraded","collectors":[],"item_count":1,"item_ids":[raw["id"]]}))
    return path


def make_spec(row):
    return {"item_id": row["item_id"], "expected_body_sha256":row["body_sha"], "label":"Controlled test",
            "topic":"Evaluation","template":"On {scope}, authors report {result}. Verify the limitations and actual outcome of this source report on an approved workload before deciding.",
            "facts":[{"id":"scope","role":"scope","anchor":"90 tasks in a controlled benchmark","value":"90 tasks in a controlled benchmark"},
                     {"id":"result","role":"result","anchor":"42% completion","value":"42% completion"}],
            "practical_links":[{"label":"Code","url":"https://example.org/repo"}]}


def test_exact_slots_links_and_prior(tmp_path):
    with Ledger(tmp_path/"db") as db:
        old=db.import_archive(archive(tmp_path,1,BODY))
        new=db.import_archive(archive(tmp_path,2,BODY))
        row=db.observations(new["snapshot_id"])[0]
        spec=make_spec(row)
        spec["same_body_prior_snapshot_id"]=old["snapshot_id"]
        item=build_item(db,new["snapshot_id"],new["completed_at"],spec)
        assert item["temporal_relation"]["relation"]=="exact_same_captured_body"
        assert len(item["receipts"])==2
        assert item["practical_links"][0]["live_access"]=="unverified"
        assert "90 tasks" in item["text"] and "42%" in item["text"]
        for rec in item["receipts"]:
            assert rec["value"] in row["body"][rec["start"]:rec["end"]]
        with pytest.raises(ValueError,match="must precede"):
            temporal(db,new["snapshot_id"],row,new["snapshot_id"])


def test_reject_literal_numbers_unbound_and_unseen_url(tmp_path):
    with Ledger(tmp_path/"db") as db:
        curr=db.import_archive(archive(tmp_path,1,BODY))
        row=db.observations(curr["snapshot_id"])[0]
        bad=make_spec(row)
        bad["template"]+=" Cost is 100 dollars."
        with pytest.raises(ValueError,match="exact source fact"):
            build_item(db,curr["snapshot_id"],curr["completed_at"],bad)
        bad=make_spec(row)
        bad["practical_links"]=[{"label":"Invented","url":"https://example.org/missing"}]
        with pytest.raises(ValueError,match="not captured"):
            build_item(db,curr["snapshot_id"],curr["completed_at"],bad)


def test_reject_missing_future_qualifier(tmp_path):
    with Ledger(tmp_path/"db") as db:
        curr=db.import_archive(archive(tmp_path,1,BODY+" "+FUTURE))
        row=db.observations(curr["snapshot_id"])[0]
        bad=make_spec(row)
        with pytest.raises(ValueError,match="future availability"):
            build_item(db,curr["snapshot_id"],curr["completed_at"],bad)
        okay=copy.deepcopy(bad)
        okay["template"]+=" {future}"
        okay["facts"].append({"id":"future","role":"availability","anchor":FUTURE,"value":FUTURE})
        assert FUTURE in build_item(db,curr["snapshot_id"],curr["completed_at"],okay)["text"]


def test_community_cannot_be_used_as_research(tmp_path):
    with Ledger(tmp_path/"db") as db:
        curr=db.import_archive(archive(tmp_path,1,BODY,"Hacker News"))
        row=db.observations(curr["snapshot_id"])[0]
        with pytest.raises(ValueError,match="community activity"):
            build_item(db,curr["snapshot_id"],curr["completed_at"],make_spec(row))


def test_later_audit_must_not_impersonate_frozen_evidence():
    from radar_next.wide_edition import validate_post_audit, audit_html
    result = {"snapshot_id": "snapshot", "edition":"2030-01-01", "deep_packet_sha256":"deep",
              "deep":[{"id":"a"}], "sections":[{"items":[{"item_id":"b"}]}]}
    source = {"label":"Full text","url":"https://arxiv.org/html/1234.5v1"}
    audit = {"schema_version":1,"historical_snapshot_id":"snapshot","deep_packet_sha256":"deep",
             "observed_date":"2030-01-02","frozen_archive_evidence":False,"publication_eligible":False,
             "deep_notes":[{"id":"a","title":"Deep A","text":"Later qualification.","sources":[source]}],
             "discovery_notes":[{"id":"b","title":"Note B","text":"Later source check.","sources":[source]}]}
    validate_post_audit(result,audit)
    assert "Not frozen abstract receipts" in audit_html(audit,deep=True)
    for key,value in (("observed_date","2030-01-01"),("frozen_archive_evidence",True),
                      ("publication_eligible",True),("deep_packet_sha256","other")):
        altered=copy.deepcopy(audit)
        altered[key]=value
        with pytest.raises(ValueError,match="separate"):
            validate_post_audit(result,altered)
    altered=copy.deepcopy(audit)
    altered["discovery_notes"][0]["id"]="unrelated"
    with pytest.raises(ValueError,match="unrelated"):
        validate_post_audit(result,altered)
