import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("generic_intent_render", HERE / "render.py")
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


def test_pinned_aggregate_and_render():
    d = r.read()
    assert d["queries"] == 8 and d["missing_source_slots"] == 4
    assert d["intended_at_cutoff"] == d["direct_queries_at_cutoff"] == {"1": 4, "3": 7, "5": 7, "10": 7}
    assert d["partial_queries_at_cutoff"] == {"1": 2, "3": 6, "5": 8, "10": 8}
    assert d["overall_relevance"] == {"direct": 9, "partial": 39, "none": 32, "unknown": 0}
    assert d["other_retrieved_relevance"]["direct"] == 2
    assert d["intended_not_selected"] == 1 and d["truncated_candidate_pairs"] == 71
    output = r.render(d)
    assert output == (HERE / "section.html").read_text()
    assert "not a paired ranker comparison" in output and "not whole-document relevance" in output
    assert "Direct and partial query counts can overlap" in output
    assert "rank 15 was not graded" in output
    assert "https://" not in output and "<script" not in output
    assert "/tmp/" not in json.dumps(d) and "https://" not in json.dumps(d)
