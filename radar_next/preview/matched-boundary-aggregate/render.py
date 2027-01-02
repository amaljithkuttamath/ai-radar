"""Portable aggregate-only matched-boundary fragment."""

from pathlib import Path
import hashlib
import html
import json

ROOT = Path(__file__).parent
HASH = "7e4305a3780afb4315dbe91607a9d8a81ce29e3b637e35d986ddc3e0e3278879"


def read(path=ROOT / "aggregate.json"):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != HASH:
        raise ValueError("aggregate digest mismatch")
    return json.loads(raw)


def render(x):
    a = x["aggregate"]
    methods = ("baseline_exact", "centered_matched", "rightward_matched")

    def tr(label, values):
        return (
            "<tr><th scope='row'>"
            + html.escape(label)
            + "</th>"
            + "".join("<td>" + html.escape(str(v)) + "</td>" for v in values)
            + "</tr>"
        )

    def ratios(group, key, den="n"):
        return [f"{a[group][m][key]}/{a[group][m][den]}" for m in methods]

    rows = [
        tr("Complete boundary · 18 distinct queries", ratios("distinct_queries", "complete_boundary_union")),
        tr(
            "Complete boundary · six engineered gaps",
            ratios("engineered_local_gaps", "complete_boundary_union"),
        ),
        tr(
            "Intended proof-eligible boundary (not proof)",
            ratios("distinct_queries", "proof_eligible_complete_boundary", "proof_eligible_n"),
        ),
        tr(
            "Insufficient-target scope boundary only",
            ratios("distinct_queries", "insufficient_scope_boundary_complete", "insufficient_target_n"),
        ),
        tr(
            "Actual chars · 18 distinct queries",
            [f"{a['distinct_queries'][m]['actual_selected_chars_all_documents']:,}" for m in methods],
        ),
    ]
    return f"""<section id="matched-boundary-grade" aria-labelledby="matched-boundary-grade-title" style="margin:2rem 0;padding:1rem;border:1px solid #b5c6cb;border-radius:8px">
<p><small>DEC 31 · HISTORICAL OPEN DEVELOPMENT · CHARACTER-CAPPED PASSAGES</small></p>
<h2 id="matched-boundary-grade-title">A tighter contiguous window can cover more evidence</h2>
<p>Document ranks and selected identities held fixed. Every variant consumed no more characters than baseline on each document and query.</p>
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;text-align:left"><thead><tr><th scope="col">Exact authored boundary diagnostic</th><th scope="col">Baseline</th><th scope="col">Centered</th><th scope="col">Rightward</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<p>Centered: thirteen complete-boundary wins, zero losses, five ties. Rightward: twelve wins, zero complete-boundary losses, six ties; one case lost boundary characters. Word-boundary trimming reduced actual counts in both variants.</p>
<p><b>Limit:</b> This is exact boundary coverage, not semantic sufficiency or an actual recovered proof. The queries and six correlated source families are reused historical open-development examples. No human, held-out, provider, full-corpus or production claim. Actual chars are not measured tokens or monetary cost.</p>
<details><summary>Aggregate receipt provenance</summary><p><small>Frozen boundary audit SHA-256: <code>{x["grade_receipt_sha256"]}</code><br>Aggregate SHA-256: <code>{HASH}</code></small></p></details></section>
"""


if __name__ == "__main__":
    (ROOT / "section.html").write_text(render(read()))
