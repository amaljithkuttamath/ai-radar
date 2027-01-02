"""Render a portable aggregate-only historical diagnostic."""

import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).parent
HASH = "f97095718de9ca9f7f3796392a31ed0449a41cd0e739eed0a5d9e6192584c77f"


def read(path=ROOT / "aggregate.json"):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != HASH:
        raise ValueError("aggregate digest mismatch")
    return json.loads(raw)


def esc(x):
    return html.escape(str(x), quote=True)


def render(x):
    arms = [x["arms"][a] for a in ("baseline", "centered", "sentence")]
    b, c, s = arms

    def ratio(a, k, n="n"):
        return f"{a[k]}/{a[n]}"

    def row(label, values):
        return (
            f"<tr><th scope='row'>{esc(label)}</th>" + "".join(f"<td>{esc(v)}</td>" for v in values) + "</tr>"
        )

    rows = [
        row(label, [ratio(a, k, n) for a in arms])
        for label, k, n in [
            ("Complete intended evidence boundary", "boundary_complete", "n"),
            ("Strict local verdict + exact minimal spans", "strict_joint", "n"),
            ("Local reference matches intended target (descriptive)", "local_reference_vs_target", "n"),
            ("Reader matches intended target (descriptive)", "reader_vs_target", "n"),
            (
                "Intended E/C target + strict local joint",
                "intended_proof_target_and_local_joint",
                "intended_proof_eligible_n",
            ),
        ]
    ]
    rows.extend(
        row(label, [ratio(a["gaps"], k) for a in arms])
        for label, k in [
            ("Six original gaps: strict local joint", "strict_joint"),
            ("Six original gaps: target + strict local joint", "target_and_local_exact_joint"),
        ]
    )
    rows.append(row("Actual selected characters", [f"{a['actual_chars']:,}" for a in arms]))
    decrease = (1 - s["actual_chars"] / b["actual_chars"]) * 100

    def wlt(k):
        p = x["paired"][k]
        return f"{p['win']} gain / {p['loss']} loss / {p['tie']} ties"

    return f"""<section id="sentence-semantic-grade" aria-labelledby="sentence-semantic-grade-title" style="margin:2rem 0;padding:1rem;border:1px solid #b5c6cb;border-radius:8px">
<p><small>DEC 31 · HISTORICAL OPEN DEVELOPMENT · SENTENCE-AWARE PASSAGES</small></p>
<h2 id="sentence-semantic-grade-title">Complete boundaries with fewer characters in this replay</h2>
<p>All 18 reused queries contained their intended evidence boundaries in the sentence-aware packet. Strict packet-local verdict + exact span agreement was {ratio(s, "strict_joint")} and actual selected characters fell <b>{decrease:.1f}%</b> from baseline. The boundary audit measures offsets, not semantic sufficiency.</p>
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;text-align:left"><thead><tr><th scope="col">Observed diagnostic</th><th scope="col">Baseline</th><th scope="col">Centered</th><th scope="col">Sentence-aware</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<p><small>Strict local agreement compares the reader's verdict and exact minimal span set to a separately authored packet-local reference. Intended target is the earlier source-relative authored label, not truth. E/C includes only intended entailed or contradicted claims, excluding insufficient claims.</small></p>
<p><b>Paired strict outcomes:</b> sentence-aware vs baseline {wlt("sentence_minus_baseline")}; vs centered {wlt("sentence_minus_centered")}. The boundary audit records anchored character-budget validation. Actual character totals differ; this is not an equal-cost or token comparison. One selected document supplied no excerpt and was explicitly unavailable as evidence. No out-of-packet citations.</p>
<details><summary>Ambiguity sensitivity, separate from strict results</summary>
<p>Explicit alternate adjudications were {c["explicit_alternate_adjudications"]} in centered and {s["explicit_alternate_adjudications"]} in sentence-aware. Neither sentence-aware alternate was needed. Label-only sensitivity was {", ".join(ratio(a, "label_sensitivity") for a in arms)}; explicit alternate label + proof sensitivity was {", ".join(ratio(a, "joint_sensitivity_explicit_proof_only") for a in arms)} for baseline, centered and sentence-aware respectively. Baseline's alternate label has no alternate proof adjudication and cannot increase its exact proof result.</p></details>
<p><small>Same six correlated source families and reused historical open-development queries; different context-isolated same-family readers and references. No authenticated human gold, held-out or production evaluation, general superiority, token savings, or promotion conclusion.</small></p>
<details><summary>Aggregate receipt provenance</summary><p><small>Boundary grade SHA-256: <code>{esc(x["boundary_sha256"])}</code><br>Semantic grade SHA-256: <code>{esc(x["semantic_sha256"])}</code><br>Public aggregate SHA-256: <code>{HASH}</code></small></p></details>
</section>
"""


if __name__ == "__main__":
    (ROOT / "section.html").write_text(render(read()))
