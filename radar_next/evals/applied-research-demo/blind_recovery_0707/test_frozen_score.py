import json
from pathlib import Path
from score_frozen import run


def test_frozen_score_reproduction():
    recorded = json.loads((Path(__file__).resolve().parent / "scores.json").read_text())
    # Non-executing score reproduction, never pass gold to a candidate.
    assert json.dumps(run(), indent=2, sort_keys=True) == json.dumps(recorded, indent=2, sort_keys=True)
    assert recorded["arms"]["verify_then_recover"]["strict"] == 24
    assert recorded["arms"]["verifier"]["false_abstain"] == 4
