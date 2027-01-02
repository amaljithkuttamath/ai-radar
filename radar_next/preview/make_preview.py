from pathlib import Path
import json
from html import escape
from packet import ACTIONS, COLLECTION_STATES, full_finding, headline_value, issue_date, scope_line, validate
d=Path("dist")
e=validate(json.loads((d/"edition.json").read_text()))
date_label=issue_date(e)
coverage_label=COLLECTION_STATES[e["collection"]["status"]]
coverage_text=scope_line(e)
ledger_backed=e["origin"] == "curated_source_span_preview"
preview_label="Ledger-span replay" if ledger_backed else "Manual preview"
empty=not e["cards"]
subject=e["subject"] if not empty else f"AI Radar | No decisions available | {date_label}"
headline=e["headline"] if not empty else "No evidence-backed decisions available"
preheader=e["preheader"] if not empty else "No source-backed cards; preview only."
web_lead=e["lead"] if not empty else e["empty_message"]
email_lead=e["email_lead"] if not empty else e["empty_message"]
email_status=e["email_status"] if not empty else "NOT SENDABLE: no evidence-backed decision cards."
counts={action:sum(card["action"] == action for card in e["cards"]) for action in ACTIONS}

def esc(x): return escape(str(x))
def links(card, inline=False):
    style=' style="color:#8c4b13;text-decoration:underline;font-weight:bold;"' if inline else ' class="source-link"'
    return ' &nbsp;·&nbsp; '.join(f'<a{style} href="{esc(s["url"])}" target="_blank" rel="noopener noreferrer">{esc(s["label"])}</a>' for s in card["sources"])
def email_card(c):
    color={"ADOPT":"#235d45","TEST":"#7d4420","WATCH":"#536080"}[c["action"]]
    return f"""<tr><td style="padding:19px 0;border-top:1px solid #ddd8cc;">
    <div style="font-size:13px;line-height:1.5;color:{color};font-weight:bold;letter-spacing:1px;">{esc(c['action'])} &nbsp;·&nbsp; {esc(c['freshness'])}</div>
    <h2 style="margin:8px 0 8px;color:#202720;font-size:22px;line-height:1.22;font-family:Georgia,serif;">{esc(c['email_title'])}</h2>
    <p style="margin:0 0 10px;color:#242a26;font-size:17px;line-height:1.5;">{esc(full_finding(c, email=True))}</p>
    <p style="margin:0 0 9px;font-size:16px;line-height:1.5;"><strong>Next:</strong> {esc(c['email_decision'])}</p>
    <p style="margin:0;font-size:14px;line-height:1.8;">{links(c,True)}</p></td></tr>"""
def email_extra(c):
    return f"""<tr><td style="padding:15px 0;border-top:1px solid #ddd8cc;"><p style="font-size:14px;line-height:1.5;margin:0;color:#536452;"><strong>ALSO {esc(c['action'])} · {esc(c['freshness'])} · {esc(c['email_title'])}:</strong> {esc(full_finding(c, email=True))} {esc(c.get('email_decision',''))} &nbsp; {links(c,True)}</p></td></tr>"""
def email_rows():
    if empty:
        return f'<tr><td style="padding:20px 0;font-size:17px;">{esc(e["empty_message"])}</td></tr>'
    return "".join(email_extra(c) if c["email_role"] == "compact" else email_card(c) for c in e["cards"])

email=f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(subject)}</title></head>
<body style="margin:0;background:#eae7dd;color:#242a26;font-family:Arial,sans-serif;">
<div style="display:none;max-height:0;overflow:hidden;opacity:0">{esc(preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#eae7dd"><tr><td align="center" style="padding:18px 10px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;background:#fffefa;border:1px solid #ddd8cc"><tr><td style="padding:26px 24px 12px">
<div style="font-size:15px;font-weight:bold;letter-spacing:2.2px;color:#26362d;">RADAR <span style="color:#b86b29">/ NEXT</span></div>
<div style="margin:14px 0 0;color:#5f665e;font-size:14px;">{esc(date_label)} &nbsp;·&nbsp; READER PREVIEW</div>
<p style="background:#f5e8cb;border:1px solid #e6c481;padding:10px 12px;font-size:14px;line-height:1.5;color:#674005;margin:12px 0 17px;">{esc(coverage_label.title())}: {esc(coverage_text)}</p>
<h1 style="font-family:Georgia,serif;font-size:32px;line-height:1.12;margin:0 0 12px;color:#202720;">{esc(headline)}</h1>
<p style="font-size:17px;line-height:1.55;margin:0 0 7px;">{esc(email_lead)}</p>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0">{email_rows()}</table>
<p style="font-size:14px;line-height:1.5;color:#5e625a;border-top:1px solid #ddd8cc;padding-top:17px;margin:0 0 15px;">{esc(email_status)}</p>
<p style="padding:14px 0 10px;font-size:15px;">{links({"sources":e["edition_links"]},True)}</p>
</td></tr></table></td></tr></table></body></html>"""
(d/"email.html").write_text(email)
def chart_html(c):
    rows=[]
    for row in c.get("comparisons", []):
        if row["unit"] != "%":
            continue
        before,after=row["before"],row["after"]
        delta=after-before
        state="after" if delta>=0 else "loss"
        change=f"{delta:+.2f} pp"
        rows.append(f'<div class="chart-row"><span>{esc(row["label"])}</span><div class="bars" aria-label="{before:g}% to {after:g}%"><i style="width:{before:g}%"></i><i class="{state}" style="width:{after:g}%"></i></div><strong class="{"negative" if delta<0 else ""}">{change}</strong></div>')
    if not rows:
        return ""
    return '<div class="chart" aria-label="Paired benchmark comparison"><div class="chart-caption">REPORTED % · BASELINE / CANDIDATE</div>'+''.join(rows)+'</div>'

def fact_receipts(c):
    if not c.get("receipts"):
        return ""
    rows="".join(f'<li><strong>{esc(r["role"].replace("_"," ").title())}:</strong> {esc(r["value"])}<small>Span {r["start"]}–{r["end"]} · body {esc(r["body_sha256"][:12])} · span {esc(r["span_sha256"][:12])}</small></li>' for r in c["receipts"])
    return f'<div class="fact-receipts"><p class="eyebrow">CAPTURED EVIDENCE RECEIPTS · {len(c["receipts"])} SPANS</p><p class="receipt-note">Exact excerpt hashes and offsets in the frozen source body. Semantic support and reviewer identity unassessed.</p><ul>{rows}</ul></div>'

def website_card(c):
    chart=chart_html(c)
    return f"""<article class="decision-card" data-action="{esc(c['action'])}" id="{esc(c['id'])}">
      <div class="card-meta"><span class="chip {esc(c['action'].lower())}">{esc(c['action'])}</span><span>{esc(c['freshness'])}</span><span class="topic">{esc(c['topic'])}</span></div>
      <h2>{esc(c['title'])}</h2><p class="system-name">{esc(c['name'])}</p>
      <div class="metric-line"><span class="metric">{esc(headline_value(c))}</span><span class="metric-caption">{esc(c['metric_label'])}</span></div>
      <p class="finding">{esc(full_finding(c))}</p>{chart}
      <div class="action-box"><span>DECISION</span><p>{esc(c['decision'])}</p></div>
      <p class="limit"><strong>LIMIT</strong> {esc(c['caveat'])}</p>
      <div class="card-foot"><button class="evidence-button" data-select="{esc(c['id'])}" aria-expanded="false">Inspect evidence</button><div>{links(c)}</div></div>
      <div class="mobile-receipt" id="receipt-{esc(c['id'])}" hidden><h3>Source evidence</h3><p>{esc(c['evidence'])}</p><p class="receipt-note">Author-reported or first-party. Reader preview, no independent replication.</p>{links(c)}{fact_receipts(c)}</div>
    </article>"""
def corr(c): return f'<div class="correction"><h3>{esc(c["title"])}</h3><p>{esc(c["text"])}</p><a href="{esc(c["source"])}" target="_blank" rel="noopener noreferrer">Check primary source</a></div>'
cards=''.join(website_card(c) for c in e["cards"]) if not empty else f'<article class="decision-card empty"><h2>No publishable decisions</h2><p>{esc(e["empty_message"])}</p></article>'
corrections=''.join(corr(c) for c in e.get("corrections",[]))
review=e.get("critique",{})
concepts=''.join(f'<article><h2>{esc(c["name"])}</h2><p>{esc(c["text"])}</p><p class="verdict">{esc(c["verdict"])}</p></article>' for c in review.get("concepts",[]))
audit=''.join(f'<div class="audit-card"><strong>{esc(c["title"])}</strong><p>{esc(c["text"])}</p></div>' for c in review.get("audit",[]))
tasks=''.join(f'<p><b>{i:02}</b> {esc(t)}</p>' for i,t in enumerate(review.get("tasks",[]),1))
critique=f"""<section class="critique-intro"><p class="eyebrow">EDITORIAL REVIEW · SAME EDITION</p><h1>Reader critique</h1><p>{esc(review.get("summary","No independent editorial review attached to this edition."))}</p></section>
<div class="concept-grid">{concepts}</div><h2 class="section-title">Edition-specific audit</h2><div class="audit-grid">{audit}</div>
<h2 class="section-title">Corrections desk</h2>{corrections}<h2 class="section-title">Acceptance tests before promotion</h2>
<div class="testlist">{tasks}</div><p class="notice">Success criteria, not claimed results. Test the rendered mobile/desktop designs and reader correctness before claiming superiority.</p><p>{links({"sources":e["edition_links"]})}</p>"""
if empty:
    inspector='<aside class="inspector" id="inspector"><h2>No evidence cards</h2><p>Unavailable; publication blocked in this preview.</p></aside>'
else:
    initial=e['cards'][0]
    inspector=f"""<aside class="inspector" id="inspector"><div class="inspector-head"><div class="eyebrow">SOURCE DESK</div><span class="chip neutral">{"SPAN CHECKED" if ledger_backed else "MANUAL AUDIT"}</span></div><h2 id="inspect-title">{esc(initial['name'])}</h2><p class="meta" id="inspect-fresh">{esc(initial['freshness'])}</p><div class="rule"></div><p class="eyebrow">WHAT THE SOURCE SAYS</p><p class="receipt-text" id="inspect-evidence">{esc(initial['evidence'])}</p><p class="eyebrow">WHAT IT DOES NOT ESTABLISH</p><p class="receipt-text" id="inspect-limit">{esc(initial['caveat'])}</p><div class="rule"></div><p class="eyebrow">PRIMARY SOURCES</p><div class="inspect-links" id="inspect-links">{links(initial)}</div><p class="receipt-note">Author-reported or first-party source. No independent replication. Exact source version where provided; no fabricated evidence hashes or review score.</p><div id="inspect-receipts">{fact_receipts(initial)}</div><div class="next-step"><p class="eyebrow">NEXT EXPERIMENT</p><p id="inspect-next">{esc(initial['decision'])}</p></div></aside>"""
filters=''.join(f'<button aria-pressed="{str(action=="ALL").lower()}" data-filter="{action}">{action.title()} <span>{len(e["cards"]) if action=="ALL" else counts[action]}</span></button>' for action in ("ALL",*ACTIONS))
html=f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="Radar Next decision intelligence preview"><title>Radar / Next — Decision Desk</title><link rel="stylesheet" href="style.css"></head>
<body><header class="masthead"><div class="brand"><span class="mark">R</span><span>RADAR<span class="subbrand"> / NEXT</span><small>Research intelligence</small></span></div>
<nav aria-label="Preview views"><button data-view="desk" aria-pressed="true">Website</button><button data-view="email" aria-pressed="false">Email</button><button data-view="critique" aria-pressed="false">Critique</button></nav>
<div class="date"><strong>{esc(date_label)}</strong><small>{esc(preview_label)}</small></div></header>
<main id="main"><div class="statusbar"><span class="status-dot"></span><strong>{esc(coverage_label)}</strong><span>{esc(coverage_text)}</span></div>
<section id="desk" data-panel><div class="hero"><p class="eyebrow">{esc(e['hero_label'])}</p><h1>{esc(headline)}</h1><p>{esc(web_lead)}</p><div class="hero-bottom"><span>{len(e["cards"])} decision cards · {counts["WATCH"]} watch</span><span>{esc(preview_label)} · not sent</span></div></div>
<div class="toolbar"><span class="eyebrow">DECISION QUEUE</span><div class="filters" aria-label="Filter decisions">{filters}</div></div>
<div class="desk-grid"><div id="card-list">{cards}</div>{inspector}</div>
<section class="bottom"><h2>Reader's trail</h2><p>{esc(e['reader_trail'])}</p><div>{links({"sources":e["edition_links"]})}</div></section>
</section>
<section id="email" data-panel hidden><div class="email-top"><div><p class="eyebrow">INBOX PREVIEW</p><h1>One email. One thesis.</h1><p>Same evidence, tighter format. No star scores, repeated lead, or hidden caveats.</p></div><div class="email-controls"><button id="phone-mode" aria-pressed="false">Phone width</button> <a class="outline" href="email.html" target="_blank">Open email HTML</a></div></div>
<div class="mail-envelope" id="mail-envelope"><div class="mail-heading"><span>SUBJECT</span><strong>{esc(subject)}</strong><span>PREHEADER</span><p>{esc(preheader)}</p><span>STATUS</span><p>{"NOT SENDABLE · NO DECISION CARDS" if empty else "Ledger-span replay · not sent" if ledger_backed else "Manually edited sample · not sent"}</p></div><iframe title="Radar Next actual email HTML preview" src="email.html"></iframe></div></section>
<section id="critique" data-panel hidden>{critique}</section>
</main><footer><span>RADAR / NEXT</span><span>Preview only · main publication unchanged · {esc(date_label)}</span></footer><script src="app.js"></script></body></html>"""
(d/"index.html").write_text(html)

plain = [date_label, subject, f"{coverage_label}: {coverage_text}", headline, email_lead]
if empty:
    plain.append(e["empty_message"])
for card in e["cards"]:
    plain += [
        f"{card['action']} | {card['freshness']} | {card['email_title']}",
        full_finding(card, email=True),
        card.get("email_decision", ""),
        *(source["url"] for source in card["sources"]),
    ]
plain += [email_status, *(f"{item['label']}: {item['url']}" for item in e["edition_links"])]
(d / "email.txt").write_text("\n\n".join(value for value in plain if value) + "\n")
