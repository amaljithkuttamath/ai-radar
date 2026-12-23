"""A single bad link or a source's stray HTML must not cost the reader the day's edition."""

import json
from datetime import datetime, timezone

import pytest

from distill import frontpage, synthesize

TODAY = f"{datetime.now(timezone.utc):%Y-%m-%d}"


def _user(**fields):
    row = {
        "id": "x:1",
        "title": "Tool",
        "url": "https://example.org/tool",
        "source": "Feed",
        "category": "releases",
        "score": 3,
        **fields,
    }
    return f"TODAY={TODAY}\n\nCANDIDATES_JSON\n" + json.dumps([row], indent=2)


@pytest.mark.parametrize(
    "fields",
    [
        {
            "summary": '<p><b><span style="x">TLDR</span></b> We introduce <a href="https://e.x/a">SEAM</a></p>'
        },
        {"summary": "word " * 46 + '<span style="white-space: pre-wrap;">cut off here</span>'},
        {"title": "The <datasette-lite> Web Component"},
        {"title": "See https://other.example/x now", "summary": "[a](https://other.example/y)"},
        {"summary": "&lt;script&gt;alert(1)&lt;/script&gt; text"},
    ],
)
def test_the_backup_edition_always_passes_the_publish_check(fields):
    user = _user(**fields)
    reason = "unexpected response shape from https://openrouter.ai/api/v1: {'error': '<b>x</b>'}"
    report = synthesize.degraded_banner("openai", reason) + synthesize.call_template("", user)
    synthesize.validate_report(report, user, 1)
    assert len(frontpage._items(frontpage._section(report, "Main list"))) == 1


def test_invented_secondary_links_are_removed_and_the_edition_survives():
    report = (
        f"# AI Radar — {TODAY}\n\n## Main list\n\n### [Tool](https://example.org/tool) · 3/5\n\n"
        "Try the [weights](https://fake.example/w) today.\n\n"
        "[Home](https://example.org/tool) · [Project](https://fake.example/p)\n"
    )
    fixed = synthesize.drop_unsupported_links(report, _user())
    synthesize.validate_report(fixed, _user(), 1)
    assert "Try the weights today." in fixed
    assert "Project" not in fixed


@pytest.mark.parametrize("lead", ["### ", "### 1. ", "**", "- ", ""])
def test_a_story_whose_own_link_is_invented_is_still_rejected(lead):
    report = f"# AI Radar — {TODAY}\n\n{lead}[Fake](https://fake.example/a) · 3/5\n"
    fixed = synthesize.drop_unsupported_links(report, _user())
    with pytest.raises(ValueError, match="unsupported URL"):
        synthesize.validate_report(fixed, _user(), 1)


def test_frontpage_reads_bare_link_stories_but_not_link_rows():
    body = "[Story](https://e.x/1) · 4/5  \nIt works. [GitHub](https://e.x/g)\n\n[Code](https://e.x/c) · [Page](https://e.x/p)\n"
    items = frontpage._items(body)
    assert [(i["title"], i["score"], i["blurb"]) for i in items] == [("Story", 4, "It works.")]


def test_frontpage_blurb_reads_the_new_story_format():
    body = "### [Story](https://e.x/1) · 4/5\n\nIt works.\n\n**Why it matters:** You can use it.\n"
    assert frontpage._items(body)[0]["blurb"] == "It works."
