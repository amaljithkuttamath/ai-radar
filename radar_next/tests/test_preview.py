from html.parser import HTMLParser
import json
from pathlib import Path
import shutil
import subprocess
import sys

PREVIEW = Path(__file__).resolve().parents[1] / "preview"


class EmailText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.words = []
        self.hide = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("head", "script", "style") or (tag == "div" and "display:none" in dict(attrs).get("style", "")):
            self.hide += 1

    def handle_endtag(self, tag):
        if self.hide and tag in ("head", "script", "style", "div"):
            self.hide -= 1

    def handle_data(self, text):
        if not self.hide:
            self.words.extend(text.split())


def test_preview_deterministic_outputs(tmp_path):
    copy = tmp_path / "preview"
    shutil.copytree(PREVIEW, copy)
    subprocess.run([sys.executable, "make_preview.py"], cwd=copy, check=True)
    for name in ("index.html", "email.html", "email.txt"):
        assert (PREVIEW / "dist" / name).read_bytes() == (copy / "dist" / name).read_bytes()


def test_preview_critical_qualifiers_visible_and_shared():
    dist = PREVIEW / "dist"
    packet = json.loads((dist / "edition.json").read_text())
    email = (dist / "email.html").read_text()
    web = (dist / "index.html").read_text()
    plain = (dist / "email.txt").read_text()
    reader = EmailText()
    reader.feed(email)
    text = " ".join(reader.words)
    assert 195 <= len(reader.words) <= 280
    # Diagnostic content gates, not broad claim correctness or reader preference.
    for phrase in ("62.34/100", "88 professional", "70.5% of zero scores", "63.64", "54.55",
                   "model time", "request-access beta", "pretrained completion", "Import AI"):
        for variant in (text, web, plain):
            assert phrase.lower() in variant.lower(), phrase
    for card in packet["cards"]:
        for source in card["sources"]:
            for variant in (email, web, plain):
                assert source["url"] in variant
    assert "not sent" in email.lower()
    assert "not independently replicated" in email.lower()
    assert "follow-up" in email.lower()
    assert "follow-up" in web.lower()


def render_packet(tmp_path, packet):
    copy = tmp_path / "preview"
    shutil.copytree(PREVIEW, copy)
    (copy / "dist" / "edition.json").write_text(json.dumps(packet))
    subprocess.run([sys.executable, "make_preview.py"], cwd=copy, check=True)
    return {name: (copy / "dist" / name).read_text() for name in ("index.html", "email.html", "email.txt")}


def synthetic_packet():
    """Synthetic changed edition, deliberately reuses skycua ID, no real source assertion."""
    return {
        "schema_version": 2,
        "origin": "manual_preview",
        "edition": "2031-02-03",
        "subject": "SYNTHETIC · Changed packet",
        "preheader": "Fixture-only comparison",
        "headline": "A different dated headline",
        "lead": "Synthetic reader fixture. No real research claim.",
        "email_lead": "Synthetic only.",
        "hero_label": "SYNTHETIC · NEW EDITION",
        "reader_trail": "Synthetic changed edition trail.",
        "empty_message": "No source-backed decisions available.",
        "collection": {"status": "ok", "observations": 17, "issues": [], "external_coverage": "unassessed"},
        "status": "Synthetic mock-up only; not sent.",
        "email_status": "Synthetic mock-up only; not sent.",
        "edition_links": [{"label": "Dated fixture target", "url": "https://example.org/editions/2031-02-03"},
                          {"label": "Preview target", "url": "https://example.org/preview/2031-02-03"}],
        "cards": [
            {"id": "skycua", "action": "TEST", "topic": "Synthetic", "freshness": "FIXTURE NEW",
             "title": "Changed ID reused", "name": "Synthetic comparison", "metric_label": "Test duration ratio",
             "headline_metric": {"kind": "ratio", "comparison": "latency"},
             "finding": "Synthetic findings.", "email_finding": "Synthetic findings.",
             "decision": "Test the new value.", "email_decision": "Test the new value.",
             "caveat": "Synthetic not real.", "evidence": "Synthetic source evidence.",
             "email_title": "Changed ID reused", "email_role": "primary",
             "sources": [{"label": "Synthetic source", "url": "https://example.org/method"}],
             "comparisons": [
                 {"id": "score", "label": "Synthetic mean fractional credit", "unit": "%",
                  "before": 41.2, "after": 48.3, "source": "https://example.org/method"},
                 {"id": "latency", "label": "Synthetic model time", "unit": "s",
                  "before": 80, "after": 40, "source": "https://example.org/method"},
                 {"id": "negative", "label": "Synthetic completion fraction", "unit": "%",
                  "before": 50, "after": 37, "source": "https://example.org/method"},
             ]},
            {"id": "extra", "action": "WATCH", "topic": "Synthetic", "freshness": "FIXTURE WATCH",
             "title": "Compact fixture", "name": "Synthetic extra", "metric": "Pending",
             "metric_label": "Test status", "finding": "Another synthetic claim.", "decision": "Wait.",
             "caveat": "Not real.", "evidence": "Synthetic only.", "email_title": "Compact fixture",
             "email_finding": "Another synthetic claim.", "email_role": "compact",
             "email_decision": "Wait.", "sources": [{"label": "Synthetic extra source", "url": "https://example.org/extra"}]},
        ],
        "corrections": []
    }


def test_second_edition_changed_date_metrics_roles_and_source_targets(tmp_path):
    packet = synthetic_packet()
    outputs = render_packet(tmp_path, packet)
    for name, output in outputs.items():
        for term in ("FEB 03, 2031", "17 observations", "A different dated headline",
                     "41.2 → 48.3%", "80 → 40s", "50 → 37%", "Changed ID reused", "Compact fixture",
                     "https://example.org/editions/2031-02-03", "https://example.org/preview/2031-02-03",
                     "https://example.org/method", "https://example.org/extra"):
            assert term in output, (name, term)
        for stale in ("JAN 01, 2027", "590 observations", "Import AI", "OmniALE", "SERG",
                      "57.62", "65.62", "63.64", "54.55", "70.5%"):
            assert stale not in output, (name, stale)
        assert output.index("Changed ID reused") < output.index("Compact fixture")
    assert 'width:41.2%' in outputs["index.html"]
    assert 'width:48.3%' in outputs["index.html"]
    assert '+7.10 pp' in outputs["index.html"]
    assert '-13.00 pp' in outputs["index.html"]
    assert '~2.0×' in outputs["index.html"]
    assert 'href="index.html"' not in outputs["email.html"]
    assert 'All <span>2</span>' in outputs["index.html"]
    assert 'Test <span>1</span>' in outputs["index.html"]


def test_empty_degraded_edition_fails_closed_without_yesterday_filler(tmp_path):
    packet = synthetic_packet()
    packet["collection"] = {"status": "failed", "observations": 0,
                            "issues": ["Synthetic feeds unavailable"], "external_coverage": "unassessed"}
    packet["cards"] = []
    outputs = render_packet(tmp_path, packet)
    for name, output in outputs.items():
        for term in ("FEB 03, 2031", "0 observations", "Synthetic feeds unavailable",
                     "No source-backed decisions available."):
            assert term in output, (name, term)
        assert "Changed ID reused" not in output
        assert "OmniALE" not in output
    assert "No evidence cards" in outputs["index.html"]
    assert "publication blocked" in outputs["index.html"]
    assert 'All <span>0</span>' in outputs["index.html"]


def test_packet_requires_absolute_secure_target_and_comparison_source(tmp_path):
    packet = synthetic_packet()
    packet["edition_links"][0]["url"] = "index.html"
    import pytest
    with pytest.raises(subprocess.CalledProcessError):
        render_packet(tmp_path, packet)
    packet = synthetic_packet()
    packet["cards"][0]["comparisons"][0]["source"] = "https://example.org/unprovided"
    other = tmp_path / "second"
    other.mkdir()
    with pytest.raises(subprocess.CalledProcessError):
        render_packet(other, packet)
