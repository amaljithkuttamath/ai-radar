import json
from pathlib import Path
from score_typed_frozen import run


def test_reproduces_frozen_typed_score():
    recorded = json.loads((Path(__file__).resolve().parent / "scores.json").read_text())
    assert json.dumps(run(), sort_keys=True) == json.dumps(recorded, sort_keys=True)
    assert recorded["metrics"]["correct_answerable"] == 18
    assert recorded["metrics"]["correct_abstain"] == 14
