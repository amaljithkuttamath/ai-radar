import copy
import json
from pathlib import Path

import pytest

from radar_next.source_coverage import analyze, cross_day


def fixture():
    rows=[
      {"id":"arxiv:a","source":"arXiv cs.AI","url":"https://arxiv.org/abs/a","category":"research",
       "published":"2030-01-01T08:00:00Z","raw_summary":"abstract","signals":{"hf_upvotes":2}},
      {"id":"blog:b","source":"Example Blog","url":"https://example.org/b","category":"releases",
       "published":None,"raw_summary":"","signals":{}},
    ]
    m={"item_ids":[r["id"] for r in rows],"item_count":2,"finished_at":"2030-01-01T10:00:00Z",
       "started_at":"2030-01-01T09:00:00Z","window":"48h","status":"ok","collectors":[
       {"collector":"arxiv","written":1,"status":"ok","sources":[{"source":"cs.AI","status":"ok","items":120}]},
       {"collector":"hf_papers","written":1,"status":"ok","sources":[{"source":"2030-01-01","status":"ok","items":1}]},
       {"collector":"lab_blogs","written":1,"status":"ok","sources":[{"source":"Example Blog","status":"ok","items":1},
        {"source":"Empty blog","status":"ok","items":0}]}]}
    return m,rows


def test_empty_cap_and_missing_fields_are_diagnostics_not_failure():
    m,rows=fixture()
    a=analyze(m,rows)
    assert a["collection_status"]=="ok"
    assert a["external_coverage"]=="unassessed"
    assert "source_count_at_or_above_configured_default_cap" in a["source_lane_census"][0]["flags"]
    assert a["source_lane_census"][-1]["flags"]==["successful_empty"]
    assert a["archive_row_source_census"]["Example Blog"]["missing_or_invalid_published"]==1
    assert a["archive_row_source_census"]["Example Blog"]["blank_summary"]==1
    assert a["metadata_merge_diagnostic"]["inferred_overlap_hf_arxiv"]==1
    assert a["metadata_merge_diagnostic"]["arxiv_labeled_rows_with_hf_signals"]==1


def test_refuse_mismatched_memberships_and_duplicate_ids():
    m,rows=fixture()
    for wrong in [m|{"item_count":3},m|{"item_ids":["arxiv:a","arxiv:a","blog:b"]}]:
        with pytest.raises(ValueError,match="membership"):
            analyze(wrong,rows)


def test_cross_day_query_category_changes_not_automatically_body_changes():
    m,rows=fixture()
    one=analyze(m,rows)
    other=copy.deepcopy(rows)
    other[0]["source"]="arXiv cs.RO"
    two=analyze(m|{"finished_at":"2030-01-02T10:00:00Z"},other)
    result=cross_day([one,two],[rows,other])
    flip=result["source_label_changes"][0]
    assert flip["item_id"]=="arxiv:a"
    assert len({v["body_sha256"] for v in flip["observations"]})==1
    assert result["external_coverage"]=="unassessed"


def test_frozen_five_day_census_counts():
    path=Path(__file__).resolve().parents[1]/"evals/source_coverage_audit/census.json"
    c=json.loads(path.read_text())
    assert [v["item_count"] for v in c["days"]]==[132,555,572,595,590]
    assert c["cross_day"]["observations"]==2444
    assert c["cross_day"]["unique_item_ids"]==1979
    assert len(c["cross_day"]["source_label_changes"])==9
    flags=[f for d in c["days"] for lane in d["source_lane_census"] for f in lane["flags"]]
    assert flags.count("successful_empty")==111
    assert flags.count("source_count_at_or_above_configured_default_cap")==14
    assert flags.count("source_failed_or_degraded")==5
    assert sum(d["metadata_merge_diagnostic"]["arxiv_labeled_rows_with_hf_signals"] for d in c["days"])==45
