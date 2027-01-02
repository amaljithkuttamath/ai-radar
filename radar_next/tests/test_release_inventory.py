"""Synthetic metadata-only census and owner-private output protections."""
import json

import pytest

from radar_next.ledger import Ledger, canonical, sha
from radar_next.release_inventory import census,write_private
from radar_next.tests.test_material_changes import archive,record


def item(item_id,day,source,*,category="releases",published=None,created=None,**extra):
    return record(item_id,day,body="PRIVATE BODY NEVER EXPORT",title="PRIVATE TITLE NEVER EXPORT",
                  source=source,category=category,url="https://example.invalid/?token=LOCATOR_SECRET",
                  published=published,created=created,**extra)


def test_census_exact_identity_gap_and_safe_groups(tmp_path):
    days=["2030-01-01","2030-01-02","2030-01-03"]
    a,b,c=days
    opaque="blog:https://example.invalid/?token=OPAQUE_ID_SECRET"
    gh="ghrepo:owner/repo"
    hf="hfmodel:owner/model"
    first=[
        item(gh,a,"GitHub Search",published=a+"T10:00:00Z",created="2029-12-01T10:00:00Z"),
        item(hf,a,"HF Trending Models",published="2029-12-01T10:00:00Z",created="2029-12-01T10:00:00Z"),
        item(opaque,a,"Anthropic News"),
        item("arxiv:3001.12345",a,"arXiv cs.AI",category="research"),
        item("blog:opaque-other",a,"UNTRUSTED SOURCE LABEL SECRET",category="hardware"),
    ]
    second=[
        item(gh,b,"GitHub Search",published=b+"T10:00:00Z",created="2029-12-01T10:00:00Z"),
        item(opaque,b,"Anthropic News"),
        item("hn:123",b,"Hacker News",published=b+"T09:00:00Z"),
    ]
    third=[item(hf,c,"HF Trending Models",published="2029-12-01T10:00:00Z",created="2029-12-01T10:00:00Z")]
    with Ledger(":memory:") as ledger:
        ids=[ledger.import_archive(archive(tmp_path/f"{day}.zip",day,rows))["snapshot_id"]
             for day,rows in zip(days,[first,second,third])]
        aggregate,index=census(ledger,ids,as_of=c+"T12:30:00Z")
        assert (aggregate,index)==census(ledger,list(reversed(ids)),as_of=c+"T12:30:00Z")
        early,_=census(ledger,ids,as_of=b+"T12:30:00Z")
        assert early["release_inventory"]["memberships"]==7
    m=aggregate["release_inventory"]
    assert m["memberships"]==8 and m["distinct_exact_identities"]==5
    assert m["first_seen_in_selected_window"]==5 and m["reobserved_contiguous"]==2 and m["reobserved_after_gap"]==1
    assert aggregate["all_selected_memberships"]==9 and aggregate["excluded_memberships"]=={"paper_metadata":1}
    assert aggregate["by_capture_lane"]["repository_activity_proxy"]["memberships"]==2
    assert aggregate["by_capture_lane"]["model_registry_trending_proxy"]["reported_published_timestamp_states"]=={"older_than_48h":2}
    assert aggregate["by_capture_lane"]["configured_vendor_page_metadata"]["reported_published_timestamp_states"]=={"explicit_null":2}
    assert aggregate["by_source_label"]["unrecognized_source"]["memberships"]==1
    assert aggregate["by_category"]["hardware"]["memberships"]==1
    assert aggregate["actual_product_launch_count"]=="unassessed"
    assert not aggregate["publication_eligible"]
    raw=json.dumps(aggregate)
    private=json.dumps(index)
    for forbidden in ("PRIVATE BODY","PRIVATE TITLE","LOCATOR_SECRET","OPAQUE_ID_SECRET","UNTRUSTED SOURCE LABEL SECRET"):
        assert forbidden not in raw and forbidden not in private
    assert gh not in raw and hf not in raw and "hn:123" not in raw
    by={x["identity_sha256"]:x for x in index["identities"]}
    assert len(by)==5 and by[sha(opaque.encode())]["owner_private_safe_identifier"] is None
    assert by[sha(gh.encode())]["owner_private_safe_identifier"]==gh
    assert len(by[sha(hf.encode())]["captures"])==2
    assert aggregate["aggregate_sha256"]==sha(canonical({k:v for k,v in aggregate.items() if k!="aggregate_sha256"}))
    assert index["index_sha256"]==sha(canonical({k:v for k,v in index.items() if k!="index_sha256"}))


def test_temporal_metadata_distinct_missing_null_invalid_future_and_48h(tmp_path):
    day="2030-01-03"
    items=[
        item("ghrepo:x/a",day,"GitHub Search",published="2030-01-01T12:00:00Z",created="2029-12-01T12:00:00Z"),
        item("ghrepo:x/b",day,"GitHub Search",published="2030-01-03T12:00:01Z",created="2030-01-03T12:00:01Z"),
        item("ghrepo:x/c",day,"GitHub Search",published="",created="PRIVATE INVALID CREATED FIELD"),
        item("ghrepo:x/d",day,"GitHub Search"),
        item("ghrepo:x/e",day,"GitHub Search"),
    ]
    items[-1].pop("published")
    items[-1].pop("created")
    with Ledger(":memory:") as ledger:
        sid=ledger.import_archive(archive(tmp_path/"a.zip",day,items))["snapshot_id"]
        aggregate,private=census(ledger,[sid],as_of=day+"T12:30:00Z")
    assert aggregate["release_inventory"]["reported_published_timestamp_states"]=={
        "within_48h_of_capture":1,"future_vs_capture":1,"invalid_or_unrecognized_timestamp":1,
        "explicit_null":1,"absent_field":1}
    assert aggregate["release_inventory"]["reported_created_timestamp_states"]=={
        "older_than_48h":1,"future_vs_capture":1,"invalid_or_unrecognized_timestamp":1,
        "explicit_null":1,"absent_field":1}
    assert "PRIVATE INVALID CREATED FIELD" not in json.dumps(private)
    assert aggregate["recognized_dedicated_release_event_lane_memberships"]==0


def test_owner_private_exclusive_file_refuses_unsafe_destinations(tmp_path):
    # Current executor has mounted Git ancestor guards in writable roots.
    # Exercise refusal deterministically; never bypass with a new private index.
    repo=tmp_path/"repo"
    repo.mkdir(mode=0o700)
    (repo/".git").mkdir()
    target=repo/"index.json"
    with pytest.raises(ValueError,match="Git checkout"):
        write_private(target,b'{"test":"private"}\n')
    assert not target.exists()
    shared=tmp_path/"shared"
    shared.mkdir(mode=0o755)
    with pytest.raises(ValueError):
        write_private(shared/"index.json",b"no")
    assert not (shared/"index.json").exists()
    alias=tmp_path/"alias"
    alias.symlink_to(repo,target_is_directory=True)
    with pytest.raises(ValueError):
        write_private(alias/"index.json",b"no")
    assert not target.exists()


@pytest.mark.parametrize("published",["not-a-date", True, 1234, ["bad"]])
def test_truthy_malformed_legacy_publication_rejected_at_ingest(tmp_path,published):
    # Existing Ledger import validates its published timestamp before census.
    # Do not reconstruct or bypass rejected legacy records; invalid category
    # only describes accepted metadata (e.g. empty strings or strict-format mismatch).
    row=item("ghrepo:x/invalid","2030-01-01","GitHub Search",published=published)
    with Ledger(":memory:") as ledger:
        with pytest.raises((ValueError,TypeError,AttributeError)):
            ledger.import_archive(archive(tmp_path/"bad.zip","2030-01-01",[row]))


def test_recent_creation_memberships_not_distinct_creations(tmp_path):
    a,b="2030-01-01","2030-01-02"
    created=a+"T11:00:00Z"
    rows=[
        [item("ghrepo:x/a",a,"GitHub Search",created=created),
         item("hfmodel:x/model",a,"HF Trending Models",created=created)],
        [item("ghrepo:x/a",b,"GitHub Search",created=created)],
    ]
    with Ledger(":memory:") as ledger:
        ids=[ledger.import_archive(archive(tmp_path/f"{day}.zip",day,rs))["snapshot_id"] for day,rs in zip([a,b],rows)]
        result,_=census(ledger,ids,as_of=b+"T12:30:00Z")
    assert result["release_inventory"]["reported_created_timestamp_states"]["within_48h_of_capture"]==3
    assert result["release_inventory"]["reported_created_timestamp_distinct_identity_counts"]["within_48h_of_capture"]==2
    group=result["by_capture_lane"]["repository_activity_proxy"]
    assert group["reported_created_timestamp_states"]["within_48h_of_capture"]==2
    assert group["reported_created_timestamp_distinct_identity_counts"]["within_48h_of_capture"]==1
