import json

import pytest

from radar_next.evals.temporal_lexical_v2 import direct_alias_strength, parse_dates, parse_intent, temporal_rank


CUTOFF = "2027-01-01T18:00:00Z"


def row(oid, item_id, title, day, text):
    return {"id": oid, "item_id": item_id, "title": title, "body": text,
            "source": "test", "observed_at": day + "T12:00:00.000000+00:00",
            "raw_json": json.dumps({"links": {}, "signals": {}})}


def versions():
    return [
        row("old", "repo:team/bluewidget", "BlueWidget: visual model", "2026-12-28", "bluewidget image experiment"),
        row("middle", "repo:team/bluewidget", "BlueWidget: visual model", "2026-12-30", "bluewidget image experiment"),
        row("new", "repo:team/bluewidget", "BlueWidget: visual model", "2026-12-31", "bluewidget image experiment"),
        row("future", "repo:team/bluewidget", "BlueWidget: visual model", "2027-01-02", "bluewidget image experiment"),
    ]


@pytest.mark.parametrize("question,expected", [
    ("latest Blue Widget", ["new", "middle", "old"]),
    ("first Blue Widget", ["old", "middle", "new"]),
    ("first and latest Blue Widget", ["old", "new", "middle"]),
    ("what changed in Blue Widget between Dec 28–31?", ["old", "new", "middle"]),
    ("what changed in Blue Widget between 28-31 Dec?", ["old", "new", "middle"]),
    ("latest BlueWidget as of 2026/12/30", ["middle", "old"]),
    ("BlueWidget on 2026/12/31", ["new"]),
    ("BlueWidget on January 1", []),
    ("BlueWidget after December 30", ["new"]),
    ("BlueWidget before December 30", ["old"]),
    ("BlueWidget on 2027/01/02", []),
])
def test_explicit_temporal_intent(question, expected):
    assert temporal_rank(versions(), question, CUTOFF) == expected


def test_date_parser_support_and_ambiguity():
    assert parse_dates("between December 28–31, 2026", CUTOFF) == ["2026-12-28", "2026-12-31"]
    assert parse_dates("compare Dec 31 and January 1", CUTOFF) == ["2026-12-31", "2027-01-01"]
    assert parse_dates("observe 2026/12/30", CUTOFF) == ["2026-12-30"]
    assert parse_dates("observe 31/12/2026", CUTOFF) == ["2026-12-31"]
    assert parse_dates("observe 12/31/2026", CUTOFF) == ["2026-12-31"]
    assert parse_dates("observe Feb 29", CUTOFF) == ["2024-02-29"]
    assert parse_dates("observe Feb 29", "2101-03-01T12:00:00Z") == ["2096-02-29"]
    assert parse_intent("BlueWidget on 01/02/2027", CUTOFF).error
    assert parse_intent("BlueWidget on 2026/02/31", CUTOFF).error
    assert parse_intent("BlueWidget between Dec 31–28", CUTOFF).error
    assert parse_intent("BlueWidget between Dec 28", CUTOFF).error
    assert temporal_rank(versions(), "BlueWidget on 01/02/2027", CUTOFF) == []


def test_alias_boundaries_and_short_versions():
    long = row("a", "repo:team/bluewidget", "BlueWidget: experiment", "2026-12-30", "image model")
    short = row("b", "paper:example", "GLM-5.4: model report", "2026-12-30", "language model")
    longer = row("c", "paper:another", "GLM-5.40: model report", "2026-12-31", "language model")
    assert direct_alias_strength([long], "blue widget") == len("bluewidget")
    assert direct_alias_strength([long], "superbluewidget") == 0
    assert direct_alias_strength([long], "bluewidgets") == 0
    assert direct_alias_strength([short], "GLM5.4") == len("glm54")
    assert direct_alias_strength([longer], "GLM5.4") == 0
    assert temporal_rank([short, longer], "latest GLM5.4", CUTOFF)[0] == "b"


def test_alias_only_requires_content_when_additional_request_present():
    rows = [
        row("a", "repo:bluewidget", "BlueWidget: report", "2026-12-30", "image model"),
        row("b", "repo:other", "Evidence", "2026-12-30", "pricing analysis"),
        row("c", "repo:third", "Other", "2026-12-30", "unrelated"),
    ]
    assert temporal_rank(rows, "Blue Widget", CUTOFF) == ["a"]
    ranked = temporal_rank(rows, "Blue Widget pricing", CUTOFF)
    assert "a" not in ranked
    assert "c" not in ranked
    assert temporal_rank(rows, "What changed on 2026/12/30?", CUTOFF) == []


def test_multiple_aliases_not_treated_as_conflicting_content():
    rows = [
        row("a", "repo:bluewidget", "BlueWidget: report", "2026-12-30", "image model"),
        row("b", "repo:greenwidget", "GreenWidget: report", "2026-12-30", "different architecture"),
    ]
    assert set(temporal_rank(rows, "Compare Blue Widget and Green Widget", CUTOFF)) == {"a", "b"}


def test_absolute_cutoff_enforced():
    rows = versions() + [row("same-day-future", "repo:team/bluewidget", "BlueWidget: visual model", "2027-01-01",
                             "image model")]
    rows[-1]["observed_at"] = "2027-01-01T19:00:00+00:00"
    ranked = temporal_rank(rows, "latest BlueWidget", CUTOFF)
    assert "same-day-future" not in ranked and "future" not in ranked
    assert len(ranked) == len(set(ranked))
