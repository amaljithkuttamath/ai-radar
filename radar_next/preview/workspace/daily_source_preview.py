"""Render a pinned public-source issue locally; no collection or sending."""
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
MANIFEST_SHA = "9fcbc0aa18289d87bd8dab5394b8dc0d6012beb56ca73503a4ee49a81afd3d87"

PUBLIC_LINKS = frozenset({
    "https://github.com/openai/codex/issues/71902#issuecomment-8294833502",
    "https://github.com/openai/codex/issues/72162",
    "https://arxiv.org/html/2612.49973v1",
    "https://huggingface.co/papers/2612.49973",
    "https://arxiv.org/abs/2612.44359",
    "https://huggingface.co/papers/2612.44359",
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


def esc(v):
    return html.escape(v, quote=True)


def manifest():
    raw = (HERE / "daily_source_preview.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA:
        raise ValueError("Reviewed issue manifest changed.")
    d = json.loads(raw)
    assert d["schema_version"] == 3
    rows = d["current"] + d["research"] + d["items"] + d["field_notes"]
    assert [r["id"] for r in rows] == [
        "codex-analytics", "abforge", "webprogrambench", "magi2", "hermes", "opencode", "llamacpp", "confrac", "tots"
    ]
    links = [s for r in rows for s in r["sources"]] + [d["coverage_source"]]
    assert len(links) == len(PUBLIC_LINKS) and {s["url"] for s in links} == PUBLIC_LINKS
    for s in links:
        u = urlsplit(s["url"])
        assert u.scheme == "https" and not (u.username or u.password or u.query)
    assert d["previous"]["url"] == "/research/jan1-brief/"
    assert d["archive_context_link"]["url"] == "explorer/"
    assert [r["source"] for r in d["current"][0]["updates"]] == d["current"][0]["sources"]
    return d


def link(s):
    return f'<a href="{esc(s["url"])}">{esc(s["label"])}</a>'


def sources(r):
    return '<p class="issue-links">' + ' · '.join(link(s) for s in r["sources"]) + '</p>'


def disclosure(title, content, mail):
    if mail:
        return '<div>' + content + '</div>'
    return f'<details class="issue-detail"><summary>{esc(title)}</summary>{content}</details>'


def current(r, mail):
    trail = ''.join(f'<li><time>{esc(u["time"])}</time><div>{esc(u["text"])} {link(u["source"])}</div></li>'
                    for u in r["updates"])
    return (
        f'<article id="daily-{esc(r["id"])}"><p class="issue-source">{esc(r["project"])}</p>'
        f'<h3>{esc(r["title"])}</h3><p class="issue-story">{esc(r["finding"])}</p>'
        f'<p class="issue-caveat">{esc(r["limit"])}</p>'
        f'<p class="issue-story">{esc(r["why"])}</p>'
        '<p class="issue-links issue-dated-links">'
        + ' · '.join(f'<a href="{esc(u["source"]["url"])}">{esc(u["time"])} {esc(u["source"]["label"])}</a>' for u in r["updates"])
        + '</p>'
        + disclosure("Two reports, in sequence", f'<ol class="issue-timeline">{trail}</ol>', mail)
        + '</article>'
    )


def reading(r, mail):
    return (
        f'<article class="issue-reading" id="daily-{esc(r["id"])}"><p class="issue-source">{esc(r["project"])}'
        f' <span>· {esc(r["event"])}</span></p><h3>{esc(r["title"])}</h3>'
        f'<p class="issue-story">{esc(r["finding"])}</p><p class="issue-caveat">{esc(r["limit"])}</p>'
        + sources(r) + disclosure("Study setup and Radar implication",
                                   f'<p>{esc(r["detail"])}</p><p class="issue-application">{esc(r["why"])}</p>', mail)
        + '</article>'
    )


def tape(r, mail):
    heading = f'<span>{esc(r["project"])}</span><span>{esc(r["brief"])}</span>'
    detail = (
        f'<p>{esc(r["event"])} · {esc(r["title"])}</p><p>{esc(r["finding"])}</p>'
        f'<p>{esc(r["limit"])}</p><p>{esc(r["why"])}</p>{sources(r)}'
    )
    if mail:
        return f'<article id="daily-{esc(r["id"])}"><h3>{esc(r["project"])}</h3><p>{esc(r["brief"])}</p>{detail}</article>'
    return f'<details class="issue-tape" id="daily-{esc(r["id"])}"><summary>{heading}</summary>{detail}</details>'


def filed(r, mail):
    return (
        f'<article id="daily-{esc(r["id"])}"><h3>{esc(r["project"])} · {esc(r["event"])}</h3>'
        f'<p>{esc(r["finding"])}</p><p>{esc(r["resources"])}</p><p>{esc(r["limit"])}</p>{sources(r)}</article>'
    )


def render(d, *, email=False):
    nav = f'<p class="issue-prev">{link(d["previous"])}</p>' if not email else ''
    archive = f'<p>{link(d["archive_context_link"])}</p>' if not email else '<p>Previous archive in private workspace.</p>'
    filed_notes = ''.join(filed(r, email) for r in d["field_notes"])
    return '\n'.join([
        '<section id="daily-preview" class="issue" aria-labelledby="daily-title">',
        '<div class="issue-masthead"><div>',
        f'<h1 id="daily-title">{esc(d["title"])}</h1><p>Daily AI research &amp; engineering</p></div>',
        f'<div><time datetime="2027-01-02">{esc(d["edition"])}</time>{nav}</div></div>',
        f'<p class="issue-status">{esc(d["preview_status"])}</p>',
        '<div class="issue-columns"><section class="issue-now" id="daily-today" aria-labelledby="now-heading">',
        '<h2 id="now-heading">What changed today</h2>',
        f'<p class="issue-sidenote">{esc(d["current_intro"])}</p>',
        *(current(r, email) for r in d["current"]),
        '</section><section class="issue-papers" id="daily-research" aria-labelledby="papers-heading">',
        '<h2 id="papers-heading">Worth reading <span>Earlier papers</span></h2>',
        f'<p class="issue-sidenote">{esc(d["research_intro"])}</p>',
        *(reading(r, email) for r in d["research"]),
        '</section>',
        '<section class="issue-updates" id="daily-engineering" aria-labelledby="tape-heading">',
        '<h2 id="tape-heading">Release tape <span>Jan 1–2</span></h2>',
        *(tape(r, email) for r in d["items"]),
        '</section></div>',
        disclosure("Filed notes · two small-model training reports", filed_notes, email),
        '<aside id="daily-coverage" class="issue-foot"><h2>Coverage &amp; archive</h2>',
        f'<p>{esc(d["coverage"])} {link(d["coverage_source"])}.</p>',
        f'<p id="daily-archive-status">{esc(d["archive_status"])}</p>',
        f'<p id="daily-archive-context">{esc(d["archive_context"])}</p>',
        archive, '</aside></section>'
    ])


class Plain(HTMLParser):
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
        if tag in {"div", "h1", "h2", "h3", "p", "time", "section", "article", "li"}:
            self.parts.append("\n")

    def handle_data(self, value):
        self.parts.append(value)


# This is the verified owner-only issue destination, not a public archive.
ISSUE_URL = "https://radar-next-decision-desk.akuttama.chatgpt.site/"


def email_body(d):
    """Purposeful abridgment: full top-level findings, key caveats, and routes to deeper evidence."""
    r = d["current"][0]
    parts = [
        f'<h1>Radar · {esc(d["edition"])}</h1>',
        f'<p>{esc(d["preview_status"])}</p>',
        '<h2>Today</h2>',
        f'<h3>{esc(r["title"])}</h3>',
        f'<p>{esc(r["finding"])} {esc(r["limit"])}</p>',
        f'<p>{esc(r["why"])}</p>', sources(r),
        '<h2>Worth reading · earlier papers</h2>',
    ]
    for r in d["research"]:
        parts.extend([
            f'<h3>{esc(r["project"])} · {esc(r["event"])}</h3>',
            f'<p>{esc(r["finding"])} {esc(r["limit"])}</p>',
            f'<p>{esc(r["why"])} {link(r["sources"][0])}.</p>',
        ])
    parts += ['<h2>Release tape · Jan 1–2</h2>', '<ul>']
    for r in d["items"]:
        links = " · ".join(link(src) for src in r["sources"])
        parts.append(f'<li><b>{esc(r["project"])}</b>: {esc(r["brief"])} {links}.</li>')
    parts += [
        '</ul>',
        '<p>No major new paper or model launch verified for Jan 2 in this limited scan; scheduled capture pending. '
        'The last archived edition (Jan 1) was degraded.</p>',
        f'<p><a href="{ISSUE_URL}">Read the full issue, evidence and archive (private)</a>.</p>',
    ]
    return '\n'.join(parts)


def email_text(d):
    p = Plain()
    p.feed(email_body(d))
    return '\n'.join(s.strip() for s in ''.join(p.parts).splitlines() if s.strip()) + '\n'


def email_html(d):
    body = email_body(d)
    body = body.replace('<h1>', '<h1 style="font:normal 28px/1.1 Georgia,serif;margin:0 0 10px">')
    body = body.replace('<h2>', '<h2 style="border-top:1px solid #a0a8a2;padding-top:12px;font-size:18px">')
    body = body.replace('<h3>', '<h3 style="font-size:16px;margin:9px 0 5px">')
    body = body.replace('<li>', '<li style="margin-bottom:6px">')
    body = body.replace('<a ', '<a style="color:#664713;text-decoration:underline" ')
    return '<div style="max-width:630px;margin:auto;padding:16px;background:#f6f8f7;color:#171b19;font:15px/1.45 Arial,sans-serif">' + body + '</div>\n'


def outputs():
    d = manifest()
    page = (HERE / "index.html").read_text()
    assert page.count(START) == page.count(END) == 1
    before, tail = page.split(START, 1)
    _, after = tail.split(END, 1)
    return {"index.html": before + START + "\n" + render(d) + "\n" + END + after,
            "daily-preview-email.txt": email_text(d), "daily-preview-email.html": email_html(d),
            "daily-preview-subject.txt": d["subject"] + "\n"}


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
