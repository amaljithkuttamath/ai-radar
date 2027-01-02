from copy import deepcopy
from html import escape
import json
from pathlib import Path

import pytest

from radar_next.ledger import canonical, sha
from radar_next.preview.discovery.render import render

ROOT = Path(__file__).parent
DATA = json.loads((ROOT / "discovery.json").read_text())


def resign(data):
    data["discovery_sha256"] = sha(canonical({k: v for k, v in data.items() if k != "discovery_sha256"}))


def test_committed_fragment_is_exact_and_preserves_all_qualifiers():
    html = render(DATA)
    assert html == (ROOT / "fragment.html").read_text()
    assert html.count('class="glance-item"') == 4
    assert "Claims, availability and sponsorship unassessed." in html
    assert "Curated for breadth, not popularity" in html
    assert "Captured feed · date unverified" in html
    assert "We will release our code at " in html
    for item in DATA["items"]:
        assert f'href="{escape(item["url"])}"' in html
        for quote in item["quotes"]:
            assert escape(quote["text"]) in html


@pytest.mark.parametrize("variant", ["fixture", "quote", "duplicate", "access", "sponsor", "scheme"])
def test_fail_closed_for_invalid_pointer_presentation(variant):
    data = deepcopy(DATA)
    item = data["items"][0]
    if variant == "fixture":
        item["label"] = "unknown"
    elif variant == "quote":
        item["quotes"][0]["text"] += " invented"
        resign(data)
    elif variant == "duplicate":
        item["item_id"] = data["lead_exclusions"]["item_ids"][0]
        resign(data)
    elif variant == "access":
        item["access_status"] = "available"
        resign(data)
    elif variant == "sponsor":
        item["sponsorship"] = "verified"
        resign(data)
    elif variant == "scheme":
        item["url"] = "http://example.org/article"
        resign(data)
    with pytest.raises(ValueError):
        render(data)
