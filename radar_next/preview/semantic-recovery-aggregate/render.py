"""Portable aggregate-only HTML fragment; no inference or grade computation."""

import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "aggregate.json"
HASH = "55c8a3d73e2f3892f1fafeaa7c4fa12434eb6be7b344e759f88168d2a3aa898f"


def esc(t):
    return html.escape(str(t), quote=True)


def read(path=DATA):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != HASH:
        raise ValueError("aggregate digest mismatch")
    return json.loads(raw)


def render(d):
    b, a = (d["arms"][k] for k in ("baseline", "adjacent"))

    def row(label, left, right):
        return f"<tr><th scope='row'>{esc(label)}</th><td>{esc(left)}</td><td>{esc(right)}</td></tr>"

    def ratio(x, k, n="n"):
        return f"{x[k]}/{x[n]}"

    rows = [
        row("Strict local label + exact minimal proof", ratio(b, "joint_exact"), ratio(a, "joint_exact")),
        row(
            "Local reference agrees with intended target",
            ratio(b, "local_reference_vs_target"),
            ratio(a, "local_reference_vs_target"),
        ),
        row(
            "Reader agrees with intended target (descriptive)",
            ratio(b, "prediction_vs_target"),
            ratio(a, "prediction_vs_target"),
        ),
        row(
            "Intended proof-eligible: target + local exact joint",
            ratio(b, "intended_proof_target_and_local_joint_exact", "intended_proof_eligible_n"),
            ratio(a, "intended_proof_target_and_local_joint_exact", "intended_proof_eligible_n"),
        ),
        row(
            "Six original gap queries: strict local joint",
            ratio(b["gaps"], "joint_exact"),
            ratio(a["gaps"], "joint_exact"),
        ),
        row(
            "Six gaps: reader and local reference agree with target",
            ratio(b["gaps"], "prediction_vs_target"),
            ratio(a["gaps"], "prediction_vs_target"),
        ),
        row(
            "Actual selected characters",
            f"{b['actual_chars']:,}",
            f"{a['actual_chars']:,} (+{(a['actual_chars'] / b['actual_chars'] - 1) * 100:.2f}%)",
        ),
    ]
    ambiguity = "".join(
        f"<li><b>{esc(x['arm'].title())}:</b> {esc(x['interpretation'])}</li>" for x in d["ambiguities"]
    )
    return f"""<section id="semantic-recovery-grade" aria-labelledby="semantic-recovery-grade-title" style="margin:2rem 0;padding:1rem;border:1px solid #b5c6cb;border-radius:8px">
<p><small>DEC 31 · HISTORICAL OPEN DEVELOPMENT · SEMANTIC RECOVERY</small></p>
<h2 id="semantic-recovery-grade-title">Better evidence coverage, same strict local grade</h2>
<p>Adjacent passage expansion yielded more matches to the intended target, while strict local judgment and minimal-proof agreement stayed <b>17/18</b> in both arms. The original six wrong-citation queries were included once each.</p>
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;text-align:left"><thead><tr><th scope="col">Observed diagnostic</th><th scope="col">Baseline</th><th scope="col">Adjacent</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<p><small>Target agreement is descriptive against authored intended-source labels, not independently established truth. Proof-eligible means intended entailed/refuted cases only; insufficient targets are excluded. Both readers and local references are separate context-isolated same-family agents.</small></p>
<details><summary>Two strict disagreements and alternate readings</summary><ul>{ambiguity}</ul><p>Each local reference explicitly allowed the alternate <em>label</em> reading: label-only sensitivity <b>{ratio(b, "label_match_with_explicit_ambiguity_alternate")} in baseline and {ratio(a, "label_match_with_explicit_ambiguity_alternate")} in adjacent</b>. Alternate proof sets were not adjudicated. Strict local label + exact minimal proof remains 17/18 each; the reference disagreement is not erased.</p></details>
<p><b>Paired local outcome:</b> one adjacent win, one loss, sixteen ties. No citations outside supplied packets in either arm. Same 360-character maximum per document, but not equal actual characters, tokens or measured cost.</p>
<p><small>Reused 18 queries, six correlated source families, different same-family readers and local references; no human, held-out, authenticated provider, true-support generalization or production claim. This is a development diagnostic, not a promotion decision.</small></p>
<details><summary>Aggregate receipt provenance</summary><p><small>Frozen mechanical grade SHA-256: <code>{esc(d["grade_receipt_sha256"])}</code><br>Public aggregate SHA-256: <code>{HASH}</code></small></p></details>
</section>
"""


if __name__ == "__main__":
    (ROOT / "section.html").write_text(render(read()))
