import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def test_equal_budget_frozen_receipt():
    s = json.loads((ROOT / "blind-scores.json").read_text())
    assert hashlib.sha256((ROOT / "blind-scores.json").read_bytes()).hexdigest() == "78c224a2fa1ae313a9e4e95e3c42a673883623dba9826447ebe826045ae35001"
    for n in ("questions.json", "gold.json", "manifest.json", "R-blind.json", "S-blind.json"):
        assert hashlib.sha256((ROOT / n).read_bytes()).hexdigest() == s["input_hashes"][n]
    for arm in ("R", "S"):
        answer = json.loads((ROOT / (arm + "-blind.json")).read_text())
        assert len(answer["answers"]) == 6
        assert sum(len(a["answer"].split()) for a in answer["answers"]) == answer["total_answer_words"] <= 450
        assert sum(s["counts"][arm].values()) == 6
    assert sum(s["preference_counts"].values()) == 6
