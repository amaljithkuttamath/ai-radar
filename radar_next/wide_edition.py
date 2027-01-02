"""Layered, in-session-curated reader edition with frozen fact receipts.

The deep cards reuse a verified reader packet. Additional short pointers are
agent-authored templates, not autonomous editorial selection or semantic review.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from html import escape

from .evidence import find_span
from .ledger import Ledger, canonical, sha
from .preview.packet import require_https
from .reader import render_template, verify_against_plan

VERSION = "layered-reader-curated-v1"
PROMOTION = re.compile(r"\b(?:sponsored|advertorial|paid partnership|advertisement)\b", re.I)
FUTURE = re.compile(r"\b(?:will (?:release|publish|be available|be released)|not yet available|coming soon|upon acceptance)\b", re.I)


def receipt(ledger: Ledger, sid: str, row: dict, fact: dict) -> dict:
    span = find_span(row, fact["anchor"])
    span.check(ledger, sid)
    if span.quote.count(fact["value"]) != 1 or not fact["value"].strip():
        raise ValueError("fact value is not a unique source literal")
    obj = {"fact_id": fact["id"], "role": fact["role"], "value": fact["value"],
           "observation_id": row["id"], "item_id": row["item_id"], "body_sha256": span.body_sha,
           "start": span.start, "end": span.end, "span_sha256": sha(span.quote.encode()),
           "source_url": row["url"], "observed_at": row["observed_at"], "published_at": row["published_at"],
           "semantic_support": "unassessed", "span_integrity": "pass"}
    obj["receipt_id"] = "fact:" + sha(canonical(obj))
    return obj


def temporal(ledger: Ledger, sid: str, row: dict, prior_id: str) -> dict:
    now = ledger.summary(sid)
    before = ledger.summary(prior_id)
    if before["completed_at"] >= now["completed_at"]:
        raise ValueError("prior comparison must precede current snapshot")
    rows = ledger.observations(prior_id, row["item_id"])
    if len(rows) != 1 or rows[0]["body_sha"] != row["body_sha"]:
        raise ValueError("cannot claim unchanged captured body")
    old = rows[0]
    if old["observed_at"] >= row["observed_at"]:
        raise ValueError("prior observation time must precede current")
    return {"relation": "exact_same_captured_body", "prior_snapshot_id": prior_id,
            "prior_observation_id": old["id"], "prior_observed_at": old["observed_at"],
            "current_observation_id": row["id"], "current_observed_at": row["observed_at"],
            "body_sha256": row["body_sha"], "semantic_novelty": "unassessed"}


def build_item(ledger: Ledger, sid: str, cutoff: str, spec: dict) -> dict:
    rows = ledger.observations(sid, spec["item_id"])
    if len(rows) != 1:
        raise ValueError("missing or ambiguous archived source")
    row = rows[0]
    if row["body_sha"] != spec["expected_body_sha256"]:
        raise ValueError("unexpected source body")
    if row["observed_at"] > cutoff or (row["published_at"] and row["published_at"] > cutoff):
        raise ValueError("source after cutoff")
    if row["kind"] not in {"paper_metadata", "unassessed"}:
        raise ValueError("community activity is not substantive evidence")
    raw = json.loads(row["raw_json"])
    if raw.get("sponsored") is True or PROMOTION.search(row["title"] + " " + row["body"]):
        raise ValueError("promotion marker; withhold")
    if spec["label"] not in row["title"]:
        raise ValueError("label must be literal source title fragment")
    require_https(row["url"])
    values = {}
    receipts = []
    for f in spec["facts"]:
        if f["id"] in values:
            raise ValueError("duplicate fact")
        r = receipt(ledger, sid, row, f)
        values[f["id"]] = r["value"]
        receipts.append(r)
    text, used = render_template(spec["template"], values)
    if used != set(values):
        raise ValueError("every fact must be rendered")
    if row["kind"] == "unassessed" and text != row["body"].strip():
        raise ValueError("unassessed provider statement needs full captured body")
    # Explicit future-access statements cannot be left off a pointer that
    # references the source; retain the whole relevant sentence.
    from .proposer import sentences
    for s in sentences(row["body"]):
        if FUTURE.search(s.text) and s.text not in text:
            raise ValueError("future availability statement omitted")
    links = []
    for link in spec.get("practical_links", []):
        url = require_https(link["url"])
        captured = url in (raw.get("links") or {}).values()
        quoted = bool(re.search(re.escape(url) + r"(?=$|[\s.,;!\)\]])", row["body"]))
        if not captured and not quoted:
            raise ValueError("practical URL not captured")
        links.append({"label": link["label"], "url": url,
                      "basis": "captured metadata" if captured else "captured abstract",
                      "live_access": "unverified"})
    same = temporal(ledger, sid, row, spec["same_body_prior_snapshot_id"]) if spec.get("same_body_prior_snapshot_id") else None
    if not 20 <= len(text.split()) <= 75:
        raise ValueError("short discovery outside 20–75 prose words")
    return {"item_id": row["item_id"], "title": row["title"], "label": spec["label"],
            "topic": spec["topic"], "source": row["source"], "kind": row["kind"],
            "source_url": row["url"], "observation_id": row["id"], "body_sha256": row["body_sha"],
            "text": text, "words": len(text.split()), "receipts": receipts, "practical_links": links,
            "temporal_relation": same, "semantic_support": "unassessed",
            "source_version": "captured URL only, version unverified",
            "source_access": "unverified", "sponsorship": "unassessed"}


def compose(ledger: Ledger, plan: dict, deep_packet: dict, deep_plan: dict) -> dict:
    verify_against_plan(ledger, deep_packet, deep_plan)
    sid = plan["snapshot_id"]
    if deep_packet["provenance"]["snapshot_id"] != sid:
        raise ValueError("deep packet and wide source snapshots differ")
    snapshot = ledger.summary(sid)
    if plan["edition"] != snapshot["completed_at"][:10] or plan["schema_version"] != 1:
        raise ValueError("plan date/version mismatched")
    if not 10 <= len(plan["items"]) <= 15:
        raise ValueError("wide edition expects 10–15 discovery pointers")
    if any(ch.isdigit() for ch in plan["thesis"]):
        raise ValueError("thesis must not introduce unbound quantitative claims")
    def identity_url(url):
        return re.sub(r"v[1-9][0-9]*$", "", url.rstrip("/")) if url.startswith("https://arxiv.org/abs/") else url.rstrip("/")
    used = {r["item_id"] for c in deep_packet["cards"] for r in c["receipts"]}
    used_urls = {identity_url(s["url"]) for c in deep_packet["cards"] for s in c["sources"]}
    result = {"schema_version": 1, "origin": VERSION, "edition": plan["edition"], "snapshot_id": sid,
              "archive_sha256": snapshot["archive_sha"], "as_of": snapshot["completed_at"],
              "collection_status": snapshot["manifest_status"], "observations": snapshot["observation_count"],
              "source_issues": snapshot["reported_source_issues"], "external_coverage": "unassessed",
              "plan_sha256": sha(canonical(plan)), "deep_packet_sha256": deep_packet["packet_sha256"],
              "thesis": plan["thesis"], "deep": deep_packet["cards"], "deep_links": deep_packet["edition_links"],
              "sections": [], "semantic_support": "unassessed", "review_identity_verified": False,
              "publication_eligible": False, "model_calls": 0,
              "author_mode": "in-session agent-curated plan; deterministic rendering"}
    section_map = {}
    for section in plan["sections"]:
        if section in section_map:
            raise ValueError("duplicate section")
        section_map[section] = {"title": section, "items": []}
        result["sections"].append(section_map[section])
    for spec in plan["items"]:
        item = build_item(ledger, sid, snapshot["completed_at"], spec)
        if item["item_id"] in used or identity_url(item["source_url"]) in used_urls:
            raise ValueError("duplicate lead/discovery source item")
        used.add(item["item_id"])
        used_urls.add(identity_url(item["source_url"]))
        if item["topic"] not in section_map:
            raise ValueError("unrecognized section")
        section_map[item["topic"]]["items"].append(item)
    if any(not s["items"] for s in result["sections"]):
        raise ValueError("empty topic section")
    result["metrics"] = {"deep_cards": len(result["deep"]),
                         "deep_fact_receipts": sum(len(c["receipts"]) for c in result["deep"]),
                         "discovery_items": sum(len(s["items"]) for s in result["sections"]),
                         "discovery_receipts": sum(len(i["receipts"]) for s in result["sections"] for i in s["items"]),
                         "discovery_prose_words": sum(i["words"] for s in result["sections"] for i in s["items"]),
                         "source_item_identities": len(used)}
    result["edition_sha256"] = sha(canonical(result))
    return result


def validate_post_audit(result: dict, audit: dict) -> None:
    """Later source reading is separate from the historic packet and its receipts."""
    if (audit.get("schema_version") != 1 or audit.get("historical_snapshot_id") != result["snapshot_id"]
            or audit.get("deep_packet_sha256") != result["deep_packet_sha256"]
            or audit.get("observed_date", "") <= result["edition"]
            or audit.get("frozen_archive_evidence") is not False
            or audit.get("publication_eligible") is not False):
        raise ValueError("post-replay audit provenance must remain separate and later-dated")
    deep_ids = {c["id"] for c in result["deep"]}
    discovery_ids = {c["item_id"] for section in result["sections"] for c in section["items"]}
    if {n["id"] for n in audit["deep_notes"]} != deep_ids:
        raise ValueError("post-replay deep audit scope is incomplete or differs")
    if any(n["id"] not in discovery_ids for n in audit["discovery_notes"]):
        raise ValueError("post-replay discovery audit references unrelated items")
    for note in audit["deep_notes"] + audit["discovery_notes"]:
        if not note["text"].strip() or not note["sources"]:
            raise ValueError("post-replay note needs source and scoped text")
        for source in note["sources"]:
            require_https(source["url"])


def audit_md(audit: dict, *, deep: bool) -> list[str]:
    heading = "Later full-text audit — deep decisions" if deep else "Later full-text audit — discovery qualifications"
    lines = [f"## {heading}", "", f"Observed {audit['observed_date']}, after the historical replay. "
             "These versioned full-text observations are NOT frozen abstract receipts or independent replication.", ""]
    for note in audit["deep_notes" if deep else "discovery_notes"]:
        sources = " · ".join(f"[{source['label']}]({source['url']})" for source in note["sources"])
        lines += [f"- **{note['title']}** — {note['text']} {sources}"]
    return lines + [""]


def audit_html(audit: dict, *, deep: bool) -> str:
    heading = "Later full-text audit — deep decisions" if deep else "Later full-text audit — discovery qualifications"
    section_id = "post-replay-audit" if deep else "post-replay-discovery-audit"
    parts = []
    for note in audit["deep_notes" if deep else "discovery_notes"]:
        links = " · ".join(f'<a href="{escape(source["url"])}">{escape(source["label"])}</a>' for source in note["sources"])
        parts.append(f'<article><h3>{escape(note["title"])}</h3><p>{escape(note["text"])}</p><small>{links}</small></article>')
    return f'<section class="audit" id="{section_id}"><div class="eyebrow">LATER SOURCE CHECK · {escape(audit["observed_date"])}</div><h2>{heading}</h2><p>Versioned full texts checked after the historical replay. Not frozen abstract receipts or independent replication.</p><div class="grid">{"".join(parts)}</div></section>'


def render_md(result: dict, audit: dict | None = None) -> str:
    issue = ", ".join(f"{i['source']} ({i['status']})" for i in result["source_issues"]) or "none reported"
    lines = [f"# AI Radar · {result['edition']}", "", result["thesis"], "",
             f"**Coverage:** {result['observations']} observations; {result['collection_status']} collection; "
             f"{issue}. External coverage and independent semantic review unassessed. In-session author replay; not published.",
             ""]
    if audit:
        validate_post_audit(result, audit)
        lines += [f"**Later evidence check ({audit['observed_date']}): [read material qualifications](#later-full-text-audit--deep-decisions).** [Separate source notes](post-replay-audit-2027-01-02.md). The historical receipt packet remains separate.", ""]
    lines += ["## Three decisions", ""]
    for c in result["deep"]:
        lines += [f"### {c['action']} · {c['title']}", "", c["finding"], "",
                  "**Limit:** " + c["caveat"], "**Next:** " + c["decision"],
                  " · ".join(f"[{s['label']}]({s['url']})" for s in c["sources"]), ""]
    if audit:
        lines += audit_md(audit, deep=True)
    lines += ["## Wider radar", "",
              "Selected source reports, not full summaries. Captured links are unverified live; source sponsorship and novelty unassessed unless an exact earlier observation is stated.", ""]
    for section in result["sections"]:
        lines += ["### " + section["title"], ""]
        for i in section["items"]:
            provenance = " _(unassessed provider feed; date/access unverified)_" if i["kind"] == "unassessed" else ""
            body = "“" + i["text"] + "”" if i["kind"] == "unassessed" else i["text"]
            item = f"- **[{i['label']}]({i['source_url']})**{provenance} — {body}"
            if i["temporal_relation"]:
                date = i["temporal_relation"]["prior_observed_at"][:10]
                item += f" *Same captured abstract as {date}; not a new version claim.*"
            if i["practical_links"]:
                item += " " + " · ".join(f"[{link['label']}]({link['url']})" for link in i["practical_links"]) + " (captured; unverified)"
            if audit and i["item_id"] in {n["id"] for n in audit["discovery_notes"]}:
                item += " [Later source qualification](#later-full-text-audit--discovery-qualifications)."
            lines.append(item)
        lines.append("")
    if audit:
        lines += audit_md(audit, deep=False)
    lines += ["---", "Original issue / links: " + " · ".join(f"[{link['label']}]({link['url']})" for link in result["deep_links"]),
              "Historical quantitative discovery statements have exact archived source-span receipts in edition.json. Later audit statements are separate source readings. No reader preference or universe-coverage estimate."]
    return "\n".join(lines) + "\n"


def render_html(result: dict, audit: dict | None = None) -> str:
    if audit:
        validate_post_audit(result, audit)
    later_ids = {n["id"] for n in audit["discovery_notes"]} if audit else set()
    def a(label,url):return f'<a href="{escape(url)}">{escape(label)}</a>'
    def evidence_details(rs):
        parts = []
        for r in rs:
            body = r["body_sha256"][:12]
            span = r["span_sha256"][:12]
            parts.append(f'<li><b>{escape(r["role"])}</b>: {escape(r["value"])}<small>Span {r["start"]}–{r["end"]} · body {body} · span {span}</small></li>')
        return f'<details><summary>Source receipts ({len(rs)})</summary><ul>{"".join(parts)}</ul><small>Exact frozen spans, semantic support unassessed.</small></details>'
    issue=", ".join(f"{i['source']} ({i['status']})" for i in result["source_issues"]) or "none reported"
    sections=[]
    for c in result["deep"]:
        sections.append(f'<article><div class="eyebrow">{escape(c["action"])}</div><h3>{escape(c["title"])}</h3><p>{escape(c["finding"])}</p><p class="limit"><b>Limit</b> {escape(c["caveat"])}</p><p><b>Next</b> {escape(c["decision"])}</p><p>{" · ".join(a(s["label"],s["url"]) for s in c["sources"])}</p>{evidence_details(c["receipts"])}</article>')
    deep="".join(sections)
    blocks=[]
    for s in result["sections"]:
        items=[]
        for i in s["items"]:
            note=[]
            if i["kind"]=="unassessed":
                note.append("Unassessed provider feed; publication date and access unverified")
            if i["temporal_relation"]:
                note.append("Same captured abstract as "+i["temporal_relation"]["prior_observed_at"][:10]+"; novelty unassessed")
            if i["practical_links"]:
                note.append(" · ".join(a(link["label"],link["url"]) for link in i["practical_links"])+" (captured, unverified)")
            if i["item_id"] in later_ids:
                note.append('<a href="#post-replay-discovery-audit">Later source qualification</a>')
            quote = "“" + i["text"] + "”" if i["kind"] == "unassessed" else i["text"]
            items.append(f'<article><h3>{a(i["label"],i["source_url"])}</h3><p>{escape(quote)}</p><small>{" · ".join(note)}</small>{evidence_details(i["receipts"])}</article>')
        blocks.append(f'<section><h2>{escape(s["title"])}</h2><div class="grid">{"".join(items)}</div></section>')
    css="*{box-sizing:border-box}body{background:#f6f4ed;color:#1e2922;font:17px/1.6 system-ui,sans-serif;margin:0}main{max-width:1040px;padding:30px 22px 64px;margin:auto}h1,h2,h3{font-family:Georgia,serif;line-height:1.15}h1{font-size:clamp(36px,6vw,62px);margin:.4em 0 .2em}h2{font-size:30px;margin:42px 0 15px}h3{font-size:22px;margin:6px 0 10px}a{color:#79511b;text-underline-offset:3px}.eyebrow{font-weight:700;letter-spacing:2px;color:#7d5126;font-size:12px}.sub{color:#516354}.status{border-left:4px solid #9b6628;padding:9px 12px;background:#f0e4cd}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:18px}article{padding:18px 22px;border:1px solid #dedbd0;background:#fffdf7}article p{margin:9px 0}.limit{color:#654a2b}small{color:#53665a}.lead{display:grid;gap:13px}details{margin-top:14px;border-top:1px solid #e0dbd0;padding-top:9px;font-size:14px}summary{cursor:pointer;font-weight:650;color:#79511b}details ul{padding-left:20px}details small{display:block;overflow-wrap:anywhere} .audit{background:#e8eee6;padding:18px 20px 22px;margin-top:30px;border-left:4px solid #517451}.audit h2{margin:10px 0 14px}footer{border-top:1px solid #cec8b9;margin-top:45px;padding-top:15px;color:#5b6358}"
    footer_links = " · ".join(a(link["label"],link["url"]) for link in result["deep_links"])
    audit_banner = f'<p class="status"><b>Later evidence check · {escape(audit["observed_date"])}:</b> <a href="#post-replay-audit">read material qualifications</a>. Historical receipts remain separate.</p>' if audit else ""
    audit_deep = audit_html(audit, deep=True) if audit else ""
    audit_discovery = audit_html(audit, deep=False) if audit else ""
    return f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AI Radar · {escape(result["edition"])}</title><style>{css}</style><main><div class="eyebrow">RADAR / NEXT · {escape(result["edition"])} · DEVELOPMENT REPLAY</div><h1>Decisions first. Breadth next.</h1><p class="sub">{escape(result["thesis"])}</p><div class="status">{result["observations"]} captured observations · {escape(result["collection_status"])} collection · {escape(issue)}. Coverage and semantic support unassessed; not published.</div>{audit_banner}<h2>Three decisions</h2><div class="lead">{deep}</div>{audit_deep}<h2>Wider radar</h2><p class="sub">Curated source reports, not verified full summaries. Live access, sponsorship and novelty unassessed.</p>{"".join(blocks)}{audit_discovery}<footer>In-session agent-curated source replay. Exact evidence receipts in edition.json. No independent validation or reader preference claim.<p>{footer_links}</p></footer></main></html>'


def main() -> int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--prior",type=Path,action="append",default=[])
    p.add_argument("--db",type=Path,required=True)
    p.add_argument("--plan",type=Path,required=True)
    p.add_argument("--deep-packet",type=Path,required=True)
    p.add_argument("--deep-plan",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--post-audit",type=Path)
    args=p.parse_args()
    plan=json.loads(args.plan.read_text())
    dp=json.loads(args.deep_packet.read_text())
    dplan=json.loads(args.deep_plan.read_text())
    with Ledger(args.db) as ledger:
        ledger.import_archive(args.archive)
        for archive in args.prior:
            ledger.import_archive(archive)
        result=compose(ledger,plan,dp,dplan)
        if canonical(result)!=canonical(compose(ledger,plan,dp,dplan)):
            raise ValueError("nonreproducible wide edition")
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/"edition.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
    audit=json.loads(args.post_audit.read_text()) if args.post_audit else None
    if audit:
        validate_post_audit(result,audit)
    (args.out/"edition.md").write_text(render_md(result,audit))
    (args.out/"index.html").write_text(render_html(result,audit))
    print(json.dumps({"edition_sha256":result["edition_sha256"],"metrics":result["metrics"]},indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
