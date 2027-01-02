import json

from radar_next.captured_change_triage import build_triage
from radar_next.ledger import Ledger, canonical, sha
from radar_next.tests.test_material_changes import archive, record, scenario as scenario


def test_projection_all_changes_and_exact_hashes(scenario):
    ledger,ids,_=scenario
    report=build_triage(ledger,ids)
    assert report==build_triage(ledger,list(reversed(ids)))
    assert report["counts"]["body_hash_changed_transitions"]==7
    assert report["counts"]["all_changed_transitions"]==8
    assert report["counts"]["metadata_only_changed_transitions"]==1
    assert report["report_sha256"]==sha(canonical({k:v for k,v in report.items() if k!="report_sha256"}))
    for change in report["body_changes"]:
        for comparison in ("word_change_receipts","character_change_receipts"):
            diff=change.get(comparison)
            if not diff:
                continue
            for op in diff["operations_receipts"]:
                for side in ("old","new"):
                    ref=change[side]
                    body=ledger.observation(ref["snapshot_id"],ref["observation_id"])["body"]
                    receipt=op[side]
                    value=body[receipt["start"]:receipt["end"]]
                    assert sha(value.encode())==receipt["sha256"]
                    if "exact_short_excerpt" in receipt:
                        assert receipt["exact_short_excerpt"]==value
    assert "https://example.org/x?width=2000" not in json.dumps(report)
    assert not report["publication_eligible"]
    assert report["external_coverage"]=="unassessed"


def test_gap_and_unobserved_is_not_deletion(scenario):
    ledger,ids,_=scenario
    r=build_triage(ledger,ids)
    gap=next(x for x in r["body_changes"] if x["item_id"]=="arxiv:gap")
    assert gap["gap_snapshot_count"]==1
    assert r["counts"]["not_observed_latest_existence_unknown"]>0
    cutoff="2030-01-02T12:30:00Z"
    early=build_triage(ledger,ids,as_of=cutoff)
    assert early==build_triage(ledger,ids[:2],as_of=cutoff)
    assert "arxiv:future" not in json.dumps(early)
    assert early["missing_membership_note"].startswith("No current membership is not external deletion")


def test_unicode_units_negation_withdrawn_and_title_only(tmp_path):
    a,b="2030-01-01","2030-01-02"
    r1=[
        record("arxiv:unicode",a,"Author claims −６２% GPU time improvement, tested on 10 tasks."),
        record("arxiv:unit",a,"A measured latency was 62% GPU time, under stated conditions."),
        record("arxiv:negative",a,"The method uses 62% of GPU time and remains available."),
        record("arxiv:withdraw",a,"An initial method is described in this captured text."),
        record("arxiv:title",a,"The captured body is the same."),
        record("arxiv:label",a,"The captured body is the same."),
    ]
    r2=[
        record("arxiv:unicode",b,"Author claims −６３% GPU time improvement, tested on 10 tasks."),
        record("arxiv:unit",b,"A measured latency was 62% wall-clock time, under stated conditions."),
        record("arxiv:negative",b,"The method does not use 62% of GPU time and remains available."),
        record("arxiv:withdraw",b,"The authors say they withdraw the recommendation in this captured text."),
        record("arxiv:title",b,"The captured body is the same.",title="New title"),
        record("arxiv:label",b,"The captured body is the same.",source="arXiv cs.CL"),
    ]
    with Ledger(":memory:") as ledger:
        ids=[ledger.import_archive(archive(tmp_path/f"{i}.zip",day,rs))["snapshot_id"] for i,(day,rs) in enumerate([(a,r1),(b,r2)])]
        result=build_triage(ledger,ids)
    assert result["counts"]["body_hash_changed_item_ids"]==4
    assert result["counts"]["metadata_only_changed_transitions"]==2
    changes={x["item_id"]:x for x in result["body_changes"]}
    assert changes["arxiv:unicode"]["reader_review_candidate"]=="numeric_or_unit_tokens"
    assert {"token":"−６２%","count":1} in changes["arxiv:unicode"]["numeric_token_delta"]["removed_examples"]
    assert changes["arxiv:unit"]["numeric_token_delta"]["same_ordered_sequence"]
    assert changes["arxiv:unit"]["standalone_unit_delta"]["sequence_changed"]
    assert changes["arxiv:negative"]["reader_review_candidate"]=="scope_or_negation_markers"
    assert changes["arxiv:negative"]["material_significance"]=="unassessed"
    assert changes["arxiv:withdraw"]["reader_review_candidate"]=="scope_or_negation_markers"
    assert all(x["new"]["version"]["status"]=="unknown_or_unversioned_locator" for x in changes.values())
    by={x["item_id"]:x for x in result["metadata_only_changes"]}
    assert by["arxiv:title"]["metadata_fields_changed"]==["title"]
    assert by["arxiv:label"]["metadata_fields_changed"]==["source_label"]


def test_version_locator_unverified_and_no_nonpaper_excerpt(tmp_path):
    a,b="2030-01-01","2030-01-02"
    with Ledger(":memory:") as ledger:
        ids=[]
        for day,word,version in [(a,"old","v1"),(b,"new","v2")]:
            row=record("arxiv:3001.12345",day,f"Long captured {word} wording with many additional words.",url="https://arxiv.org/abs/3001.12345"+version)
            other=record("ghrepo:synthetic/repo",day,f"Long captured {word} wording with many additional words.",
                         source="GitHub Search",url="https://github.com/synthetic/repo")
            ids.append(ledger.import_archive(archive(tmp_path/f"{day}.zip",day,[row,other]))["snapshot_id"])
        report=build_triage(ledger,ids)
    changes={x["item_id"]:x for x in report["body_changes"]}
    assert changes["arxiv:3001.12345"]["new"]["version"]["captured_locator_version_label"]=="v2"
    assert not changes["arxiv:3001.12345"]["new"]["version"]["contemporaneous_source_version_authenticated"]
    assert "exact_short_excerpt" not in json.dumps(changes["ghrepo:synthetic/repo"])


def test_brief_preserves_all_changed_ids(scenario):
    from radar_next.captured_change_triage import brief
    ledger,ids,_=scenario
    full=build_triage(ledger,ids)
    result=brief(full)
    assert result["all_changed_exact_item_ids"]==sorted({r["item_id"] for r in full["body_changes"]+full["metadata_only_changes"]})
    assert len(result["body_changes"])==len(full["body_changes"])
    assert result["full_report_sha256"]==full["report_sha256"]
    assert result["brief_sha256"]==sha(canonical({k:v for k,v in result.items() if k!="brief_sha256"}))
