import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).parent
HASH = "b96b12bfd4fe09e8c215e23fc9b47b46add8d60d6e3508546366277b6d718c18"


def read(p=ROOT / "aggregate.json"):
    raw = Path(p).read_bytes()
    if hashlib.sha256(raw).hexdigest() != HASH:
        raise ValueError("aggregate digest mismatch")
    return json.loads(raw)


def e(x):
    return html.escape(str(x), quote=True)


def render(x):
    a = x["arms"]
    n = x["n"]

    def row(label, values):
        return f"<tr><th scope='row'>{e(label)}</th>" + "".join(f"<td>{e(v)}</td>" for v in values) + "</tr>"

    arms = ("A1", "A2", "B")
    rows = [
        row(label, [f"{a[k][metric]}/{n}" for k in arms])
        for label, metric in [
            ("Correct decision", "decision_correct"),
            ("Exact decisive record set", "exact_decisive_record_sets"),
            ("Correct decision + exact evidence", "both_correct"),
        ]
    ]
    rows.extend(
        row(label, [a[k][metric] for k in arms])
        for label, metric in [
            ("False SUPPORT (gold HOLD/REJECT)", "false_support"),
            ("False REJECT", "false_reject"),
            ("Unnecessary HOLD", "unnecessary_hold"),
        ]
    )
    rows.append(row("Actual evidence characters", [f"{x['evidence_chars'][k]:,}" for k in arms]))
    repeat = x["pairs"]["A1_A2"]
    p = x["pairs"]["A1_B"]
    p2 = x["pairs"]["A2_B"]
    if p != p2:
        raise ValueError("paired comparison not identical")
    excess = (p["decision_disagreements"] - repeat["decision_disagreements"]) / n * 100
    c = x["conservative_followup"]
    return f"""<section id="synthetic-memory-decision" aria-labelledby="synthetic-memory-title" style="margin:2rem 0;padding:1rem;border:1px solid #b5c6cb;border-radius:8px">
<p><small>JAN 1 BRIEF FOLLOW-UP · DESIGNED SYNTHETIC TEST</small></p>
<h2 id="synthetic-memory-title">Decision regression: fewer characters, three false SUPPORT decisions</h2>
<p>We ran the proposed memory comparison on {n} fictional artifact-review tasks. Two separate full-history readers (A1/A2) saw identical record content; the deterministic compact representation (B) kept the same {x["notes_omitted"]} record IDs and order but omitted free-text notes. <b>Do not adopt this naive projection as a decision policy.</b></p>
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;text-align:left"><thead><tr><th scope="col">Observed result</th><th scope="col">Full A1</th><th scope="col">Full A2</th><th scope="col">Compact B</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<p><b>Same-memory repeats:</b> {repeat["decision_disagreements"]}/{n} decision disagreements. Compact vs either full reader: {p["decision_disagreements"]}/{n}, an observed excess of {excess:.0f} percentage points on these constructed cases; {p["correctness_wins_b"]} wins / {p["correctness_losses_b"]} losses / {p["correctness_ties"]} ties. All three incorrect SUPPORT decisions should have been HOLD.</p>
<p><b>Three omitted gate-critical constraints:</b></p><ul>{"".join("<li>" + e(v) + "</li>" for v in x["loss_mechanisms"].values())}</ul>
<p>Compact memory saved {x["evidence_char_reduction_percent"]:.2f}% of selected evidence characters. The next candidate must preserve explicit measurement applicability, action scope and invalidation status before another reader comparison.</p>
<p><b>Conservative follow-up (actual identity check):</b> preserved {c["nonempty_notes_preserved"]}/{c["record_count"]} nonempty notes on gate-bearing records; {c["original_characters"]:,} → {c["projected_characters"]:,} evidence characters, zero characters saved. No records changed, so no new reader rerun or semantic score was claimed. This exact-preservation policy yielded no compression in these fixtures; it does not establish that safe compression elsewhere is impossible.</p>
<p><small>Constructed synthetic examples deliberately include note-dependent decisions; readers are separate same-family contexts. No paper replication, learned compression, real human/provider evaluation, deployment, population estimate, retrieval score, token savings or equal budget. No actual distribution or approval was performed.</small></p>
<details><summary>Aggregate receipt provenance</summary><p><small>Independent grade SHA-256: <code>{e(x["grade_sha256"])}</code><br>Conservative receipt SHA-256: <code>{e(c["receipt_sha256"])}</code><br>Predeclared plan SHA-256: <code>{e(c["plan_sha256"])}</code><br>Public aggregate SHA-256: <code>{HASH}</code></small></p></details>
</section>
"""


if __name__ == "__main__":
    s = render(read())
    (ROOT / "section.html").write_text(s)
    (ROOT / "index.html").write_text(
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Memory decision regression</title></head><body style="max-width:760px;margin:auto;padding:12px;font:16px Arial,sans-serif;line-height:1.5;color:#23343b">'
        + s
        + "</body></html>\n"
    )
