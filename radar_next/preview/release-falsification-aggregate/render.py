"""Deterministic aggregate-only embedded panel; no scripts or URLs."""

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def render(a):
    rows = []
    for key, label in [("naive", "Naive date proxy"), ("strict", "Strict event gate")]:
        v = a["comparison"][key]
        rows.append(
            f'<tr><th scope="row">{label}</th><td>{v["expected_event_promotions"]}</td><td>{v["expected_non_event_promotions"]}</td><td>{v["abstentions"]}</td></tr>'
        )
    return f"""<section id="synthetic-falsification" aria-labelledby="synthetic-falsification-title">
  <h2 id="synthetic-falsification-title">Can activity masquerade as a release?</h2>
  <p><strong>Designed stress test · {a["rows"]} synthetic rows</strong> ({a["expected_event_rows"]} expected events, {a["expected_non_event_rows"]} expected non-events). A date alone is a poor proxy for a release.</p>
  <table>
    <caption>Expected-category promotions and withheld rows in the same synthetic test</caption>
    <thead><tr><th scope="col">Rule</th><th scope="col">Expected events promoted</th><th scope="col">Non-events promoted</th><th scope="col">Abstained</th></tr></thead>
    <tbody>{"".join(rows)}</tbody>
  </table>
  <p>The strict gate withheld {a["comparison"]["strict"]["abstentions"]} non-events instead of labeling them as launches. {a["retained_rows"]} rows were retained for inspection and {a["rejected_rows"]} malformed row was rejected; retained is not released. A changed registry reference alone did not imply a release or establish semantic change.</p>
  <p><strong>Remaining limits:</strong> unknown and malformed date states can collapse into the same category; a publication-looking conflict type must still be blocked by its conflict state. This report tests deliberately constructed inputs, not the live feed. It establishes neither live precision or recall nor any actual verified launch; production eligibility is not granted.</p>
</section>
"""


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    s = render(json.loads((HERE / "aggregate.json").read_text()))
    f = HERE / "section.html"
    if a.check:
        assert f.read_text() == s
    else:
        f.write_text(s)
