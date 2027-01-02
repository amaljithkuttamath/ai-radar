"""Render the supplied selective Jan 2 source preview locally; no fetching or sending."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
START = "<!-- GENERATED DAILY SOURCE PREVIEW START -->"
END = "<!-- GENERATED DAILY SOURCE PREVIEW END -->"
MANIFEST_SHA = "431f62d62a3742736469a5a5d76836cb356d296810a69f46700f6a5620fccddb"
PUBLIC_LINKS = frozenset({
    "https://github.com/sgl-project/sglang/pull/63981",
    "https://docs.sglang.io/cookbook/diffusion/SandAI/MAGI-2#prepare-the-checkpoint",
    "https://github.com/NousResearch/hermes-agent/releases/tag/canary.20270101T192859Z-v1.1.3",
    "https://github.com/anomalyco/opencode/releases/tag/cli-rs-v0.1.0-preview.12",
    "https://github.com/ggml-org/llama.cpp/releases/tag/b13894",
    "https://github.com/ggml-org/llama.cpp/releases/tag/b13895",
    "https://info.arxiv.org/help/availability.html",
})


def esc(value):
    return html.escape(value, quote=True)


def manifest():
    raw = (HERE / "daily_source_preview.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA:
        raise ValueError("Pinned source preview changed. Review facts and update the pin deliberately.")
    data = json.loads(raw)
    assert data["schema_version"] == 1
    assert [i["id"] for i in data["items"]] == ["magi2", "hermes", "opencode", "llamacpp"]
    links = [source for item in data["items"] for source in item["sources"]] + [data["coverage_source"]]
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


def render(data):
    parts = [
        '<section id="daily-preview" class="daily-preview" aria-labelledby="daily-title">',
        '<p class="daily-kicker">JAN 2 · SOURCE PREVIEW</p>',
        f'<h1 id="daily-title">{esc(data["title"])}</h1>',
        f'<p class="daily-timestamp">{esc(data["preview_status"])}</p>',
        f'<p class="daily-archive" id="daily-archive-status">{esc(data["archive_status"])}</p>',
        f'<p class="daily-lead">{esc(data["lead"])}</p>',
        '<div class="daily-items" aria-label="Four source-checked developments">',
    ]
    for item in data["items"]:
        parts += [
            f'<article class="daily-item" id="daily-{esc(item["id"])}">',
            f'<p class="daily-event">{esc(item["event"])}</p>',
            f'<h2>{esc(item["title"])}</h2>',
            f'<p>{esc(item["finding"])}</p>',
            f'<p class="daily-why"><strong>Why it matters / next:</strong> {esc(item["why"])}</p>',
            f'<p class="daily-limit">{esc(item["limit"])}</p>',
            '<p class="daily-sources">Sources: ' + " · ".join(link(x) for x in item["sources"]) + '</p>',
            '</article>',
        ]
    parts += [
        '</div>',
        '<aside class="daily-coverage" id="daily-coverage" aria-label="Coverage limitations">',
        f'<p>{esc(data["coverage"])} {link(data["coverage_source"])}.</p>',
        '</aside>',
        f'<p class="daily-archive-context" id="daily-archive-context">{esc(data["archive_context"])} {link(data["archive_context_link"])}.</p>',
        f'<p class="daily-previous">{link(data["previous"])}.</p>',
        '</section>',
    ]
    return "\n".join(parts)


def email_text(data):
    lines = [data["title"], data["preview_status"], data["archive_status"], "", data["lead"], ""]
    for item in data["items"]:
        lines.extend([item["title"] + " — " + item["event"], item["finding"],
                      "Why it matters / next: " + item["why"], item["limit"]])
        lines.extend(source["label"] + ": " + source["url"] for source in item["sources"])
        lines.append("")
    lines.extend([data["coverage"], data["coverage_source"]["label"] + ": " + data["coverage_source"]["url"],
                  "", data["archive_context"], "Previous Jan 1 captured briefing: available in the private workspace."])
    return "\n".join(lines) + "\n"


def email_html(data):
    parts = ['<article style="box-sizing:border-box;max-width:680px;margin:0 auto;padding:20px;color:#263238;background:#fff;font:16px/1.55 Arial,sans-serif;overflow-wrap:anywhere">',
             f'<h1 style="font-size:25px;line-height:1.2;color:#152d3a">{esc(data["title"])}</h1>',
             f'<p>{esc(data["preview_status"])}</p>', f'<p>{esc(data["archive_status"])}</p>', f'<p>{esc(data["lead"])}</p>']
    for item in data["items"]:
        parts += [f'<h2 style="font-size:20px;line-height:1.2;margin-top:24px;color:#152d3a">{esc(item["title"])}</h2>',
                  f'<p style="font-size:14px;color:#47535a">{esc(item["event"])}</p>', f'<p>{esc(item["finding"])}</p>',
                  f'<p><strong>Why it matters / next:</strong> {esc(item["why"])}</p>', f'<p>{esc(item["limit"])}</p>',
                  '<p>Sources: ' + ' · '.join(link(x) for x in item["sources"]) + '</p>']
    parts += [f'<p style="border-top:1px solid #d5dde0;padding-top:14px">{esc(data["coverage"])} {link(data["coverage_source"])}.</p>',
              f'<p>{esc(data["archive_context"])}</p>', '<p>Previous Jan 1 captured briefing: available in the private workspace.</p>', '</article>']
    return "\n".join(parts) + "\n"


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
