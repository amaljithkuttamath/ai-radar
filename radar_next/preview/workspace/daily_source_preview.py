"""Render the supplied selective Jan 2 source preview locally; no fetching or sending."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
START = "<!-- GENERATED DAILY SOURCE PREVIEW START -->"
END = "<!-- GENERATED DAILY SOURCE PREVIEW END -->"
MANIFEST_SHA = "8b606a93443207c24dcbe9783bf6fbd04cb36c799c6785245379064ff1cc4247"
PUBLIC_LINKS = frozenset({
    "https://github.com/sgl-project/sglang/pull/63981",
    "https://docs.sglang.io/cookbook/diffusion/SandAI/MAGI-2#prepare-the-checkpoint",
    "https://github.com/NousResearch/hermes-agent/releases/tag/canary.20270101T192859Z-v1.1.3",
    "https://github.com/anomalyco/opencode/releases/tag/cli-rs-v0.1.0-preview.12",
    "https://github.com/ggml-org/llama.cpp/releases/tag/b13894",
    "https://github.com/ggml-org/llama.cpp/releases/tag/b13895",
    "https://huggingface.co/blog/cahlen/confrac-320m-v12",
    "https://github.com/cahlen/confrac/blob/main/runs/evalplus_v12_results.json",
    "https://huggingface.co/blog/TOTS-SLM/tots-97m-from-scratch",
    "https://info.arxiv.org/help/availability.html",
})


def esc(value):
    return html.escape(value, quote=True)


def manifest():
    raw = (HERE / "daily_source_preview.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA:
        raise ValueError("Pinned source preview changed. Review facts and update the pin deliberately.")
    data = json.loads(raw)
    assert data["schema_version"] == 2
    assert [i["id"] for i in data["items"]] == ["magi2", "hermes", "opencode", "llamacpp"]
    assert [r["id"] for r in data["research"]] == ["confrac", "tots"]
    links = [source for item in data["research"] + data["items"] for source in item["sources"]] + [data["coverage_source"]]
    assert len(links) == len(PUBLIC_LINKS) and {x["url"] for x in links} == PUBLIC_LINKS
    for source in links:
        u = urlsplit(source["url"])
        assert u.scheme == "https" and not u.username and not u.password and not u.query
        assert source["label"]
    assert data["previous"]["url"] == "/research/jan1-brief/"
    assert data["archive_context_link"]["url"] == "explorer/"
    return data


def link(source):
    return f'<a href="{esc(source["url"])}">{esc(source["label"])}</a>'


def sources(item):
    return '<p class="citations">' + ' · '.join(link(src) for src in item["sources"]) + '</p>'


def plot(bench, email=False):
    """Fixed zero-to-total axis; arithmetic and accessible text share inputs."""
    total = bench["total"]
    rows = []
    for row in bench["rows"]:
        solved = row["passed"]
        if not 0 <= solved <= total or total <= 0:
            raise ValueError("Invalid solved-task denominator")
        pct = f"{solved / total:.2%}"
        rows.append(
            f'<div class="bar-row"><div><span>{esc(row["label"])}</span> '
            f'<b>{solved}/{total} <small>({pct})</small></b></div>'
            f'<div aria-hidden="true" class="bar-track"><i style="width:{pct}"></i></div></div>'
        )
    if email:
        return (
            '<div class="email-benchmark"><p><b>' + esc(bench["label"]) + '</b></p>'
            + ''.join(
                f'<p>{esc(row["label"])}: {row["passed"]}/{total} ({row["passed"] / total:.2%})</p>'
                for row in bench["rows"]
            ) + '</div>'
        )
    return (
        '<figure class="folio-plot"><figcaption>' + esc(bench["label"])
        + '</figcaption>' + ''.join(rows)
        + f'<p class="plot-axis" aria-hidden="true"><span>0</span> <span>{total} tasks</span></p></figure>'
    )


def checkpoint(selection):
    cells = []
    for row in selection["rows"]:
        cells.append(
            f'<div><dt>{esc(row["name"])}</dt><dd><strong>{esc(row["loss"])}</strong> '
            f'<span>{esc(row["verdict"])}</span></dd></div>'
        )
    return ('<figure class="folio-plot checkpoint"><figcaption>' + esc(selection["label"])
            + '</figcaption><dl>' + ''.join(cells) + '</dl></figure>')


def research(item):
    graph = ""
    if "selection" in item:
        graph = checkpoint(item["selection"])
    return (
        f'<article class="research-story" id="daily-{esc(item["id"])}">'
        f'<p class="eyebrow">{esc(item["project"])} <span> / {esc(item["event"])}</span></p>'
        f'<h3>{esc(item["title"])}</h3><div class="research-body">'
        f'<div><p class="answer">{esc(item["finding"])}</p><p class="resources">{esc(item["resources"])}</p>'
        f'{graph}</div><div class="interpretation"><p><b>Why it matters:</b> {esc(item["why"])}</p>'
        f'<p><b>Limit:</b> {esc(item["limit"])}</p>{sources(item)}</div></div></article>'
    )


def engineering(item, position):
    return (
        f'<article class="daily-item" id="daily-{esc(item["id"])}">'
        f'<div class="entry-stamp"><span aria-hidden="true">{position:02d} / </span>'
        f'{esc(item["project"])}</div><div><h3>{esc(item["title"])}</h3>'
        f'<p class="event-date">{esc(item["event"])}</p><p>{esc(item["finding"])}</p>'
        f'<p class="next-test"><b>Try it:</b> {esc(item["why"])}</p>'
        f'<p class="limit"><b>Limit:</b> {esc(item["limit"])}</p>{sources(item)}</div></article>'
    )


def render(data, *, email=False):
    """One editorial sequence for web and both mail previews."""
    parts = [
        '<section id="daily-preview" class="folio-edition" aria-labelledby="daily-title">',
        '<div class="edition-opening"><div>',
        f'<p class="folio-date">AI Radar / {esc(data["edition"])}</p>',
        f'<h1 id="daily-title">{esc(data["title"])}</h1>',
        f'<p class="folio-deck">{esc(data["lead"])}</p>',
        '</div><div class="opening-measure">',
        plot(data["research"][0]["benchmark"], email),
        '</div></div>',
        f'<p class="scan-time">{esc(data["preview_status"])}</p>',
        '<section id="daily-research" aria-labelledby="research-heading">',
        '<div class="section-rule"><span aria-hidden="true">01 / </span><h2 id="research-heading">Research notes</h2></div>',
        f'<p class="section-intro">{esc(data["research_intro"])}</p>',
        *(research(item) for item in data["research"]),
        '</section><section id="daily-engineering" aria-labelledby="engineering-heading">',
        '<div class="section-rule"><span aria-hidden="true">02 / </span>'
        '<h2 id="engineering-heading">Model &amp; engineering updates</h2></div>',
        f'<p class="section-intro">{esc(data["engineering_intro"])}</p>',
        *(engineering(item, position) for position, item in enumerate(data["items"], 1)),
        '</section><aside class="edition-colophon" id="daily-coverage" aria-labelledby="coverage-heading">',
        '<h2 id="coverage-heading">What this scan covers</h2>',
        f'<p>{esc(data["coverage"])} {link(data["coverage_source"])}.</p>',
        f'<p id="daily-archive-status">{esc(data["archive_status"])}</p>',
        f'<p id="daily-archive-context">{esc(data["archive_context"])}</p>',
    ]
    if not email:
        parts.append(f'<p>{link(data["previous"])} · {link(data["archive_context_link"])}</p>')
    else:
        parts.append('<p>Previous Jan 1 captured briefing: available in the private workspace.</p>')
    return '\n'.join([*parts, '</aside></section>'])


class PlainEmail(HTMLParser):
    """Linear text fallback; show source URLs rather than hiding them in anchors."""
    def __init__(self):
        super().__init__()
        self.parts = []
        self.href = None

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs)["href"]

    def handle_endtag(self, tag):
        if tag == "a":
            self.parts.append(f" ({self.href})")
            self.href = None
        if tag in {"p", "h1", "h2", "h3", "figcaption", "div", "article", "section", "dt", "dd"}:
            self.parts.append("\n")

    def handle_data(self, value):
        self.parts.append(value)


def email_text(data):
    parser = PlainEmail()
    parser.feed(render(data, email=True))
    lines = ''.join(parser.parts).splitlines()
    return '\n'.join(line.strip() for line in lines if line.strip()) + '\n'


def email_html(data):
    body = render(data, email=True)
    styles = {
        '<h1 ': 'font:normal 34px/1.06 Georgia,serif;color:#171b19;margin:10px 0',
        '<h2 ': 'font:normal 24px/1.2 Georgia,serif;color:#171b19;border-top:1px solid #9fa8a2;padding-top:16px',
        '<h3>': 'font:normal 21px/1.2 Georgia,serif;color:#171b19;margin:12px 0',
        '<figcaption>': 'font-weight:bold;margin:10px 0 4px',
        '<a ': 'color:#614313;text-decoration:underline',
    }
    for marker, style in styles.items():
        name = marker.rstrip(' >')
        body = body.replace(marker, name + f' style="{style}"' + marker[len(name):])
    return ('<div style="max-width:660px;margin:auto;padding:20px;background:#f6f8f7;color:#242925;'
            'font:16px/1.5 Arial,sans-serif">' + body + '</div>\n')


def outputs():
    data = manifest()
    page = (HERE / "index.html").read_text()
    assert page.count(START) == page.count(END) == 1
    before, tail = page.split(START, 1)
    _, after = tail.split(END, 1)
    return {"index.html": before + START + "\n" + render(data) + "\n" + END + after,
            "daily-preview-email.txt": email_text(data), "daily-preview-email.html": email_html(data),
            "daily-preview-subject.txt": data["subject"] + "\n"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for filename, value in outputs().items():
        p = HERE / filename
        if args.check:
            assert p.read_text() == value, filename
        else:
            p.write_text(value)
