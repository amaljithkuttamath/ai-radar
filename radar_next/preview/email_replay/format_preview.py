"""Static Dec 30 historical email preview only; no network, no email transport."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

SUBJECT = "AI Radar | DEC30 HISTORICAL REPLAY · DEGRADED — 6 engineering decisions"
LABEL = "DEC30 HISTORICAL REPLAY · DEGRADED"
SCOPE = (
    "December 30, 2026 captured arXiv abstracts only. Six targeted answers (445 words), "
    "written after seeing the diagnostic questions and gold. The reported results are "
    "the authors’ findings; the suggested tests are not findings. Selected spans and "
    "hashes are recorded, not independent replication, full-paper verification, "
    "a held-out comparison, or publication readiness."
)
DEFAULT_HEALTH = (
    "Historical source health: Dec 30 collection finished 18:12 UTC, 572 raw records "
    "in the 48-hour window. Degraded: Import AI HTTP 403 and lab blogs degraded. "
    "arXiv hit the 120-record category cap in cs.LG, cs.AI and cs.CV. Complete recall "
    "cannot be inferred; this is not a current-day coverage report."
)
REWRITE_SHA = "558004f17eb93013235c4ef283c563ee083152873b25e186d6b2e319de1f1157"
TAGS = ("TEST", "TEST", "ADD GATE", "SKIP SHORTCUT", "BENCHMARK FIRST", "TEST")
ARCHIVE_SHA = "793b483eb9d48b904521aa14f03e0129ac6c6a9830bb1324e587aba9da1c2d1a"

def safe_link(url: str) -> str:
    if not isinstance(url, str) or re.search(r"[\s\x00-\x20]", url):
        raise ValueError("malformed link")
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise ValueError("only HTTPS links with no embedded credentials")
    return url

def read_rewrite(path: Path) -> dict:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != REWRITE_SHA:
        raise ValueError("rewrite receipt SHA mismatch; refuse silent content drift")
    return json.loads(raw)

def render(rewrite: dict, *, web_url: str | None = None,
           source_health: str = DEFAULT_HEALTH) -> tuple[str, str]:
    if rewrite["archive_sha256"] != ARCHIVE_SHA:
        raise ValueError("wrong historical archive")
    cards = rewrite["cards"]
    if [card["question_id"] for card in cards] != [f"E{i:02}" for i in range(1, 7)]:
        raise ValueError("wrong card set")
    if sum(len(card["answer"].split()) for card in cards) != 445:
        raise ValueError("wrong answer budget")
    if web_url:
        safe_link(web_url)
    esc = html.escape
    p = [SUBJECT, "", "PREVIEW ONLY · Not sent · Not a new daily edition", "",
         "Six engineering decisions", SCOPE, "", source_health]
    if web_url:
        p += ["", "Optional private web view: " + web_url]
    blocks = []
    for tag, card in zip(TAGS, cards, strict=True):
        answer = card["answer"]
        link = safe_link(card["source"]["url"])
        item = card["source"]["item_id"]
        title = card["title"]
        capture = card["source"]["fetched_at_utc"][:10]
        p.extend(["", f"{card['question_id']} | {tag} | {title}", answer,
                  f"Source ({capture} captured): {link}"])
        blocks.append(
            f'<tr><td style="padding:22px 22px 21px;border-top:1px solid #e1e5e2;">'
            f'<div style="font-size:11px;line-height:1.4;letter-spacing:1px;color:#326b57;font-weight:bold;">'
            f'{esc(card["question_id"])} &nbsp;|&nbsp; {esc(tag)}</div>'
            f'<h2 style="font-size:21px;line-height:1.3;margin:7px 0 10px;color:#19352d;">{esc(title)}</h2>'
            f'<p class="answer" style="font-size:16px;line-height:1.65;margin:0 0 14px;">{esc(answer)}</p>'
            f'<a href="{esc(link, quote=True)}" style="color:#205a46;text-decoration:underline;font-size:14px;overflow-wrap:anywhere;">'
            f'Source · {esc(item)}</a>'
            f'<span style="font-size:12px;color:#526259;"> &nbsp;· captured {esc(capture)}</span>'
            '</td></tr>'
        )
    cta = (f'<p style="margin:16px 0 0;"><a href="{esc(web_url, quote=True)}" '
           'style="display:inline-block;color:#fff;background:#245a48;border-radius:5px;'
           'padding:12px 16px;text-decoration:none;font-weight:bold;">Private diagnostic ↗</a>'
           '</p>') if web_url else ""
    markup = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{esc(SUBJECT)}</title></head>'
        '<body style="margin:0;padding:0;background:#f0f3f0;color:#26352d;'
        'font-family:Arial,Helvetica,sans-serif;-webkit-text-size-adjust:100%;">'
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" '
        'style="background:#f0f3f0;"><tr><td align="center" style="padding:12px;">'
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" '
        'style="max-width:640px;background:#fff;border:1px solid #dbe0dd;text-align:left;">'
        '<tr><td style="padding:24px 22px;background:#19392f;color:#fff;">'
        '<div style="font-size:14px;font-weight:bold;letter-spacing:2px;">AI RADAR / NEXT</div>'
        f'<div style="font-size:12px;color:#f6d79f;margin-top:12px;line-height:1.4;">{esc(LABEL)}</div>'
        '<div style="font-size:30px;font-weight:bold;line-height:1.18;margin-top:10px;">'
        'Six engineering decisions</div><p style="margin:12px 0 0;font-size:13px;color:#e0eee6;">'
        'PREVIEW ONLY · Not sent · Not a new daily edition</p></td></tr>'
        '<tr><td style="padding:22px;color:#26352d;">'
        f'<p style="font-size:15px;line-height:1.6;margin:0 0 14px;">{esc(SCOPE)}</p>'
        '<div style="background:#fbf3e2;padding:12px;border-left:3px solid #aa783c;'
        'font-size:14px;line-height:1.55;color:#503719;">'
        f'{esc(source_health)}</div>{cta}</td></tr>'
        + "".join(blocks) +
        '<tr><td style="padding:18px 22px;background:#f1f4f1;color:#526259;font-size:12px;line-height:1.5;">'
        'Historical research preview · No tracking, external images or automatic network requests.'
        '</td></tr></table></td></tr></table></body></html>\n'
    )
    return "\n".join(p) + "\n", markup

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rewrite", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--web-url")
    ap.add_argument("--source-health", default=DEFAULT_HEALTH)
    args = ap.parse_args()
    plain, markup = render(read_rewrite(args.rewrite), web_url=args.web_url,
                           source_health=args.source_health)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "subject.txt").write_text(SUBJECT + "\n", encoding="utf-8")
    (args.output / "email.txt").write_text(plain, encoding="utf-8")
    (args.output / "email.html").write_text(markup, encoding="utf-8")

if __name__ == "__main__":
    main()
