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
