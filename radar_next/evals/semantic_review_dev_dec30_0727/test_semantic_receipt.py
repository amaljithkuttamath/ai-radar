import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def test_frozen_semantic_receipt():
    score = json.loads((ROOT / "scores.json").read_text())
    assert hashlib.sha256((ROOT / "scores.json").read_bytes()).hexdigest() == "8c9d7f1448bee1ddfaf759c0d828be7c28c3b1a9a797986f26e349a9f18efd45"
    for name, h in score["sha256"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == h
    rows = score["scores"]
    assert len(rows) == score["metrics"]["claims"] == 12
    assert sum(x["label_match"] for x in rows) == 12
    assert sum(x["minimum_set_covered"] for x in rows) == 12
    assert sum(x["contradiction_set_matches"] is True for x in rows) == 4
