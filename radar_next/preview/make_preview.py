from pathlib import Path
import json
from html import escape
d=Path("dist")
e=json.loads((d/"edition.json").read_text())
def esc(x): return escape(str(x))
def links(card, inline=False):
    style=' style="color:#8c4b13;text-decoration:underline;font-weight:bold;"' if inline else ' class="source-link"'
    return ' &nbsp;·&nbsp; '.join(f'<a{style} href="{esc(s["url"])}" target="_blank" rel="noopener noreferrer">{esc(s["label"])}</a>' for s in card["sources"])
def email_card(c):
    color={"ADOPT":"#235d45","TEST":"#7d4420","WATCH":"#536080"}[c["action"]]
    return f"""<tr><td style="padding:19px 0;border-top:1px solid #ddd8cc;">
    <div style="font-size:13px;line-height:1.5;color:{color};font-weight:bold;letter-spacing:1px;">{esc(c['action'])} &nbsp;·&nbsp; {esc(c['freshness'])}</div>
    <h2 style="margin:8px 0 8px;color:#202720;font-size:22px;line-height:1.22;font-family:Georgia,serif;">{esc(c['email_title'])}</h2>
    <p style="margin:0 0 10px;color:#242a26;font-size:17px;line-height:1.5;">{esc(c['email_finding'])}</p>
    <p style="margin:0 0 9px;font-size:16px;line-height:1.5;"><strong>Next:</strong> {esc(c['email_decision'])}</p>
    <p style="margin:0;font-size:14px;line-height:1.8;">{links(c,True)}</p></td></tr>"""
def email_extra(c):
    return f"""<tr><td style="padding:15px 0;border-top:1px solid #ddd8cc;"><p style="font-size:14px;line-height:1.5;margin:0;color:#536452;"><strong>ALSO TEST · {esc(c['email_title'])}:</strong> {esc(c['email_finding'])} &nbsp; {links(c,True)}</p></td></tr>"""
email=f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(e['subject'])}</title></head>
<body style="margin:0;background:#eae7dd;color:#242a26;font-family:Arial,sans-serif;">
<div style="display:none;max-height:0;overflow:hidden;opacity:0">{esc(e['preheader'])}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#eae7dd"><tr><td align="center" style="padding:18px 10px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;background:#fffefa;border:1px solid #ddd8cc"><tr><td style="padding:26px 24px 12px">
<div style="font-size:15px;font-weight:bold;letter-spacing:2.2px;color:#26362d;">RADAR <span style="color:#b86b29">/ NEXT</span></div>
<div style="margin:14px 0 0;color:#5f665e;font-size:14px;">JAN 01, 2027 &nbsp;·&nbsp; READER PREVIEW</div>
<p style="background:#f5e8cb;border:1px solid #e6c481;padding:10px 12px;font-size:14px;line-height:1.5;color:#674005;margin:12px 0 17px;">{esc(e['email_coverage'])}</p>
<h1 style="font-family:Georgia,serif;font-size:32px;line-height:1.12;margin:0 0 12px;color:#202720;">The test is whether agents finish.</h1>
<p style="font-size:17px;line-height:1.55;margin:0 0 7px;">{esc(e['email_lead'])}</p>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0">{''.join(email_card(c) for c in e['cards'] if c['id'] != 'serg')}{email_extra(next(c for c in e['cards'] if c['id']=='serg'))}</table>
<p style="font-size:14px;line-height:1.5;color:#5e625a;border-top:1px solid #ddd8cc;padding-top:17px;margin:0 0 15px;">{esc(e['email_status'])}</p>
<p style="padding:14px 0 10px;font-size:15px;"><a style="color:#8c4b13;font-weight:bold;" href="https://github.com/amaljithkuttamath/ai-radar/blob/fae217e82123843c22ee9d12c0f02ec3b52e2a2e/reports/2027-01-01-digest.md">Original dated issue</a> &nbsp;·&nbsp; <a style="color:#8c4b13;font-weight:bold" href="index.html">Decision desk preview</a></p>
</td></tr></table></td></tr></table></body></html>"""
(d/"email.html").write_text(email)
def website_card(c):
    chart=""
    if c['id']=='skycua':
        chart="""<div class="chart" aria-label="SkyCUA benchmark score comparison">
        <div class="chart-caption">TASK SCORE (%) · NATIVE / SKYC U A</div>
        <div class="chart-row"><span>OSWorld-50</span><div class="bars"><i style="width:57.62%"></i><i class="after" style="width:65.62%"></i></div><strong>+8.00 pp</strong></div>
        <div class="chart-row"><span>WebGames-22</span><div class="bars"><i style="width:63.64%"></i><i class="loss" style="width:54.55%"></i></div><strong class="negative">−9.09 pp</strong></div>
        </div>""".replace("SKYC U A","SKYCUA")
    return f"""<article class="decision-card" data-action="{esc(c['action'])}" id="{esc(c['id'])}">
      <div class="card-meta"><span class="chip {esc(c['action'].lower())}">{esc(c['action'])}</span><span>{esc(c['freshness'])}</span><span class="topic">{esc(c['topic'])}</span></div>
      <h2>{esc(c['title'])}</h2><p class="system-name">{esc(c['name'])}</p>
      <div class="metric-line"><span class="metric">{esc(c['metric'])}</span><span class="metric-caption">{esc(c['metric_label'])}</span></div>
      <p class="finding">{esc(c['finding'])}</p>{chart}
      <div class="action-box"><span>DECISION</span><p>{esc(c['decision'])}</p></div>
      <p class="limit"><strong>LIMIT</strong> {esc(c['caveat'])}</p>
      <div class="card-foot"><button class="evidence-button" data-select="{esc(c['id'])}" aria-expanded="false">Inspect evidence</button><div>{links(c)}</div></div>
      <div class="mobile-receipt" id="receipt-{esc(c['id'])}" hidden><h3>Source evidence</h3><p>{esc(c['evidence'])}</p><p class="receipt-note">Author-reported or first-party. Reader preview, no independent replication.</p>{links(c)}</div>
    </article>"""
def corr(c): return f'<div class="correction"><h3>{esc(c["title"])}</h3><p>{esc(c["text"])}</p><a href="{esc(c["source"])}" target="_blank" rel="noopener noreferrer">Check primary source</a></div>'
cards=''.join(website_card(c) for c in e["cards"])
corrections=''.join(corr(c) for c in e["corrections"])
critique="""<section class="critique-intro"><p class="eyebrow">EDITORIAL REVIEW · SAME EDITION</p><h1>The old digest talks. The new one decides.</h1><p>Five independent approaches converged on a decision-first brief, with evidence and a persistent research docket on the website. This is a manually curated design experiment, not a benchmark result.</p></section>
<div class="concept-grid"><article><p class="eyebrow">CONCEPT A</p><h2>Decision dispatch</h2><p>One thesis, three things to test or adopt, and one release watch. Best email experience: fast decisions and caveats visible without opening papers.</p><p class="verdict">SELECTED FOR EMAIL</p></article><article><p class="eyebrow">CONCEPT B</p><h2>Research terminal</h2><p>Comparable evidence, filters, adverse results, and clickable receipts. Best web experience: drill into a claim or compare options without losing context.</p><p class="verdict">SELECTED FOR WEB</p></article><article><p class="eyebrow">CONCEPT C</p><h2>Weekly lab memo</h2><p>Persistent threads that connect results, disputed claims, and next experiments. Valuable synthesis, but too heavy for every daily email.</p><p class="verdict muted">RESERVE FOR WEEKLY</p></article></div>
<h2 class="section-title">What actually failed in the Jan 1 issue</h2>
<div class="audit-grid"><div class="audit-card"><strong>Buried coverage</strong><p>Partial-collection status appeared after the watch-list; here it is at the top.</p></div><div class="audit-card"><strong>Low signal</strong><p>Five generic “Why it matters” lines and repeated lead; no OmniALE best score or SkyCUA measured tradeoff.</p></div><div class="audit-card"><strong>Wrong implication</strong><p>ARM-FAT did not establish poisoning protection; LEGO SAM's trained Flash variant was obscured.</p></div><div class="audit-card"><strong>False freshness</strong><p>OmniALE and SkyCUA had already appeared Dec 31. They are follow-ups, not new headlines.</p></div><div class="audit-card"><strong>Unclear availability</strong><p>Grok 5 beta and River-1 Base were presented together as new knowledge-work options.</p></div><div class="audit-card"><strong>Meaningless score</strong><p>Selection scores were not claim-verification or product-quality measures. Avoid putting a star rating on editorial judgment.</p></div></div>
<h2 class="section-title">Corrections desk</h2>"""+corrections+"""<h2 class="section-title">Acceptance tests before promotion</h2>
<div class="testlist"><p><b>01</b> Reader can identify the OmniALE denominator and next evaluation change.</p><p><b>02</b> Reader can identify SkyCUA's negative result and distinguish model time from wall-clock time.</p><p><b>03</b> Reader can distinguish beta access from pretrained weights.</p><p><b>04</b> Reader can find a specific primary source in two actions or fewer.</p><p><b>05</b> Reader sees partial coverage and follow-up status immediately.</p></div>
<p class="notice">Success criteria, not claimed results. Test the rendered mobile/desktop designs and real reader time/correctness before claiming superiority.</p>
<p><a href="https://github.com/amaljithkuttamath/ai-radar/blob/fae217e82123843c22ee9d12c0f02ec3b52e2a2e/reports/2027-01-01-digest.md" target="_blank" rel="noopener">Read exact original issue</a> · <a href="https://amaljithkuttamath.github.io/radar/" target="_blank" rel="noopener">Current production website</a></p>"""
initial=e['cards'][0]
html=f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="Radar Next decision intelligence preview"><title>Radar / Next — Decision Desk</title><link rel="stylesheet" href="style.css"></head>
<body><header class="masthead"><div class="brand"><span class="mark">R</span><span>RADAR<span class="subbrand"> / NEXT</span><small>Research intelligence</small></span></div>
<nav aria-label="Preview views"><button data-view="desk" aria-pressed="true">Website</button><button data-view="email" aria-pressed="false">Email</button><button data-view="critique" aria-pressed="false">Critique</button></nav>
<div class="date"><strong>JAN 01, 2027</strong><small>Manual preview</small></div></header>
<main id="main"><div class="statusbar"><span class="status-dot"></span><strong>PARTIAL COVERAGE</strong><span>Import AI feed unavailable · 590 observed items · outside coverage unassessed</span></div>
<section id="desk" data-panel><div class="hero"><p class="eyebrow">THE DAILY SIGNAL &nbsp;·&nbsp; FOLLOW-UP EDITION</p><h1>The test is whether<br>agents <em>finish.</em></h1><p>{esc(e['lead'])}</p><div class="hero-bottom"><span>3 research decisions · 1 release watch</span><span>Source-checked editorial preview</span></div></div>
<div class="toolbar"><span class="eyebrow">DECISION QUEUE</span><div class="filters" aria-label="Filter decisions"><button aria-pressed="true" data-filter="ALL">All <span>4</span></button><button aria-pressed="false" data-filter="ADOPT">Adopt <span>1</span></button><button aria-pressed="false" data-filter="TEST">Test <span>2</span></button><button aria-pressed="false" data-filter="WATCH">Watch <span>1</span></button></div></div>
<div class="desk-grid"><div id="card-list">{cards}</div><aside class="inspector" id="inspector"><div class="inspector-head"><div class="eyebrow">SOURCE DESK</div><span class="chip neutral">MANUAL AUDIT</span></div><h2 id="inspect-title">{esc(initial['name'])}</h2><p class="meta" id="inspect-fresh">{esc(initial['freshness'])}</p><div class="rule"></div><p class="eyebrow">WHAT THE SOURCE SAYS</p><p class="receipt-text" id="inspect-evidence">{esc(initial['evidence'])}</p><p class="eyebrow">WHAT IT DOES NOT ESTABLISH</p><p class="receipt-text" id="inspect-limit">{esc(initial['caveat'])}</p><div class="rule"></div><p class="eyebrow">PRIMARY SOURCES</p><div class="inspect-links" id="inspect-links">{links(initial)}</div><p class="receipt-note">Author-reported or first-party source. No independent replication. Exact source version where provided; no fabricated evidence hashes or review score.</p><div class="next-step"><p class="eyebrow">NEXT EXPERIMENT</p><p id="inspect-next">{esc(initial['decision'])}</p></div></aside></div>
<section class="bottom"><h2>Reader's trail</h2><p>Follow research threads rather than treating the same paper as a new headline every day. This edition revisits Dec 31 OmniALE/SkyCUA and elevates SERG from the Jan 1 watch-list.</p><a href="https://github.com/amaljithkuttamath/ai-radar/blob/main/reports/2026-12-31-digest.md" target="_blank" rel="noopener">Dec 31 original</a> &nbsp;·&nbsp; <a href="https://github.com/amaljithkuttamath/ai-radar/blob/fae217e82123843c22ee9d12c0f02ec3b52e2a2e/reports/2027-01-01-digest.md" target="_blank" rel="noopener">Jan 1 original</a></section>
</section>
<section id="email" data-panel hidden><div class="email-top"><div><p class="eyebrow">INBOX PREVIEW</p><h1>One email. One thesis.</h1><p>Same evidence, tighter format. No star scores, repeated lead, or hidden caveats.</p></div><div class="email-controls"><button id="phone-mode" aria-pressed="false">Phone width</button> <a class="outline" href="email.html" target="_blank">Open email HTML</a></div></div>
<div class="mail-envelope" id="mail-envelope"><div class="mail-heading"><span>SUBJECT</span><strong>{esc(e['subject'])}</strong><span>PREHEADER</span><p>{esc(e['preheader'])}</p><span>STATUS</span><p>Manually edited sample · not sent</p></div><iframe title="Radar Next actual email HTML preview" src="email.html"></iframe></div></section>
<section id="critique" data-panel hidden>{critique}</section>
</main><footer><span>RADAR / NEXT</span><span>Preview only · main publication unchanged · January 1, 2027</span></footer><script src="app.js"></script></body></html>"""
(d/"index.html").write_text(html)

plain = [e["subject"], e["email_coverage"], e["email_lead"]]
for card in e["cards"]:
    plain += [
        f"{card['action']} | {card['freshness']} | {card['email_title']}",
        card["email_finding"],
        card.get("email_decision", ""),
        *(source["url"] for source in card["sources"]),
    ]
plain += [e["email_status"]]
(d / "email.txt").write_text("\n\n".join(value for value in plain if value) + "\n")
