"""Render compact editorial discovery from a verified, frozen pointer fixture."""
import argparse
from html import escape
import json
from pathlib import Path

from radar_next.ledger import canonical, sha
from radar_next.preview.packet import require_https


def render(data: dict) -> str:
    expected = sha(canonical({k: v for k, v in data.items() if k != "discovery_sha256"}))
    if (data.get("discovery_sha256") != expected
            or data.get("origin") != "curated-frozen-discovery-v1"
            or data.get("semantic_support") != "unassessed" or data.get("publication_eligible") is not False):
        raise ValueError("unknown or modified curiosity strip fixture")
    excluded = data["lead_exclusions"]
    ids, urls, cards = set(excluded["item_ids"]), set(excluded["urls"]), []
    for item in data["items"]:
        item_id, url = item["item_id"], require_https(item["url"])
        if item_id in ids or url in urls:
            raise ValueError("repeated source identity")
        ids.add(item_id)
        urls.add(url)
        if (item.get("semantic_support") != "unassessed" or item.get("publication_eligible") is not False
                or item.get("sponsorship") != "unassessed_no_explicit_marker_in_captured_record"):
            raise ValueError("pointer cannot claim trusted semantic or sponsorship status")
        if item["source_kind"] == "paper_metadata":
            provenance = "Paper · author claim"
        elif item["source_kind"] == "unassessed":
            provenance = "Captured feed · date unverified"
        else:
            raise ValueError("inadmissible pointer source")
        if item["access_status"] not in {"unverified", "source_future_statement_included"}:
            raise ValueError("pointer cannot claim verified availability")
        # The long RealCodeBench title can be shortened only to its exact prefix.
        title = item["label"].split(":")[0] if item["label"].startswith("RealCodeBench:") else item["label"]
        if title not in item["source_title"] or not item["quotes"]:
            raise ValueError("pointer requires a captured title and quoted source")
        quote_parts = []
        for quote in item["quotes"]:
            text = quote["text"]
            if quote["span_sha256"] != sha(text.encode()):
                raise ValueError("modified quote span")
            # Source link is always inline in the title; preserve exact quote wording.
            quote_parts.append(escape(text))
        quotes = " ".join("“" + s + "”" for s in quote_parts)
        cards.append(
            f'<article class="glance-item" data-item-id="{escape(item_id)}">'
            f'<h3><a href="{escape(url)}" title="{escape(item["source_title"])}" '
            f'target="_blank" rel="noopener noreferrer">{escape(title)}</a></h3>'
            f'<p class="glance-claim">{quotes}</p>'
            f'<p class="glance-source">{escape(provenance)}</p></article>'
        )
    if len(cards) != data["metrics"]["selected"]:
        raise ValueError("pointer count mismatch")
    return (
        '<section class="glance" aria-labelledby="glance-heading" '
        f'data-discovery-sha256="{expected}">\n'
        '<div class="glance-heading"><h2 id="glance-heading">Worth a glance</h2>'
        '<p>Curated for breadth, not popularity. Claims, availability and sponsorship unassessed.</p></div>\n'
        '<div class="glance-grid">\n' + "\n".join(cards) + '\n</div>\n'
        '<p class="glance-receipts"><a href="discovery.json">Captured source receipts</a></p>\n'
        '</section>\n'
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.write_text(render(json.loads(args.fixture.read_text())))


if __name__ == "__main__":
    main()
