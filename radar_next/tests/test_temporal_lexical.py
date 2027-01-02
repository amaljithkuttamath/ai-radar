import json

from radar_next.evals.temporal_lexical import aliases, parse_dates, temporal_rank


def record(oid, entity, title, day, text):
    return {
        "id": oid, "item_id": entity, "title": title, "body": text,
        "source": "test", "observed_at": f"{day}T12:00:00.000000+00:00",
        "raw_json": json.dumps({"links": {}, "signals": {}}),
    }


def test_date_parser_cross_year_and_explicit_future_filter():
    cutoff = "2027-01-01T18:00:00Z"
    assert parse_dates("From December 31 to January 1, as of 2027-01-02", cutoff) == [
        "2026-12-31", "2027-01-01",
    ]
    assert parse_dates("Compare 29 Dec 2026 and Jan. 1st, 2027", cutoff) == [
        "2026-12-29", "2027-01-01",
    ]


def test_alias_and_known_date_versions_without_candidate_ids():
    rows = [
        record("a", "ghrepo:team/bluewidget", "team/bluewidget — old version", "2026-12-30", "Old docs"),
        record("b", "ghrepo:team/bluewidget", "team/bluewidget — new version", "2026-12-31", "New docs"),
        record("c", "ghrepo:team/bluewidget", "team/bluewidget — latest version", "2027-01-01", "Latest docs"),
        record("noise", "arxiv:1234", "Old New Docs", "2026-12-31", "Compare old new docs"),
        record("future", "ghrepo:team/bluewidget", "team/bluewidget — future", "2027-01-02", "Future docs"),
    ]
    cutoff = "2027-01-01T18:00:00Z"
    assert "bluewidget" in aliases(rows[0])
    ranked = temporal_rank(rows, "Did the Blue Widget docs change from December 30 to December 31?", cutoff)
    assert ranked[:2] == ["a", "b"]
    assert "future" not in ranked
    assert len(ranked) == len(set(ranked))


def test_undated_non_temporal_query_diversifies_entity_groups():
    rows = [
        record("a", "repo:alpha", "Visual classifier", "2026-12-30", "visual classifier"),
        record("b", "repo:alpha", "Visual classifier", "2026-12-31", "visual classifier"),
        record("c", "repo:other", "Visual classifier system", "2026-12-31", "visual classifier"),
    ]
    ranked = temporal_rank(rows, "visual classifier", "2027-01-01T18:00:00Z")
    entities = {row["id"]: row["item_id"] for row in rows}
    assert entities[ranked[0]] != entities[ranked[1]]
    assert len(ranked) == 3


def test_no_observation_on_requested_day_cannot_return_future():
    rows = [
        record("a", "paper:alpha", "Widget model", "2026-12-31", "earlier observation"),
        record("future", "paper:alpha", "Widget model", "2027-01-02", "future observation"),
    ]
    assert temporal_rank(rows, "Was Widget model captured January 1?", "2027-01-01T18:00:00Z") == ["a"]
