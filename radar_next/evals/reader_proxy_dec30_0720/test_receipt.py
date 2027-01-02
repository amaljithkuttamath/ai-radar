"""Integrity checks for the frozen historical reader proxy, no new scoring."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def test_reader_proxy_receipt():
    s = json.loads((ROOT / "scores.json").read_text())
    assert hashlib.sha256((ROOT / "scores.json").read_bytes()).hexdigest() == "1c04f77d2256d4f52e19049fd0f141ddcf36afaba04b9cd0f488da85ad458d16"
    for f in ("questions.json", "gold.json", "manifest.json", "A-responses.json", "B-responses.json"):
        assert hashlib.sha256((ROOT / f).read_bytes()).hexdigest() == s["input_sha256"][f]
    origin = json.loads((ROOT / "arm-origins.json").read_text())
    assert origin["A"]["sha256"] == s["input_sha256"]["A.md"]
    assert origin["B"]["sha256"] == s["input_sha256"]["B.md"]
    for arm in ("A", "B"):
        rows = [r for r in s["grades"] if r["arm"] == arm]
        assert len(rows) == 6
        assert {k: sum(r["grade"] == k for r in rows) for k in ("full", "partial", "unsupported", "abstain")} == s["grade_counts"][arm]
        assert all(c["exact_at_line"] for r in rows for c in r["evidence_checks"])
